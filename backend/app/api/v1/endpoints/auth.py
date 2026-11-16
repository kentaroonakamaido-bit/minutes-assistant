"""機能 A（ログインと見える範囲）の API。持ち主：機能 A。

- POST /auth/login、POST /auth/refresh、POST /auth/logout

このファイルの router は、router.py にもうつないである（router.py は、だれも直さない）。
入出力の型は schemas/auth.py に書く。ログインした人を決める get_current_user は app/api/deps.py。
"""

from fastapi import APIRouter

router = APIRouter(prefix="/auth", tags=["auth"])
