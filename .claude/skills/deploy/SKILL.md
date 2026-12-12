---
name: deploy
description: GCP の Cloud Run に公開する前と後に確かめることの一覧を、チャットに出す（ファイルは作らない）。「公開の前に確かめたい」「公開したのに動かない」と頼まれたときに使う。
---

# deploy：公開の前と後に確かめることを出す

## 進め方の決まり
- 最初に `docs/rfp.md` を読む（書き換えない）。リージョンと費用の条件（7章、8章）を確かめる。
- 質問は、最初にまとめて3つまで。答えが無いことは「(仮)」と付けて、一覧を出す。続けたい人には、質問を1つずつ出す。
- 出すのは、確かめることの一覧（チャットに出す。ファイルは作らない）。公開の操作は、人が行う。`gcloud` のコマンドを、頼まれずに実行しない。
- チームの作り（表、API、画面）を決めつけない。リポジトリの実物（`Dockerfile`、`backend/`、`frontend/`）を読んで書く。
- ほかのスキルは呼ばない。`backend/.env` を読まない。秘密の値をチャットに出させない。

## 最初に聞くこと（3つまで）
1. 初めての公開か、公開したあとの確かめか
2. Cloud SQL と Secret Manager の準備は済んでいるか
3. Google ログインの、本番の戻り先の URL は登録したか

## 一覧に入れること
**公開の前（手元）**
- `uv run pytest`、`npm test`、`npm run build` が通る
- `git status` に `.env` が出ない。コードに秘密の値が無い
- まだ流していないマイグレーションが、`backend/alembic/versions/` に入っている（起動のたびに `alembic upgrade head` が流れる）
- `docker build -t minutes-assistant .` が通る（Docker が動いているとき）

**GCP の設定**
- リージョンは asia-northeast1（東京）。Cloud Run も Cloud SQL も同じにする
- DB は Cloud SQL（PostgreSQL）。Cloud Run のサービスに、Cloud SQL への接続を足してある
- 秘密の値は Secret Manager に入れ、Cloud Run の環境変数として渡す：`DATABASE_URL`、`JWT_SECRET`、`ANTHROPIC_API_KEY`、`GOOGLE_CLIENT_ID`、`GOOGLE_CLIENT_SECRET`。`GOOGLE_REDIRECT_URI` は本番の URL のもの
- Cloud Run を動かすサービスアカウントが、Secret Manager の値を読め、Cloud SQL につなげる
- 予算のアラートを設定してある

**公開のあと**
- `https://<本番の URL>/api/health` が `{"status":"ok"}` を返す。`/` で画面が出る
- Google でログインできる（戻り先の URL、テストユーザーの登録）
- 参加していない会議が見えない。文字起こしを貼って、AI の結果を直して確定できる
- うまくいかないときは、Cloud Run のログを読む（起動時のマイグレーションの失敗、足りない環境変数、DB につながらない）

**終わったら**
- Cloud SQL には常時の無料の枠が無い。使い終わったら、Cloud SQL を削除する

コンソールの画面やメニューの名前は、変わることがある。確かでない名前は書かず、公式のドキュメントを見るように伝える。
