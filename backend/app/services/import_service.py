"""議事録の取り込みのサービス（ImportService）。持ち主：機能 B。

- 自分が参加する会議シリーズの一覧（GET /series）と、その会議の一覧（GET /series/{series_id}/meetings）
- 会議の取り込み（POST /meetings）：参加しているシリーズか（require_series_member）、同じシリーズ・同じ日が
  無いか（あれば 409 MEETING_EXISTS）を確かめて、会議と参加者を保存する。最後に await self.db.commit() を1回
DB の読み書きは repositories/import_repository.py に書く。
"""
