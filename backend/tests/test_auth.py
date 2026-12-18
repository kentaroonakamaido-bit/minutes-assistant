"""ログイン（RFP の M-4）のテスト。

本物の Google は呼びません。Google とやりとりする所（_fetch_email）を、
決まったメールアドレスを返すものに差し替えています。
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import auth
from app.config import settings
from app.models import Member


@pytest.fixture
def google_configured(monkeypatch: pytest.MonkeyPatch) -> None:
    """Google ログインが設定されている状態にする"""
    monkeypatch.setattr(settings, "google_client_id", "test-client-id")
    monkeypatch.setattr(settings, "google_client_secret", "test-client-secret")
    monkeypatch.setattr(
        settings, "google_redirect_uri", "http://localhost:5173/api/auth/callback"
    )


@pytest.fixture
def google_email(monkeypatch: pytest.MonkeyPatch):
    """Google が返すメールアドレスを決める"""

    def _set(email: str) -> None:
        monkeypatch.setattr(auth, "_fetch_email", lambda code: email)

    return _set


class TestDevLogin:
    """Google の値が入っていないときの、手元用のログイン"""

    def test_名簿から選んでログインできる(
        self, client: TestClient, members: list[Member]
    ) -> None:
        res = client.post("/api/auth/dev-login", json={"member_id": members[0].id})

        assert res.status_code == 200
        assert res.json()["member"]["name"] == "田中 大輔"
        assert res.json()["auth_mode"] == "dev"
        # ログインの印は Cookie に入る
        assert "session" in res.cookies or client.cookies.get("session")

    def test_ログインすると自分が分かる(self, client: TestClient, members: list[Member]) -> None:
        client.post("/api/auth/dev-login", json={"member_id": members[1].id})

        res = client.get("/api/auth/me")

        assert res.status_code == 200
        assert res.json()["member"]["name"] == "佐藤 健太"

    def test_ログアウトすると見えなくなる(
        self, client: TestClient, members: list[Member]
    ) -> None:
        client.post("/api/auth/dev-login", json={"member_id": members[0].id})

        assert client.post("/api/auth/logout").status_code == 204
        assert client.get("/api/auth/me").status_code == 401

    def test_Googleが設定されていると手元用のログインは使えない(
        self, client: TestClient, members: list[Member], google_configured: None
    ) -> None:
        res = client.post("/api/auth/dev-login", json={"member_id": members[0].id})

        assert res.status_code == 404

    def test_設定の状態を画面に教える(self, client: TestClient, google_configured: None) -> None:
        assert client.get("/api/auth/config").json() == {"google_login_enabled": True}


class TestGoogleLogin:
    def test_同意画面へ送り合言葉をCookieに入れる(
        self, client: TestClient, google_configured: None
    ) -> None:
        res = client.get("/api/auth/login", follow_redirects=False)

        assert res.status_code == 307
        assert res.headers["location"].startswith(auth.GOOGLE_AUTHORIZE_URL)
        assert "client_id=test-client-id" in res.headers["location"]
        assert client.cookies.get("oauth_state")

    def test_名簿のアドレスならログインできる(
        self,
        client: TestClient,
        members: list[Member],
        db_session: Session,
        google_configured: None,
        google_email,
    ) -> None:
        members[0].email = "tanaka@example.com"
        db_session.commit()
        google_email("tanaka@example.com")

        client.get("/api/auth/login", follow_redirects=False)
        state = client.cookies.get("oauth_state")
        res = client.get(f"/api/auth/callback?code=x&state={state}", follow_redirects=False)

        assert res.status_code == 303
        assert client.get("/api/auth/me").json()["member"]["name"] == "田中 大輔"

    def test_合言葉が合わないと受け付けない(
        self, client: TestClient, google_configured: None, google_email
    ) -> None:
        google_email("tanaka@example.com")
        client.get("/api/auth/login", follow_redirects=False)

        res = client.get("/api/auth/callback?code=x&state=にせものの合言葉")

        assert res.status_code == 400

    def test_許していないアドレスは入れない(
        self, client: TestClient, members: list[Member], google_configured: None, google_email
    ) -> None:
        google_email("stranger@example.com")
        client.get("/api/auth/login", follow_redirects=False)
        state = client.cookies.get("oauth_state")

        res = client.get(f"/api/auth/callback?code=x&state={state}")

        assert res.status_code == 403


class TestBinding:
    """初めてログインした人が、名簿の自分の行に結びつける"""

    def _start(self, client: TestClient, email: str) -> None:
        client.get("/api/auth/login", follow_redirects=False)
        state = client.cookies.get("oauth_state")
        client.get(f"/api/auth/callback?code=x&state={state}", follow_redirects=False)

    def test_許したアドレスなら名簿から選べる(
        self,
        client: TestClient,
        members: list[Member],
        monkeypatch: pytest.MonkeyPatch,
        google_configured: None,
        google_email,
    ) -> None:
        monkeypatch.setattr(settings, "allowed_emails", "new@example.com")
        google_email("new@example.com")
        self._start(client, "new@example.com")

        me = client.get("/api/auth/me").json()
        assert me["member"] is None
        assert me["email"] == "new@example.com"
        assert len(me["candidates"]) == len(members)

        res = client.post("/api/auth/bind", json={"member_id": members[2].id})

        assert res.status_code == 200
        assert res.json()["member"]["name"] == "佐藤 めぐみ"
        assert client.get("/api/auth/me").json()["member"]["name"] == "佐藤 めぐみ"

    def test_すでに結びついている人は選べない(
        self,
        client: TestClient,
        members: list[Member],
        db_session: Session,
        monkeypatch: pytest.MonkeyPatch,
        google_configured: None,
        google_email,
    ) -> None:
        members[2].email = "megumi@example.com"
        db_session.commit()
        monkeypatch.setattr(settings, "allowed_emails", "new@example.com")
        google_email("new@example.com")
        self._start(client, "new@example.com")

        # 候補にも出ない
        assert all(c["id"] != members[2].id for c in client.get("/api/auth/me").json()["candidates"])

        res = client.post("/api/auth/bind", json={"member_id": members[2].id})

        assert res.status_code == 409

    def test_結びつく前は中身が見えない(
        self,
        client: TestClient,
        members: list[Member],
        monkeypatch: pytest.MonkeyPatch,
        google_configured: None,
        google_email,
    ) -> None:
        monkeypatch.setattr(settings, "allowed_emails", "new@example.com")
        google_email("new@example.com")
        self._start(client, "new@example.com")

        assert client.get("/api/meetings").status_code == 401
