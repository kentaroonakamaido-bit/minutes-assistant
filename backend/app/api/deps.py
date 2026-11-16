"""endpoints が Depends で受け取るもの：DB のセッションと、ログインした人。

@router.get("/tasks")
async def list_tasks(db: SessionDep, user: CurrentUserDep) -> ...:
"""

from collections.abc import AsyncIterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import SessionLocal
from app.core.errors import AppError
from app.models import User


async def get_db() -> AsyncIterator[AsyncSession]:
    """リクエストごとに1つのセッションを渡し、終わったら閉じる。

    自動ではコミットしない。書き込みは、サービスの最後で `await self.db.commit()` を1回呼んで確定する
    （いくつもの表を変える確定 confirm なども、全部変えてから最後に1回だけ）。
    途中で例外が起きたら、ここで rollback するので、何も保存されない（これがトランザクション）。
    `async with db.begin():` は使わない（それより前の読み出しで、トランザクションはもう始まっているため）。
    """
    async with SessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise


SessionDep = Annotated[AsyncSession, Depends(get_db)]


async def get_current_user(db: SessionDep) -> User:
    """ログインした人（users の行）を返す。

    【仮の形】機能 A（ログイン）がマージされるまでは、いつも users の id 1（田中さん）を返す。
    そのため、B〜D の担当は、A を待たずに自分の機能を作れる（先に初期データを入れておく）。

    機能 A の担当は、ここを「Cookie の access_token の JWT を確かめ、その人の行を返す。
    無い・期限切れなら 401」に置き換える。返すもの（User の行）は変えない。
    テストでログインした人を替えるときは、tests/conftest.py の login_as を使う。
    """
    user = await db.get(User, 1)
    if user is None:
        raise AppError(
            401,
            "NOT_AUTHENTICATED",
            "ログインしている人が見つかりません。初期データを入れてください（uv run python -m scripts.seed）",
        )
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]
