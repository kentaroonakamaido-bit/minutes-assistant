"""AI が読み取った「担当者の呼び名」と「期限の言い方」を、名簿と会議の日付で解決し直す。

AI の出力をそのまま信じないための部品です。ここは AI を呼ばないので、テストで何度でも試せます。
解決できなかったものには「要確認」の印を付け、人が直すまで確定できないようにします
（AI の出力を人が確かめてから確定する作りを Human-in-the-Loop と呼びます）。
"""

from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field

# 日本語の曜日と、Python の曜日の番号（月曜が 0）の対応
WEEKDAYS: dict[str, int] = {"月": 0, "火": 1, "水": 2, "木": 3, "金": 4, "土": 5, "日": 6}

# 「定例」は毎週火曜（samples/会議一覧.csv）。「次の定例まで」を日付に直すときに使う
REGULAR_MEETING_WEEKDAY = WEEKDAYS["火"]

# 呼び名の後ろに付く言葉。照合するときに落とす
HONORIFICS = ("さん", "くん", "君", "ちゃん", "さま", "様", "氏")

# 人ではないもの。AI がここに入れてきたら、担当者なしとして扱う
NOT_A_PERSON = ("全員", "みんな", "チーム", "各自", "総務", "未定", "なし", "不明")


@dataclass
class MemberLike:
    """名簿の1人分（テストでも使えるように、DB のモデルとは切り離してある）"""

    id: int
    name: str
    aliases: list[str] = field(default_factory=list)


@dataclass
class AssigneeResult:
    """担当者を解決した結果"""

    member_id: int | None
    needs_review: bool
    note: str
    # 候補が複数あったときに、画面で人に選んでもらうための id の一覧
    candidate_ids: list[int] = field(default_factory=list)


@dataclass
class DueResult:
    """期限を解決した結果"""

    due_on: dt.date | None
    needs_review: bool
    note: str


def normalize(text: str) -> str:
    """照合用に整える。前後の空白を取り、全角の空白を半角にし、敬称を落とす"""
    s = (text or "").strip().replace("　", " ")
    s = re.sub(r"\s+", " ", s)
    for honorific in HONORIFICS:
        if s.endswith(honorific) and len(s) > len(honorific):
            s = s[: -len(honorific)]
            break
    return s.strip()


def _keys_of(member: MemberLike) -> set[str]:
    """1人の呼ばれ方を、照合用のかたちで全部集める

    「佐藤 健太」なら {佐藤 健太, 佐藤健太, 佐藤, 健太} と、名簿の呼ばれ方（健太くん → 健太）。
    """
    keys: set[str] = set()
    full = normalize(member.name)
    keys.add(full)
    keys.add(full.replace(" ", ""))
    parts = [p for p in full.split(" ") if p]
    # 姓だけ、名だけでも引けるようにする（「佐藤さん」「健太くん」のような呼ばれ方のため）
    keys.update(parts)
    for alias in member.aliases:
        a = normalize(alias)
        if a:
            keys.add(a)
            keys.add(a.replace(" ", ""))
    return {k for k in keys if k}


def resolve_assignee(raw: str, members: list[MemberLike]) -> AssigneeResult:
    """呼び名から、名簿の人を1人に決める。

    members には、**その会議に出ていた人だけ**を渡します。そうすると、欠席した人（例：鈴木さん）が
    候補に入らなくなり、取り違えが減ります。

    - 1人に決まる         → そのまま使う
    - 2人以上が当てはまる → 決めずに「要確認」（例：名簿に佐藤さんが2人いる）
    - 見つからない        → 決めずに「要確認」
    """
    name = normalize(raw)
    if not name:
        return AssigneeResult(None, True, "担当者が読み取れませんでした")
    if name in NOT_A_PERSON:
        return AssigneeResult(None, True, f"「{raw}」は名簿の人ではありません")

    # 1. 呼び名が、そのまま名簿の呼ばれ方に当てはまる人を探す
    hits = [m for m in members if name in _keys_of(m)]

    # 2. 見つからなければ、呼び名が名前の一部になっている人を探す（例：ヤマちゃん → 山本）
    if not hits:
        compact = name.replace(" ", "")
        hits = [
            m
            for m in members
            if any(len(k) >= 2 and (compact in k or k in compact) for k in _keys_of(m))
        ]

    if len(hits) == 1:
        return AssigneeResult(hits[0].id, False, "")
    if len(hits) > 1:
        names = " / ".join(m.name for m in hits)
        note = f"「{raw}」に当てはまる人が{len(hits)}人います（{names}）。どちらかを選んでください"
        return AssigneeResult(None, True, note, [m.id for m in hits])
    return AssigneeResult(None, True, f"「{raw}」は、この会議の参加者の名簿に見つかりませんでした")


