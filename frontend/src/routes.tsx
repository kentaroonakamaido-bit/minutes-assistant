import { Navigate, type RouteObject } from 'react-router-dom'

import { AppLayout } from '@/components/AppLayout'
import ImportPage from '@/pages/ImportPage'
import LoginPage from '@/pages/LoginPage'
import NotFoundPage from '@/pages/NotFoundPage'
import ReviewPage from '@/pages/ReviewPage'
import TasksPage from '@/pages/TasksPage'

// 画面の一覧（URL と画面のファイルの対応）。画面は1人1ファイルを受け持つので、ここは増やすときだけ直す
export const routes: RouteObject[] = [
  { path: '/login', element: <LoginPage /> }, // 機能 A
  {
    path: '/',
    element: <AppLayout />,
    children: [
      { index: true, element: <Navigate to="/tasks" replace /> }, // ログインした直後の画面
      { path: 'meetings/new', element: <ImportPage /> }, // 機能 B
      { path: 'meetings/:meetingId', element: <ReviewPage /> }, // 機能 C
      { path: 'tasks', element: <TasksPage /> }, // 機能 D
      { path: '*', element: <NotFoundPage /> },
    ],
  },
]
