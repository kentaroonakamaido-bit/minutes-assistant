"""議事録の取り込みの API。持ち主：機能 B（議事録の取り込み）。

- POST /meetings（会議シリーズ、日付、参加者、文字起こしを保存する）

会議を開く・抽出する・直す・確定する API は、機能 C の meeting_review.py に書く。
このファイルの router は、router.py にもうつないである（router.py は、だれも直さない）。
入出力の型は schemas/meeting.py に書く。
"""

from fastapi import APIRouter

router = APIRouter(prefix="/meetings", tags=["meetings"])
