from fastapi import APIRouter

from app.api.deps import CurrentUserDep
from app.api.v1.schemas.user import UserMe

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
async def get_me(user: CurrentUserDep) -> UserMe:
    """ログインしている人を返す（機能 A がマージされるまでは、いつも田中さん）"""
    return UserMe.model_validate(user)
