"""/api/v1 の API をまとめる。

機能ごとの endpoints のファイルは、最初から全部つないである。だれも、このファイルを直さない
（同じ行を何人もが直すと、マージのときにぶつかるため。docs/team.md）。
自分の API は、自分の endpoints のファイルの router に足す。
"""

from fastapi import APIRouter

from app.api.v1.endpoints import auth, health, meeting_review, meetings, series, tasks, users
from app.api.v1.schemas.error import ErrorResponse

# どの API も、失敗したときは ErrorResponse の形で返す（OpenAPI にもそう書かれる）
api_router = APIRouter(responses={"default": {"model": ErrorResponse, "description": "エラー"}})

api_router.include_router(health.router)  # スターター
api_router.include_router(users.router)  # /users/me はスターター、GET /users は機能 B
api_router.include_router(auth.router)  # 機能 A
api_router.include_router(series.router)  # 機能 B
api_router.include_router(meetings.router)  # 機能 B
api_router.include_router(meeting_review.router)  # 機能 C
api_router.include_router(tasks.router)  # 機能 D
