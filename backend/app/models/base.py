from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# 制約（主キー、外部キー、UNIQUE など）の名前の付け方を決めておく。
# 名前が毎回同じになるので、Alembic のマイグレーションの差分が、チームの間でぶれない
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_N_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """すべてのテーブルのもと。テーブルのクラスは Base を継ぐ"""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
