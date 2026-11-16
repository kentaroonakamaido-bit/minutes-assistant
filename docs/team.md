# チームの決まり（担当表とブランチ）

## メンバー
最初のプルリクエスト（Section 2.5）で、1人1行ずつ足します（ブランチの例 `feature/docs-team-青木`）。

| 名前 | GitHub のユーザー名 | やってみたいこと |
|---|---|---|
| | | |

## 担当表
機能ごとに1人が、要件の見直し → テスト（先に書く）→ 実装 → 画面 までを受け持ちます（Section 15.1）。担当とブランチの欄は、チームで決めて書きます。

| 機能 | 中身 | 主な API | 画面 | 担当 | ブランチ |
|---|---|---|---|---|---|
| A. ログインと見える範囲 | JWT のログイン、参加者だけに見せる確認 | /auth/*、/users/me | LoginPage | | |
| B. 議事録の取り込み | 会議シリーズ・日付・参加者を選び、文字起こしを貼って保存 | /series、/series/{id}/meetings、POST /meetings、/users | ImportPage | | |
| C. 抽出と確認・修正 | LLM で決定・ToDo・未決に仕分け、人が直して確定（ToDo からタスクを作る） | /meetings/{id}/extract、/meetings/{id}、/meetings/{id}/items/{item_id}、/meetings/{id}/confirm | ReviewPage | | |
| D. タスク一覧と持ち越し | 担当者別・期限別の一覧、完了の切り替え、持ち越しの絞り込み | GET /tasks、PATCH /tasks/{id} | TasksPage | | |

- 3人のチームは、A と B を1人で受け持ちます。
- 5人のチームは、5人目が Scope 2 の「会議シリーズとメンバーの管理」か「抽出の精度の計測」を受け持ちます。

## 進め方
1. **全員で決める（Chapter 1〜6）**：要件（docs/backlog.md）と担当 → 共通の画面（docs/mock/）→ テーブル（docs/db.md、マイグレーション）→ API の約束（docs/api.md、backend/openapi.json）。全部のテーブルと API の形を先に決めて、プルリクエストで合意してマージします。機能をまたぐ約束だからです。
2. **機能ごとに1人が作る（Section 15.1）**：自分のブランチで、自分の機能のファイルを作ります。
3. **見せ合う（15.2）→ マージしてつなぐ（15.3）→ AWS で動かす（15.4。代表の1人が画面を共有して行う）**。

## ブランチとプルリクエスト
- ブランチ：`main` ← `feature/<機能>-<短い名前>`。`main` に直接 push しません。
  - 例：`feature/auth-login`（A）、`feature/meetings-import`（B）、`feature/review-confirm`（C）、`feature/tasks-carryover`（D）
  - 資料：`feature/docs-backlog`、`feature/docs-mock`、`feature/docs-architecture`。最初のプルリクエストは `feature/docs-team-<名字>`
- プルリクエストを出す前に、手元でテストと Lint を通します（backend：`uv run pytest`、`uv run ruff check`。frontend：`npm test`、`npm run lint`）。
- CI（GitHub Actions）が緑になってから、レビューを頼みます。1人以上が承認したら、squash merge でマージします。
- ブランチ保護（main への直接の push を止め、承認と CI の成功がないとマージできなくする GitHub の設定）は、非公開のリポジトリでは GitHub の有料のプランでないと使えません。使えないときは、上の決まりをチームの約束として守ります。
- レビューの観点：要件、テスト、認可（参加者でない人に見せない）、秘密の値、読みやすさ。`/review` のスキルで、コメントの下書きを作れます。

## ぶつからないための決まり
- **自分の機能のファイルだけを直す。** 新しく作るファイルは、機能ごとに分けます。
  - backend：`app/api/v1/endpoints/<名前>.py`、`app/api/v1/schemas/<名前>.py`、`app/services/<名前>.py`、`app/repositories/<名前>.py`、`tests/unit/`、`tests/integration/` の自分のテスト
  - frontend：`src/pages/<画面>.tsx`、`src/features/<機能>/`、`tests/` の自分のテスト
- **共通のファイルを直すときは、チームに一言かけて、小さなプルリクエストで先にマージする。** 共通のファイル：`app/models/`、`alembic/versions/`、`app/api/v1/router.py`、`app/api/deps.py`、`app/core/`、`src/routes.tsx`、`src/shared/`、`pyproject.toml`、`package.json`。
- **表は Section 5.4 で全部決めて、先にマージする。** 最初からある4つ（users、user_aliases、meeting_series、series_members）に、meetings、meeting_attendees、items、tasks を足すマイグレーションを、チームで1つ作ります。
- **そのあとのマイグレーションは、1つのプルリクエストに1つまで。** 作る前に `main` を取り込みます。マージの前に `uv run alembic heads` が1行だけであることを確かめます。2行出たら流れが分かれているので、自分のマイグレーションを消し、`main` を取り込んでから作り直します。
- **API を変えたら、約束を書き出し直してコミットする。** `cd backend && uv run python scripts/export_openapi.py` → `cd frontend && npm run gen:api`。書き出し忘れは、テスト（`tests/integration/test_openapi.py`）が見つけます。`openapi.json` と `generated.ts` がコンフリクトしたら、手で直さず、`main` を取り込んでから両方を作り直します。
- **依存（ライブラリ）は、最初に入れてある。** 足すときはチームに一言かけます。`uv.lock` や `package-lock.json` がコンフリクトしたら、`main` の版を採ってから、`uv add` や `npm install` をやり直します。

## 機能 A がマージされるまで
- `backend/app/api/deps.py` の `get_current_user` は、いつも users の id 1（田中さん）の行を返す仮の形です。そのため、B〜D は A を待たずに作れます。先に初期データを入れておきます（`uv run python -m scripts.seed`）。
- テストでは、`tests/conftest.py` の `make_user` で利用者を作り、`login_as` でログインした人にします。
- 参加者かを確かめる `app/services/access.py` の `require_series_member` は、B〜D も使います。A の担当は、これを最初の小さなプルリクエストでマージします。

## 毎日の共有
- Slack のスレッドに、昨日やったこと、今日やること、困っていることを書きます。

## LLM の API キー
- 各自の手元：各自のキー（`backend/.env`。費用は自己負担）。本番：チームで1本に決めたキー（SSM Parameter Store。入れるのは代表）。CI：使わない（テストはモック）。
- 一度抽出した結果は、`backend/tests/fixtures/extract_<日付>.json` に保存して使い回します。LLM を本物で呼ぶのは、指示文を直したときだけです。
