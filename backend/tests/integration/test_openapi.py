import json
from pathlib import Path

from app.main import app

OPENAPI_FILE = Path(__file__).resolve().parents[2] / "openapi.json"


def test_openapi_json_is_up_to_date() -> None:
    """backend/openapi.json が、いまの API と同じであることを確かめる（約束の書き出し忘れを防ぐ）"""
    saved = json.loads(OPENAPI_FILE.read_text(encoding="utf-8"))

    assert saved == app.openapi(), (
        "backend/openapi.json が古くなっています。"
        "cd backend && uv run python scripts/export_openapi.py で書き出し、"
        "cd frontend && npm run gen:api で画面側も作り直してから、一緒にコミットしてください"
    )
