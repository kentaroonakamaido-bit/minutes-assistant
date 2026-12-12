"""テストで使う部品（fixture）。DB にはつながない。"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> Iterator[TestClient]:
    """アプリを起動せずに、API を呼べるクライアント"""
    with TestClient(app) as c:
        yield c
