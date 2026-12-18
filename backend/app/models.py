"""テーブルの定義（モデル）。

このアプリが覚えておくもの：
- Member   チームの人（名簿）。会議での呼ばれ方（あだ名）も持つ
- Meeting  会議。文字起こしと、AI がまとめた要約を持つ
- Task     会議から取り出した「やること」。担当者・期限・完了したかどうか
- Decision 会議で「決まったこと」

テーブルを変えたら、マイグレーションを作って DB に流す：

    uv run alembic revision --autogenerate -m "変更の説明"
    uv run alembic upgrade head
"""

from __future__ import annotations

import datetime as dt

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Table, Text, func
from sqlalchemy import Column as SAColumn
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """すべてのモデルの親。Alembic は、Base につながるモデルを見て差分を作る"""


# 会議と参加者をつなぐ表。会議1つに対して参加者が何人もいて、人1人も会議にいくつも出る
meeting_members = Table(
    "meeting_members",
    Base.metadata,
    SAColumn("meeting_id", ForeignKey("meetings.id", ondelete="CASCADE"), primary_key=True),
    SAColumn("member_id", ForeignKey("members.id", ondelete="CASCADE"), primary_key=True),
)


class Member(Base):
    """チームの人（samples/チーム名簿.csv の1行にあたる）"""

    __tablename__ = "members"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # 氏名（例：佐藤 健太）
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    # 役割（例：エンジニア）
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="")
    # 会議での呼ばれ方を、読点で区切って並べたもの（例：佐藤さん、健太くん）。名寄せに使う
    aliases: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # Google ログインで使うメールアドレス。初めてログインしたときに、本人が自分の行に結びつける。
    # 本番では、あらかじめ Google Workspace の名簿から入れておく想定
    email: Mapped[str | None] = mapped_column(String(200), nullable=True, unique=True)

    meetings: Mapped[list[Meeting]] = relationship(
        secondary=meeting_members, back_populates="members", viewonly=True
    )


class Meeting(Base):
    """会議1回分。文字起こしと、そこから取り出したものをまとめて持つ"""

    __tablename__ = "meetings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # 会議の名前（例：プロダクト定例）
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    # 開かれた日。「木曜までに」のような言い方を日付に直すときの基準になる
    held_on: Mapped[dt.date] = mapped_column(Date, nullable=False)
    # 貼り付けられた文字起こしの全文
    transcript: Mapped[str] = mapped_column(Text, nullable=False)
    # AI がまとめた、3〜5行の要約（欠席した人が読む用）
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # draft：人の確認待ち / confirmed：確定済み
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="draft")
    # どの方法で取り出したか（claude または rule）。あとで精度を見返すために残す
    extractor: Mapped[str] = mapped_column(String(20), nullable=False, default="")
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    members: Mapped[list[Member]] = relationship(
        secondary=meeting_members, back_populates="meetings", lazy="selectin"
    )
    tasks: Mapped[list[Task]] = relationship(
        back_populates="meeting", cascade="all, delete-orphan", lazy="selectin"
    )
    decisions: Mapped[list[Decision]] = relationship(
        back_populates="meeting", cascade="all, delete-orphan", lazy="selectin"
    )


class Task(Base):
    """会議で決まった「やること」1件"""

    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    meeting_id: Mapped[int] = mapped_column(
        ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )

    # やること（例：予約一覧の直し方の案を出す）
    title: Mapped[str] = mapped_column(Text, nullable=False)

    # 担当者。名簿の人に決まっていれば id が入る。決まっていなければ空（要確認）
    assignee_id: Mapped[int | None] = mapped_column(
        ForeignKey("members.id", ondelete="SET NULL"), nullable=True
    )
    # AI が文字起こしから読み取った、そのままの呼び名（例：健太くん）。直す前の記録として残す
    assignee_raw: Mapped[str] = mapped_column(String(100), nullable=False, default="")

    # 期限の日付。決まっていなければ空
    due_on: Mapped[dt.date | None] = mapped_column(Date, nullable=True)
    # AI が読み取った、そのままの期限の言い方（例：木曜までに）
    due_raw: Mapped[str] = mapped_column(String(100), nullable=False, default="")

    # 文字起こしの中の、根拠になった一文
    evidence: Mapped[str] = mapped_column(Text, nullable=False, default="")

    # 人の確認が要るか。要るときは、その理由（例：佐藤さんが2人いる）
    needs_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    review_note: Mapped[str] = mapped_column(Text, nullable=False, default="")

    # 人が確認を終えたか（レビュー画面で確定すると True になる）
    confirmed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # 完了したか
    done: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    # AI の出した担当者・期限を、人が直したか。成功を測る数字（requirements.md の 2.）に使う
    edited_by_human: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    meeting: Mapped[Meeting] = relationship(back_populates="tasks")
    assignee: Mapped[Member | None] = relationship(lazy="selectin")


class Decision(Base):
    """会議で「決まったこと」1件。欠席した人が読む用、あとから見返す用"""

    __tablename__ = "decisions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    meeting_id: Mapped[int] = mapped_column(
        ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False, index=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    evidence: Mapped[str] = mapped_column(Text, nullable=False, default="")

    meeting: Mapped[Meeting] = relationship(back_populates="decisions")
