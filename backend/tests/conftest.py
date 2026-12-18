"""テストで使う部品（fixture）。

本番の PostgreSQL ではなく、その場で作って捨てる SQLite を使います（テストごとにまっさらになる）。
AI（Claude の API）は呼ばず、決まった答えを返すものに差し替えます。
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import ai, api
from app.config import settings
from app.db import get_db
from app.main import app
from app.models import Base, Member


@pytest.fixture(autouse=True)
def test_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """テストのあいだは、設定を決まった値にする（手元の .env に左右されないように）"""
    monkeypatch.setattr(settings, "jwt_secret", "test-secret-" + "0" * 32)
    monkeypatch.setattr(settings, "google_client_id", "")
    monkeypatch.setattr(settings, "google_client_secret", "")
    monkeypatch.setattr(settings, "google_redirect_uri", "")
    monkeypatch.setattr(settings, "allowed_emails", "")
    monkeypatch.setattr(settings, "anthropic_api_key", "")


@pytest.fixture
def db_session() -> Iterator[Session]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    maker = sessionmaker(engine, expire_on_commit=False)
    with maker() as session:
        yield session
    engine.dispose()


@pytest.fixture
def members(db_session: Session) -> list[Member]:
    """samples/チーム名簿.csv と同じ顔ぶれ（同じ姓の人とあだ名を含む）"""
    people = [
        Member(name="田中 大輔", role="PM", aliases="田中さん、大輔さん"),
        Member(name="佐藤 健太", role="エンジニア", aliases="佐藤さん、健太くん"),
        Member(name="佐藤 めぐみ", role="デザイナー", aliases="佐藤さん、めぐみさん"),
        Member(name="山本 直樹", role="エンジニア", aliases="山本さん、ヤマちゃん"),
    ]
    db_session.add_all(people)
    db_session.commit()
    return people


@pytest.fixture
def client(db_session: Session) -> Iterator[TestClient]:
    """アプリを起動せずに API を呼べるクライアント。DB はテスト用のものに差し替える"""

    def override_get_db() -> Iterator[Session]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def login(client: TestClient):
    """その人としてログインする（手元用のログインを使う）。Cookie はクライアントが覚える"""

    def _login(member: Member) -> None:
        res = client.post("/api/auth/dev-login", json={"member_id": member.id})
        assert res.status_code == 200, res.text

    return _login


@pytest.fixture
def fake_ai(monkeypatch: pytest.MonkeyPatch) -> list[ai.ExtractedTask]:
    """AI の代わりに、決まったタスクを返すものを入れる。

    返ってきたリストに ExtractedTask を足すと、次の取り込みでそれが使われます。
    """
    tasks: list[ai.ExtractedTask] = []

    def fake_extract(transcript: str, participants: list[str]) -> ai.Extraction:
        return ai.Extraction(
            summary="テスト用の要約",
            tasks=list(tasks),
            decisions=[ai.ExtractedDecision(content="SMS は最初のリリースに入れない")],
            extractor="fake",
        )

    monkeypatch.setattr(api.ai, "extract", fake_extract)
    return tasks
