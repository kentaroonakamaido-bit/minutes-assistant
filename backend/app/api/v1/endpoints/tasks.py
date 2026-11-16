"""タスクの API。持ち主：機能 D（タスク一覧と持ち越し）。

- GET /tasks（自分が参加する会議シリーズのタスクの一覧。絞り込みとページ分け）
- PATCH /tasks/{task_id}（完了と未完了の切り替え）

このファイルの router は、router.py にもうつないである（router.py は、だれも直さない）。
入出力の型は schemas/task.py に書く。
"""

from fastapi import APIRouter

router = APIRouter(prefix="/tasks", tags=["tasks"])
