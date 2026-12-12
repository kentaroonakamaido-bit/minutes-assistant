import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'

import App from '../src/App'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('API につながると、題と「API につながりました」が出る', async () => {
  // 本物の API は呼ばない。fetch を、決まった答えを返すものに差し替える
  vi.stubGlobal(
    'fetch',
    vi.fn(async () => new Response(JSON.stringify({ status: 'ok' }))),
  )

  render(<App />)

  expect(screen.getByRole('heading', { name: '会議フォローアップシステム' })).toBeTruthy()
  expect(await screen.findByText('API につながりました')).toBeTruthy()
  expect(fetch).toHaveBeenCalledWith('/api/health')
})
