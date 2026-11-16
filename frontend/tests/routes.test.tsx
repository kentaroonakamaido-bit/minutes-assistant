import { render, screen } from '@testing-library/react'
import { createMemoryRouter, RouterProvider } from 'react-router-dom'
import { describe, expect, it, vi } from 'vitest'

import { AppProviders } from '@/AppProviders'
import { createQueryClient } from '@/lib/queryClient'
import { routes } from '@/routes'

const tanaka = { id: 1, name: '田中 大輔', email: 'tanaka@example.com', role: 'PM' }

// URL を決めて、画面を描く。本物の API の代わりに、fetch を決まった答え（/users/me）に置き換える
function renderAt(path: string, me: () => Response = () => json(tanaka)) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => me()),
  )
  const router = createMemoryRouter(routes, { initialEntries: [path] })
  render(
    <AppProviders client={createQueryClient()}>
      <RouterProvider router={router} />
    </AppProviders>,
  )
}

function json(body: unknown, status = 200) {
  return new Response(JSON.stringify(body), { status })
}

describe('画面の行き先', () => {
  it('/ を開くと、タスク一覧の仮の画面に移る', async () => {
    renderAt('/')

    expect(await screen.findByRole('heading', { name: 'タスク一覧' })).toBeInTheDocument()
    expect(screen.getByText('ここにタスクの一覧が入ります')).toBeInTheDocument()
  })

  it('上のバーに、ログインしている人の名前が出る', async () => {
    renderAt('/tasks')

    expect(await screen.findByText('田中 大輔')).toBeInTheDocument()
  })

  it('ログインしていないときは、そう出る', async () => {
    const body = { error: { code: 'NOT_AUTHENTICATED', message: 'ログインしてください' } }
    renderAt('/tasks', () => json(body, 401))

    expect(await screen.findByText('ログインしていません')).toBeInTheDocument()
  })

  it('確認と修正の画面は、URL の会議の番号を受け取る', async () => {
    renderAt('/meetings/42')

    expect(
      await screen.findByRole('heading', { name: '抽出結果の確認と修正（会議 42）' }),
    ).toBeInTheDocument()
  })
})
