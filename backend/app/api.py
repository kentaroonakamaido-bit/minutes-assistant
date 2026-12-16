"""API の中身（/api/... で始まるもの）。

見える範囲について：
    どの API も、ヘッダー `X-Member-Id`（いまだれとして見ているか）を見ます。
    その人が参加者に入っていない会議とタスクは、一覧に出ないだけでなく、
    id を直に指定しても 404 を返します（RFP の M-4「参加していない会議は見えない」の土台）。
    2〜3週目に Google ログインを入れるときは、このヘッダーを、ログインした人に差し替えます。
"""

from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import ai, samples
from app.db import get_db
from app.matching import MemberLike, resolve_assignee, resolve_due
from app.models import Decision, Meeting, Member, Task, meeting_members
from app.schemas import (
    DecisionResponse,
    MeetingCreate,
    MeetingDetailResponse,
    MeetingSummaryResponse,
    MemberResponse,
    SampleResponse,
    StatsResponse,
    TaskResponse,
    TaskUpdate,
)

router = APIRouter(prefix="/api")


# ---- いまだれとして見ているか ----


def current_member(
    db: Session = Depends(get_db),
    x_member_id: int | None = Header(default=None, alias="X-Member-Id"),
) -> Member:
    """ヘッダーの X-Member-Id から、見ている人を決める。

    いまは画面で選んだ人をそのまま使います。Google ログインを入れたら、ここだけを差し替えます。
    """
    if x_member_id is None:
        raise HTTPException(status_code=401, detail="だれとして見るかが決まっていません")
    member = db.get(Member, x_member_id)
    if member is None:
        raise HTTPException(status_code=401, detail="その人は名簿にいません")
    return member


def _visible_meeting(db: Session, meeting_id: int, viewer: Member) -> Meeting:
    """見ている人が参加している会議だけを返す。参加していなければ 404"""
    meeting = db.get(Meeting, meeting_id)
    if meeting is None or viewer.id not in {m.id for m in meeting.members}:
        # 「ある」ことも知られないように、権限が無い場合も 404 にする
        raise HTTPException(status_code=404, detail="会議が見つかりません")
    return meeting


# ---- 名簿 ----


@router.get("/members", response_model=list[MemberResponse])
def list_members(db: Session = Depends(get_db)) -> list[Member]:
    """名簿の全員。画面の「だれとして見るか」で使う"""
    return list(db.scalars(select(Member).order_by(Member.id)))


# ---- 見本の文字起こし ----


@router.get("/samples", response_model=list[SampleResponse])
def list_samples() -> list[SampleResponse]:
    """見本の文字起こしの一覧（中身は入れない）"""
    return [
        SampleResponse(
            name=s.name, title=s.title, held_on=s.held_on, participants=s.participants
        )
        for s in samples.list_transcripts()
    ]


@router.get("/samples/{name}", response_model=SampleResponse)
def get_sample(name: str) -> SampleResponse:
    """見本の文字起こしを1件、中身ごと返す"""
    found = samples.read_transcript(name)
    if found is None:
        raise HTTPException(status_code=404, detail="見本が見つかりません")
    return SampleResponse(
        name=found.name,
        title=found.title,
        held_on=found.held_on,
        participants=found.participants,
        transcript=found.transcript,
    )


# ---- 会議 ----


@router.get("/meetings", response_model=list[MeetingSummaryResponse])
def list_meetings(
    db: Session = Depends(get_db), viewer: Member = Depends(current_member)
) -> list[MeetingSummaryResponse]:
    """見ている人が参加した会議を、新しい順に返す"""
    stmt = (
        select(Meeting)
        .join(meeting_members, meeting_members.c.meeting_id == Meeting.id)
        .where(meeting_members.c.member_id == viewer.id)
        .order_by(Meeting.held_on.desc(), Meeting.id.desc())
    )
    return [_to_summary(m) for m in db.scalars(stmt)]