def _next_weekday(base: dt.date, weekday: int, *, allow_today: bool = False) -> dt.date:
    """base の日から見て、次にその曜日が来る日を返す"""
    delta = (weekday - base.weekday()) % 7
    if delta == 0 and not allow_today:
        delta = 7
    return base + dt.timedelta(days=delta)


def _end_of_month(base: dt.date) -> dt.date:
    first_of_next_month = (base.replace(day=28) + dt.timedelta(days=4)).replace(day=1)
    return first_of_next_month - dt.timedelta(days=1)


def _end_of_this_week(base: dt.date) -> dt.date:
    """その週の金曜。すでに金曜を過ぎていれば、その週の日曜"""
    if base.weekday() <= WEEKDAYS["金"]:
        return base + dt.timedelta(days=WEEKDAYS["金"] - base.weekday())
    return base + dt.timedelta(days=6 - base.weekday())


def resolve_due(raw: str, meeting_date: dt.date) -> DueResult:
    """「木曜までに」のような言い方を、会議の日を基準に日付へ直す。

    はっきりした言い方（木曜までに、11月20日）は、そのまま日付にします。
    あいまいな言い方（今週中、来週まで）は、日付に直したうえで「要確認」を付けます。
    期限が無いものも「要確認」にします（期限の無いタスクは追えないため）。
    """
    s = normalize(raw)
    if not s:
        return DueResult(None, True, "期限が決まっていません")

    # 2026-11-20 のような書き方
    m = re.search(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})", s)
    if m:
        year, month, day = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            return DueResult(dt.date(year, month, day), False, "")
        except ValueError:
            return DueResult(None, True, f"「{raw}」を日付に直せませんでした")

    # 11月20日 のような書き方（年は会議の年。会議より前の日付なら翌年とみなす）
    m = re.search(r"(\d{1,2})\s*月\s*(\d{1,2})\s*日", s)
    if m:
        month, day = int(m.group(1)), int(m.group(2))
        try:
            due = dt.date(meeting_date.year, month, day)
        except ValueError:
            return DueResult(None, True, f"「{raw}」を日付に直せませんでした")
        if due < meeting_date:
            due = due.replace(year=meeting_date.year + 1)
        return DueResult(due, False, "")

    next_week = "来週" in s
    this_week = "今週" in s
    end_of_this_week = _end_of_this_week(meeting_date)

    # 曜日の指定（木曜までに、来週の火曜）
    m = re.search(r"([月火水木金土日])\s*曜", s)
    if m:
        due = _next_weekday(meeting_date, WEEKDAYS[m.group(1)], allow_today=True)
        # 「来週の◯曜」が今週のうちに来てしまうときは、1週間あとにずらす
        if next_week and due <= end_of_this_week:
            due += dt.timedelta(days=7)
        return DueResult(due, False, "")

    # 「次の定例まで」「来週の定例まで」。定例は毎週火曜
    if "定例" in s:
        due = _next_weekday(meeting_date, REGULAR_MEETING_WEEKDAY)
        if next_week and due <= end_of_this_week:
            due += dt.timedelta(days=7)
        return DueResult(due, False, "")

    if "今日" in s or "本日" in s:
        return DueResult(meeting_date, False, "")
    if "明後日" in s:
        return DueResult(meeting_date + dt.timedelta(days=2), False, "")
    if "明日" in s:
        return DueResult(meeting_date + dt.timedelta(days=1), False, "")
    if "月末" in s:
        return DueResult(_end_of_month(meeting_date), False, "")

    # ここから下は、日付に直せるものの、人によって受け取り方が変わる言い方
    if this_week:
        note = f"「{raw}」を今週の金曜とみなしました。確かめてください"
        return DueResult(end_of_this_week, True, note)
    if next_week:
        note = f"「{raw}」を来週の金曜とみなしました。確かめてください"
        return DueResult(end_of_this_week + dt.timedelta(days=7), True, note)

    m = re.search(r"(\d+)\s*(日|週間)", s)
    if m:
        count = int(m.group(1))
        days = count if m.group(2) == "日" else count * 7
        return DueResult(meeting_date + dt.timedelta(days=days), False, "")

    return DueResult(None, True, f"「{raw}」を日付に直せませんでした。日付を入れてください")
