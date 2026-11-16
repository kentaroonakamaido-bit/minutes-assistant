"""API の入出力の形（Pydantic v2）。1つの機能に1つのファイルで、最初から全部ある。

共通：error.py（ErrorResponse。だれも直さない）、user.py（UserMe はスターター。GET /users の形は機能 B が足す）、
health.py（スターター）。機能ごと：auth.py（A）、series.py と meeting.py（B）、review.py（C）、task.py（D）。
ここに書いた型から、FastAPI が OpenAPI（backend/openapi.json）を作る。
"""
