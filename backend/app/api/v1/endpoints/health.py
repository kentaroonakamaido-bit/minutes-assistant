"""API が動いているかの確かめ（GET /health）。最初からある（スターター）。だれも直さない。"""

from fastapi import APIRouter

from app.api.v1.schemas.health import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health")
async def get_health() -> HealthResponse:
    """API が動いているかを返す。AWS の ALB が30秒ごとに呼ぶので、DB には触れない"""
    return HealthResponse(status="ok")
