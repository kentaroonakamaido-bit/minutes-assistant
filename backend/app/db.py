"""データベース（PostgreSQL）への接続。SQLAlchemy 2 の書き方（Session と select()）を使う。

API の関数でセッションを受け取る例：

    from fastapi import Depends
    from sqlalchemy.orm import Session
    from app.db import get_db

    @app.get("/api/...")
    def 関数の名前(db: Session = Depends(get_db)): ...
"""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings

# ここではまだ DB につながない（最初に使うときにつながる）。pool_pre_ping：切れた接続を使わない
engine = create_engine(settings.database_url, pool_pre_ping=True)

SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """リクエスト1回につき、セッションを1つ渡す。終わったら閉じる"""
    with SessionLocal() as session:
        yield session
