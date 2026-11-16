import Box from '@mui/material/Box'
import Paper from '@mui/material/Paper'
import Typography from '@mui/material/Typography'

// ログインの画面（/login）。機能 A（ログインと見える範囲）の担当が、Section 15.1 で作る。
// メールとパスワードで POST /api/v1/auth/login。成功すると Cookie に JWT が入り、/tasks へ移る
export default function LoginPage() {
  return (
    <Box
      sx={{
        minHeight: '100vh',
        display: 'grid',
        placeItems: 'center',
        bgcolor: 'background.default',
      }}
    >
      <Paper variant="outlined" sx={{ p: 4, width: 360 }}>
        <Typography variant="h5" component="h1" gutterBottom>
          ログイン
        </Typography>
        <Typography color="text.secondary">ここにログインの画面が入ります</Typography>
      </Paper>
    </Box>
  )
}
