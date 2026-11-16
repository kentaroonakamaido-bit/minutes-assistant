---
name: tdd
description: "「テストから作って」「テストを先に書いて」「このストーリーを作って」「自分の機能を作って」と頼まれたとき（Section 9.2、15.1）。Test-driven development of one user story or one feature of the minutes assistant with pytest and Vitest: failing test first, minimal implementation, one commit."
---

# tdd：テストを先に書いて、1つのストーリーを作る

## 最初に呼ぶスキル（英語のスキル。Skill ツールで呼ぶ）
1. 最初に Skill ツールで `test-driven-development` を呼ぶ。Red → Green → Refactor の進め方とテストの書き方は、このスキルに従う
2. ストーリーがはっきりしないとき（Section 15.1 で自分の機能を始めるときなど）は、先に Skill ツールで `grilling` を呼んで要件を詰め、次に Skill ツールで `planning-and-task-breakdown` を呼んで作業に分ける
3. API（backend）を書くときは、Skill ツールで `fastapi` を呼ぶ
4. 画面（frontend）を書くときは、Skill ツールで `frontend-ui-engineering` を呼ぶ
5. パッケージを足すときや、Python のコマンドを動かすときは、Skill ツールで `uv` を呼ぶ（pip は使わない）
6. テストが落ちて原因が分からないときや、エラーが出たときは、Skill ツールで `debugging-and-error-recovery` を呼ぶ

英語のスキルの手順に従いながら、返事と作るものは日本語にする。英語のスキルとこのファイルの決まりが食い違うときは、このファイルを優先する。

### 英語のスキルと違うところ
- fastapi のスキルがすすめる FastAPI Cloud と SQLModel は、このプロジェクトでは使わない。公開先は AWS（ECS）、データベースは SQLAlchemy 2 + Alembic。API は `fastapi dev` ではなく `uv run uvicorn app.main:app --reload` で動かす
- エラーは HTTPException ではなく、app/core/errors.py の AppError で返す
- 作業の分け方は、チャットとプルリクエストの説明に書く。tasks/plan.md、tasks/todo.md は作らない
- 画面の見た目は MUI と src/shared/theme/tokens.ts で作る（Tailwind や shadcn などは使わない）。API は src/services/api/generated.ts のフックで呼ぶ
- test-driven-development にあるブラウザでの確かめ（Chrome DevTools MCP）は、入っていなければ使わない。画面は Vitest のテストと、`npm run dev` で開いて確かめる
- コミットメッセージは日本語で書く

## このプロジェクトで決まっていること
- **テストのファイルは、頼まれない限り変えない**。テストが通らないとき、テストを書き換えて通さない。テストが間違っていると思ったら、変える前に人に聞く
- backend のテスト（pytest）：
  - 1つの関数の決まり（例 resolve_due）は `backend/tests/unit/`、API を呼ぶテストは `backend/tests/integration/`
  - API のテストの前に DB を起動する（`docker compose up -d db`）。テスト用の DB は自動で作られ、テストごとに書いた内容は取り消される
  - `tests/conftest.py` の fixture：`client`（API を呼ぶ）、`db_session`（DB）、`make_user`（利用者を作る）、`login_as`（ログインした人にする）
  - 本物の LLM は呼ばない（呼ぶとテストが失敗する）。LLM を使う処理は、`monkeypatch` で `app.llm.client.extract_items` を置き換え、`tests/fixtures/` に保存した結果を返す
  - 参加者でない人のテスト（404 になる）を、どの API にも1つ入れる
- frontend のテスト（Vitest）：`frontend/tests/`。fetch は `vi.stubGlobal` で決まった答えに置き換える
- 名前と規則は CLAUDE.md の「決まった名前」に従う（例 resolve_due の規則、TaskService(db).list(user, filters)、エラーの code）
- パッケージを足す（`uv add`、`npm install <名前>`）と、共通のファイル（pyproject.toml、uv.lock、package.json、package-lock.json）が変わる。足す前にチームに伝える（docs/team.md）

## 進め方
1. **ストーリーを1つだけ選ぶ**：docs/backlog.md の受け入れ条件を読み、今回作る範囲を言葉で確かめる。
2. **Red**：受け入れ条件をテストにし、`cd backend && uv run pytest tests/unit/test_dates.py` のように動かして、**失敗することを見せる**。
3. **Green**：テストが通る、いちばん小さな実装をする。docs/api.md と docs/db.md の約束に従い、endpoints → services → repositories の3層に分ける。
4. **確かめる**：`uv run pytest`、`uv run ruff check`、`uv run ruff format`、`npm test`、`npm run lint`、`npm run typecheck` を動かし、結果をそのまま見せる。API を変えたら `uv run python scripts/export_openapi.py` と `npm run gen:api` も。
5. **Refactor**：通ったまま、名前や重なりを整え、もう一度テストを動かす。
6. **コミット**：テストと実装を、1つのコミットにする。メッセージは日本語で、1行目に何を作ったか（例「持ち越しのみ表示の絞り込みを作る（GET /tasks?carried_over=true）」）。

## 終わりに伝えること
- Red のときの出力（失敗した行）と、Green のときの出力（passed の数）
- 変えたファイルの一覧と、テストのファイルを変えていないこと
- 次に作るとよいストーリー
