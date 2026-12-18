"""アプリの入口。API（/api/...）と、ビルドした画面の両方を返す。

手元：uv run uvicorn app.main:app --reload（http://localhost:8000/docs で API の一覧が見える）
"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from app.api import router as api_router
from app.auth import router as auth_router
from app.db import SessionLocal
from app.seed import seed_members

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """起動したときに、名簿（samples/チーム名簿.csv）を DB に入れる"""
    try:
        with SessionLocal() as db:
            added = seed_members(db)
        if added:
            logger.info("名簿を %s 人ぶん入れました", added)
    except Exception:  # DB がまだ無くても、アプリ自体は起動できるようにする
        logger.warning("名簿を入れられませんでした（DB につながっているか確かめてください）")
    yield


app = FastAPI(title="会議フォローアップシステム", lifespan=lifespan)


@app.get("/api/health")
def health() -> dict[str, str]:
    """動いているかを確かめるための API"""
    return {"status": "ok"}


# ---- API は、ここより上に足す（下の「画面を返す」より先に書かないと、画面のほうが返ってしまう） ----
app.include_router(auth_router)
app.include_router(api_router)


# ---- 画面を返す ----
# 画面をビルドした結果（frontend/dist の中身）を置くフォルダ。公開用の Dockerfile が backend/static に入れる。
# 手元では、このフォルダは無い（画面は npm run dev の http://localhost:5173 で見る）
STATIC_DIR = Path(__file__).resolve().parent.parent / "static"


@app.get("/{path:path}", include_in_schema=False)
def frontend(path: str) -> FileResponse:
    # /api/... で、上のどの API にも当たらなかったものは 404
    if path == "api" or path.startswith("api/") or not STATIC_DIR.is_dir():
        raise HTTPException(status_code=404)
    # ファイルがあれば、それを返す（JavaScript、CSS、画像）。static の外のファイルは返さない
    file = (STATIC_DIR / path).resolve()
    if file.is_relative_to(STATIC_DIR) and file.is_file():
        return FileResponse(file)
    # それ以外のパスは index.html を返す（どの画面を出すかは、React の側で決める）
    return FileResponse(STATIC_DIR / "index.html")
