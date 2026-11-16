"""抽出と確認・修正の API。持ち主：機能 C（抽出と確認・修正）。

- GET /meetings/{meeting_id}（会議と抽出結果）
- POST /meetings/{meeting_id}/extract（AI で抽出する）
- PATCH /meetings/{meeting_id}/items/{item_id}、DELETE /meetings/{meeting_id}/items/{item_id}（直す、消す）
- POST /meetings/{meeting_id}/confirm（確定する。ToDo からタスクを作る）

このファイルの router は、router.py にもうつないである（router.py は、だれも直さない）。
入出力の型は schemas/review.py に書く。
"""

from fastapi import APIRouter

router = APIRouter(prefix="/meetings", tags=["meeting_review"])
