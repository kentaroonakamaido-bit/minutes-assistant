# minutes-assistant-starter

ブートキャンプ Sprint2 の教材用リポジトリです。議事録タスク抽出アシスタントを、チームで作るための土台が入っています。
チームの代表1人が「Use this template」で、チームのリポジトリ `minutes-assistant` を作り、ほかのメンバーを Collaborator に招待します。全員が `git clone` してから使います（Section 1.4）。

## 入っているもの

| もの | 中身 |
|---|---|
| backend/ | API の土台（FastAPI）。`/api/v1/health`、`/api/v1/users/me`、設定、DB の接続、最初の表（利用者、呼ばれ方、会議シリーズ、参加者）のマイグレーション、仮の `get_current_user`（いつも田中さん）、テストの道具（pytest）、`scripts/seed.py`（初期データ）、`scripts/export_openapi.py`（API の約束を書き出す） |
| frontend/ | 画面の土台（React 19 + Vite + TypeScript、MUI、TanStack Query）。共通のレイアウト、4つの画面の置き場所、API を呼ぶ入口、orval の設定、テストの道具（Vitest） |
| compose.yaml | 手元で、DB（PostgreSQL 18）、API、画面（nginx）をコンテナで動かす |
| infra/、scripts/deploy.sh | AWS で動かすための構成（Terraform。運営が用意したもの）と、公開の手順（Section 15.4） |
| .github/ | CI（プルリクエストのたびに、テストと Lint を動かす）と、プルリクエストのひな形 |
| docs/rfp.md | 依頼主からの依頼書 |
| docs/team.md | 担当表の枠と、チームの決まり（ブランチ、レビュー、ぶつからないための決まり） |
| CLAUDE.md、.claude/ | Claude Code が読むこのプロジェクトの決まり、スキル、日本語で返事をする設定 |
| THIRD_PARTY_NOTICES.md | 取り込んだ英語のスキルの出どころ、版、ライセンス |

`samples/`（お題のサンプルデータ）は入っていません。お題の資料の「サンプルデータ.zip」を、代表がリポジトリの直下に解凍し、1回コミットします（架空のデータなので、チームのリポジトリに入れてかまいません）。

## スキル

スキルは `.claude/skills/` に入っています。2つの種類があります。

### 工程ごとのスキル（日本語。教材のセクションで使う）
Claude Code で `/名前` と打つか、依頼文の中で名前を挙げると使われます。中で、下の「土台のスキル」を呼びます。スキルが作るのは下書きなので、読んで直してから採ります。

