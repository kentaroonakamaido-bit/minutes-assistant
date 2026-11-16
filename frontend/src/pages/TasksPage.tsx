import Typography from '@mui/material/Typography'

// タスク一覧の画面（/tasks。ログインした直後に開く）。機能 D（タスク一覧と持ち越し）の担当が、Section 15.1 で作る。
// 担当者別・期限別の一覧、完了の切り替え、「持ち越しのみ表示」（GET /api/v1/tasks、PATCH /api/v1/tasks/{task_id}）
export default function TasksPage() {
  return (
    <>
      <Typography variant="h5" component="h1" gutterBottom>
        タスク一覧
      </Typography>
      <Typography color="text.secondary">ここにタスクの一覧が入ります</Typography>
    </>
  )
}
