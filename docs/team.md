# チームの決まり（担当表とブランチ）

## メンバー
最初のプルリクエスト（Section 2.5）で、この表の最後に1人1行を足します（ブランチの例 `feature/docs-team-aoki`）。ほかの行は変えません。

| 名前 | GitHub のユーザー名 | やってみたいこと |
|---|---|---|

## 担当表
機能ごとに1人が、要件の見直し → テスト（先に書く）→ 実装 → 画面 までを受け持ちます（Section 15.1）。担当とブランチの欄は、Section 3.4 でチームが決めて書きます。

| 機能 | 中身 | API（/api/v1） | 画面 | 担当 | ブランチ |
|---|---|---|---|---|---|
| A. ログインと見える範囲 | JWT のログイン、参加者だけに見せる確かめ | POST /auth/login、POST /auth/refresh、POST /auth/logout | LoginPage | | |
| B. 議事録の取り込み | 会議シリーズ・日付・参加者を選び、文字起こしを貼って保存 | GET /users、GET /series、GET /series/{series_id}/meetings、POST /meetings | ImportPage | | |
| C. 抽出と確認・修正 | LLM で決定・ToDo・未決に仕分け、人が直して確定（ToDo からタスクを作る） | GET /meetings/{meeting_id}、POST /meetings/{meeting_id}/extract、PATCH と DELETE /meetings/{meeting_id}/items/{item_id}、POST /meetings/{meeting_id}/confirm | ReviewPage | | |
| D. タスク一覧と持ち越し | 担当者別・期限別の一覧、完了の切り替え、持ち越しの絞り込み | GET /tasks、PATCH /tasks/{task_id} | TasksPage | | |

- 3人のチームは、A と B を1人で受け持ちます。
- 5人のチームは、5人目が Scope 2 の「会議シリーズとメンバーの管理」か「抽出の精度の計測」を受け持ちます。
- GET /users/me と GET /health は、最初からあります。

## ファイルの持ち主
同じファイルを何人もが直すと、マージのときにぶつかります。そこで、ファイルごとに持ち主を決めてあります。自分の機能のファイルだけを直します。

| 機能 | backend（backend/app/ の下） | frontend（frontend/src/ の下） |
|---|---|---|
| A | api/v1/endpoints/auth.py、api/v1/schemas/auth.py、api/deps.py の get_current_user（仮の形を置き換える）、services/access.py の require_series_member（参加者かの確かめを足す）、core/security.py の JWT の関数 | pages/LoginPage.tsx、context/AuthContext.tsx（新しく作る）、ログインしていないとき（401）の動き：components/AppLayout.tsx の 401 の表示と、shared/api/mutator.ts の 401 → /auth/refresh |
| B | api/v1/endpoints/users.py（GET /users を足す）、api/v1/schemas/user.py（GET /users の形を足す）、api/v1/endpoints/series.py、api/v1/endpoints/meetings.py、api/v1/schemas/series.py、api/v1/schemas/meeting.py、services/import_service.py、repositories/import_repository.py | pages/ImportPage.tsx |
| C | api/v1/endpoints/meeting_review.py、api/v1/schemas/review.py、services/meeting_service.py（get_visible、確定 confirm など）、services/extract_service.py、services/dates.py（resolve_due。新しく作る）、repositories/meeting_repository.py、repositories/item_repository.py、llm/client.py の extract_items、llm/schemas.py、backend/prompts/extract.md | pages/ReviewPage.tsx |
| D | api/v1/endpoints/tasks.py、api/v1/schemas/task.py、services/task_service.py、repositories/task_repository.py | pages/TasksPage.tsx |

