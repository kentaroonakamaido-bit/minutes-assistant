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

Claude Code で `/requirements` のように打つと使えます。使わなくても進められます。
どのスキルも、最初にまとめて3つまで質問し、残りは「(仮)」と付けて下書きを出します。決めるのは、チームです。

| スキル | すること | 作るもの |
|---|---|---|
| `requirements` | 解く課題、成功を測る数字、最小限の範囲、受け入れ条件の下書き | `docs/requirements.md` |
| `mock` | 画面の見本 | `docs/mock/` の HTML |
| `db-design` | テーブルの案 | `docs/db.md` |
| `api-design` | API の案 | `docs/api.md` |
| `ai-design` | AI に取り出させるものの形と、指示文の下書き | `docs/ai.md` |
| `tdd` | `/tdd 機能の名前` で、その1つの機能だけを、テスト → 実装の順で作る | コードとテスト |
| `pr-check` | プルリクエストを出す前に差分を読み、気になる点を挙げる（直さない） | なし（チャットに出す） |
| `deploy` | Cloud Run に公開する前と後に確かめることの一覧 | なし（チャットに出す） |
| `architecture` | 構成図 | `docs/architecture.md` |

## 気をつけること

- `backend/.env` は GitHub に送られません（`.gitignore` に入っています）。API キーなどの秘密の値を、コード、コミット、チャットに書かないでください。
- main に直接プッシュせず、ブランチを切って、プルリクエストを出します。
