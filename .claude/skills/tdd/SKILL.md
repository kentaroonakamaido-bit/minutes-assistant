---
name: tdd
description: "「テストから作って」「テストを先に書いて」「このストーリーを作って」「自分の機能を作って」と頼まれたとき（Section 9.2、15.1）。Test-driven development of one user story or one feature of the minutes assistant with pytest and Vitest: failing test first, minimal implementation, one commit."
---

# tdd：テストを先に書いて、1つのストーリーを作る

## 最初に呼ぶスキル（英語のスキル。Skill ツールで呼ぶ）
1. 最初に Skill ツールで `test-driven-development` を呼ぶ。Red → Green → Refactor の進め方とテストの書き方は、このスキルに従う
2. backend（API、サービス、DB）にさわるストーリーでは、毎回、続けて Skill ツールで `fastapi` を呼び、さらに Skill ツールで `uv` を呼ぶ（必要かどうかを考えずに、必ず呼ぶ。pip は使わない）
3. 画面（frontend）にさわるストーリーでは、Skill ツールで `frontend-ui-engineering` を呼ぶ
4. ストーリーがはっきりしないとき（Section 15.1 で自分の機能を始めるときなど）は、先に Skill ツールで `grilling` を呼んで要件を詰め、次に Skill ツールで `planning-and-task-breakdown` を呼んで作業に分ける
5. テストが落ちて原因が分からないときや、エラーが出たときは、Skill ツールで `debugging-and-error-recovery` を呼ぶ

英語のスキルの手順に従いながら、返事と作るものは日本語にする。英語のスキルとこのファイルの決まりが食い違うときは、このファイルを優先する。

### 英語のスキルと違うところ
- fastapi のスキルがすすめる FastAPI Cloud と SQLModel は、このプロジェクトでは使わない。公開先は AWS（ECS）、データベースは SQLAlchemy 2 + Alembic。API は `fastapi dev` ではなく `uv run uvicorn app.main:app --reload` で動かす
- エラーは HTTPException ではなく、app/core/errors.py の AppError で返す
- 作業の分け方は、チャットとプルリクエストの説明に書く。tasks/plan.md、tasks/todo.md は作らない
- 画面の見た目は MUI と src/shared/theme/tokens.ts で作る（Tailwind や shadcn などは使わない）。API は src/services/api/generated.ts のフックで呼ぶ
- test-driven-development にあるブラウザでの確かめ（Chrome DevTools MCP）は、入っていなければ使わない。画面は Vitest のテストと、`npm run dev` で開いて確かめる
- コミットメッセージは日本語で書く

## このプロジェクトで決まっていること
- **いまのストーリーのために書いたテストは、頼まれない限り変えない**。テストが通らないとき、テストを書き換えて通さない。テストが間違っていると思ったら、変える前に人に聞く
- ただし、スターターに入っている**仮のテスト**（「スターターの仮のテスト」と書いてあるもの）は、その機能の持ち主が、自分の機能を作るときに自分のテストへ置き換えてよい（聞かずに進めてよい。置き換えたことは、終わりに伝える）
  - `frontend/tests/routes.test.tsx`：「機能 A〜D」の印を付けた見出しの確かめ（自分の機能の印のものだけ）
  - `backend/tests/integration/test_users.py` の `test_temporary_login_is_user_1` と `test_me_without_initial_data_is_401`（機能 A が get_current_user を本物にするとき）
