"""テストで使う部品（fixture）。共通のファイルなので、だれも直さない（docs/team.md）。

- client：API を呼ぶ道具（httpx）。API の中の DB は、db_session と同じもの（テストで入れたデータが見える）
- db_session：テスト用の DB（training_db_test）のセッション。テストの中で commit しても、テストが終わると全部取り消す
- roster：seed と同じ8名（id 1〜8）と3つの会議シリーズ（id 1〜3）と参加者を、テスト用の DB に入れる
    roster.users["tanaka"]（tanaka、kenta、megumi、suzuki、yamamoto、takahashi、ito、nakamura）
    roster.series["teirei"]（プロダクト定例 1）、["zentai"]（全体会 2）、["tsuchi"]（通知告知打ち合わせ 3）
    roster.password（8名に共通の、テストだけで使うパスワード）
- tanaka、kenta、megumi、suzuki、yamamoto、takahashi、ito、nakamura：roster のその人（近道。例 def test_x(suzuki):）
- make_user：名簿にいない利用者を1人入れる（例 user = await make_user("新人 花子", role="エンジニア")）
- login_as：ログインした人を替える（例 login_as(suzuki)）。app.dependency_overrides.clear() は使わない

自分の機能のテストだけで使う fixture（会議など）は、自分のテストのファイルの中に書く。
テストの前に DB を起動しておく（docker compose up -d db）。テスト用の DB は、uv run pytest のたびに
作り直し、いまのブランチの alembic/versions のマイグレーションを流す。本物の LLM は呼ばない。
"""

import itertools
import os
from collections.abc import AsyncIterator, Awaitable, Callable, Iterator
from dataclasses import dataclass
from functools import cache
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
from app.core.security import hash_password
from app.llm import client as llm
from app.main import app
from app.models import MeetingSeries, SeriesMember, User, UserAlias

BACKEND_DIR = Path(__file__).resolve().parents[1]
_user_numbers = itertools.count(1)


def _test_database_url() -> str:
    """テスト用の DB の URL。.env の DB の名前に _test を付けたもの（手元は training_db_test）"""
    if url := os.environ.get("TEST_DATABASE_URL"):
        return url
    url = make_url(settings.database_url)
    return url.set(database=f"{url.database}_test").render_as_string(hide_password=False)


TEST_DATABASE_URL = _test_database_url()


@pytest.fixture(scope="session")
def _prepared_database() -> str:
    """テスト用の DB を作り直し、いまのブランチのマイグレーションを流す（ブランチを替えても困らない）"""
    url = make_url(TEST_DATABASE_URL)
    if not (url.database or "").endswith("_test"):
        pytest.fail("テスト用の DB の名前は _test で終わるものにしてください（毎回作り直すため）")
    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    reachable = True
    try:
        with admin.connect() as conn:
            conn.execute(text(f'DROP DATABASE IF EXISTS "{url.database}" WITH (FORCE)'))
            conn.execute(text(f'CREATE DATABASE "{url.database}"'))
    except OperationalError:
        reachable = False
    finally:
        admin.dispose()
    if not reachable:
        pytest.fail(
            "テスト用のデータベースにつながりません。docker compose up -d db で DB を起動してから、"
            "もう一度 uv run pytest を実行してください（backend/.env の POSTGRES_PASSWORD も確かめる）",
            pytrace=False,
        )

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
    """テストごとのセッション。テストの中（サービスの中）で commit しても、最後に全部取り消す"""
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


# ---- 名簿（roster）：seed と同じ人と会議シリーズ ----

ROSTER_PASSWORD = "roster-test-password"  # テストだけで使うパスワード（本番の値ではない）

# (ローマ字, id, 氏名, メール, 役割, 会議での呼ばれ方)。samples/ の名簿から seed が入れるものと同じ
_ROSTER_USERS = [
    ("tanaka", 1, "田中 大輔", "tanaka@example.com", "PM", ["田中さん", "大輔さん"]),
    ("kenta", 2, "佐藤 健太", "kenta.sato@example.com", "エンジニア", ["佐藤さん", "健太くん"]),
    (
        "megumi",
        3,
        "佐藤 めぐみ",
        "megumi.sato@example.com",
        "デザイナー",
        ["佐藤さん", "めぐみさん"],
    ),
    ("suzuki", 4, "鈴木 一郎", "suzuki@example.com", "エンジニア", ["鈴木さん"]),
    ("yamamoto", 5, "山本 直樹", "yamamoto@example.com", "エンジニア", ["山本さん", "ヤマちゃん"]),
    ("takahashi", 6, "高橋 彩", "takahashi@example.com", "カスタマーサポート", ["高橋さん"]),
    ("ito", 7, "伊藤 翔太", "ito@example.com", "エンジニア", ["伊藤さん"]),
    ("nakamura", 8, "中村 由紀", "nakamura@example.com", "営業", ["中村さん"]),
]
# (ローマ字, id, 名前, 頻度, 参加者のローマ字。None は8名全員)
_ROSTER_SERIES = [
    ("teirei", 1, "プロダクト定例", "毎週火曜 10:00", None),
    ("zentai", 2, "全体会", "月1回", None),
    ("tsuchi", 3, "通知告知打ち合わせ", "不定期", ["tanaka", "kenta", "megumi", "takahashi"]),
]


