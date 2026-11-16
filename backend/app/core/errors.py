"""API のエラー。endpoints や services で raise すると、app/main.py の例外ハンドラが
{"error": {"code": "...", "message": "..."}} の形の JSON にして返す（Section 6.2）。

    raise AppError(404, "MEETING_NOT_FOUND", "会議が見つかりません")

message は、画面にそのまま出せる日本語にする。code は次のものを使う（CLAUDE.md の「エラーの code」）：
  401 NOT_AUTHENTICATED
  404 SERIES_NOT_FOUND、MEETING_NOT_FOUND、ITEM_NOT_FOUND、TASK_NOT_FOUND（見えないものも、無いものと同じ code）
  409 MEETING_EXISTS、MEETING_CONFIRMED、ASSIGNEE_REQUIRED
  422 VALIDATION_ERROR、501 NOT_IMPLEMENTED、503 LLM_UNAVAILABLE、500 INTERNAL_ERROR
"""


class AppError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
