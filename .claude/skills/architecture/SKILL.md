---
name: architecture
description: 構成図を docs/architecture.md に Mermaid で描く。「構成図を描いて」「処理の流れを図にして」と頼まれたときに使う。
---

# architecture：構成図を、実物から描く

## 進め方の決まり
- 最初に `docs/rfp.md` を読む（書き換えない）。
- 質問は、最初にまとめて3つまで。答えが無いことは、自分で仮に決めて「(仮)」と付け、下書きを出す。
- 下書きを出したあと、「続けて決めたいことはありますか」と聞く。続けたい人には、質問を1つずつ出す。
- 出すのは下書き。決めるのは人。表、API、画面はチームごとに違うので、リポジトリの実物を読んで描く。思い込みで部品を足さない。
- ほかのスキルは呼ばない。コードは変えない。`backend/.env` を読まない。

## 最初に聞くこと（3つまで）
1. だれに見せる図か（例：発表を聞く人、チームに新しく入る人）
2. 公開は済んでいるか（済んでいなければ、予定の構成として描く）
3. 流れを図にしたい操作はどれか（1つか2つ）

## 読むもの
- `Dockerfile`、`compose.yaml`、`backend/app/`、`backend/alembic/versions/`、`frontend/src/`
- `docs/` にあるチームの設計書（requirements.md、db.md、api.md、ai.md）

## 作るもの：docs/architecture.md
```markdown
# 構成（下書き）
## 構成図（Mermaid の flowchart）
## 部品の表（部品、役割、動く場所、関係するファイル）
## 処理の流れ（Mermaid の sequenceDiagram。聞いた操作を1つか2つ）
## 秘密の値の置き場所（手元は backend/.env、本番は Secret Manager。値は書かない）
## これから（まだ無いもの。図には入れない）
```

## 書くときの注意
- 土台の形：ブラウザ → Cloud Run（FastAPI が、API と、ビルドした React の画面の両方を返す）→ Cloud SQL（PostgreSQL）。FastAPI から Claude の API と、Google（ログインなど）へ。手元は、Vite（5173番）が `/api` を FastAPI（8000番）へ中継し、DB は Docker。
- 実際にコードにある部品とつながりだけを描く。まだ作っていないものは「これから」に書く。
- 線には、流れるものを書く（HTTP、SQL、文字起こし、ログインの Cookie など）。1枚の図の部品は、10個くらいまで。
- Mermaid が GitHub で表示される書き方にする。

## 終わりに伝えること
- (仮) と付けたものの一覧と、チームで読んで直してほしいこと