@dataclass
class Roster:
    """テスト用の DB に入れた名簿。roster.users["tanaka"]、roster.series["tsuchi"] のように引く"""

    users: dict[str, User]
    series: dict[str, MeetingSeries]
    password: str


@cache
def _roster_password_hash() -> str:
    return hash_password(ROSTER_PASSWORD)  # argon2 は遅いので、1回だけ作って使い回す


@pytest.fixture
async def roster(db_session: AsyncSession) -> Roster:
    """seed と同じ8名、3つの会議シリーズ、参加者、呼ばれ方を入れる（テストが終わると消える）"""
    users = {}
    for key, user_id, name, email, role, _ in _ROSTER_USERS:
        users[key] = User(
            id=user_id, name=name, email=email, password_hash=_roster_password_hash(), role=role
        )
        db_session.add(users[key])
    series = {}
    for key, series_id, name, cadence, _ in _ROSTER_SERIES:
        series[key] = MeetingSeries(id=series_id, name=name, cadence=cadence)
        db_session.add(series[key])
    await db_session.flush()

    for key, *_, aliases in _ROSTER_USERS:
        for alias in aliases:
            db_session.add(UserAlias(user_id=users[key].id, alias=alias))
    for key, *_, members in _ROSTER_SERIES:
        for member in members or users:
            db_session.add(SeriesMember(series_id=series[key].id, user_id=users[member].id))
    await db_session.flush()

    # id を決めて入れたので、このあと make_user などで足す行の id が、9（シリーズは 4）から続くようにする
    for table in ("users", "meeting_series"):
        await db_session.execute(
            text(
                f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), (SELECT MAX(id) FROM {table}))"
            )
        )
    return Roster(users=users, series=series, password=ROSTER_PASSWORD)


@pytest.fixture
def tanaka(roster: Roster) -> User:
    """田中 大輔（id 1、PM）。3つのシリーズの参加者"""
    return roster.users["tanaka"]


@pytest.fixture
def kenta(roster: Roster) -> User:
    """佐藤 健太（id 2、エンジニア）。3つのシリーズの参加者"""
    return roster.users["kenta"]


@pytest.fixture
def megumi(roster: Roster) -> User:
    """佐藤 めぐみ（id 3、デザイナー）。3つのシリーズの参加者"""
    return roster.users["megumi"]


@pytest.fixture
def suzuki(roster: Roster) -> User:
    """鈴木 一郎（id 4、エンジニア）。通知告知打ち合わせの参加者ではない"""
    return roster.users["suzuki"]


@pytest.fixture
def yamamoto(roster: Roster) -> User:
    """山本 直樹（id 5、エンジニア。ヤマちゃん）。通知告知打ち合わせの参加者ではない"""
    return roster.users["yamamoto"]


@pytest.fixture
def takahashi(roster: Roster) -> User:
    """高橋 彩（id 6、カスタマーサポート）。3つのシリーズの参加者"""
    return roster.users["takahashi"]


@pytest.fixture
def ito(roster: Roster) -> User:
    """伊藤 翔太（id 7）。通知告知打ち合わせの参加者ではない"""
    return roster.users["ito"]


@pytest.fixture
def nakamura(roster: Roster) -> User:
    """中村 由紀（id 8）。通知告知打ち合わせの参加者ではない"""
    return roster.users["nakamura"]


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
    """ログインした人を替える（例 login_as(suzuki)）。替えなければ、get_current_user の決まりどおり"""

    def _login_as(user: User) -> None:
        app.dependency_overrides[get_current_user] = lambda: user

    yield _login_as
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture(autouse=True)
def _no_real_llm(monkeypatch: pytest.MonkeyPatch) -> None:
    """テストで本物の LLM を呼べないようにする（費用がかかり、結果も毎回変わるため）。

    LLM を使う処理のテストでは、使う側のモジュールの名前を置き換え、tests/fixtures/ に保存した結果を返す。
    例：monkeypatch.setattr("app.services.extract_service.extract_items", fake_extract_items)
    （app.llm.client.extract_items を置き換えても、from ... import で読み込んだ側には効かない）
    """

    async def _refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError("テストで本物の LLM を呼ぼうとしました。モックに置き換えてください")

    monkeypatch.setattr(llm.client.messages, "parse", _refuse)
    monkeypatch.setattr(llm.client.messages, "create", _refuse)
