"""利用者の API。

- GET /users/me：最初からある（スターター）。機能 A も、このファイルは直さない
  （ログインした人を決めるのは、app/api/deps.py の get_current_user）
- GET /users（名簿。取り込みの画面で参加者を選ぶ）：機能 B が、このファイルに足す

このファイルの router は、router.py にもうつないである（router.py は、だれも直さない）。
"""

from fastapi import APIRouter

from app.api.deps import CurrentUserDep
from app.api.v1.schemas.user import UserMe

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
async def get_me(user: CurrentUserDep) -> UserMe:
    """ログインしている人を返す（機能 A がマージされるまでは、いつも田中さん）"""
    return UserMe.model_validate(user)
