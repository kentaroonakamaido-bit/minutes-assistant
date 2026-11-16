"""API の約束（OpenAPI）を backend/openapi.json に書き出す。

    cd backend && uv run python scripts/export_openapi.py
    cd frontend && npm run gen:api      # 画面側の型と呼び出し関数を作り直す

FastAPI が Pydantic の型から作る OpenAPI を、そのまま保存する。openapi.json はコミットし、
約束の変更は、この差分としてプルリクエストでレビューする。
"""

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))  # scripts/ から app を import できるようにする

from app.main import app  # noqa: E402  上の1行のあとで import する

OUTPUT = BACKEND_DIR / "openapi.json"


def main() -> None:
    text = json.dumps(app.openapi(), ensure_ascii=False, indent=2) + "\n"
    OUTPUT.write_text(text, encoding="utf-8")
    print(
        f"{OUTPUT.relative_to(BACKEND_DIR.parent)} を書き出しました（パス {len(app.openapi()['paths'])} 本）"
    )


if __name__ == "__main__":
    main()
