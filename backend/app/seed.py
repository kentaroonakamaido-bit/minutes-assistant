"""名簿（samples/チーム名簿.csv）を、起動したときに DB へ入れる。

名簿は RFP の添付資料で、人が画面から足すものではないので、ここで入れておきます。
すでに同じ名前の人が入っていれば、役割と呼ばれ方だけを合わせます。
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Member
from app.samples import read_roster


def seed_members(db: Session) -> int:
    """名簿を入れる。入れた人数（新しく足した数）を返す"""
    entries = read_roster()
    if not entries:
        return 0

    existing = {m.name: m for m in db.scalars(select(Member))}
    added = 0
    for entry in entries:
        aliases = "、".join(entry.aliases)
        member = existing.get(entry.name)
        if member is None:
            db.add(Member(name=entry.name, role=entry.role, aliases=aliases))
            added += 1
        else:
            member.role = entry.role
            member.aliases = aliases
    db.commit()
    return added
