# minutes-assistant

会議の文字起こしを貼ると、AI が決定事項、ToDo、未決事項に仕分け、人が確かめて直してから確定し、
ToDo を担当者と期限つきで会議をまたいで追いかける Web アプリ。チームで、機能ごとに1人が受け持って作る。

## 言葉
- 返事は日本語で書く。このリポジトリで作るファイル（docs/ の設計書、画面の文言、コードのコメント、コミットメッセージ、プルリクエストの説明）も日本語で書く。コード、コマンド、ファイル名、ライブラリの名前は英語のまま
- .claude/skills には英語のスキルもある。英語のスキルを読んで作業しても、返事と作るファイルは日本語にする
- 説明は、プログラミングを学び始めた人に分かる言葉で書く。新しい言葉を使うときは、ひとことで意味を添える

## 技術
- 画面（frontend/）：React 19 + Vite + TypeScript、MUI v9、TanStack Query v5、react-router-dom。API の型とフックは orval で作る
- API（backend/）：Python 3.13、FastAPI、Pydantic v2、SQLAlchemy 2（非同期）、Alembic。パッケージは uv
- データベース：PostgreSQL 18（手元は docker compose の db、本番は RDS）
- LLM：Claude の API（anthropic）。テストは pytest（backend）と Vitest（frontend）
- 本番：AWS（ALB → ECS のタスクの web（nginx）と api → RDS）。構成は infra/ の Terraform（運営が用意。Section 15.4 で動かすだけ）

## 作業の決まり
- 実装の前にテストを書き、失敗するのを見てから作る。いまのストーリーのために書いたテストは、頼まれない限り変えない（「スターターの仮のテスト」と書いたものは、その機能の持ち主が自分のテストへ置き換えてよい。tdd のスキル）
- 1つの機能に1つのブランチ（例 feature/tasks-carryover）。main に直接 push しない。変更は小さく分けてコミットする
- 自分の機能のファイルだけを直す（docs/team.md の「ファイルの持ち主」）。router.py と tests/conftest.py は、だれも直さない。共通のファイルを変えるときは、先にチームに伝える
- マージは「Update branch」で main を取り込み、CI が緑になってから Squash and merge
- 秘密の値は backend/.env に書き、コード、コミット、チャットに入れない。backend/.env は読まない（名前は .env.example を見る）
- 設計書は docs/ に置く

## 守ってほしい条件（依頼主）
- ログインした人だけが、自分が参加する会議シリーズの議事録とタスクを見て、操作できる
- AI の抽出結果は、人が画面で確かめて直してから確定する（確定したあとは直せない）
- 文字起こしは、貼り付けて取り込む

