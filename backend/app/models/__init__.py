"""テーブルの定義（SQLAlchemy のモデル）。

最初から入っているのは、初期データとログインに使う4つ（users、user_aliases、meeting_series、series_members）。
meetings、meeting_attendees、items、tasks は、Section 5.4 でチームが設計して足す（db-design のスキル）。

モデルのファイルを足したら、ここで import する。import しないと、Alembic（alembic/env.py）から
テーブルが見えず、マイグレーションに入らない。
"""

from app.models.base import Base
from app.models.meeting_series import MeetingSeries, SeriesMember
from app.models.user import User, UserAlias

__all__ = ["Base", "MeetingSeries", "SeriesMember", "User", "UserAlias"]
