import AppBar from '@mui/material/AppBar'
import Box from '@mui/material/Box'
import Button from '@mui/material/Button'
import Container from '@mui/material/Container'
import Toolbar from '@mui/material/Toolbar'
import Typography from '@mui/material/Typography'
import { NavLink, Outlet } from 'react-router-dom'

import { useGetMe } from '@/services/api/generated'

// ログインのあとの画面に共通の枠：上のバー（アプリの名前、画面の切り替え、ログインしている人）と、中身（Outlet）
export function AppLayout() {
  return (
    <Box sx={{ minHeight: '100vh', bgcolor: 'background.default' }}>
      <AppBar
        position="static"
        color="inherit"
        elevation={0}
        sx={{ borderBottom: 1, borderColor: 'divider' }}
      >
        <Toolbar sx={{ gap: 1 }}>
          <Typography variant="h6" component="span" sx={{ fontWeight: 700, mr: 2 }}>
            議事録タスク抽出アシスタント
          </Typography>
          <Button component={NavLink} to="/meetings/new" sx={navSx}>
            議事録の取り込み
          </Button>
          <Button component={NavLink} to="/tasks" sx={navSx}>
            タスク一覧
          </Button>
          <Box sx={{ flexGrow: 1 }} />
          <CurrentUser />
        </Toolbar>
      </AppBar>
      <Container maxWidth="lg" sx={{ py: 3 }}>
        <Outlet />
      </Container>
    </Box>
  )
}

// いま開いている画面のボタンを太字にする（NavLink が active を付ける）
const navSx = {
  '&.active': { fontWeight: 700, textDecoration: 'underline', textUnderlineOffset: 6 },
}

// ログインしている人の名前（GET /api/v1/users/me）。機能 A がマージされるまでは、いつも田中さん
function CurrentUser() {
  const me = useGetMe()

  if (me.isSuccess) return <Typography variant="body2">{me.data.name}</Typography>
  if (me.error?.status === 401)
    return (
      <Typography variant="body2" color="text.secondary" title={me.error.message}>
        ログインしていません
      </Typography>
    )
  if (me.isError)
    return (
      <Typography variant="body2" color="error">
        API につながりません
      </Typography>
    )
  return null
}
