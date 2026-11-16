"""tests/conftest.py の roster と、近道の fixture（tanaka など）を確かめる。"""

from collections.abc import Awaitable, Callable

from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_password
from app.models import SeriesMember, User, UserAlias
from tests.conftest import Roster


async def test_roster_has_the_same_ids_as_the_seed(roster: Roster) -> None:
    assert isinstance(roster, Roster)
    assert {key: user.id for key, user in roster.users.items()} == {
        "tanaka": 1,
        "kenta": 2,
        "megumi": 3,
        "suzuki": 4,
        "yamamoto": 5,
        "takahashi": 6,
        "ito": 7,
        "nakamura": 8,
    }
    assert {key: s.id for key, s in roster.series.items()} == {
        "teirei": 1,
        "zentai": 2,
        "tsuchi": 3,
    }
    assert roster.series["tsuchi"].name == "通知告知打ち合わせ"


async def test_only_four_people_attend_tsuchi(roster: Roster, db_session: AsyncSession) -> None:
    members = await db_session.scalars(
        select(SeriesMember.user_id).where(SeriesMember.series_id == roster.series["tsuchi"].id)
    )
    assert sorted(members) == [1, 2, 3, 6]  # 田中、佐藤 健太、佐藤 めぐみ、高橋


async def test_aliases_and_password(
    yamamoto: User, roster: Roster, db_session: AsyncSession
) -> None:
    aliases = await db_session.scalars(
        select(UserAlias.alias).where(UserAlias.user_id == yamamoto.id)
    )
    assert "ヤマちゃん" in set(aliases)
    assert verify_password(roster.password, yamamoto.password_hash)


async def test_make_user_after_roster_gets_a_new_id(
    roster: Roster, make_user: Callable[..., Awaitable[User]]
) -> None:
    newcomer = await make_user("新人 花子", role="エンジニア")
    assert newcomer.id == 9


async def test_login_as_a_roster_member(
    client: AsyncClient, suzuki: User, login_as: Callable[[User], None]
) -> None:
    login_as(suzuki)

    res = await client.get("/api/v1/users/me")

    assert res.json()["name"] == "鈴木 一郎"
