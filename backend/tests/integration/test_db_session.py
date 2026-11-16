"""DB への保存の決まり（Section 5.2）を確かめる。

書き込みは、サービスの最後で await self.db.commit() を1回呼んで確定する。途中で例外が出たら、
get_db が rollback するので何も保存されない。テストの中で commit しても、テストが終わると消える。
"""

import pytest
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from app.api import deps
from app.models import MeetingSeries


async def _count(session: AsyncSession, name: str) -> int:
    query = select(func.count()).select_from(MeetingSeries).where(MeetingSeries.name == name)
    return await session.scalar(query) or 0


async def test_commit_in_a_test_stays_inside_the_test(
    db_session: AsyncSession, _engine: AsyncEngine
) -> None:
    db_session.add(MeetingSeries(name="テストで作った会議", cadence="不定期"))
    await db_session.commit()  # サービスの最後と同じ commit

    assert await _count(db_session, "テストで作った会議") == 1  # テストの中では見える
    async with _engine.connect() as other:  # ほかの接続（テストの外）からは見えない
        found = await other.scalar(
            text("SELECT count(*) FROM meeting_series WHERE name = 'テストで作った会議'")
        )
    assert found == 0


async def test_get_db_saves_nothing_when_an_error_happens(
    db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    conn = await db_session.connection()  # get_db のセッションも、テスト用の DB につなぐ
    monkeypatch.setattr(
        deps,
        "SessionLocal",
        lambda: AsyncSession(bind=conn, join_transaction_mode="create_savepoint"),
    )
    requests_db = deps.get_db()
    session = await anext(requests_db)
    session.add(MeetingSeries(name="途中で失敗した会議", cadence="不定期"))
    await session.flush()

    with pytest.raises(RuntimeError):
        await requests_db.athrow(RuntimeError("途中で失敗"))  # サービスの途中で例外が出た

    assert await _count(db_session, "途中で失敗した会議") == 0
