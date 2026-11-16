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
- docs/backlog.md（受け入れ条件）、docs/mock/（画面に出す項目）、docs/db.md（表と列）
- backend/app/api/v1/（最初からある health.py、users.py と、router.py）、backend/app/main.py（エラーの形）

## 作るもの
1. **docs/api.md**：先頭に一覧の表（メソッド、パス、送るもの、返すもの、エラー、受け持つ機能）。そのあと API ごとに、だれが呼ぶか、入力、処理（読み書きする表）、出力、エラー
2. **backend/app/api/v1/schemas/<名前>.py**：入出力の型（Pydantic v2。例 meeting.py の MeetingCreate、MeetingDetail）
3. **backend/app/api/v1/endpoints/<機能>.py**：仮の形。中身はまだ作らず、`raise AppError(501, "NOT_IMPLEMENTED", "まだ作っていません")` を返す。router.py に1行ずつ足す
4. **backend/openapi.json**：`cd backend && uv run python scripts/export_openapi.py` で書き出し、`cd frontend && npm run gen:api` で画面側の型とフックも作り直す

## このプロジェクトで決まっていること
- API はすべて `/api/v1` で始める。URL は名詞（/meetings、/tasks）、操作は HTTP のメソッドで表す
- 最初からあるもの：GET /health、GET /users/me（機能 A がマージされるまでは、いつも田中さん）
- 一覧（Section 6.3 の正解例）：/auth/login、/auth/refresh、/auth/logout、GET /users、GET /series、GET /series/{series_id}/meetings、POST /meetings、GET /meetings/{meeting_id}、POST /meetings/{meeting_id}/extract、PATCH・DELETE /meetings/{meeting_id}/items/{item_id}、POST /meetings/{meeting_id}/confirm、GET /tasks、PATCH /tasks/{task_id}
- 状態の番号：200、201（作った）、204（中身なし）、401（ログインしていない）、404、409（状態が合わない・重複）、422（入力の形）、500、503（LLM が使えない）
- エラーの形は `{"error": {"code", "message"}}`（422 は fields も。app/main.py の例外ハンドラが作る）。code の例：MEETING_NOT_FOUND、SERIES_NOT_FOUND、MEETING_EXISTS、MEETING_CONFIRMED、VALIDATION_ERROR、LLM_UNAVAILABLE、NOT_IMPLEMENTED
- **参加者でない会議・シリーズ・タスクには 404 を返す**（403 だと「ある」ことが分かってしまう）
- 一覧（GET /tasks）はページに分ける：page（1〜）、per_page（既定 20、最大 100）。返すのは {items, total, page, per_page}
- 入力の決まりは Pydantic の Field で書く（例 transcript は1〜20000字）
- エンドポイントの関数の名前は、アプリ全体で重ならないようにする（get_meeting、list_tasks など）。画面側のフックの名前（useGetMeeting、useListTasks）になる

## 手順
1. 受け入れ条件ごとに、どの画面のどの操作が、どの API を呼ぶかを決める。1つの画面の操作に、API は少なく。
2. docs/api.md を書き、チームで読み合わせて合意する。
3. schemas と、501 を返す endpoints を書き、router.py につなぐ。
4. `uv run python scripts/export_openapi.py` → `npm run gen:api` → http://localhost:8000/docs で一覧を見て確かめる。
5. `uv run pytest`、`uv run ruff check`、`npm run typecheck` が通ることを確かめる。

## 確かめること
- Scope 1 のどの受け入れ条件も、どれかの API で満たせる
- /auth/login と /health のほかは、401 と 404 の場合が書いてある
- 出力の項目が、画面の見本（docs/mock/）に出す項目と合っている
- openapi.json の差分を、プルリクエストでチームがレビューできる

## やらないこと
- 中身（services、repositories）は作らない（Section 15.1 で、各自が tdd のスキルで作る）
