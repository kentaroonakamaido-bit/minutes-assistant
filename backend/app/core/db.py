"""データベース（PostgreSQL）への接続。

SQLAlchemy 2 の非同期の書き方（AsyncSession と select()）を使う。
endpoints は、app/api/deps.py の get_db（SessionDep）でセッションを受け取り、repositories に渡す。
"""

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core.config import settings

# 接続は作るのに時間がかかるので、作った接続を使い回す（接続プール。最大5本）
engine = create_async_engine(settings.database_url, pool_size=5, pool_pre_ping=True)

# expire_on_commit=False：commit のあとも、読んだ値をそのまま使えるようにする
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)
