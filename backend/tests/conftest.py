"""テストで使う部品（fixture）。

- client：API を呼ぶ道具（httpx）。DB は、テスト用の DB（training_db_test）を使う
- db_session：テスト用の DB のセッション。テストが終わると、書いた内容は取り消される
- make_user：テスト用の DB に利用者を1人入れる（例 user = await make_user("高橋 彩", role="カスタマーサポート")）
- login_as：ログインした人を替える（例 login_as(user)）

テストの前に、DB を起動しておく（docker compose up -d db）。テスト用の DB は、最初の1回に自動で作り、
alembic/versions のマイグレーションを流す。本物の LLM は呼ばない（呼ぶとテストが失敗する）。
"""

import itertools
import os
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from pathlib import Path

import pytest
from alembic.config import Config
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

from alembic import command
from app.api.deps import get_current_user, get_db
from app.core.config import settings
from app.llm import client as llm
from app.main import app
from app.models import User

BACKEND_DIR = Path(__file__).resolve().parents[1]
_user_numbers = itertools.count(1)


def _test_database_url() -> str:
    """テスト用の DB の URL。指定が無ければ、.env の DB の名前に _test を付けたもの"""
    if url := os.environ.get("TEST_DATABASE_URL"):
        return url
    url = make_url(settings.database_url)
    return url.set(database=f"{url.database}_test").render_as_string(hide_password=False)


TEST_DATABASE_URL = _test_database_url()


@pytest.fixture(scope="session")
def _prepared_database() -> str:
    """テスト用の DB を（無ければ）作り、マイグレーションを流す"""
    url = make_url(TEST_DATABASE_URL)
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as conn:
            exists = conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": url.database}
            ).scalar()
            if not exists:
                conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    except OperationalError:
        pytest.fail(
            "テスト用のデータベースにつながりません。docker compose up -d db で DB を起動してから、"
            "もう一度 uv run pytest を実行してください（backend/.env の DATABASE_URL も確かめる）",
            pytrace=False,
        )
    finally:
        admin.dispose()

    config = Config(BACKEND_DIR / "alembic.ini")
    config.attributes["database_url"] = TEST_DATABASE_URL
    config.attributes["configure_logger"] = False
    command.upgrade(config, "head")
    return TEST_DATABASE_URL


@pytest.fixture(scope="session")
async def _engine(_prepared_database: str) -> AsyncIterator[AsyncEngine]:
    engine = create_async_engine(_prepared_database, poolclass=NullPool)
    yield engine
    await engine.dispose()


@pytest.fixture
async def db_session(_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """テストごとのセッション。テストの中で commit しても、最後に全部取り消す"""
    async with _engine.connect() as conn:
        await conn.begin()
        session = AsyncSession(
            bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False
        )
        try:
            yield session
        finally:
            await session.close()
            await conn.rollback()


@pytest.fixture
async def client(db_session: AsyncSession) -> AsyncIterator[AsyncClient]:
    """API を呼ぶ道具。API の中の DB は、db_session と同じもの（テストで入れたデータが見える）"""

    async def _get_db_for_test() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_db] = _get_db_for_test
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
def make_user(db_session: AsyncSession) -> Callable[..., Awaitable[User]]:
    """テスト用の DB に利用者を1人入れて返す（メールを書かなければ、重ならないものを作る）"""

    async def _make_user(
        name: str = "田中 大輔", role: str = "PM", email: str | None = None
    ) -> User:
        user = User(
            name=name,
            email=email or f"user{next(_user_numbers)}@example.com",
            password_hash="テストでは使わない",
            role=role,
        )
        db_session.add(user)
        await db_session.flush()  # id が決まる
        return user

    return _make_user


@pytest.fixture
def login_as() -> Iterator[Callable[[User], None]]:
    """ログインした人を替える。替えなければ、get_current_user の決まりどおり"""

    def _login_as(user: User) -> None:
        app.dependency_overrides[get_current_user] = lambda: user

    yield _login_as
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture(autouse=True)
def _no_real_llm(monkeypatch: pytest.MonkeyPatch) -> None:
    """テストで本物の LLM を呼べないようにする（費用がかかり、結果も毎回変わるため）。

    LLM を使う処理のテストでは、extract_items を monkeypatch で置き換え、
    tests/fixtures/ に保存した結果を返すようにする。
    """

    async def _refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError("テストで本物の LLM を呼ぼうとしました。モックに置き換えてください")

    monkeypatch.setattr(llm.client.messages, "parse", _refuse)
    monkeypatch.setattr(llm.client.messages, "create", _refuse)
