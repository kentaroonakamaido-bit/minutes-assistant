#!/usr/bin/env bash
# 手元のデータベースを作り直す。リポジトリの直下で実行する（Section 15.3）。
#
#   ./scripts/reset-db.sh
#
# 使うとき：別のマイグレーションを含むブランチに切り替えたとき（レビューで人のブランチを試すときなど）、
#           手元の DB が壊れたとき（Can't locate revision、Multiple head revisions と出たときなど）
# すること：1. db のコンテナとボリュームを消して、作り直す（手元の DB のデータは、全部消える）
#           2. いまのブランチのマイグレーションを流す（uv run alembic upgrade head）
#           3. 初期データ（名簿の8名と会議シリーズ）を入れ直す（uv run python -m scripts.seed）。
#              Section 5.4 で作る scripts/seed_demo.py があれば、デモの会議とタスクも入れ直す
#           テスト用のデータベース（training_db_test）も同じボリュームの中なので、一緒に消える。
#           次の uv run pytest が、いまのブランチの形で作り直す。
set -euo pipefail
cd "$(dirname "$0")/.."

fail() {
  echo "止めました：$1" >&2
  exit 1
}

for cmd in docker uv; do
  command -v "$cmd" >/dev/null || fail "$cmd が見つかりません。入れてから、もう一度実行してください"
done
docker info >/dev/null 2>&1 || fail "Docker が動いていません。Docker Desktop を起動してください"
[ -f backend/.env ] ||
  fail "backend/.env がありません。cp backend/.env.example backend/.env で作り、値を入れてください"

echo "1. db のコンテナとボリュームを作り直します（手元の DB のデータは消えます）"
docker compose down --volumes
docker compose up -d --wait db

echo "2. いまのブランチのマイグレーションを流します"
cd backend
uv run alembic upgrade head

echo "3. 初期データを入れます"
uv run python -m scripts.seed
if [ -f scripts/seed_demo.py ]; then
  uv run python -m scripts.seed_demo
fi

echo "作り直しました。テスト用の DB は、次の uv run pytest で作り直されます"
