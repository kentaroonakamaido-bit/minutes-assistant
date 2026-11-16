from collections.abc import Awaitable, Callable

from httpx import AsyncClient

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


async def test_temporary_login_is_user_1(client: AsyncClient, tanaka: User) -> None:
    """【スターターの仮のテスト】仮の get_current_user は、いつも id 1 の人（田中さん）を返す。

    機能 A が get_current_user を本物（Cookie の JWT を確かめる）に置き換えるとき、このテストは消すか、
    自分のテストに置き換えてよい（tdd のスキル）。
    """
    res = await client.get("/api/v1/users/me")

    assert res.json() == {"id": 1, "name": "田中 大輔", "email": "tanaka@example.com", "role": "PM"}


async def test_me_without_initial_data_is_401(client: AsyncClient) -> None:
    """【スターターの仮のテスト】初期データが無いと 401。機能 A は「Cookie が無ければ 401」などに置き換えてよい"""
    res = await client.get("/api/v1/users/me")

    assert res.status_code == 401
    assert res.json()["error"]["code"] == "NOT_AUTHENTICATED"
