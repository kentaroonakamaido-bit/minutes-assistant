"""/api/v1 の API をまとめる。endpoints のファイルを足したら、ここに1行足す。"""

from fastapi import APIRouter

from app.api.v1.endpoints import health, users
from app.api.v1.schemas.error import ErrorResponse

# どの API も、失敗したときは ErrorResponse の形で返す（OpenAPI にもそう書かれる）
api_router = APIRouter(responses={"default": {"model": ErrorResponse, "description": "エラー"}})

api_router.include_router(health.router)
api_router.include_router(users.router)
