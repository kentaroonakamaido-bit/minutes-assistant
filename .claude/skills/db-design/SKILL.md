---
name: db-design
description: "「テーブルを設計して」「データベースを決めて」「ER 図を書いて」「マイグレーションを作って」と頼まれたとき（Section 5.4）。Database design for the minutes assistant on PostgreSQL: normalization, many-to-many, SQLAlchemy 2 models and Alembic migrations; writes docs/db.md."
---

# db-design：機能をまたぐテーブルを決めて、モデルとマイグレーションを作る

## 最初に呼ぶスキル
- なし。取り込んだ英語のスキルの中に、PostgreSQL、SQLAlchemy、Alembic のものが無いため、このファイルの決まりだけで進める

## 読むもの
- docs/backlog.md（受け入れ条件）、docs/mock/（画面に出る項目）
- samples/ の2つの CSV（名簿と会議シリーズの列）
- backend/app/models/（最初からある4つの表：user.py、meeting_series.py。Base と制約の名前の決まりは base.py）
- backend/alembic/versions/0f6b2a1c8e35_create_roster_tables.py（最初のマイグレーション）、backend/scripts/seed.py（初期データが書く列）

## 作るもの
1. **docs/db.md**：最初からある4つと、足す4つ（meetings、meeting_attendees、items、tasks）の全部について、目的、列（名前、型、NULL の可否、既定の値、制約）、主キー、外部キー、索引。関係の図（Mermaid の erDiagram）。どのストーリーがどのテーブルを読み書きするか
2. **backend/app/models/<名前>.py**：1つのファイルに1つのテーブル（SQLAlchemy 2 の `Mapped` と `mapped_column`）。作ったら `backend/app/models/__init__.py` で import する
3. **マイグレーション**：`cd backend && uv run alembic revision --autogenerate -m "create meeting tables"` で作り、中身を読んで直してから `uv run alembic upgrade head`（最初のマイグレーションの次につながる）

## このプロジェクトで決まっていること
- 最初からある表：users、user_aliases、meeting_series、series_members（初期データとログインで使う。読んで確かめ、必要なら直す）
- ここで足す表：meetings（会議）、meeting_attendees（出席者）、items（抽出結果）、tasks（タスク）。機能をまたぐ約束なので、ここでチームで先に決め、15.1 で各自が足さない
- PostgreSQL 18。日付は DATE（会議の日、期限）、時刻は TIMESTAMPTZ（UTC。`DateTime(timezone=True)`、既定は `func.now()`）
- 多対多は中間テーブルにする（会議シリーズと参加者、会議と出席者）。見える範囲の正は、会議シリーズの参加者のテーブル
- 決まった値だけの列は CHECK（会議の状態 imported／extracted／confirmed、抽出結果の種類 decision／todo／open、タスクの状態 open／done）。制約の名前の決まりがあるので、CHECK には名前を付ける（例 `CheckConstraint("status IN ('open','done')", name="status")`）
- インデックスは tasks(assignee_id, status) と tasks(series_id, status) だけ。meetings(series_id, held_on) は UNIQUE の制約がインデックスを作るので、別に作らない
- 同じ会議の二重の取り込みは、UNIQUE（会議シリーズ、開催日）で防ぐ
- 抽出結果（確定までは人が直せる）と、タスク（確定のときに ToDo から作る）は、別のテーブルにする
- **scripts/seed.py が使う列と制約を残す**：`users(name, email, password_hash, role)`（email は UNIQUE）、`user_aliases(user_id, alias)`（UNIQUE(user_id, alias)）、`meeting_series(name, cadence)`（name は UNIQUE）、`series_members(series_id, user_id)`（主キー）
- 制約の名前は Base の決まりで自動で付く。パスワードはハッシュだけを保存する

## 手順
1. 最初からある4つの表を読み、受け入れ条件と画面から、ほかに保存する「もの」（会議、出席者、抽出結果、タスク）を洗い出す。
2. 同じ値が何度も入る列（重複）を見つけ、テーブルを分ける（正規化）。
3. docs/db.md を書き、チームで読み合わせて合意する。
4. モデル（例 app/models/meeting.py、app/models/task.py）を書き、app/models/__init__.py で import し、マイグレーションを作る。作られたファイルを読んで、意図と違うところを直す。
5. 手元の DB に流して確かめる：`docker compose up -d db` → `uv run alembic upgrade head` → `uv run python -m scripts.seed` → `docker compose exec db psql -U postgres -d training_db -c "\d"`。
6. `uv run pytest` が通ることを確かめる（テスト用の DB にもマイグレーションが流れる）。

## 確かめること
- `uv run alembic upgrade head` と、初期データ（seed）が、エラーなく終わる
- `uv run alembic downgrade -1` のあと `uv run alembic upgrade head` で、元に戻せる
- `uv run alembic heads` が1行だけ
- docs/db.md の列と、モデルの列が一致している

## やらないこと
- 一度 main にマージしたマイグレーションは書き換えない。変更は新しいマイグレーションにする（1つのプルリクエストに1つまで）
- 本番の RDS には流さない（Section 15.4 の deploy で、コンテナの起動時に流れる）
