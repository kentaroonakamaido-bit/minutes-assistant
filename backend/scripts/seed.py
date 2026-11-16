"""初期データを入れる：名簿の8名（ログインできる利用者）、会議シリーズ3件、その参加者。

    cd backend && uv run python -m scripts.seed

読むもの：リポジトリの直下の samples/（お題の資料の「サンプルデータ.zip」を解凍したもの）
  - samples/チーム名簿.csv          列：氏名、会議での呼ばれ方、役割
  - samples/会議シリーズ一覧.csv    列：会議、頻度、参加者
書くもの：users、user_aliases、meeting_series、series_members（最初のマイグレーション 0f6b2a1c8e35 の表）
パスワード：backend/.env の SEED_PASSWORD（8名とも同じ。argon2 のハッシュにして保存する）
メール：姓のローマ字@example.com。同じ姓の人は 名.姓@example.com（例 kenta.sato@example.com）

何度流してもよい（同じメールの人、同じ名前の会議シリーズは、作り直さずに上書きする）。
本番（AWS）では、./scripts/deploy.sh seed が ECS の一度きりのタスクでこれを動かす。
"""

import asyncio
import csv
import re
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import OperationalError

from app.core.config import settings
from app.core.db import engine
from app.core.security import hash_password

BACKEND_DIR = Path(__file__).resolve().parents[1]
# 手元はリポジトリの直下の samples/。本番の一度きりのタスク（コンテナの中）は /app/samples/
SAMPLES_DIRS = [BACKEND_DIR.parent / "samples", BACKEND_DIR / "samples"]
ROSTER_FILE = "チーム名簿.csv"
SERIES_FILE = "会議シリーズ一覧.csv"
TABLES = ["users", "user_aliases", "meeting_series", "series_members"]

# メールに使うローマ字。名簿に新しい人を足したら、ここにも足す
ROMAJI = {
    "田中": "tanaka",
    "佐藤": "sato",
    "鈴木": "suzuki",
    "山本": "yamamoto",
    "高橋": "takahashi",
    "伊藤": "ito",
    "中村": "nakamura",
    "健太": "kenta",
    "めぐみ": "megumi",
}


class SeedError(Exception):
    """初期データを入れられない理由（画面に出して止まる）"""


@dataclass
class Person:
    name: str  # 例 "佐藤 健太"
    family: str  # 例 "佐藤"
    given: str  # 例 "健太"
    aliases: list[str]  # 会議での呼ばれ方（例 "佐藤さん"、"健太くん"）
    role: str
    email: str = ""
    id: int = 0


@dataclass
class Series:
    name: str
    cadence: str
    members: list[Person] = field(default_factory=list)
    id: int = 0


def find_samples_dir() -> Path:
    for d in SAMPLES_DIRS:
        if (d / ROSTER_FILE).exists() and (d / SERIES_FILE).exists():
            return d
    raise SeedError(
        "samples/ に、お題のサンプルデータが見つかりません。\n"
        "お題の資料の「サンプルデータ.zip」をダウンロードし、リポジトリの直下で解凍してください。\n"
        f"samples/{ROSTER_FILE} と samples/{SERIES_FILE} ができます。\n"
        "（Windows で samples/ が二重のフォルダになったときは、リポジトリの直下に移します）"
    )


def read_csv(path: Path, columns: dict[str, list[str]]) -> list[dict[str, str]]:
    """CSV を読み、columns の名前（候補のどれか）で値を取り出す"""
    with path.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = [h.strip() for h in reader.fieldnames or []]
        picked: dict[str, str] = {}
        for key, candidates in columns.items():
            match = next((h for h in candidates if h in headers), None)
            if match is None:
                raise SeedError(
                    f"{path.name} に「{candidates[0]}」の列がありません（ある列：{'、'.join(headers)}）"
                )
            picked[key] = match
        rows = []
        for raw in reader:
            row = {k.strip(): (v or "").strip() for k, v in raw.items() if k}
            if any(row.values()):
                rows.append({key: row[h] for key, h in picked.items()})
        return rows


def split_list(cell: str) -> list[str]:
    return [s.strip() for s in re.split(r"[、,，/／・]", cell) if s.strip()]


def read_roster(path: Path) -> list[Person]:
    columns = {
        "name": ["氏名", "名前"],
        "aliases": ["会議での呼ばれ方", "呼ばれ方"],
        "role": ["役割"],
    }
    people = []
    for row in read_csv(path, columns):
        family, _, given = re.sub(r"[ 　]+", " ", row["name"]).partition(" ")
        people.append(Person(row["name"], family, given, split_list(row["aliases"]), row["role"]))
    if not people:
        raise SeedError(f"{path.name} に人がいません")
    same_family = Counter(p.family for p in people)
    for p in people:
        family, given = ROMAJI.get(p.family), ROMAJI.get(p.given)
        if same_family[p.family] > 1:  # 同じ姓の人が2人以上（佐藤さん）
            local = f"{given}.{family}" if given and family else None
        else:
            local = family
        if local is None:
            raise SeedError(
                f"{p.name} さんのメールを作れません。scripts/seed.py の ROMAJI にローマ字を足してください"
            )
        p.email = f"{local}@example.com"
    return people


