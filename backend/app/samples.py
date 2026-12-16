"""samples/ に入っている見本（名簿と、会議の文字起こし6件）を読む。

名簿は、起動したときに DB へ入れます（app/seed.py）。
文字起こしは、取り込みの画面で「見本を読み込む」を押したときに使います。
"""

from __future__ import annotations

import csv
import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path

# backend/app/samples.py から見て、2つ上がリポジトリの直下
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SAMPLES_DIR = REPO_ROOT / "samples"
TRANSCRIPTS_DIR = SAMPLES_DIR / "transcripts"
ROSTER_CSV = SAMPLES_DIR / "チーム名簿.csv"

# ファイル名の形：2026-11-17_プロダクト定例.txt
FILENAME_PATTERN = re.compile(r"^(?P<date>\d{4}-\d{2}-\d{2})_(?P<title>.+)$")


@dataclass
class RosterEntry:
    name: str
    role: str
    aliases: list[str] = field(default_factory=list)


@dataclass
class SampleTranscript:
    name: str
    title: str
    held_on: dt.date
    participants: list[str] = field(default_factory=list)
    transcript: str = ""


def read_roster() -> list[RosterEntry]:
    """samples/チーム名簿.csv を読む"""
    if not ROSTER_CSV.is_file():
        return []
    entries: list[RosterEntry] = []
    with ROSTER_CSV.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            name = (row.get("氏名") or "").strip()
            if not name:
                continue
            raw_aliases = (row.get("会議での呼ばれ方") or "").strip()
            aliases = [a.strip() for a in re.split(r"[、,]", raw_aliases) if a.strip()]
            entries.append(
                RosterEntry(name=name, role=(row.get("役割") or "").strip(), aliases=aliases)
            )
    return entries


def _parse_participants(text: str) -> list[str]:
    """文字起こしの冒頭にある「出席者」の行から、名前を取り出す"""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.strip() == "出席者":
            # 「出席者」の次の、中身のある行が名前の並び
            for candidate in lines[i + 1 : i + 4]:
                if candidate.strip():
                    return [p.strip() for p in re.split(r"[、,]", candidate) if p.strip()]
    return []


def list_transcripts() -> list[SampleTranscript]:
    """見本の文字起こしを、日付の新しい順に並べて返す（中身は入れない）"""
    if not TRANSCRIPTS_DIR.is_dir():
        return []
    items: list[SampleTranscript] = []
    for path in sorted(TRANSCRIPTS_DIR.glob("*.txt")):
        parsed = _read_transcript(path, with_body=False)
        if parsed:
            items.append(parsed)
    return sorted(items, key=lambda s: s.held_on, reverse=True)


def read_transcript(name: str) -> SampleTranscript | None:
    """見本の文字起こしを1件、中身ごと読む。

    name は list_transcripts() が返した名前だけを受け付けます（別のファイルを読ませないため）。
    """
    for item in list_transcripts():
        if item.name == name:
            return _read_transcript(TRANSCRIPTS_DIR / f"{name}.txt", with_body=True)
    return None


def _read_transcript(path: Path, *, with_body: bool) -> SampleTranscript | None:
    matched = FILENAME_PATTERN.match(path.stem)
    if not matched:
        return None
    try:
        held_on = dt.date.fromisoformat(matched.group("date"))
    except ValueError:
        return None
    text = path.read_text(encoding="utf-8")
    return SampleTranscript(
        name=path.stem,
        title=matched.group("title"),
        held_on=held_on,
        participants=_parse_participants(text),
        transcript=text if with_body else "",
    )
