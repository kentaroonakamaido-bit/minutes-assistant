"""サービス（3層の2つ目）。機能の判断と手順を書く。

例：参加者かを確かめる（access.py の require_series_member。最初からある仮の形を、機能 A が仕上げる）、期限の言い方を日付に直す（dates.py）、
確定を1つのトランザクションで行う（meeting_service.py）。DB の読み書きは repositories に頼む。
書き込みは、サービスの最後で `await self.db.commit()` を1回呼んで確定する（app/api/deps.py の get_db）。
"""
