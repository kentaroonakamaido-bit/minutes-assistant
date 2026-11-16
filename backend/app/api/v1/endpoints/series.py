"""会議シリーズの API。持ち主：機能 B（議事録の取り込み）。

- GET /series（自分が参加する会議シリーズ）
- GET /series/{series_id}/meetings（そのシリーズの会議。参加者でなければ 404）

このファイルの router は、router.py にもうつないである（router.py は、だれも直さない）。
入出力の型は schemas/series.py に書く。
"""

from fastapi import APIRouter

router = APIRouter(prefix="/series", tags=["series"])