## コマンド
- 準備：`cd backend && uv sync && cp .env.example .env`（値を入れる）、`cd frontend && npm ci`（パッケージを足すときだけ `npm install <名前>`）
- DB：`docker compose up -d db` → `cd backend && uv run alembic upgrade head` → 初期データ `uv run python -m scripts.seed`（samples/ の名簿と会議シリーズ一覧から、8名と3シリーズと参加者を入れる。パスワードは .env の SEED_PASSWORD）→ Section 5.4 のあとは、デモの会議とタスク `uv run python -m scripts.seed_demo`
- API：`cd backend && uv run uvicorn app.main:app --reload`（http://localhost:8000/docs）。画面：`cd frontend && npm run dev`（http://localhost:5173）
- 全部をコンテナで：`docker compose up --build`（http://localhost:8080）
- DB の中身：`docker compose exec db psql -U postgres -d training_db -c "SELECT id, name FROM users;"`
- API の約束：`cd backend && uv run python scripts/export_openapi.py` → `cd frontend && npm run gen:api`
- テスト：`cd backend && uv run pytest`（先に DB を起動。テスト用の DB は毎回作り直す。1ファイルなら `uv run pytest tests/unit/test_dates.py`）、`cd frontend && npm test`
- CI と同じ確かめ：`cd backend && uv run ruff check && uv run ruff format --check && uv run pytest`、`cd frontend && npm run lint && npm run typecheck && npm test && npm run build`（そろえるのは `uv run ruff format`、`npm run format`）。CI は `export_openapi.py` と `npm run gen:api` を流し直し、openapi.json と generated.ts に差分が出ると止まる
- マイグレーション：`git pull origin main` → `cd backend && uv run alembic upgrade head` → `uv run alembic revision --autogenerate -m "..."` → 中身を読んで直す → `uv run alembic upgrade head`。main を取り込んだあと `uv run alembic heads` が2行なら、`uv run alembic merge heads -m "merge heads"` → `uv run alembic upgrade head` → できたファイルをコミット（流したファイルを消して作り直さない。CI の tests/unit/test_alembic_single_head.py も知らせる）
- 手元の DB を作り直す（別のマイグレーションのブランチに切り替えたとき、DB が壊れたとき）：リポジトリの直下で `./scripts/reset-db.sh`
- AWS（Section 15.4。代表の1人。アカウントと SSO のユーザーは運営が用意）：`aws sso login --profile minutes`、`export AWS_PROFILE=minutes`、`cd infra && terraform apply`、`git status` が空なのを確かめて `./scripts/deploy.sh`、`./scripts/deploy.sh seed`、片付けは `terraform -chdir=infra destroy` と SSM の /minutes/* の削除

## フォルダ
- backend/app/main.py：API の入口と、例外ハンドラ（エラーを {"error": {...}} の形にする）
- backend/app/core/：設定（config.py）、DB の接続（db.py）、パスワードと JWT（security.py）、AppError（errors.py）
- backend/app/api/deps.py：endpoints が受け取るもの（get_db、get_current_user。SessionDep、CurrentUserDep）
- backend/app/api/v1/：endpoints/（入口。機能ごとのファイルが最初から全部ある）、schemas/（入出力の型。機能ごとにある）、router.py（全部つないである。だれも直さない）
- backend/app/services/（判断と手順。access.py の require_series_member は仮の形で最初からある）、app/repositories/（DB の読み書き）、app/models/（テーブル）、app/llm/（Claude の API）
- backend/prompts/：AI への指示。backend/alembic/versions/：マイグレーション。backend/scripts/：seed.py、export_openapi.py、seed_demo.py（5.4 で作る）。backend/openapi.json：API の約束
- backend/tests/：unit/、integration/、fixtures/（保存した LLM の結果）。conftest.py（共通。だれも直さない）に client、db_session、roster、tanaka などの近道、make_user、login_as
- frontend/src/：pages/（画面。1人1ファイル）、components/AppLayout.tsx（共通の枠）、routes.tsx（URL と画面）、shared/api/mutator.ts（API を呼ぶ入口 customFetch）、services/api/generated.ts（orval が作る）、shared/theme/（色と文字）、lib/queryClient.ts
- infra/：AWS の Terraform。scripts/deploy.sh：AWS で動かす。scripts/reset-db.sh：手元の DB を作り直す。compose.yaml：手元のコンテナ
- docs/：rfp.md（依頼書）、team.md（担当表、ファイルの持ち主、決まり）、api.md（API の約束。見出しは 共通・A・B・C・D）、ほかの設計書。samples/：お題のサンプルデータ（代表が解凍してコミットする）

## 決まった名前（教材と合わせてある。変えない）
- 最初からある表（マイグレーション `0f6b2a1c8e35_create_roster_tables.py`。scripts/seed.py と get_current_user が使う）
  - users(id, name, email UNIQUE, password_hash, role)、user_aliases(id, user_id, alias。UNIQUE(user_id, alias))
  - meeting_series(id, name UNIQUE, cadence)、series_members(series_id, user_id。主キーは2つの組)
- Section 5.4 でチームが足す表：meetings、meeting_attendees、items、tasks。CREATE INDEX は tasks(assignee_id, status) と tasks(series_id, status) の2つだけ。UNIQUE の制約（meetings(series_id, held_on)、tasks.item_id）はインデックスとは別のもので、必ず付ける
- 初期データの id：users は 田中 大輔 1、佐藤 健太 2、佐藤 めぐみ 3、鈴木 一郎 4、山本 直樹 5、高橋 彩 6、伊藤 翔太 7、中村 由紀 8。meeting_series は プロダクト定例 1、全体会 2、通知告知打ち合わせ 3
- 画面の URL：/login、/tasks（ログインした直後）、/meetings/new（取り込み。保存したら /meetings/{id} へ移る）、/meetings/{id}（確認と修正。「抽出する」ボタンもこの画面）
- API（/api/v1）：GET /health、GET /users/me（ここまでが最初からある）、POST /auth/login、POST /auth/refresh、POST /auth/logout、GET /users、GET /series、GET /series/{series_id}/meetings、POST /meetings、GET /meetings/{meeting_id}、POST /meetings/{meeting_id}/extract、PATCH と DELETE /meetings/{meeting_id}/items/{item_id}、POST /meetings/{meeting_id}/confirm、GET /tasks、PATCH /tasks/{task_id}
- エラーの code（これで全部。message は例）：
  - 401 NOT_AUTHENTICATED「ログインしてください」（ログインしていない・期限切れ）
  - 404 SERIES_NOT_FOUND「会議シリーズが見つかりません」、MEETING_NOT_FOUND「会議が見つかりません」、ITEM_NOT_FOUND「抽出結果が見つかりません」、TASK_NOT_FOUND「タスクが見つかりません」（無いものも、参加していなくて見えないものも、同じ code）
  - 409 MEETING_EXISTS「同じ日の会議が、もう取り込まれています」（同じ会議シリーズ・同じ日）、MEETING_CONFIRMED「この会議は確定済みです」、ASSIGNEE_REQUIRED「担当者が空の ToDo があります」（確定できない。Section 5.2）
  - 422 VALIDATION_ERROR、501 NOT_IMPLEMENTED（作る前の仮）、503 LLM_UNAVAILABLE、500 INTERNAL_ERROR
- 関数：get_db、get_current_user（app/api/deps.py）、AppError（app/core/errors.py）、hash_password、verify_password、create_access_token、decode_token（app/core/security.py）、require_series_member(db, user_id, series_id)（app/services/access.py）、resolve_due(due_said, held_on)（app/services/dates.py）、extract_items(transcript, roster, attendees, held_on)（app/llm/client.py）、ExtractService.run(meeting_id, user)、MeetingService.confirm(meeting_id, user)、TaskService(db).list(user, filters)、TaskService(db).set_status(...)
- スキーマ：ErrorResponse、ConfirmResult、UserMe。AI の抽出の形（app/llm/schemas.py）：ExtractedItem(kind: decision／todo／open、text、assignee_id、due_said、quote)、Extraction(items)
- resolve_due の規則：基準日は会議の日。「明日」＝翌日、「今週中」＝その週の金曜、「来週の金曜」＝次の週の金曜、「月末」＝その月の最後の日。決まらない言い方は None
- タスク一覧の並び：期限の早い順、期限なしは最後、同じなら id の順
- services と repositories のファイル（最初からある）：B は services/import_service.py（ImportService）と repositories/import_repository.py。C は services/meeting_service.py（MeetingService：get_visible、confirm など）、services/extract_service.py（ExtractService）、services/dates.py（resolve_due。C が作る）、repositories/meeting_repository.py と item_repository.py。D は services/task_service.py（TaskService）と repositories/task_repository.py。A は services/access.py（require_series_member）
- 確定（C）は、tasks の行を MeetingService.confirm の中で直接作る（self.db.add(Task(...))。Section 5.2）。D の task_repository.py は直さない
- endpoints のファイル（app/api/v1/endpoints/）：health.py、users.py（/users/me はスターター、GET /users は B）、auth.py（A）、series.py と meetings.py（B）、meeting_review.py（C：GET /meetings/{meeting_id}、extract、items、confirm）、tasks.py（D）
- schemas のファイル（app/api/v1/schemas/）：error.py、user.py（共通）、auth.py（A）、series.py と meeting.py（B）、review.py（C）、task.py（D）
- テストの部品（tests/conftest.py）：client、db_session、roster（roster.users["tanaka"] など。ローマ字は tanaka、kenta、megumi、suzuki、yamamoto、takahashi、ito、nakamura。roster.series["teirei"]、["zentai"]、["tsuchi"]。roster.password）、近道の tanaka、kenta、megumi、suzuki、yamamoto、takahashi、ito、nakamura、make_user、login_as(user)
- 5.4 のマイグレーションのメッセージは "add meeting tables"。デモのデータは backend/scripts/seed_demo.py（5.4 で作る）。作る前の仮のエンドポイントは `raise AppError(501, "NOT_IMPLEMENTED", "まだ実装していません")`
- 設定（app/core/config.py の settings）：cookie_secure（いつも False）、cookie_samesite（手元 "lax"、本番 "strict"）、jwt_secret、app_env

## ログインの Cookie の決まり（機能 A）
- JWT（HS256、pyjwt）を httpOnly の Cookie に入れる。access_token は 15 分、path `/`。refresh_token は 7 日、path `/api/v1/auth`
- SameSite は `settings.cookie_samesite`（手元 Lax、本番 Strict）
- Secure は付けない（`settings.cookie_secure` は False）。本番の ALB は HTTP（80番）で返すので、Secure を付けるとブラウザが Cookie を送らず、本番でログインできなくなる。HTTPS を使わないのはブートキャンプの制約で、実際のサービスでは HTTPS にして Secure を付ける。`secure=settings.app_env == "production"` のように app_env で切り替えない
- 画面は 401 を受けたら `/api/v1/auth/refresh` を呼んで取り直す。パスワードは pwdlib の argon2（hash_password、verify_password）

## コードの決まり
- API はすべて /api/v1/ で始める。endpoints（入口）→ services（判断）→ repositories（DB）の3層に分け、endpoints に SQL や判断を書かない
- 入出力の型は app/api/v1/schemas/ の Pydantic v2 で書く。エンドポイントの関数の名前は、アプリ全体で重ならない名前にする（画面側のフックの名前になる）
- エラーは `raise AppError(404, "MEETING_NOT_FOUND", "会議が見つかりません")` のように返す（HTTPException は使わない）。message は画面にそのまま出せる日本語
- 参加者でない会議、シリーズ、タスクには 404 を返す（403 だと「ある」ことが分かってしまう）。参加者かの確かめは require_series_member の1か所だけで行い、SQL やサービスに自分で書かない
- 見えない行は、無い行と同じ 404 の code にする（get_visible の形）。会議なら MeetingService.get_visible、タスクなら TaskService.get_visible のように、サービスに1つ作り、どの API もそれを通す：
  ```python
  async def get_visible(self, meeting_id: int, user: User) -> Meeting:
      """参加している会議だけを返す。無い会議も、見えない会議も、同じ 404 にする"""
      meeting = await self.meetings.get(meeting_id)
      if meeting is None:
          raise AppError(404, "MEETING_NOT_FOUND", "会議が見つかりません")
      try:
          await require_series_member(self.db, user.id, meeting.series_id)
      except AppError:  # 参加していない会議も、無い会議と同じに見せる
          raise AppError(404, "MEETING_NOT_FOUND", "会議が見つかりません") from None
      return meeting
  ```
- id を2つ受け取る API（PATCH・DELETE /meetings/{meeting_id}/items/{item_id}）は、item を meeting_id と item_id の両方で探す。その会議の item でなければ 404 ITEM_NOT_FOUND
- SQL は SQLAlchemy 2 の select() で書き、値はパラメータで渡す。文字列をつなげて SQL を作らない
- 日付は DATE、時刻は TIMESTAMPTZ（UTC で保存し、画面で日本時間に直す）
- 書き込みは、サービスの最後で `await self.db.commit()` を1回呼んで確定する（get_db は自動ではコミットしない）。確定（confirm）のように、いくつもの表を変えるものも、全部変えてから最後に1回だけ commit する（途中で例外が出れば、何も保存されない）。`async with self.db.begin():` は使わない
- LLM を呼ぶのは app/llm/client.py だけ。モデル名は MODEL の1か所。1回の抽出につき1回だけ呼ぶ。期限の日付は LLM に決めさせず、resolve_due で計算する
- テストと CI では本物の LLM を呼ばない（モックか、tests/fixtures/ に保存した JSON）。置き換えるのは、使う側のモジュールの名前（例 `monkeypatch.setattr(extract_service, "extract_items", fake)`）
- API のテストでは、roster と近道の fixture（tanaka、suzuki など）を使い、`login_as(suzuki)` でログインした人を替える。`app.dependency_overrides.clear()` は使わない。自分の機能だけで使う fixture は、自分のテストのファイルに書く
- 画面から API を呼ぶときは、src/services/api/generated.ts のフック（useGetMe など）を使う。fetch を直接書かない。generated.ts は手で直さない
- 色や大きさは、src/shared/theme/tokens.ts の値を MUI のテーマから使う。画面のコードに直接書かない
- 秘密の値に、VITE_ で始まる名前を使わない（ブラウザに届くコードに入る）

## スキル（.claude/skills）
- 工程ごとのスキル（日本語の入口）：requirements、mock、db-design、api-design、ai-design、tdd、review、deploy、architecture。`/名前` と打つか、依頼文の中で名前を挙げて使う
- 工程ごとのスキルが中で呼ぶ土台のスキル（英語。元の版のまま取り込んだもの。Addy Osmani、Matt Pocock、FastAPI、Astral、AWS のもの）：grilling、spec-driven-development、planning-and-task-breakdown、prototype、frontend-ui-engineering、api-and-interface-design、fastapi、security-and-hardening、test-driven-development、debugging-and-error-recovery、code-review-and-quality、git-workflow-and-versioning、uv、aws-containers。中身は書き換えない。出どころとライセンスは THIRD_PARTY_NOTICES.md
- 土台のスキルとこのファイルの決まりが食い違うときは、このファイルを優先する（例：fastapi のスキルがすすめる FastAPI Cloud と SQLModel は使わない。このプロジェクトは AWS と SQLAlchemy 2 + Alembic）
- `/review` と打つと、このプロジェクトの review のスキルが動く。Claude Code に元からあるレビューは `/code-review`
- スキルが作るのは下書きなので、読んで直してから採る