@router.post("/meetings", response_model=MeetingDetailResponse, status_code=201)
def create_meeting(
    payload: MeetingCreate,
    db: Session = Depends(get_db),
    viewer: Member = Depends(current_member),
) -> MeetingDetailResponse:
    """文字起こしを取り込み、AI に中身を取り出させて、人の確認待ち（draft）の会議を作る"""
    member_ids = set(payload.member_ids) | {viewer.id}
    members = list(db.scalars(select(Member).where(Member.id.in_(member_ids))))
    if not members:
        raise HTTPException(status_code=400, detail="参加者が1人もいません")

    meeting = Meeting(
        title=payload.title,
        held_on=payload.held_on,
        transcript=payload.transcript,
        status="draft",
    )
    meeting.members = members
    db.add(meeting)
    db.flush()

    # AI（またはルール）に、やること・決まったこと・要約を取り出させる
    extracted = ai.extract(payload.transcript, [m.name for m in members])
    meeting.summary = extracted.summary
    meeting.extractor = extracted.extractor

    # 名寄せと期限の解決は、この会議に出ていた人だけを候補にして行う
    candidates = [MemberLike(id=m.id, name=m.name, aliases=_aliases_of(m)) for m in members]

    for item in extracted.tasks:
        assignee = resolve_assignee(item.assignee, candidates)
        due = resolve_due(item.due, payload.held_on)
        notes = [n for n in (assignee.note, due.note) if n]
        db.add(
            Task(
                meeting_id=meeting.id,
                title=item.title,
                assignee_id=assignee.member_id,
                assignee_raw=item.assignee[:100],
                due_on=due.due_on,
                due_raw=item.due[:100],
                evidence=item.evidence,
                needs_review=assignee.needs_review or due.needs_review,
                review_note="\n".join(notes),
            )
        )

    for item in extracted.decisions:
        db.add(Decision(meeting_id=meeting.id, content=item.content, evidence=item.evidence))

    db.commit()
    db.refresh(meeting)
    return _to_detail(db, meeting)


@router.get("/meetings/{meeting_id}", response_model=MeetingDetailResponse)
def get_meeting(
    meeting_id: int,
    db: Session = Depends(get_db),
    viewer: Member = Depends(current_member),
) -> MeetingDetailResponse:
    """会議の中身（要約・決まったこと・やること・文字起こし）"""
    return _to_detail(db, _visible_meeting(db, meeting_id, viewer))


@router.post("/meetings/{meeting_id}/confirm", response_model=MeetingDetailResponse)
def confirm_meeting(
    meeting_id: int,
    db: Session = Depends(get_db),
    viewer: Member = Depends(current_member),
) -> MeetingDetailResponse:
    """人が確認を終えて、会議を確定する。

    「要確認」が1件でも残っていると確定できません（AI の推測のままタスクが流れるのを防ぐため）。
    """
    meeting = _visible_meeting(db, meeting_id, viewer)
    remaining = [t for t in meeting.tasks if t.needs_review]
    if remaining:
        raise HTTPException(
            status_code=400,
            detail=f"確認が終わっていないタスクが{len(remaining)}件あります",
        )
    for task in meeting.tasks:
        task.confirmed = True
    meeting.status = "confirmed"
    db.commit()
    db.refresh(meeting)
    return _to_detail(db, meeting)


@router.delete("/meetings/{meeting_id}", status_code=204)
def delete_meeting(
    meeting_id: int,
    db: Session = Depends(get_db),
    viewer: Member = Depends(current_member),
) -> None:
    """取り込みをやり直したいときに、会議ごと消す"""
    db.delete(_visible_meeting(db, meeting_id, viewer))
    db.commit()


# ---- やること ----


@router.get("/tasks", response_model=list[TaskResponse])
def list_tasks(
    db: Session = Depends(get_db),
    viewer: Member = Depends(current_member),
    assignee_id: int | None = Query(default=None),
    done: bool | None = Query(default=None),
    only_mine: bool = Query(default=False),
) -> list[TaskResponse]:
    """確定したやることの一覧。見ている人が参加した会議のものだけが出る"""
    stmt = (
        select(Task)
        .join(Meeting, Task.meeting_id == Meeting.id)
        .join(meeting_members, meeting_members.c.meeting_id == Meeting.id)
        .where(meeting_members.c.member_id == viewer.id, Task.confirmed.is_(True))
    )
    if only_mine:
        stmt = stmt.where(Task.assignee_id == viewer.id)
    elif assignee_id is not None:
        stmt = stmt.where(Task.assignee_id == assignee_id)
    if done is not None:
        stmt = stmt.where(Task.done.is_(done))
    # 期限の近いものから。期限が決まっていないものは最後
    stmt = stmt.order_by(Task.done.asc(), Task.due_on.asc().nulls_last(), Task.id.asc())
    return [_to_task(db, t) for t in db.scalars(stmt)]


@router.patch("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    viewer: Member = Depends(current_member),
) -> TaskResponse:
    """やることを1件直す。担当者か期限を直すと、「要確認」が外れる"""
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="やることが見つかりません")
    _visible_meeting(db, task.meeting_id, viewer)

    touched_ai_output = False

    if payload.title is not None:
        task.title = payload.title
    if payload.clear_assignee:
        task.assignee_id = None
        touched_ai_output = True
    elif payload.assignee_id is not None:
        if db.get(Member, payload.assignee_id) is None:
            raise HTTPException(status_code=400, detail="その人は名簿にいません")
        touched_ai_output = touched_ai_output or task.assignee_id != payload.assignee_id
        task.assignee_id = payload.assignee_id
    if payload.clear_due:
        task.due_on = None
        touched_ai_output = True
    elif payload.due_on is not None:
        touched_ai_output = touched_ai_output or task.due_on != payload.due_on
        task.due_on = payload.due_on
    if payload.done is not None:
        task.done = payload.done

    if touched_ai_output:
        task.edited_by_human = True

    # 担当者と期限がそろったら、確認が終わったものとして「要確認」を外す
    if task.assignee_id is not None and task.due_on is not None:
        task.needs_review = False
        task.review_note = ""

    db.commit()
    db.refresh(task)
    return _to_task(db, task)


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    viewer: Member = Depends(current_member),
) -> None:
    """AI が拾いすぎたものを、レビュー画面で消す"""
    task = db.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="やることが見つかりません")
    meeting = _visible_meeting(db, task.meeting_id, viewer)
    # 会議の持ちもの（meeting.tasks）から外して消す。こうすると、すでに読み込み済みの
    # 会議から見ても、消えたことがすぐ分かる（delete-orphan の設定で DB からも消える）
    meeting.tasks.remove(task)
    db.commit()


