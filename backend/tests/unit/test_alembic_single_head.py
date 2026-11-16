"""マイグレーションの流れが1本（head が1つ）かを確かめる。DB は使わない。

ちがうブランチで作ったマイグレーションが2つとも main に入ると、ファイルはぶつからないのに
head が2つになり、uv run alembic upgrade head が止まる。CI（main と「Update branch」）で、ここが知らせる。
"""

from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

BACKEND_DIR = Path(__file__).resolve().parents[2]


def test_migrations_have_a_single_head() -> None:
    heads = ScriptDirectory.from_config(Config(BACKEND_DIR / "alembic.ini")).get_heads()

    assert len(heads) == 1, (
        f"マイグレーションの head が {len(heads)} つあります（{'、'.join(heads)}）。"
        'main を取り込んだブランチで cd backend && uv run alembic merge heads -m "merge heads" → '
        "uv run alembic upgrade head → できたファイルをコミットしてください（docs/team.md）"
    )
