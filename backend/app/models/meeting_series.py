from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class MeetingSeries(Base):
    """会議シリーズ（プロダクト定例、全体会、通知告知打ち合わせ）。初期データで入れる"""

    __tablename__ = "meeting_series"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text, unique=True)
    cadence: Mapped[str] = mapped_column(Text)  # 頻度（例 "毎週火曜 10:00"）


class SeriesMember(Base):
    """会議シリーズの参加者（多対多の中間テーブル）。見える範囲は、この表で決まる"""

    __tablename__ = "series_members"

    series_id: Mapped[int] = mapped_column(
        ForeignKey("meeting_series.id", ondelete="CASCADE"), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
