"""サービス（3層の2つ目）。機能の判断と手順を書く。機能ごとのファイルが、最初からある（持ち主は docs/team.md）。

- access.py：参加者かを確かめる require_series_member（最初からある仮の形を、機能 A が仕上げる）
- import_service.py（B）、meeting_service.py と extract_service.py（C）、task_service.py（D）
- dates.py（C）：期限の言い方を日付に直す resolve_due
DB の読み書きは repositories に頼む。書き込みは、サービスの最後で `await self.db.commit()` を1回呼んで確定する
（app/api/deps.py の get_db）。見えない行は、無い行と同じ 404 にする（get_visible。CLAUDE.md）。
"""
