import Button from '@mui/material/Button'
import Typography from '@mui/material/Typography'
import { Link } from 'react-router-dom'

export default function NotFoundPage() {
  return (
    <>
      <Typography variant="h5" component="h1" gutterBottom>
        ページが見つかりません
      </Typography>
      <Button component={Link} to="/tasks" variant="contained">
        タスク一覧へ
      </Button>
    </>
  )
}
