from sqlalchemy import ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class User(Base):
    """利用者（チームの名簿の8名）。初期データ（scripts/seed.py）で入れる"""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text)  # 例 "田中 大輔"
    email: Mapped[str] = mapped_column(Text, unique=True)  # ログインに使う
    password_hash: Mapped[str] = mapped_column(
        Text
    )  # argon2 のハッシュ。パスワードそのものは持たない
    role: Mapped[str] = mapped_column(Text)  # 例 "PM"、"エンジニア"


class UserAlias(Base):
    """会議での呼ばれ方（例 "田中さん"、"ヤマちゃん"）。1人に複数ある"""

    __tablename__ = "user_aliases"
    __table_args__ = (UniqueConstraint("user_id", "alias"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    alias: Mapped[str] = mapped_column(Text)
