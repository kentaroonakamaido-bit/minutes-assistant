"""タスクのサービス（TaskService）。持ち主：機能 D。

- TaskService(db).list(user, filters)：自分が参加する会議シリーズのタスクの一覧（絞り込み、持ち越し、ページ分け）
- TaskService(db).set_status(...)：完了と未完了の切り替え（PATCH /tasks/{task_id}）
- get_visible(task_id, user)：無いタスクも、見えないタスクも、同じ 404 TASK_NOT_FOUND
DB の読み書きは repositories/task_repository.py に書く。タスクの行を作るのは、確定（機能 C の MeetingService.confirm）。
"""