def find_members(series_name: str, cell: str, people: list[Person]) -> list[Person]:
    """参加者の欄（例「チーム8名全員」「田中・佐藤 健太・佐藤 めぐみ・高橋の4名」）から名簿の人を選ぶ"""
    compact = re.sub(r"\s", "", cell)
    if "全員" in compact or "全社" in compact:
        return list(people)
    same_family = Counter(p.family for p in people)
    members = [
        p
        for p in people
        if (p.family + p.given) in compact or (same_family[p.family] == 1 and p.family in compact)
    ]
    count = re.search(r"(\d+)名", compact)
    if not members or (count and int(count.group(1)) != len(members)):
        found = "、".join(p.name for p in members) or "なし"
        raise SeedError(
            f"{SERIES_FILE} の「{series_name}」の参加者「{cell}」を、名簿の人と結び付けられません"
            f"（見つかった人：{found}）。参加者の欄を、名簿の氏名で書き直してください"
        )
    return members


def read_series(path: Path, people: list[Person]) -> list[Series]:
    columns = {"name": ["会議", "会議シリーズ", "名前"], "cadence": ["頻度"], "members": ["参加者"]}
    series = []
    for row in read_csv(path, columns):
        # 「通知告知打ち合わせ（機能ごとの打ち合わせ）」のような補足の括弧は、名前に入れない
        name = re.sub(r"\s*[（(][^（）()]*[）)]\s*$", "", row["name"])
        series.append(Series(name, row["cadence"], find_members(name, row["members"], people)))
    return series


async def check_tables() -> None:
    async with engine.connect() as conn:
        for table in TABLES:
            if (await conn.execute(text("SELECT to_regclass(:t)"), {"t": table})).scalar() is None:
                raise SeedError(
                    f"テーブル {table} がまだありません。先に uv run alembic upgrade head を実行してから、"
                    "もう一度実行してください"
                )


async def save(people: list[Person], series: list[Series], password: str) -> None:
    # 全部を1つのトランザクションで入れる（途中で失敗したら、何も入らない）
    async with engine.begin() as conn:
        for p in people:
            p.id = (
                await conn.execute(
                    text(
                        "INSERT INTO users (name, email, password_hash, role)"
                        " VALUES (:name, :email, :password_hash, :role)"
                        " ON CONFLICT (email) DO UPDATE SET name = EXCLUDED.name,"
                        " password_hash = EXCLUDED.password_hash, role = EXCLUDED.role"
                        " RETURNING id"
                    ),
                    {
                        "name": p.name,
                        "email": p.email,
                        "role": p.role,
                        "password_hash": hash_password(password),
                    },
                )
            ).scalar_one()
            for alias in p.aliases:
                await conn.execute(
                    text(
                        "INSERT INTO user_aliases (user_id, alias) VALUES (:user_id, :alias)"
                        " ON CONFLICT DO NOTHING"
                    ),
                    {"user_id": p.id, "alias": alias},
                )
        for s in series:
            s.id = (
                await conn.execute(
                    text(
                        "INSERT INTO meeting_series (name, cadence) VALUES (:name, :cadence)"
                        " ON CONFLICT (name) DO UPDATE SET cadence = EXCLUDED.cadence RETURNING id"
                    ),
                    {"name": s.name, "cadence": s.cadence},
                )
            ).scalar_one()
            for m in s.members:
                await conn.execute(
                    text(
                        "INSERT INTO series_members (series_id, user_id)"
                        " VALUES (:series_id, :user_id) ON CONFLICT DO NOTHING"
                    ),
                    {"series_id": s.id, "user_id": m.id},
                )


def report(people: list[Person], series: list[Series]) -> None:
    url = make_url(settings.database_url)
    print(f"初期データを入れました（DB：{url.host}:{url.port}/{url.database}）")
    print(f"利用者 {len(people)}名")
    for p in people:
        print(f"  id {p.id:>2}  {p.name}（{p.role}）  {p.email}")
    print(f"会議シリーズ {len(series)}件")
    for s in series:
        names = "、".join(m.name for m in s.members)
        print(f"  id {s.id:>2}  {s.name}（{s.cadence}）  参加者 {len(s.members)}名：{names}")
    print("ログインは、上のメールと、.env の SEED_PASSWORD のパスワードで行います")


async def main() -> None:
    if not settings.seed_password:
        raise SeedError(
            "SEED_PASSWORD が空です。backend/.env に、名簿の8名の最初のパスワードを入れてください"
        )
    samples = find_samples_dir()
    people = read_roster(samples / ROSTER_FILE)
    series = read_series(samples / SERIES_FILE, people)
    try:
        await check_tables()
        await save(people, series, settings.seed_password)
    except OperationalError as e:
        raise SeedError(
            "データベースにつながりません。docker compose up -d db で DB を起動し、"
            "backend/.env の POSTGRES_PASSWORD（と、DB_HOST などを書いたときはその値）を確かめてください"
        ) from e
    finally:
        await engine.dispose()
    report(people, series)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except SeedError as e:
        print(f"初期データを入れられませんでした：{e}", file=sys.stderr)
        sys.exit(1)