- 自分の機能のファイルだけを直す（docs/team.md の「ファイルの持ち主」）。endpoints、schemas、services、repositories の自分のファイルは最初からある（例 D は endpoints/tasks.py、schemas/task.py、services/task_service.py、repositories/task_repository.py）。自分の API は、自分の endpoints のファイルの router に足す。router.py、tests/conftest.py などの共通のファイルは直さない
- **データを保存するとき**：サービスの最後で `await self.db.commit()` を1回呼んで確定する。いくつもの表を変える処理（確定 confirm など）も、全部変えてから最後に1回。`async with self.db.begin():` は使わない（それより前の読み出しで、トランザクションはもう始まっているため）。commit を忘れると、テストは通っても本物のアプリでは保存されない
- エラーは `raise AppError(404, "MEETING_NOT_FOUND", "会議が見つかりません")` で返す（HTTPException は使わない）。code は CLAUDE.md の「エラーの code」の中から選ぶ
- **見えない行は、無い行と同じ 404**：会議やタスクを id で読む API は、サービスの get_visible（CLAUDE.md の形）を通す。行が無ければ 404、あれば `require_series_member(db, user_id, series_id)` で参加者かを確かめ、参加していなければ同じ code の 404 にする（会議 MEETING_NOT_FOUND、タスク TASK_NOT_FOUND）。参加者かの確かめを、SQL やサービスに自分で書かない。/meetings/{meeting_id}/items/{item_id} は、item がその会議のものかも確かめる（違えば ITEM_NOT_FOUND）
- 確定（C）は、ToDo からタスクの行を MeetingService.confirm の中で直接作る（`self.db.add(Task(...))`）。D の task_repository.py は直さない
- backend のテスト（pytest）：
  - 1つの関数の決まり（例 resolve_due）は `backend/tests/unit/`、API を呼ぶテストは `backend/tests/integration/`。ファイルは自分の機能ごとに新しく作る（例 `tests/integration/test_tasks.py`）
  - API のテストの前に DB を起動する（`docker compose up -d db`）。テスト用の DB は `uv run pytest` のたびに作り直され、テストの中で commit しても、テストが終わると取り消される
  - `tests/conftest.py` の fixture：`client`（API を呼ぶ）、`db_session`（DB）、`roster`（seed と同じ8名と3つの会議シリーズ。`roster.users["suzuki"]`、`roster.series["tsuchi"]`）、近道の `tanaka`、`kenta`、`megumi`、`suzuki`、`yamamoto`、`takahashi`、`ito`、`nakamura`、`make_user`（名簿にいない人を作る）、`login_as`（ログインした人を替える。例 `login_as(suzuki)`）。`app.dependency_overrides.clear()` は使わない
  - 自分の機能のテストだけで使う fixture（会議、抽出結果など）は、自分のテストのファイルの中に書く
  - 本物の LLM は呼ばない（呼ぶとテストが失敗する）。LLM を使う処理は、**使う側のモジュールの名前**を monkeypatch で置き換え、`tests/fixtures/` に保存した結果を返す（例 `monkeypatch.setattr(extract_service, "extract_items", fake_extract_items)`。`app.llm.client.extract_items` を置き換えても、`from ... import` で読み込んだ側には効かない）
  - 参加者でない人のテスト（404 になる）を、どの API にも1つ入れる（例 通知告知打ち合わせ（`roster.series["tsuchi"]`）の会議を、参加者でない `suzuki` で開く）。無い id でも、同じ 404 と同じ code になることも確かめる
- frontend のテスト（Vitest）：`frontend/tests/`。画面の操作は `@testing-library/user-event`、API の答えは `msw`（`setupServer` と `http.get("*/api/v1/...")`）で URL ごとに決まった答えに置き換える（書き方の見本は `tests/routes.test.tsx`）。msw は v3 なので、決めていないリクエストの扱いは `server.listen({ onUnhandledFrame: 'error' })`（v2 の `onUnhandledRequest` ではない）
- ログインの Cookie（機能 A）：CLAUDE.md の「Cookie の決まり」のとおり。Secure は `settings.cookie_secure`（False）、SameSite は `settings.cookie_samesite` を使い、`app_env` で切り替えない（本番の ALB は HTTP なので、Secure を付けると本番でログインできなくなる）
- マイグレーションを足したら、`uv run alembic heads` が1行かを確かめる（2行なら、`uv run alembic merge heads -m "merge heads"` → `uv run alembic upgrade head` → できたファイルをコミット。docs/team.md）
- 名前と規則は CLAUDE.md の「決まった名前」に従う（例 resolve_due の規則、TaskService(db).list(user, filters)、エラーの code）
- パッケージを足す（`uv add`、`npm install <名前>`）と、共通のファイル（pyproject.toml、uv.lock、package.json、package-lock.json）が変わる。足す前にチームに伝える（docs/team.md）

## 進め方
1. **ストーリーを1つだけ選ぶ**：docs/backlog.md の受け入れ条件を読み、今回作る範囲を言葉で確かめる。
2. **Red**：受け入れ条件をテストにし、`cd backend && uv run pytest tests/unit/test_dates.py` のように動かして、**失敗することを見せる**。
3. **Green**：テストが通る、いちばん小さな実装をする。docs/api.md と docs/db.md の約束に従い、endpoints → services → repositories の3層に分ける。
4. **確かめる**：CI と同じ確かめを動かし、結果をそのまま見せる。backend は `uv run ruff check`、`uv run ruff format --check`（そろっていなければ `uv run ruff format`）、`uv run pytest`。frontend は `npm run lint`、`npm run typecheck`、`npm test`、`npm run build`。API を変えたら `uv run python scripts/export_openapi.py` と `npm run gen:api` を動かし、できた openapi.json と generated.ts もコミットに入れる（CI は、書き出し直して差分が出ると止まる）。
5. **Refactor**：通ったまま、名前や重なりを整え、もう一度テストを動かす。
6. **コミット**：テストと実装を、1つのコミットにする。メッセージは日本語で、1行目に何を作ったか（例「持ち越しのみ表示の絞り込みを作る（GET /tasks?carried_over=true）」）。

## 終わりに伝えること
- Red のときの出力（失敗した行）と、Green のときの出力（passed の数）
- 変えたファイルの一覧と、いまのストーリーのテストを変えていないこと（スターターの仮のテストを置き換えたときは、どれを置き換えたか）
- 次に作るとよいストーリー