# ---- 数字 ----


@router.get("/stats", response_model=StatsResponse)
def get_stats(
    db: Session = Depends(get_db), viewer: Member = Depends(current_member)
) -> StatsResponse:
    """うまくいったかどうかを測る数字（docs/requirements.md の 2.）"""
    today = dt.date.today()
    end_of_week = today + dt.timedelta(days=6 - today.weekday())

    visible_tasks = (
        select(Task)
        .join(meeting_members, meeting_members.c.meeting_id == Task.meeting_id)
        .where(meeting_members.c.member_id == viewer.id, Task.confirmed.is_(True))
    )
    tasks = list(db.scalars(visible_tasks))
    open_tasks = [t for t in tasks if not t.done]

    edited = len([t for t in tasks if t.edited_by_human])
    rate = round(edited * 100 / len(tasks)) if tasks else 0

    meetings_stmt = (
        select(Meeting.status, func.count(Meeting.id))
        .join(meeting_members, meeting_members.c.meeting_id == Meeting.id)
        .where(meeting_members.c.member_id == viewer.id)
        .group_by(Meeting.status)
    )
    counts = dict(db.execute(meetings_stmt).all())

    return StatsResponse(
        total_tasks=len(tasks),
        open_tasks=len(open_tasks),
        overdue_tasks=len([t for t in open_tasks if t.due_on and t.due_on < today]),
        due_this_week=len([t for t in open_tasks if t.due_on and today <= t.due_on <= end_of_week]),
        human_edit_rate=rate,
        confirmed_meetings=int(counts.get("confirmed", 0)),
        draft_meetings=int(counts.get("draft", 0)),
    )


# ---- モデルを、API が返す形に移しかえる ----


def _aliases_of(member: Member) -> list[str]:
    return [a.strip() for a in member.aliases.split("、") if a.strip()]


def _to_summary(meeting: Meeting) -> MeetingSummaryResponse:
    return MeetingSummaryResponse(
        id=meeting.id,
        title=meeting.title,
        held_on=meeting.held_on,
        status=meeting.status,
        extractor=meeting.extractor,
        task_count=len(meeting.tasks),
        needs_review_count=len([t for t in meeting.tasks if t.needs_review]),
        open_task_count=len([t for t in meeting.tasks if t.confirmed and not t.done]),
    )


def _to_task(db: Session, task: Task) -> TaskResponse:
    # 担当者が決まらなかったものは、候補を画面に出して人に選んでもらう
    candidates: list[Member] = []
    if task.assignee_id is None and task.meeting is not None:
        members = task.meeting.members
        found = resolve_assignee(
            task.assignee_raw,
            [MemberLike(id=m.id, name=m.name, aliases=_aliases_of(m)) for m in members],
        )
        wanted = set(found.candidate_ids)
        candidates = [m for m in members if m.id in wanted]

    return TaskResponse(
        id=task.id,
        meeting_id=task.meeting_id,
        title=task.title,
        assignee_id=task.assignee_id,
        assignee_name=task.assignee.name if task.assignee else None,
        assignee_raw=task.assignee_raw,
        due_on=task.due_on,
        due_raw=task.due_raw,
        evidence=task.evidence,
        needs_review=task.needs_review,
        review_note=task.review_note,
        confirmed=task.confirmed,
        done=task.done,
        edited_by_human=task.edited_by_human,
        meeting_title=task.meeting.title if task.meeting else None,
        meeting_held_on=task.meeting.held_on if task.meeting else None,
        candidates=[MemberResponse.model_validate(m) for m in candidates],
    )


def _to_detail(db: Session, meeting: Meeting) -> MeetingDetailResponse:
    summary = _to_summary(meeting)
    return MeetingDetailResponse(
        **summary.model_dump(),
        summary=meeting.summary,
        transcript=meeting.transcript,
        members=[MemberResponse.model_validate(m) for m in meeting.members],
        tasks=[_to_task(db, t) for t in sorted(meeting.tasks, key=lambda t: t.id)],
        decisions=[DecisionResponse.model_validate(d) for d in meeting.decisions],
    )
