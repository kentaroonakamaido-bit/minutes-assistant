"""タスクの入出力の型（Pydantic v2）。持ち主：機能 D。

GET /tasks の結果（items、total、page、per_page）と1件のタスク、PATCH /tasks/{task_id} で送るもの
（status：open か done）など。
"""