- endpoints、schemas、services、repositories のファイルは、最初から全部あります（中身は空で、先頭に持ち主が書いてあります）。`api/v1/router.py` には全部つないであるので、だれも router.py を直しません。自分の API は、自分の endpoints のファイルの router に足します。
- A は users.py を直しません（/users/me はそのまま。ログインした人は get_current_user で決まります）。
- 確定（C）は、ToDo からタスクの行を MeetingService.confirm の中で直接作ります（`self.db.add(Task(...))`。Section 5.2 の形）。D の task_repository.py は直しません。会議を新しく作るのは B の import_repository.py、会議を読む・状態を変えるのは C の meeting_repository.py です。
- 自分の機能のテストは、新しいファイルとして作ります（例 `tests/integration/test_tasks.py`）。
- スターターの仮のテスト（「スターターの仮のテスト」と書いてあるもの）は、その機能の持ち主が、自分の機能を作るときに自分のテストへ置き換えてかまいません：`frontend/tests/routes.test.tsx` の「機能 A〜D」の印の確かめ、`backend/tests/integration/test_users.py` の `test_temporary_login_is_user_1` と `test_me_without_initial_data_is_401`（A）。
- `backend/scripts/seed_demo.py`（デモのデータ）は、Section 5.4 で表と一緒に作ります。表を変えるプルリクエストでは、同じプルリクエストで seed_demo.py も直します。
- docs/api.md は、Section 6.3 で代表がまとめて書きます。そのあとは、自分の機能の見出しの中だけを直します。
- 共通のファイル（だれも直さない。直す必要が出たら、先にチームで話して、小さなプルリクエストで先にマージする）：`api/v1/router.py`、`api/v1/schemas/error.py`、`main.py`、`core/config.py`、`core/db.py`、`core/errors.py`、`models/`（Section 5.4 で全員で決める）、`tests/conftest.py`、`frontend/src/routes.tsx`、`frontend/src/components/AppLayout.tsx`（401 の動きは A）、`frontend/src/shared/`（mutator.ts の 401 の処理は A）、`pyproject.toml`、`package.json`。

## 進め方
1. **全員で決める（Chapter 1〜6）**：要件（docs/backlog.md）と担当 → 共通の画面（docs/mock/）→ テーブル（docs/db.md、マイグレーション）→ API の約束（docs/api.md、backend/openapi.json）。全部のテーブルと API の形を先に決めて、プルリクエストで合意してマージします。機能をまたぐ約束だからです。
2. **機能ごとに1人が作る（Section 15.1）**：自分のブランチで、自分の機能のファイルを作ります。
3. **見せ合う（15.2）→ マージしてつなぐ（15.3）→ AWS で動かす（15.4。代表の1人が画面を共有して行う）**。

## ブランチとプルリクエスト
- ブランチ：`main` ← `feature/<機能>-<短い名前>`。`main` に直接 push しません。
  - 例：`feature/auth-login`（A）、`feature/meetings-import`（B）、`feature/review-confirm`（C）、`feature/tasks-carryover`（D）
  - 資料：`feature/docs-backlog`、`feature/docs-mock`、`feature/docs-architecture`。最初のプルリクエストは `feature/docs-team-<名字のローマ字>`（例 `feature/docs-team-aoki`）
- プルリクエストを出す前に、手元で CI と同じ確かめを通します。
  - backend（`cd backend`）：`uv run ruff check`、`uv run ruff format --check`、`uv run pytest`（マイグレーションの head が1つかも、ここで確かめる）、`uv run python scripts/export_openapi.py` のあとで `git status` に openapi.json が出ない（最新）
  - frontend（`cd frontend`）：`npm run lint`（ESLint）、`npm run typecheck`、`npm test`（Vitest）、`npm run build`、`npm run gen:api` のあとで `git status` に generated.ts が出ない（最新）
  - CI は、openapi.json と generated.ts を書き出し直して、差分が出ると止まります。API を変えたら、書き出した2つのファイルも必ずコミットします
- マージの順番：レビューで1人以上が承認 →「Update branch」で main を取り込む → CI（GitHub Actions）が緑になる →「Squash and merge」。CI は、main に入ったあとにも動きます。
- ブランチ保護（main への直接の push を止め、承認と CI の成功がないとマージできなくする GitHub の設定）は、非公開のリポジトリでは GitHub の有料のプランでないと使えません。使えないときは、上の決まりをチームの約束として守ります。
- レビューの観点：要件、テスト、認可（参加者でない人に見せない）、秘密の値、読みやすさ。`/review` のスキルで、コメントの下書きを作れます。

## マイグレーション（表の変更）
- **表は Section 5.4 で全部決めて、先にマージします。** 最初からある4つ（users、user_aliases、meeting_series、series_members）に、meetings、meeting_attendees、items、tasks を足すマイグレーションを、チームで1つ作ります。
- **そのあとで自分のマイグレーションを作るとき**は、先に main を取り込んで、手元の DB を最新にしてから作ります。

  ```sh
  git pull origin main
  cd backend
  uv run alembic upgrade head
  uv run alembic revision --autogenerate -m "..."
  ```

