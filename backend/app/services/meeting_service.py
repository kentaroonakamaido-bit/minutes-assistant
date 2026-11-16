"""会議の確認・修正・確定のサービス（MeetingService）。持ち主：機能 C。

- get_visible(meeting_id, user)：参加している会議だけを返す（無い会議も、見えない会議も、同じ 404 MEETING_NOT_FOUND）
- 会議と抽出結果を返す（GET /meetings/{meeting_id}）、抽出結果を直す・消す（PATCH・DELETE …/items/{item_id}。
  item がその会議のものでなければ 404 ITEM_NOT_FOUND。確定済みなら 409 MEETING_CONFIRMED）
- 確定（MeetingService.confirm。Section 5.2）：担当者が空の ToDo があれば 409 ASSIGNEE_REQUIRED。会議の状態を
  confirmed にし、ToDo からタスクの行を、この中で直接作る（self.db.add(Task(...))）。最後に await self.db.commit() を1回
DB の読み書きは repositories/meeting_repository.py と item_repository.py に書く。
"""