| 名前 | 使うセクション | 作るもの | 中で呼ぶ土台のスキル |
|---|---|---|---|
| requirements | 3.4 | docs/backlog.md、docs/team.md の機能の分け方の案 | grilling、spec-driven-development、planning-and-task-breakdown |
| mock | 4.1 | docs/mock/*.html（4つの画面と、共通のレイアウト） | prototype、frontend-ui-engineering |
| db-design | 5.4 | docs/db.md、backend/app/models/*.py、マイグレーション | なし |
| api-design | 6.3 | docs/api.md、backend/app/api/v1/schemas/*.py、仮の endpoints（501）、backend/openapi.json | api-and-interface-design、fastapi |
| ai-design | 7.1（機能 C の人は 15.1） | backend/prompts/extract.md、backend/app/llm/schemas.py、docs/ai-tests.md | security-and-hardening（と、Claude Code に元から入っている claude-api） |
| tdd | 9.2、15.1 | 失敗するテスト → 実装 → コミット | test-driven-development、fastapi、uv、debugging-and-error-recovery（画面では frontend-ui-engineering。ストーリーがはっきりしないときは grilling、planning-and-task-breakdown） |
| review | 2.4、15.2、15.3 | プルリクエストのレビューのコメントの下書き | code-review-and-quality、security-and-hardening、git-workflow-and-versioning |
| deploy | 15.4 | AWS で動かす手順のチェックリスト（docs/deploy.md） | aws-containers、debugging-and-error-recovery |
| architecture | 20.1 | docs/architecture.md（構成図と処理の流れ） | なし |

`/review` と打つと、このプロジェクトの review のスキルが動きます。Claude Code に元からあるレビューは `/code-review` で使えます。

### 土台のスキル（英語。そのまま取り込んだもの）
ベストプラクティスとして広く使われているスキルを、元の版のまま取り込んでいます。ふだんは、上の工程ごとのスキルから呼ばれます。説明文（description）の先頭にだけ、日本語の頼み方を足しています。本文は英語ですが、返事と作るファイルは日本語になります（.claude/settings.json と .claude/hooks/ で、日本語で答えるようにしています）。

| 出どころ | スキル |
|---|---|
| Addy Osmani（addyosmani/agent-skills、MIT） | spec-driven-development、planning-and-task-breakdown、frontend-ui-engineering、api-and-interface-design、security-and-hardening、test-driven-development、debugging-and-error-recovery、code-review-and-quality、git-workflow-and-versioning |
| Matt Pocock（mattpocock/skills、MIT） | grilling（grill-me の中身）、prototype |
| FastAPI（fastapi/fastapi、MIT） | fastapi |
| Astral（astral-sh/agent-plugins、Apache-2.0 または MIT） | uv |
| AWS（aws/agent-toolkit-for-aws、Apache-2.0） | aws-containers |

Addy Osmani のスキルが使う共通のチェックリストは `.claude/references/` にあります。出どころ、版（コミット）、ライセンスは THIRD_PARTY_NOTICES.md にあります。土台のスキルの中身は書き換えないでください。
fastapi のスキルは FastAPI Cloud と SQLModel をすすめますが、このプロジェクトは AWS と SQLAlchemy 2 + Alembic を使います（工程ごとのスキルに、そう書いてあります）。

## 手元で動かす

最初に1回だけ（`samples/` を解凍してから）：

```sh
cd backend
uv sync
cp .env.example .env                    # 値を入れる（作り方は .env.example に書いてある）
docker compose up -d db                 # DB をコンテナで動かす
uv run alembic upgrade head             # 表を作る
uv run python -m scripts.seed           # 初期データ（名簿の8名、会議シリーズ3件と参加者）を入れる
cd ../frontend
npm install
```

ふだんの開発（ターミナルを2つ使う）：

```sh
# ターミナル1：API（http://localhost:8000/docs）
docker compose up -d db
cd backend
uv run uvicorn app.main:app --reload

# ターミナル2：画面（http://localhost:5173）
cd frontend
npm run dev
```

画面を開くとタスク一覧の仮の画面（/tasks）に移り、右上に「田中 大輔」と出れば、画面 → API → DB の道が通っています（ログインの機能ができるまでは、いつも田中さんです）。

本番と同じ形で、全部をコンテナで動かすとき：`docker compose up --build` → http://localhost:8080

## よく使うコマンド

| コマンド | すること |
|---|---|
| `cd backend && uv run pytest` | API のテスト（先に `docker compose up -d db`。1つのファイルだけなら `uv run pytest tests/unit/test_dates.py`） |
| `cd backend && uv run ruff check`、`uv run ruff format` | API の書き方を確かめる、そろえる |
| `cd backend && uv run alembic revision --autogenerate -m "..."` | モデルの変更から、マイグレーションを作る（そのあと `uv run alembic upgrade head`） |
| `cd backend && uv run python scripts/export_openapi.py` | API の約束を backend/openapi.json に書き出す |
| `cd frontend && npm run gen:api` | openapi.json から、画面側の型とフック（useGetMe など）を作る |
| `cd frontend && npm test` | 画面のテスト |
| `cd frontend && npm run lint`、`npm run typecheck`、`npm run format` | 画面の書き方と型を確かめる、そろえる |
| `docker compose exec db psql -U postgres -d training_db -c "SELECT id, name FROM users;"` | 手元の DB の中身を見る |
| `./scripts/deploy.sh`、`./scripts/deploy.sh seed` | AWS で動かす、初期データを入れる（Section 15.4。代表の1人） |

ログイン（機能 A ができたあと）：メールは `tanaka@example.com` など（`姓のローマ字@example.com`。佐藤さんは `kenta.sato@example.com` と `megumi.sato@example.com`）、パスワードは `backend/.env` の `SEED_PASSWORD` です。

## 気をつけること

- `backend/.env` は GitHub に送りません（.gitignore に入っています）。値をチャットや Claude Code への依頼文に貼りません。
- テストと CI では、本物の LLM を呼びません。抽出の結果は `backend/tests/fixtures/` に保存して使い回します（費用を抑えるため）。
- AWS は、使い終わったら必ず `terraform -chdir=infra destroy` で消します（infra/README.md）。
