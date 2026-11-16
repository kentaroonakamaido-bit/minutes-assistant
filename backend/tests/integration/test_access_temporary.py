"""app/services/access.py の require_series_member（仮の形）を確かめる。

機能 A が「参加者でなければ 404」を足しても、この2つは通る（参加者でない人のテストは、A が足す）。
"""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models import User
from app.services.access import require_series_member
from tests.conftest import Roster


async def test_unknown_series_is_404(db_session: AsyncSession, tanaka: User) -> None:
    with pytest.raises(AppError) as error:
        await require_series_member(db_session, tanaka.id, 999)

    assert (error.value.status_code, error.value.code) == (404, "SERIES_NOT_FOUND")


async def test_member_passes(db_session: AsyncSession, roster: Roster, tanaka: User) -> None:
    await require_series_member(db_session, tanaka.id, roster.series["tsuchi"].id)
