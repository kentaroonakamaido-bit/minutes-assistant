## 何をしたか
-

## 関係するストーリーと機能
- （例：docs/backlog.md のストーリー 3、機能 D）

## 確かめたこと（CI と同じ確かめ）
- [ ] テストを先に書いて、失敗するのを見てから作った
- [ ] backend：`uv run ruff check`、`uv run ruff format --check`、`uv run pytest` が通る
- [ ] frontend：`npm run lint`（ESLint）、`npm run typecheck`、`npm test`（Vitest）、`npm run build` が通る
- [ ] API を変えたときは、`openapi.json` と `generated.ts` を作り直した
- [ ] マイグレーションを足したときは、`uv run alembic heads` が1行だけ
- [ ] 参加者でない人には、データを返さない（404）
- [ ] 秘密の値（.env の値、API キー、パスワード）を入れていない
- [ ] 「Update branch」で main を取り込み、CI が緑になった

## レビューで見てほしいところ
-
