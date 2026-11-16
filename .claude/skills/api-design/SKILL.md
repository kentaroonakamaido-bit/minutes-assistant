---
name: api-design
description: "「API を設計して」「API の一覧を作って」「入力と出力の形を決めて」「OpenAPI を書き出して」と頼まれたとき（Section 6.3）。API design for the minutes assistant: endpoint list, Pydantic v2 schemas, FastAPI stubs returning 501 and the OpenAPI contract backend/openapi.json; writes docs/api.md."
---

# api-design：API の約束を決めて、OpenAPI に書き出す

## 最初に呼ぶスキル（英語のスキル。Skill ツールで呼ぶ）
1. 最初に Skill ツールで `api-and-interface-design` を呼ぶ。使う側（画面）から見た約束（入力と出力の形、エラーの形、状態の番号）を、作る前に決める進め方に従う
2. 次に Skill ツールで `fastapi` を呼ぶ。FastAPI の書き方（`Annotated`、APIRouter の prefix と tags、返り値の型、Pydantic のモデル）に合わせる

英語のスキルの手順に従いながら、返事と作るものは日本語にする。英語のスキルとこのファイルの決まりが食い違うときは、このファイルを優先する。

### 英語のスキルと違うところ
- fastapi のスキルがすすめる FastAPI Cloud と SQLModel は、このプロジェクトでは使わない。公開先は AWS（ECS。scripts/deploy.sh）、データベースは SQLAlchemy 2 + Alembic。`fastapi dev`、pyproject.toml の `[tool.fastapi]`、`app.frontend()` も使わない（API は `uv run uvicorn app.main:app --reload` で動かし、画面は nginx が返す）
- エラーは HTTPException ではなく `raise AppError(404, "MEETING_NOT_FOUND", "会議が見つかりません")` で返す。422 の中身の名前は `fields`（api-and-interface-design の例の `details` ではない）
- JSON の項目名とクエリの名前は snake_case（held_on、assignee_id、per_page）。決まった値は小文字（kind の decision／todo／open、status の open／done）。api-and-interface-design の例の camelCase と UPPER_SNAKE には合わせない
- API の一覧、名前、ページの分け方は、下の「このプロジェクトで決まっていること」のとおりにする。決まっていないもの（Idempotency-Key など）は足さない

## 読むもの
- docs/backlog.md（受け入れ条件）、docs/mock/（画面に出す項目）、docs/db.md（表と列）、docs/team.md（ファイルの持ち主）
- docs/api.md（最初は、共通・A・B・C・D の見出しだけ）
- backend/app/api/v1/endpoints/（機能ごとのファイルが最初から全部ある）、backend/app/api/v1/schemas/（同じく機能ごとにある）、backend/app/main.py（エラーの形）

## 作るもの
1. **docs/api.md**：
   - 代表がまとめて書くとき（Section 6.3 の最初）：「共通」の見出しに、全部の API の一覧の表（メソッド、パス、送るもの、返すもの、主な失敗、受け持つ機能 A〜D）と、エラーの形。各機能の見出しは空けておく
   - 自分の機能を書くとき：自分の機能の見出しの中だけに、API ごとに、だれが呼ぶか、入力、処理（読み書きする表）、出力、エラーを書く。ほかの見出しは変えない
2. **入出力の型**：自分の機能の schemas のファイルに書く（Pydantic v2）。A は schemas/auth.py、B は schemas/series.py と schemas/meeting.py（GET /users の形は schemas/user.py に足す）、C は schemas/review.py、D は schemas/task.py。エラーの形 ErrorResponse（schemas/error.py）と UserMe（schemas/user.py）は最初からあるので、作り直さない
3. **仮のエンドポイント**：自分の機能の endpoints のファイル（A は auth.py、B は users.py の GET /users と series.py と meetings.py、C は meeting_review.py、D は tasks.py）の `router` に足す。中身はまだ作らず、`raise AppError(501, "NOT_IMPLEMENTED", "まだ実装していません")` を投げるだけ。失敗は `responses` に ErrorResponse で書く（404、409、422 など）。router.py は直さない（全部つないである）
4. **backend/openapi.json**：`cd backend && uv run python scripts/export_openapi.py` で書き出し、`cd frontend && npm run gen:api` で画面側の型とフックも作り直す

