#!/usr/bin/env bash
# AWS（ECS）で動かす。リポジトリの直下で、AWS を動かす代表の1人が実行する（Section 15.4）。
#
#   ./scripts/deploy.sh        1. 画面と API のイメージを作って ECR に送る
#                              2. ECS の一度きりのタスクで alembic upgrade head を動かし、本番の表を新しくする
#                              3. ECS のサービスを、新しいイメージで入れ直す
#   ./scripts/deploy.sh seed   初期データを入れる（ECS の一度きりのタスクで python -m scripts.seed を動かす）
#
# 先にすること：aws sso login --profile minutes と export AWS_PROFILE=minutes（AWS のアカウントと SSO の
# ユーザーは運営が用意する）、cd infra && terraform apply、SSM に秘密の値を入れる。
# イメージのタグは、いまのコミットの SHA（:latest は使わない）。コミットしていない変更があると止まる
set -euo pipefail
cd "$(dirname "$0")/.."

fail() {
  echo "止めました：$1" >&2
  exit 1
}

for cmd in aws docker terraform jq git; do
  command -v "$cmd" >/dev/null || fail "$cmd が見つかりません。入れてから、もう一度実行してください（jq は brew install jq）"
done
docker info >/dev/null 2>&1 || fail "Docker が動いていません。Docker Desktop を起動してください"
aws sts get-caller-identity >/dev/null 2>&1 ||
  fail "AWS にログインしていません。aws sso login --profile minutes を実行し、export AWS_PROFILE=minutes にしてください"

# infra/ の terraform output から、作ったものの名前を読む
tf() { terraform -chdir=infra output -raw "$1" 2>/dev/null || fail "infra の値（$1）が読めません。先に cd infra && terraform apply を実行してください"; }
REGION=$(tf region)
CLUSTER=$(tf cluster_name)
SERVICE=$(tf service_name)
FAMILY=$(tf task_family)
WEB_REPO=$(tf ecr_web_url)
API_REPO=$(tf ecr_api_url)
LOG_GROUP=$(tf log_group)
export AWS_REGION="$REGION"

# 一度きりのタスクで、api コンテナのコマンドだけを替えて動かし、終わるのを待つ
#   run_once <タスク定義> <足す環境変数の JSON> <コマンド…>
run_once() {
  local task_def=$1 env_json=$2
  shift 2
  local command_json overrides task_arn exit_code
  command_json=$(printf '%s\n' "$@" | jq -R . | jq -s .)
  overrides=$(jq -n --argjson cmd "$command_json" --argjson env "$env_json" \
    '{containerOverrides: [{name: "api", command: $cmd, environment: $env}]}')
  task_arn=$(aws ecs run-task --cluster "$CLUSTER" --task-definition "$task_def" \
    --capacity-provider-strategy capacityProvider=FARGATE_SPOT,weight=1 \
    --network-configuration "awsvpcConfiguration={subnets=[$(tf public_subnet_ids)],securityGroups=[$(tf ecs_security_group_id)],assignPublicIp=ENABLED}" \
    --overrides "$overrides" --query 'tasks[0].taskArn' --output text)
  aws ecs wait tasks-stopped --cluster "$CLUSTER" --tasks "$task_arn"
  # api コンテナのログ（CloudWatch Logs）を出す
  aws logs get-log-events --log-group-name "$LOG_GROUP" --log-stream-name "api/api/${task_arn##*/}" \
    --query 'events[].message' --output text | tr '\t' '\n' || true
  exit_code=$(aws ecs describe-tasks --cluster "$CLUSTER" --tasks "$task_arn" \
    --query "tasks[0].containers[?name=='api'].exitCode | [0]" --output text)
  [ "$exit_code" = "0" ] || fail "一度きりのタスク（$*）が失敗しました（終了コード $exit_code）。上のログを確かめてください"
}

deploy() {
  [ -z "$(git status --porcelain)" ] ||
    fail "コミットしていない変更があります。イメージのタグはコミットの SHA なので、先にコミットしてください"
  [ -f "samples/チーム名簿.csv" ] ||
    fail "samples/ がありません。お題の資料のサンプルデータ.zip をリポジトリの直下に解凍し、コミットしてください（初期データに使う）"

  local tag current next revision
  tag=$(git rev-parse --short HEAD)

  echo "1. コミット $tag のイメージを作って、ECR に送ります（Graviton 用の linux/arm64）"
  aws ecr get-login-password | docker login --username AWS --password-stdin "${API_REPO%%/*}" >/dev/null
  # api のイメージには、初期データの CSV（samples/）も入れる（./scripts/deploy.sh seed で使う）
  docker build --platform linux/arm64 --build-context samples=samples -t "$API_REPO:$tag" backend
  docker build --platform linux/arm64 -t "$WEB_REPO:$tag" frontend
  docker push "$API_REPO:$tag"
  docker push "$WEB_REPO:$tag"

  # いまのタスク定義を写し、イメージだけを差し替えた新しい版を登録する
  current=$(aws ecs describe-task-definition --task-definition "$FAMILY" --query taskDefinition)
  next=$(echo "$current" | jq --arg web "$WEB_REPO:$tag" --arg api "$API_REPO:$tag" '
    .containerDefinitions |= map(
      if .name == "web" then .image = $web elif .name == "api" then .image = $api else . end)
    | {family, executionRoleArn, taskRoleArn, networkMode, containerDefinitions,
       requiresCompatibilities, cpu, memory, runtimePlatform}
    | with_entries(select(.value != null))')
  revision=$(aws ecs register-task-definition --cli-input-json "$next" --query taskDefinition.revision --output text)

  echo "2. 一度きりのタスクで、本番の表を新しくします（alembic upgrade head）"
  run_once "$FAMILY:$revision" '[]' alembic upgrade head

  echo "3. サービス $SERVICE を $FAMILY:$revision に入れ替えます（新しいタスクがヘルスチェックに通るまで、数分かかります）"
  aws ecs update-service --cluster "$CLUSTER" --service "$SERVICE" --task-definition "$FAMILY:$revision" >/dev/null
  aws ecs wait services-stable --cluster "$CLUSTER" --services "$SERVICE" ||
    fail "入れ替えが終わりませんでした。CloudWatch Logs の $LOG_GROUP で、api と web のログを確かめてください"
  echo "公開しました：$(tf alb_url)"
}

seed() {
  local password image
  password=$(grep -E '^SEED_PASSWORD=' backend/.env 2>/dev/null | cut -d= -f2- || true)
  [ -n "$password" ] || fail "backend/.env の SEED_PASSWORD が空です。名簿の8名の最初のパスワードを入れてください"
  image=$(aws ecs describe-task-definition --task-definition "$FAMILY" \
    --query "taskDefinition.containerDefinitions[?name=='api'].image | [0]" --output text)
  [[ "$image" != *":init" ]] || fail "まだイメージを送っていません。先に ./scripts/deploy.sh を実行してください"

  echo "一度きりのタスクで、初期データを入れます"
  run_once "$FAMILY" "$(jq -n --arg pw "$password" '[{name: "SEED_PASSWORD", value: $pw}]')" \
    python -m scripts.seed
  echo "初期データを入れました。$(tf alb_url) で確かめます"
}

case "${1:-}" in
"") deploy ;;
seed) seed ;;
*) fail "使い方：./scripts/deploy.sh または ./scripts/deploy.sh seed" ;;
esac
