"""エラーの形（{"error": {"code", "message", "fields"}}）。共通のファイル。最初からある。だれも直さない。

この形にするのは app/main.py の例外ハンドラ。エラーを返すときは AppError（app/core/errors.py）を投げる。
"""

from pydantic import BaseModel


class FieldError(BaseModel):
    field: str
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    fields: list[FieldError] | None = None  # 入力の形が違うとき（422）だけ


class ErrorResponse(BaseModel):
    """どの API も、失敗したときはこの形で返す"""

    error: ErrorBody