## このプロジェクトで決まっていること
- API はすべて `/api/v1` で始める。URL は名詞（/meetings、/tasks）、操作は HTTP のメソッドで表す
- 最初からあるもの：GET /health、GET /users/me（機能 A がマージされるまでは、いつも田中さん）
- 一覧（Section 6.3 の正解例）：POST /auth/login、POST /auth/refresh、POST /auth/logout、GET /users、GET /series、GET /series/{series_id}/meetings、POST /meetings、GET /meetings/{meeting_id}、POST /meetings/{meeting_id}/extract、PATCH・DELETE /meetings/{meeting_id}/items/{item_id}、POST /meetings/{meeting_id}/confirm、GET /tasks、PATCH /tasks/{task_id}
- 状態の番号：200、201（作った）、204（中身なし）、401（ログインしていない）、404、409（状態が合わない・重複）、422（入力の形）、500、503（LLM が使えない）
- エラーの形は `{"error": {"code", "message"}}`（422 は fields も。app/main.py の例外ハンドラが作る）。code は CLAUDE.md の「エラーの code」の中から選ぶ：NOT_AUTHENTICATED（401）、SERIES_NOT_FOUND・MEETING_NOT_FOUND・ITEM_NOT_FOUND・TASK_NOT_FOUND（404）、MEETING_EXISTS・MEETING_CONFIRMED・ASSIGNEE_REQUIRED（409）、VALIDATION_ERROR（422）、NOT_IMPLEMENTED（501）、LLM_UNAVAILABLE（503）
- 見えない行は、無い行と同じ 404 と同じ code にする（get_visible の形。CLAUDE.md）。docs/api.md にも、そう書く（例 参加者でない会議も、無い会議も 404 MEETING_NOT_FOUND）。参加者かの確かめは require_series_member の1か所だけ
- **参加者でない会議・シリーズ・タスクには 404 を返す**（403 だと「ある」ことが分かってしまう）。/meetings/{meeting_id}/items/{item_id} は、item がその会議のものでなければ 404 ITEM_NOT_FOUND
- 一覧（GET /tasks）はページに分ける：page（1〜）、per_page（既定 20、最大 100）。返すのは {items, total, page, per_page}
- 入力の決まりは Pydantic の Field で書く（例 transcript は1〜20000字）
- エンドポイントの関数の名前は、アプリ全体で重ならないようにする（get_meeting、list_tasks など）。画面側のフックの名前（useGetMeeting、useListTasks）になる。重なると `uv run pytest` が知らせる

## 手順
1. 受け入れ条件ごとに、どの画面のどの操作が、どの API を呼ぶかを決める。1つの画面の操作に、API は少なく。
2. docs/api.md の自分の担当の見出しを書く。
3. 自分の機能の schemas と、501 を返すエンドポイントを書く。
4. `uv run uvicorn app.main:app --reload` で動かし、http://localhost:8000/docs の Try it out で、正しい形なら 501（NOT_IMPLEMENTED）、形が違えば 422（VALIDATION_ERROR）が返ることを確かめる。
5. `uv run python scripts/export_openapi.py` → `npm run gen:api` で書き出す。
6. `uv run ruff check`、`uv run ruff format --check`、`uv run pytest`、`npm run typecheck` が通ることを確かめる。

## 確かめること
- Scope 1 のどの受け入れ条件も、どれかの API で満たせる
- /auth/login と /health のほかは、401 と 404 の場合が書いてある
- 出力の項目が、画面の見本（docs/mock/）に出す項目と合っている
- 変えたのは、自分の機能のファイルと、docs/api.md の自分の見出し、openapi.json、generated.ts だけ

## やらないこと
- 中身（services、repositories）、テスト、画面は作らない（Section 15.1 で、各自が tdd のスキルで作る）
- router.py、schemas/error.py、ほかの機能のファイルは直さない
