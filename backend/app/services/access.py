"""参加者かを確かめる（Section 8.2）。会議シリーズのデータを読み書きする API は、先にこれを呼ぶ。

【仮の形】いまは、会議シリーズがあるかだけを確かめる。参加者かどうか（series_members に
その人がいるか）の確かめは、機能 A が Section 8.2・15.1 で、この関数の中に足す。
B〜D は、最初からこの関数を呼んでおく。A が中身を足すと、呼んでいる全部の API に効く。
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models import MeetingSeries


async def require_series_member(db: AsyncSession, user_id: int, series_id: int) -> None:
    """参加者でなければ 404。参加していないシリーズは、無いのと同じに見せる（403 にしない）"""
    series = await db.get(MeetingSeries, series_id)
    if series is None:
        raise AppError(404, "SERIES_NOT_FOUND", "会議シリーズが見つかりません")
