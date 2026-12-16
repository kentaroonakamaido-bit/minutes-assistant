import { cleanup, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'

import App from '../src/App'

// 本物の API は呼ばない。URL ごとに、決まった答えを返すものに差し替える
const RESPONSES: Record<string, unknown> = {
  '/api/members': [
    { id: 1, name: '田中 大輔', role: 'PM' },
    { id: 2, name: '佐藤 健太', role: 'エンジニア' },
  ],
  '/api/meetings': [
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
  ],
  '/api/stats': {
    total_tasks: 5,
    open_tasks: 3,
    overdue_tasks: 1,
    due_this_week: 2,
    human_edit_rate: 20,
    confirmed_meetings: 0,
    draft_meetings: 1,
  },
}

beforeEach(() => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url: string) => {
      const path = String(url).split('?')[0]
      const body = RESPONSES[path]
      if (body === undefined) return new Response('null', { status: 404 })
      return new Response(JSON.stringify(body))
    }),
  )
  localStorage.clear()
})

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('題と、会議の一覧が出る', async () => {
  render(<App />)

  expect(screen.getByRole('heading', { name: /会議フォローアップシステム/ })).toBeTruthy()
  expect(await screen.findByText('プロダクト定例')).toBeTruthy()
})

test('確認待ちの会議には、要確認の件数が出る', async () => {
  render(<App />)

  expect(await screen.findByText('確認待ち 2件')).toBeTruthy()
})

test('うまくいっているかの数字が出る', async () => {
  render(<App />)

  await waitFor(() => expect(screen.getByText('期限ぎれ')).toBeTruthy())
  expect(screen.getByText('AI の結果を人が直した割合')).toBeTruthy()
  expect(screen.getByText('20%')).toBeTruthy()
})

test('だれとして見るかを選べる', async () => {
  render(<App />)

  const select = (await screen.findByLabelText('だれとして見るか')) as HTMLSelectElement
  expect(select.value).toBe('1')
  expect(screen.getByRole('option', { name: '佐藤 健太（エンジニア）' })).toBeTruthy()
})
