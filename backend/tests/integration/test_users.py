from collections.abc import Awaitable, Callable

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import User


async def test_me_returns_the_logged_in_user(
    client: AsyncClient,
    make_user: Callable[..., Awaitable[User]],
    login_as: Callable[[User], None],
) -> None:
    takahashi = await make_user("高橋 彩", role="カスタマーサポート", email="takahashi@example.com")
    login_as(takahashi)

    res = await client.get("/api/v1/users/me")

    assert res.status_code == 200
    assert res.json() == {
        "id": takahashi.id,
        "name": "高橋 彩",
        "email": "takahashi@example.com",
        "role": "カスタマーサポート",
    }


async def test_temporary_login_is_user_1(client: AsyncClient, db_session: AsyncSession) -> None:
    """仮の get_current_user は、いつも id 1 の人を返す（機能 A がマージされたら、このテストは消す）"""
    db_session.add(
        User(id=1, name="田中 大輔", email="tanaka@example.com", password_hash="-", role="PM")
    )
    await db_session.flush()

    res = await client.get("/api/v1/users/me")

    assert res.json()["name"] == "田中 大輔"


async def test_me_without_initial_data_is_401(client: AsyncClient) -> None:
    res = await client.get("/api/v1/users/me")

    assert res.status_code == 401
    assert res.json()["error"]["code"] == "NOT_AUTHENTICATED"
