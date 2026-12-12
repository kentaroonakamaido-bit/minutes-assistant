# minutes-assistant（会議フォローアップシステム）

ブートキャンプの Sprint2 で、チームで作るアプリの教材用リポジトリです。
入っているのは、React の画面と FastAPI の API が起動するだけの、空の状態です。
お題（[docs/rfp.md](docs/rfp.md)）を読んで、どの課題を、どんな機能・表・API・画面で解くかは、チームで決めます。

## 使い始める

1. チームの1人が、このリポジトリの「Use this template」から、`minutes-assistant` という名前でリポジトリを作ります。
2. 作った人が、チームの全員を Collaborator に招待します。
3. 全員が、そのリポジトリを手元にクローンします。

## 入っているもの

| 場所 | 中身 |
|---|---|
| `docs/rfp.md`、`docs/rfp.pdf` | お題（依頼主から届いた RFP。PDF は同じ内容） |
| `samples/` | RFP の添付資料（チーム名簿、会議一覧、会議の文字起こし6件。すべて架空。文字起こしは、自動の文字起こしらしく、言いよどみや誤変換を含む） |
| `backend/` | API（FastAPI）。`GET /api/health` だけがある。DB の設定とマイグレーション（Alembic）の準備も済んでいる |
| `frontend/` | 画面（React + Vite + TypeScript）。API につながったかを表示する画面が1つだけある |
| `compose.yaml` | 手元で使うデータベース（PostgreSQL） |
| `Dockerfile` | 公開用。画面をビルドして FastAPI に入れ、1つのコンテナで動かす |
| `CLAUDE.md` | Claude Code に伝える、このリポジトリの決まり |
| `.claude/skills/` | 使いたい人だけが使うスキル（下の一覧） |

機能、テーブル、API、画面は、何も入っていません。

## 手元で動かす

Docker を起動してから、リポジトリの直下で、データベースを動かします。

```bash
docker compose up -d
```

API を動かします（ターミナルの1つ目）。

```bash
cd backend
cp .env.example .env
uv sync
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

`.env` は、最初はコピーしたままで動きます。API キーなどの値は、使う機能を作るときに入れます。

画面を動かします（ターミナルの2つ目）。

```bash
cd frontend
npm ci
npm run dev
```

ブラウザで http://localhost:5173 を開きます。「会議フォローアップシステム」という題の下に「API につながりました」と出れば、準備は終わりです。

止めるときは、2つのターミナルで Ctrl+C を押し、`docker compose down` でデータベースを止めます（データは残ります）。

## テスト

```bash
cd backend
uv run pytest
```

```bash
cd frontend
npm test
```

## スキル（使いたい人だけ）

Claude Code で `/名前` と打つと使えます。使わなくても、開発は進められます。
どのスキルも、質問から始めず、先にお題と見本を読んで作ります。選ぶ所は、案を見せます。決めるのは、チームです。

| 使うとき | 打つもの | できるもの |
|---|---|---|
| 最初に何を作るかを決めたい | `/requirements` | 作るものの案が3つ出る。選んだ案が `docs/requirements.md`（1ページ）になる |
| 画面のイメージを見たい | `/mock` | `docs/mock/index.html`（開くだけで見られる画面の見本。最初の画面は2案を切り替えられる） |
| 何を保存するかを決めたい | `/db-design` | `docs/db.md`（表と列、見本を入れた例、決めること） |
| 画面と API を分かれて作る前 | `/api-design` | `docs/api.md`（API の一覧と JSON の例） |
| AI への指示文を作りたい | `/ai-design` | `docs/ai.md`（出力の形、指示文、決めること、答え合わせの表、費用） |
| 機能を1つ作りたい | `/tdd 作りたい機能` | その機能のテストとコード |
| プルリクエストを出す前 | `/pr-check` | 直したほうがよい点と、説明の下書き（コードは直さない） |
| 公開の前、公開したのに動かないとき | `/deploy` | 手元の点検の結果と、GCP で確かめること |
| 発表の前 | `/architecture` | `docs/architecture.md`（構成図、処理の流れ、利用料の見積もり） |

## 気をつけること

- `backend/.env` は GitHub に送られません（`.gitignore` に入っています）。API キーなどの秘密の値を、コード、コミット、チャットに書かないでください。
- main に直接プッシュせず、ブランチを切って、プルリクエストを出します。
