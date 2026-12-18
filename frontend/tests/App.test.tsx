import { cleanup, render, screen, waitFor } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'

import App from '../src/App'

const MEMBERS = [
  { id: 1, name: '田中 大輔', role: 'PM' },
  { id: 2, name: '佐藤 健太', role: 'エンジニア' },
]

const MEETINGS = [
  {
    id: 10,
    title: 'プロダクト定例',
    held_on: '2026-11-17',
    status: 'draft',
    extractor: 'claude',
    task_count: 5,
    needs_review_count: 2,
    open_task_count: 0,
  },
]

const STATS = {
  total_tasks: 5,
  open_tasks: 3,
  overdue_tasks: 1,
  due_this_week: 2,
  human_edit_rate: 20,
  confirmed_meetings: 0,
  draft_meetings: 1,
}

/** URL ごとに、決まった答えを返す fetch を入れる。本物の API は呼ばない */
function stubFetch(routes: Record<string, { status?: number; body: unknown }>) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string) => {
      const path = String(url).split('?')[0]
      const found = routes[path]
      if (!found) return new Response(JSON.stringify({ detail: '見つかりません' }), { status: 404 })
      return new Response(JSON.stringify(found.body), { status: found.status ?? 200 })
    }),
  )
}

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('ログインしていないと、ログインの画面が出る', async () => {
  stubFetch({
    '/api/auth/me': { status: 401, body: { detail: 'ログインしてください' } },
    '/api/auth/config': { body: { google_login_enabled: true } },
  })

  render(<App />)

  expect(await screen.findByRole('link', { name: 'Google でログイン' })).toBeTruthy()
  // 中身は出ない
  expect(screen.queryByText('プロダクト定例')).toBeNull()
})

test('Google が未設定なら、手元用のログインが出る', async () => {
  stubFetch({
    '/api/auth/me': { status: 401, body: { detail: 'ログインしてください' } },
    '/api/auth/config': { body: { google_login_enabled: false } },
    '/api/auth/dev-members': { body: MEMBERS },
  })

  render(<App />)

  expect(await screen.findByLabelText('だれとしてログインしますか')).toBeTruthy()
  expect(screen.queryByRole('link', { name: 'Google でログイン' })).toBeNull()
})

test('初めてのアドレスなら、名簿と結びつける画面が出る', async () => {
  stubFetch({
    '/api/auth/me': {
      body: { member: null, email: 'new@example.com', auth_mode: 'google', candidates: MEMBERS },
    },
  })

  render(<App />)

  expect(await screen.findByText('new@example.com')).toBeTruthy()
  expect(screen.getByLabelText('名簿のあなた')).toBeTruthy()
})

test('ログインしていると、会議の一覧と数字が出る', async () => {
  stubFetch({
    '/api/auth/me': {
      body: { member: MEMBERS[0], email: 'tanaka@example.com', auth_mode: 'google', candidates: [] },
    },
    '/api/meetings': { body: MEETINGS },
    '/api/stats': { body: STATS },
    '/api/members': { body: MEMBERS },
  })

  render(<App />)

  expect(await screen.findByText('プロダクト定例')).toBeTruthy()
  expect(screen.getByText('確認待ち 2件')).toBeTruthy()
  await waitFor(() => expect(screen.getByText('20%')).toBeTruthy())
  expect(screen.getByText('AI の結果を人が直した割合')).toBeTruthy()
  // ログインしている人の名前と、ログアウトが出る（「だれとして見るか」は無くなった）
  expect(screen.getByText('田中 大輔')).toBeTruthy()
  expect(screen.getByRole('button', { name: 'ログアウト' })).toBeTruthy()
  expect(screen.queryByLabelText('だれとして見るか')).toBeNull()
})
