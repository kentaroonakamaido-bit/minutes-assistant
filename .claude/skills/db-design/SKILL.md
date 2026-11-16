---
name: db-design
description: "「テーブルを設計して」「データベースを決めて」「ER 図を書いて」「マイグレーションを作って」と頼まれたとき（Section 5.4）。Database design for the minutes assistant on PostgreSQL: normalization, many-to-many, SQLAlchemy 2 models, Alembic migrations and demo data; writes docs/db.md and scripts/seed_demo.py."
---

# db-design：機能をまたぐテーブルを決めて、モデルとマイグレーションとデモのデータを作る

## 最初に呼ぶスキル
- なし。取り込んだ英語のスキルの中に、PostgreSQL、SQLAlchemy、Alembic のものが無いため、このファイルの決まりだけで進める

## 読むもの
- docs/backlog.md（MVP のストーリーと受け入れ条件）、docs/mock/（画面に出る項目）
- samples/ の2つの CSV（名簿と会議シリーズの列）
- backend/app/models/（最初からある4つの表：user.py、meeting_series.py。Base と制約の名前の決まりは base.py）
- backend/alembic/versions/0f6b2a1c8e35_create_roster_tables.py（最初のマイグレーション）、backend/scripts/seed.py（初期データが書く列。seed_demo.py の書き方の見本にもなる）

## 作るもの
1. **docs/db.md**：最初からある4つと、足す4つ（meetings、meeting_attendees、items、tasks）の全部について、目的、列（名前、型、NULL の可否、既定の値、制約）、主キー、外部キー、UNIQUE、インデックス。関係の図（Mermaid の erDiagram）。どのストーリーがどのテーブルを読み書きするか
2. **backend/app/models/<名前>.py**：1つのファイルに1つのテーブル（SQLAlchemy 2 の `Mapped` と `mapped_column`）。作ったら `backend/app/models/__init__.py` で import する
3. **マイグレーション**：`cd backend && uv run alembic revision --autogenerate -m "add meeting tables"` で作り、中身を読んで直す。`uv run alembic upgrade head` は、まだしない（代表が、チームで読み合わせたあとで流す）
4. **backend/scripts/seed_demo.py**：デモのデータ。B と C がまだマージされていなくても、それぞれが自分の機能の画面を見せられるようにする（`cd backend && uv run python -m scripts.seed_demo`。seed のあとに流す）
   - プロダクト定例（meeting_series の id 1）の会議を2つ。担当者は名簿の id（田中 1 … 中村 8）
   - 2026-09-29：確定済み（status confirmed）。参加者、抽出結果（決定、ToDo、未決）、ToDo から作ったタスク。タスクには、完了のもの、未完了のもの（10/06 の会議から見ると持ち越し）、期限切れのもの、期限なしのものを入れる（機能 D のタスク一覧の見せ場）
   - 2026-10-06：まだ確定していない（status extracted）。抽出結果は下書きのまま、タスクは作らない（機能 C の、直す・確定する、の見せ場）。決定「アプリ内通知の既読管理は今回やらない」、ToDo「リリースノートの下書き」（担当 高橋 彩＝id 6、期限 2026-10-16、言い方「来週の金曜」）、ToDo「通知の文面のたたき台を作る」（担当者は空。「佐藤さん」が2人いて決まらない）、未決「通知メールの送信元」
   - 参加者でない人に見えないことも見せられるように、通知告知打ち合わせ（id 3）の会議とタスクも1つ入れてよい
   - 何度流しても同じになる（同じ会議シリーズ・同じ日の会議があれば、そのタスク、抽出結果、参加者、会議を消してから入れ直す）。全部を1つのトランザクションで入れ、最後に1回 commit する
   - 名簿や会議シリーズが無ければ「先に uv run python -m scripts.seed を実行してください」、表が無ければ「先に uv run alembic upgrade head を実行してください」と出して止まる
   - 本番には入れない（`./scripts/deploy.sh seed` が入れるのは scripts/seed.py の初期データだけ）

