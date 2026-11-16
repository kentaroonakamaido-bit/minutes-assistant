---
name: deploy
description: "「AWS で動かして」「公開して」「デプロイして」「AWS を片付けて」と頼まれたとき（Section 15.4）。Deploy the minutes assistant to AWS with the prepared Terraform in infra/ and scripts/deploy.sh, verify it, and tear it down; shows the checklist in chat and creates no files."
---

# deploy：AWS で動かして確かめ、最後に片付ける

## 最初に呼ぶスキル（英語のスキル。Skill ツールで呼ぶ）
1. 最初に Skill ツールで `aws-containers` を呼ぶ。ECS、Fargate、ECR の仕組みと、タスクが止まったときの調べ方は、このスキル（references/ecs.md、references/ecr.md）に従う
2. うまくいかないときは、Skill ツールで `debugging-and-error-recovery` を呼ぶ

英語のスキルの手順に従いながら、返事と作るものは日本語にする。英語のスキルとこのファイルの決まりが食い違うときは、このファイルを優先する。

### 英語のスキルと違うところ
- AWS の構成は、運営が用意した infra/ の Terraform と scripts/deploy.sh で作る。aws-containers のスキルにある別の作り方（ECS Express Mode、EKS、Elastic Beanstalk、AWS のコンソールでの手作業）には変えない
- 設定を変える案（Action Logs を有効にするなど）は、AWS のコンソールで直接変えず、代表の人に伝えて相談する
- AWS の MCP サーバーは入っていない。調べるときは aws コマンド（AWS CLI）を使う

## 読むもの
- infra/（Terraform。運営が用意したもの）、infra/README.md
- scripts/deploy.sh、compose.yaml（手元で同じ形で動くか）、backend/.env.example（秘密の値の名前）

## 作るもの
下のチェックリストを、チャットに表示する。リポジトリにはファイルを作らない（`./scripts/deploy.sh` は、コミットしていない変更が残っていると止まるため）。
終わったものは、チャットで印を付けて表示し直す。コマンドは1つずつ、代表の人に確かめてから実行する。AWS の画面の名前は変わることがあるので、公式ドキュメントで確かめる。

### 0. 始める前に
- [ ] 費用を確かめた：動かしている間、1日あたり 1.9〜2.6 ドルほど（例。ALB、RDS、ECS のタスク、パブリック IPv4）。AWS Budgets で予算のアラート（例 月30ドル）を設定した
- [ ] AWS のアカウントと IAM Identity Center（SSO）のユーザーは、運営がチームごとに用意している。代表が運営からの招待を受け、`aws configure sso --profile minutes` をした。その日の作業の前に `aws sso login --profile minutes` と `export AWS_PROFILE=minutes`。ルートユーザーは使わない
- [ ] 道具がある：aws、terraform、docker（Docker Desktop が動いている）、jq
- [ ] main が最新で、CI が緑。samples/ がコミットしてある。`git status` に何も出ない（コミットしていない変更が無い）

### 1. AWS の構成を作る（約15分）
- [ ] `cd infra && terraform init && terraform plan`。作るものが 28 であることと、消すものが無いことを読んで確かめる
- [ ] `terraform apply`。終わるまで、RDS に時間がかかる
- [ ] 直後は、まだイメージが無いので、ECS のタスクの起動の失敗が続く（次の手順で直る）

### 2. 秘密の値を SSM に入れる（値を画面やチャットに出さない）
- [ ] `aws ssm put-parameter --name /minutes/DATABASE_URL --type SecureString --value "$(terraform -chdir=infra output -raw database_url)"`
- [ ] `aws ssm put-parameter --name /minutes/JWT_SECRET --type SecureString --value "$(openssl rand -hex 32)"`
- [ ] `read -rs KEY && aws ssm put-parameter --name /minutes/ANTHROPIC_API_KEY --type SecureString --value "$KEY"`（チームで1本に決めたキー）

### 3. 公開する
- [ ] `git status` に何も出ないことを、もう一度確かめる
- [ ] `./scripts/deploy.sh`：画面と API のイメージを ECR に送る → 一度きりのタスクで `alembic upgrade head` → サービスを新しいイメージで入れ直す
- [ ] `./scripts/deploy.sh seed`：初期データ（名簿の8名、会議シリーズ3件と参加者）を入れる
- [ ] `terraform -chdir=infra output alb_url` の URL を開き、/tasks が出ることを確かめる。`<URL>/api/v1/health` が `{"status":"ok"}`
- [ ] ログイン、取り込み、抽出、確認と確定、タスク一覧を、本番の URL で確かめる。デモのログインは、代表が画面を共有して行う（SEED_PASSWORD をチャットに書かない）
- [ ] ログを見る：`aws logs tail /ecs/minutes --since 10m`

### 4. 変更を出し直す
- [ ] main にマージされた変更を出すときは、main を pull し、`git status` が空であることを確かめてから `./scripts/deploy.sh`（タスク定義の版が minutes:2 → minutes:3 と上がる）
- [ ] 表を変えたマイグレーションも、deploy.sh が一度きりのタスクで流す（コンテナの起動のときではない）

### 5. 片付ける（発表が終わったら、必ず）
- [ ] `terraform -chdir=infra destroy`
- [ ] SSM の値を消す（Terraform の外で入れたので、destroy では消えない）：`aws ssm delete-parameters --names /minutes/DATABASE_URL /minutes/JWT_SECRET /minutes/ANTHROPIC_API_KEY`
- [ ] AWS のコンソールの請求の画面で、料金が増えていないことを、次の日にも確かめる

## うまくいかないとき
- 「AWS にログインしていません」：`aws sso login --profile minutes` と `export AWS_PROFILE=minutes` をやり直す。`aws sts get-caller-identity` で、だれとして入っているかを確かめる。権限が足りなければ、運営に知らせる
- 「コミットしていない変更があります」：`git status` で変わったファイルを確かめ、コミットするか、`git restore` で戻す
- ターゲットが unhealthy：`aws logs tail /ecs/minutes --since 10m` で api と web のログを見る。SSM の値が無い・違う、マイグレーションの失敗、が多い
- RDS が作れない：`aws rds describe-orderable-db-instance-options --engine postgres --engine-version 18 --db-instance-class db.t4g.micro` で、その組み合わせが使えるかを確かめる
- Fargate Spot のタスクが止められた：ECS が自動で新しいタスクを起動する。数分待つ

## 決まり
- 本番も HTTP で動かす（独自のドメインと HTTPS は使わない。ブートキャンプの制約）。実際のサービスでは HTTPS にして、Cookie に Secure を付ける
- infra/terraform.tfstate はコミットしない。destroy が終わるまで消さない
- 秘密の値を、ファイル、コミット、チャットに書かない
- 本番のデータを消すコマンド（destroy など）は、代表の人がはっきり頼んだときだけ実行する
