// URL と画面のつながり（src/routes.tsx）を確かめるテスト。確かめるのは、見出しと URL だけ。
// API の答えは msw で URL ごとに決める（決めていない /api/v1/... は 404 を返す）。
//
// 【スターターの仮のテスト】各機能の持ち主は、自分の画面を作るときに、印（機能 A〜D）を付けた確かめを
// 自分のテスト（例 tests/TasksPage.test.tsx）に置き換えてよい（docs/team.md、tdd のスキル）。
// 例えば、機能 A が「ログインしていなければ /login へ移す」を入れるときは、ここに A の確かめを足してよい。
import { render, screen } from '@testing-library/react'
import { http, HttpResponse } from 'msw'
import { setupServer } from 'msw/node'
import { createMemoryRouter, RouterProvider } from 'react-router-dom'
import { afterAll, afterEach, beforeAll, describe, expect, it } from 'vitest'

import { AppProviders } from '@/AppProviders'
import { createQueryClient } from '@/lib/queryClient'
import { routes } from '@/routes'

const tanaka = { id: 1, name: '田中 大輔', email: 'tanaka@example.com', role: 'PM' }

const server = setupServer(
  http.get('*/api/v1/users/me', () => HttpResponse.json(tanaka)),
  // 決めていない API は 404（機能を足して画面が新しい API を呼んでも、このテストは止まらない）
  http.all('*/api/v1/*', () =>
    HttpResponse.json({ error: { code: 'NOT_FOUND', message: '見つかりません' } }, { status: 404 }),
  ),
)
beforeAll(() => server.listen({ onUnhandledFrame: 'error' })) // msw v3 の名前（v2 の onUnhandledRequest）
afterEach(() => server.resetHandlers())
afterAll(() => server.close())

// URL を決めて、画面を描く
function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(
    <AppProviders client={createQueryClient()}>
      <RouterProvider router={router} />
    </AppProviders>,
  )
}

describe('画面の行き先', () => {
  it('/ を開くと、タスク一覧（/tasks）に移る', async () => {
    renderAt('/')

    // 機能 D：画面を作ったら、自分のテストに置き換えてよい
    expect(await screen.findByRole('heading', { level: 1, name: 'タスク一覧' })).toBeInTheDocument()
  })

  it('/login は、ログインの画面', async () => {
    renderAt('/login')

    // 機能 A：画面を作ったら、自分のテストに置き換えてよい
    expect(await screen.findByRole('heading', { level: 1, name: 'ログイン' })).toBeInTheDocument()
  })

  it('/meetings/new は、議事録の取り込みの画面', async () => {
    renderAt('/meetings/new')

    // 機能 B：画面を作ったら、自分のテストに置き換えてよい
    expect(
      await screen.findByRole('heading', { level: 1, name: '議事録の取り込み' }),
    ).toBeInTheDocument()
  })

  it('/meetings/42 は、確認と修正の画面で、URL の会議の番号を受け取る', async () => {
    renderAt('/meetings/42')

    // 機能 C：画面を作ったら、自分のテストに置き換えてよい
    expect(await screen.findByRole('heading', { level: 1, name: /会議 42/ })).toBeInTheDocument()
  })

  it('知らない URL は、見つからない画面', async () => {
    renderAt('/nothing')

    expect(
      await screen.findByRole('heading', { level: 1, name: 'ページが見つかりません' }),
    ).toBeInTheDocument()
  })
})
