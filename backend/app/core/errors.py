"""API のエラー。endpoints や services で raise すると、app/main.py の例外ハンドラが
{"error": {"code": "...", "message": "..."}} の形の JSON にして返す（Section 6.2）。

    raise AppError(404, "MEETING_NOT_FOUND", "会議が見つかりません")

code は英大文字（例 MEETING_NOT_FOUND、SERIES_NOT_FOUND、MEETING_EXISTS、MEETING_CONFIRMED、
LLM_UNAVAILABLE、NOT_IMPLEMENTED）。message は、画面にそのまま出せる日本語にする。
"""


class AppError(Exception):
    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
