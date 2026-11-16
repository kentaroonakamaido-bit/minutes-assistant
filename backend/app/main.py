"""API の入口。uv run uvicorn app.main:app --reload で動かす（http://localhost:8000/docs）。"""

import logging
from collections.abc import AsyncIterator, Mapping
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1.router import api_router
from app.api.v1.schemas.error import ErrorBody, ErrorResponse, FieldError
from app.core.config import settings
from app.core.db import engine
from app.core.errors import AppError

logger = logging.getLogger(__name__)


# ---- 例外ハンドラ：どのエラーも {"error": {"code", "message"}} の形で返す（Section 6.2） ----

# FastAPI や Starlette が出すエラー（存在しない URL など）の code と message
HTTP_ERRORS = {
    400: ("BAD_REQUEST", "リクエストの形が正しくありません"),
    401: ("NOT_AUTHENTICATED", "ログインしてください"),
    403: ("FORBIDDEN", "この操作はできません"),
    404: ("NOT_FOUND", "見つかりません"),
    405: ("METHOD_NOT_ALLOWED", "この方法では使えません"),
}

# 入力の形が違うとき（422）の、よく出る種類の日本語。{…} には Pydantic が渡す値が入る
# （ここにない種類は、Pydantic の英語のまま返す）
FIELD_MESSAGES = {
    "missing": "必須です",
    "string_too_short": "短すぎます（{min_length}文字以上）",
    "string_too_long": "長すぎます（{max_length}文字まで）",
    "too_short": "少なすぎます（{min_length}個以上）",
    "too_long": "多すぎます（{max_length}個まで）",
    "string_type": "文字で入れてください",
    "int_parsing": "整数で入れてください",
    "int_type": "整数で入れてください",
    "float_parsing": "数で入れてください",
    "bool_parsing": "true か false で入れてください",
    "date_parsing": "日付（例 2026-10-06）で入れてください",
    "date_from_datetime_parsing": "日付（例 2026-10-06）で入れてください",
    "literal_error": "決まった値のどれかにしてください（{expected}）",
    "enum": "決まった値のどれかにしてください（{expected}）",
    "less_than_equal": "{le} 以下にしてください",
    "greater_than_equal": "{ge} 以上にしてください",
    "less_than": "{lt} より小さくしてください",
    "greater_than": "{gt} より大きくしてください",
    "json_invalid": "JSON の形が正しくありません",
}


def field_message(err: Mapping[str, Any]) -> str:
    """Pydantic のエラー1つを、画面に出せる日本語にする"""
    template = FIELD_MESSAGES.get(err["type"])
    if template is None:
        return str(err["msg"])
    # 'open' or 'done' → 'open'、'done'
    ctx = {
        k: str(v).replace(", ", "、").replace(" or ", "、") for k, v in err.get("ctx", {}).items()
    }
    try:
        return template.format(**ctx)
    except KeyError:
        return str(err["msg"])


def error_json(
    status_code: int, code: str, message: str, fields: list[FieldError] | None = None
) -> JSONResponse:
    body = ErrorResponse(error=ErrorBody(code=code, message=message, fields=fields))
    return JSONResponse(status_code=status_code, content=body.model_dump(exclude_none=True))


async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
    return error_json(exc.status_code, exc.code, exc.message)


async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    fields = []
    for err in exc.errors():
        # ("body", "transcript") → "transcript"、("query", "page") → "page"
        loc = [str(p) for p in err["loc"]]
        if len(loc) > 1 and loc[0] in {"body", "query", "path", "header", "cookie"}:
            loc = loc[1:]
        fields.append(FieldError(field=".".join(loc), message=field_message(err)))
    return error_json(422, "VALIDATION_ERROR", "入力の形が正しくありません", fields)


async def handle_http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
    code, message = HTTP_ERRORS.get(exc.status_code, (f"HTTP_{exc.status_code}", "エラー"))
    return error_json(exc.status_code, code, message)


async def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
    # 想定していないエラー（DB の接続が切れたときなど）。原因はログ（手元はターミナル、本番は CloudWatch）で見る
    logger.exception("想定していないエラー", exc_info=exc)
    return error_json(500, "INTERNAL_ERROR", "サーバでエラーが起きました")


def add_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(StarletteHTTPException, handle_http_error)
    app.add_exception_handler(Exception, handle_unexpected_error)


# ---- アプリ ----


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await engine.dispose()  # 止めるときに、DB の接続を閉じる


def operation_id(route: APIRoute) -> str:
    # OpenAPI の operationId を関数の名前にする（get_me → 画面側の useGetMe）
    return route.name


app = FastAPI(
    title="議事録タスク抽出アシスタント API",
    version="0.1.0",
    lifespan=lifespan,
    generate_unique_id_function=operation_id,
)

add_exception_handlers(app)

if settings.cors_origins:
    # 手元だけ。画面の開発サーバ（http://localhost:5173）から、Cookie を付けて呼べるようにする
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

app.include_router(api_router, prefix="/api/v1")
