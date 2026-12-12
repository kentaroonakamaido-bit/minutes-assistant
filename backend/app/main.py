"""アプリの入口。API（/api/...）と、ビルドした画面の両方を返す。

手元：uv run uvicorn app.main:app --reload（http://localhost:8000/docs で API の一覧が見える）
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

app = FastAPI(title="会議フォローアップシステム")


@app.get("/api/health")
def health() -> dict[str, str]:
    """動いているかを確かめるための API"""
    return {"status": "ok"}


# ---- API は、ここより上に足す（下の「画面を返す」より先に書かないと、画面のほうが返ってしまう） ----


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
