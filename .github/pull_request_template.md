## 何をしたか
-

## 関係するストーリーと機能
- （例：docs/backlog.md のストーリー 3、機能 D）

## 確かめたこと（CI と同じ確かめ）
- [ ] テストを先に書いて、失敗するのを見てから作った
- [ ] backend：`uv run ruff check`、`uv run ruff format --check`、`uv run pytest` が通る
- [ ] backend：`uv run python scripts/export_openapi.py` のあと、`git status` に openapi.json が出ない（最新）
- [ ] frontend：`npm run lint`（ESLint）、`npm run typecheck`、`npm test`（Vitest）、`npm run build` が通る
- [ ] frontend：`npm run gen:api` のあと、`git status` に generated.ts が出ない（最新）
- [ ] main を取り込んだあと、`uv run alembic heads` が1行だけ（2行なら `uv run alembic merge heads -m "merge heads"` → `uv run alembic upgrade head` → コミット）
- [ ] 参加者でない人には、データを返さない（404）
- [ ] 秘密の値（.env の値、API キー、パスワード）を入れていない
- [ ] 「Update branch」で main を取り込み、CI が緑になった

## レビューで見てほしいところ
-
