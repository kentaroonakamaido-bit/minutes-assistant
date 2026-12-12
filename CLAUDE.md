# minutes-assistant（会議フォローアップシステム）

予約管理サービスの会社のプロダクトチーム8名が使う、会議のあとを助ける Web アプリ。
会議の文字起こしを貼ると、AI が中身を取り出し、人が確かめて直してから確定する。
どの課題を、どんな機能・表・API・画面で解くかは、チームが決める。くわしくは docs/rfp.md。

## 言葉
- 返事は日本語で書く。作るファイル（docs/ の設計書、画面の文言、コードのコメント、コミットメッセージ、プルリクエストの説明）も日本語で書く。コード、コマンド、ファイル名、ライブラリの名前は英語のまま
- 説明は、プログラミングを学び始めた人に分かる言葉で書く。新しい言葉を使うときは、ひとことで意味を添える

## 技術
- 画面（frontend/）：React + Vite + TypeScript。テストは Vitest
- API（backend/）：Python、FastAPI、SQLAlchemy 2、Alembic（マイグレーション）。パッケージは uv（pip は使わない）。テストは pytest
- データベース：PostgreSQL（手元は Docker、本番は Cloud SQL）
- AI：Claude の API（Python の anthropic）
- ログイン：Google（OAuth）。ログインの状態は、JWT を httpOnly の Cookie に入れて保つ。パスワードは扱わない
- 公開：GCP の Cloud Run（リージョンは asia-northeast1）。FastAPI が、API（/api/...）と、ビルドした画面の両方を返す

## 作業の決まり
- main に直接プッシュしない。ブランチを切り、プルリクエストを出して、レビューを受けてからマージする
- 秘密の値は backend/.env に書く。コード、コミット、チャットに入れない。backend/.env は読まない（名前は backend/.env.example を見る）
- テストで、本物の AI（Claude の API）を呼ばない。決まった答えを返すものに差し替える
- 表、API、画面の形は、チームが決める。docs/ にチームの設計書があれば、それに合わせる。無いことを決めたときは「(仮)」と伝える
- 頼まれたことだけを作る。ライブラリを足すときは、先に理由を伝える

## 守る条件（docs/rfp.md の必須の要件）
- M-1：会社の Google アカウントでログインする。専用の ID とパスワードは作らない
- M-2：ログインした人だけが使える。自分が参加していない会議の内容は、見えない
- M-3：AI が取り出した内容は、人が確かめて、直してから確定する
- M-4：会議の文字起こしを、画面に貼り付けて取り込める
- M-5：パソコンの Google Chrome（最新版）で使える

## コマンド
- DB：`docker compose up -d`（止めるのは `docker compose down`）
- 準備：`cd backend && cp .env.example .env && uv sync && uv run alembic upgrade head`、`cd frontend && npm ci`
- API：`cd backend && uv run uvicorn app.main:app --reload`（http://localhost:8000/docs）
- 画面：`cd frontend && npm run dev`（http://localhost:5173。/api は 8000番の API へ中継される）
- テスト：`cd backend && uv run pytest`、`cd frontend && npm test`
- 書き方の確かめ：`cd backend && uv run ruff check`、`cd frontend && npm run lint && npm run build`
- テーブルを変えたとき：`cd backend && uv run alembic revision --autogenerate -m "変更の説明"` → 中身を読む → `uv run alembic upgrade head`
- ライブラリを足す：`uv add <名前>`（backend）、`npm install <名前>`（frontend）

## フォルダ
- backend/app/main.py：アプリの入口。`GET /api/health` と、画面を返す所。API は「画面を返す」より上に足す
- backend/app/config.py：設定（環境変数と .env から読む）。backend/app/db.py：DB の接続。backend/app/models.py：テーブルの定義（最初は Base だけ）
- backend/alembic/versions/：マイグレーション（最初は空）。backend/tests/：pytest のテスト
- frontend/src/App.tsx：最初の画面（API につながったかを表示するだけ）。frontend/tests/：Vitest のテスト
- compose.yaml：手元の DB。Dockerfile：公開用（画面をビルドして FastAPI に入れ、起動のたびにマイグレーションを流す）
- docs/rfp.md：お題（依頼書。書き換えない）。docs/ には、チームの設計書も置く
- samples/：お題の資料（名簿、会議一覧、文字起こしの見本6件。すべて架空）
- .claude/skills/：使いたい人だけが使うスキル（requirements、mock、db-design、api-design、ai-design、tdd、pr-check、deploy、architecture）
