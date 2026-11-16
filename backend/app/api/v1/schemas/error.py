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
