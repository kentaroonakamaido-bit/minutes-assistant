from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def test_first_migration_creates_the_base_tables(db_session: AsyncSession) -> None:
    """テスト用の DB にマイグレーションが流れ、最初の4つのテーブルがあることを確かめる"""
    result = await db_session.execute(
        text("SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename")
    )
    tables = set(result.scalars().all())

    assert {"users", "user_aliases", "meeting_series", "series_members"} <= tables
    # alembic_version は、流したマイグレーションの記録。1行より多いと、流れが2つに分かれている
    versions = (await db_session.execute(text("SELECT version_num FROM alembic_version"))).all()
    assert len(versions) == 1