- **main を取り込んだら（「Update branch」や `git pull origin main` のあと）、`uv run alembic heads` を確かめます。** ちがうブランチで作ったマイグレーションが2つとも main に入ると、ファイルはぶつからないのに head が2つになります（CI の `tests/unit/test_alembic_single_head.py` も知らせます）。2行出たら：

  ```sh
  cd backend
  uv run alembic merge heads -m "merge heads"
  uv run alembic upgrade head
  git add alembic/versions && git commit -m "マイグレーションの流れを1本にまとめる"
  ```

  main そのものの head が2つになったときは、1人が新しいブランチで同じことをして、プルリクエストにします。**流したマイグレーションのファイルを、消して作り直すことはしません**（ほかの人の DB にはもう流れているため）。
- **別のマイグレーションを含むブランチに切り替えるとき**（レビューで人のブランチを試すときなど）や、**手元の DB が壊れたとき**（Can't locate revision と出るなど）は、手元の DB を作り直します：リポジトリの直下で `./scripts/reset-db.sh`（db のコンテナとボリュームを作り直し、`alembic upgrade head` と初期データをやり直します。手元の DB のデータは消えます。テスト用の DB は、`uv run pytest` のたびに作り直されます）。

## ぶつからないための決まり
- **API を変えたら、約束を書き出し直してコミットする。** `cd backend && uv run python scripts/export_openapi.py` → `cd frontend && npm run gen:api`。書き出し忘れは、テスト（`tests/integration/test_openapi.py`）と CI の「最新か」の確かめが見つけます。`openapi.json` と `generated.ts` がコンフリクトしたら、手で直さず、`main` を取り込んでから両方を作り直します。
- **依存（ライブラリ）は、最初に入れてある。** 足すときはチームに一言かけます。`uv.lock` や `package-lock.json` がコンフリクトしたら、`main` の版を採ってから、`uv add` や `npm install <名前>` をやり直します。ふだんの準備は `npm ci`（package-lock.json のとおりに入れ、ファイルを変えない）です。
- **テストの部品（tests/conftest.py）は共通のファイル。** だれも直しません。自分の機能のテストだけで使う fixture（会議など）は、自分のテストのファイルの中に書きます。

## 機能 A がマージされるまで
- `backend/app/api/deps.py` の `get_current_user` は、いつも users の id 1（田中さん）の行を返す仮の形です。そのため、B〜D は A を待たずに作れます。先に初期データを入れておきます（`uv run python -m scripts.seed`）。
- `backend/app/services/access.py` の `require_series_member(db, user_id, series_id)` も仮の形です（会議シリーズがあるかだけを確かめ、無ければ 404 SERIES_NOT_FOUND）。B〜D は、最初からこれを呼びます。参加者かどうかの確かめは、A が Section 8.2・15.1 で足します。足すと、呼んでいる全部の API に効きます。
- テストでは、`tests/conftest.py` の `roster`（seed と同じ8名と3つの会議シリーズ）と、近道の `tanaka`、`kenta`、`megumi`、`suzuki`、`yamamoto`、`takahashi`、`ito`、`nakamura` を使い、`login_as(suzuki)` のようにログインした人を替えます。`app.dependency_overrides.clear()` は使いません。
- 画面で見せるための会議とタスクは、Section 5.4 のあとで `cd backend && uv run python -m scripts.seed_demo` で入れます（seed のあと）。B と C がまだマージされていなくても、D はタスク一覧を、C は確認と修正の画面を見せられます。

## 毎日の共有
- Slack のスレッドに、昨日やったこと、今日やること、困っていることを書きます。

## LLM の API キー
- 各自の手元：各自のキー（`backend/.env`。費用は自己負担）。本番：チームで1本に決めたキー（SSM Parameter Store。入れるのは代表）。CI：使わない（テストはモック）。
- 一度抽出した結果は、`backend/tests/fixtures/extract_<日付>.json` に保存して使い回します。LLM を本物で呼ぶのは、指示文を直したときだけです。
