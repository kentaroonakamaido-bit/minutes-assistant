"""Alembic（マイグレーション）の設定。

    uv run alembic revision --autogenerate -m "変更の説明"   # モデルとの差分からファイルを作る
    uv run alembic upgrade head                              # まだ流していないものを DB に流す

DB の住所は app/config.py の settings（backend/.env の DATABASE_URL）から読む。
テーブルは、app/models.py の Base につながるモデルが見える。
"""

from logging.config import fileConfig

from sqlalchemy import create_engine, pool

from alembic import context
from app.config import settings
from app.models import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """DB につながずに、SQL を画面に出す（uv run alembic upgrade head --sql）"""
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """DB につないで、マイグレーションを流す"""
    engine = create_engine(settings.database_url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
