"""API がやりとりする JSON の形（Pydantic のモデル）。

Response が付くものは API が返すもの、Create / Update が付くものは画面から送られてくるものです。
"""

from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, Field


class MemberResponse(BaseModel):
    """名簿の1人"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    role: str


class TaskResponse(BaseModel):
    """やること1件"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    meeting_id: int
    title: str
    assignee_id: int | None
    assignee_name: str | None = None
    assignee_raw: str
    due_on: dt.date | None
    due_raw: str
    evidence: str
    needs_review: bool
    review_note: str
    confirmed: bool
    done: bool
    edited_by_human: bool
    # 会議の名前と日付。タスク一覧で「どの会議で決まったか」を見せるために入れる
    meeting_title: str | None = None
    meeting_held_on: dt.date | None = None
    # 担当者の候補が複数あるときの選択肢（例：佐藤 健太 / 佐藤 めぐみ）
    candidates: list[MemberResponse] = Field(default_factory=list)


class DecisionResponse(BaseModel):
    """決まったこと1件"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    content: str
    evidence: str


class MeetingSummaryResponse(BaseModel):
    """会議一覧に出す、1件分の概要"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    held_on: dt.date
    status: str
    extractor: str
    task_count: int = 0
    needs_review_count: int = 0
    open_task_count: int = 0


class MeetingDetailResponse(MeetingSummaryResponse):
    """会議の中身。レビュー画面と、会議の詳細で使う"""

    summary: str
    transcript: str
    members: list[MemberResponse] = Field(default_factory=list)
    tasks: list[TaskResponse] = Field(default_factory=list)
    decisions: list[DecisionResponse] = Field(default_factory=list)


class MeetingCreate(BaseModel):
    """文字起こしを取り込むときに、画面から送られてくるもの"""

    title: str = Field(min_length=1, max_length=200)
    held_on: dt.date
    transcript: str = Field(min_length=1)
    # 参加者（名簿の id）。ここに入っている人だけが、この会議を見られる
    member_ids: list[int] = Field(default_factory=list)


class TaskUpdate(BaseModel):
    """レビュー画面やタスク一覧から、1件を直すときに送られてくるもの"""

    title: str | None = None
    assignee_id: int | None = None
    due_on: dt.date | None = None
    done: bool | None = None
    # 「担当者を決めない」「期限を外す」を送れるようにするための印
    clear_assignee: bool = False
    clear_due: bool = False


class SampleResponse(BaseModel):
    """samples/transcripts/ に入っている見本の文字起こし1件"""

    name: str
    title: str
    held_on: dt.date
    participants: list[str] = Field(default_factory=list)
    transcript: str | None = None


class StatsResponse(BaseModel):
    """うまくいったかどうかを測る数字（docs/requirements.md の 2.）"""

    total_tasks: int
    open_tasks: int
    overdue_tasks: int
    due_this_week: int
    # AI が出した担当者・期限を、人が直したタスクの割合（%）
    human_edit_rate: int
    confirmed_meetings: int
    draft_meetings: int