## このプロジェクトで決まっていること
- 最初からある4つの表（users、user_aliases、meeting_series、series_members）と、そのマイグレーションのファイルは変えない。気になる点があれば、変えずに docs/db.md の最後に書く（直すときは、あとで新しいマイグレーションにする）
- ここで足す表：meetings（会議）、meeting_attendees（出席者）、items（抽出結果）、tasks（タスク）。機能をまたぐ約束なので、ここでチームで先に決め、15.1 で各自が足さない
- PostgreSQL 18。日付は DATE（会議の日、期限）、時刻は TIMESTAMPTZ（UTC。`DateTime(timezone=True)`、既定は `func.now()`）
- 多対多は中間テーブルにする（会議シリーズと参加者、会議と出席者）。人は users の id、シリーズは meeting_series の id で指す（名前を並べた列や、名前を写した列を作らない）
- 決まった値だけの列は CHECK（会議の状態 imported／extracted／confirmed、抽出結果の種類 decision／todo／open、タスクの状態 open／done）。制約の名前の決まり（base.py）があるので、CHECK には名前を付ける（例 `CheckConstraint("status IN ('open','done')", name="status")`。名前が無いと Alembic が止まる）
- **UNIQUE の制約は、必ず付ける**：`meetings(series_id, held_on)`（同じ会議の二重の取り込みを防ぐ）と、`tasks.item_id`（1つの ToDo から作るタスクは1つだけ）。これはインデックスとは別のもので、省かない
- **CREATE INDEX（インデックス）は2つだけ**：`tasks(assignee_id, status)` と `tasks(series_id, status)`。UNIQUE の制約は、自分でインデックスを作るので、同じ列に別のインデックスは作らない
- 抽出結果（確定までは人が直せる）と、タスク（確定のときに ToDo から作る）は、別のテーブルにする
- **データを保存するとき**：サービスの最後で `await self.db.commit()` を1回呼んで確定する。いくつもの表を変える処理（確定 confirm など）も、全部変えてから最後に1回。途中で例外が出れば、何も保存されない。`async with self.db.begin():` は使わない
- **本番のマイグレーション**は、Section 15.4 の `./scripts/deploy.sh` が、ECS の一度きりのタスクで `alembic upgrade head` を流す（コンテナの起動のときではない）。本番の RDS に、手で流さない

## 手順
1. 最初からある4つの表のモデルを読み、受け入れ条件と画面から、ほかに保存する「もの」（会議、出席者、抽出結果、タスク）を洗い出す。
2. 同じ値が何度も入る列（重複）を見つけ、テーブルを分ける（正規化）。
3. docs/db.md を書く。
4. モデル（例 app/models/meeting.py、app/models/item.py、app/models/task.py）を書き、app/models/__init__.py で import してから、マイグレーションを作る（`-m "add meeting tables"`）。作られたファイルを読み、意図と違うところ（最初からある表の drop_table が入っている、UNIQUE が抜けている、など）を直す。
5. scripts/seed_demo.py を書く（上の「作るもの」の4）。
6. ここで止めて、チームに読み合わせを頼む。直してほしいことを言われたら、docs/db.md、models、マイグレーション、seed_demo.py をそろえて直す（まだどこにも流していないマイグレーションは、作り直してよい）。

## 確かめること（代表が流したあと）
- `uv run alembic upgrade head` が `Running upgrade 0f6b2a1c8e35 -> …, add meeting tables` で終わり、`\dt` に8つの表が並ぶ。`\d tasks` に item_id の UNIQUE と、2つのインデックスがある
- 戻せるかを1回だけ確かめる：`uv run alembic downgrade -1`（1つ戻す。-1 より多く戻さない）→ `uv run alembic upgrade head`
- `uv run python -m scripts.seed` → `uv run python -m scripts.seed_demo` が通り、もう一度流しても同じになる。名簿の8名（`SELECT id, name FROM users;`）が、そのまま残っている
- `uv run alembic heads` が1行だけ。`uv run pytest` が通る（テスト用の DB にも、毎回マイグレーションが流れる）
- docs/db.md の列と、モデルの列が一致している

## マイグレーションの流れが2本になったとき
- ちがうブランチで作ったマイグレーションが2つとも main に入ると、ファイルはぶつからないのに head が2つになる（CI の `tests/unit/test_alembic_single_head.py` が知らせる）
- main を取り込んだあと、`uv run alembic heads` が2行なら：`uv run alembic merge heads -m "merge heads"` → `uv run alembic upgrade head` → できたファイルをコミットする（docs/team.md）

## やらないこと
- 一度 main にマージしたマイグレーションは、書き換えたり消したりしない。変更は新しいマイグレーションにする（1つのプルリクエストに1つまで。表を変えたら seed_demo.py も同じプルリクエストで直す）
- `uv run alembic downgrade base` や、`-1` より多く戻す downgrade は使わない（最初からある表と名簿まで消える）
- .env の値を読んだり、どこかに書いたりしない
