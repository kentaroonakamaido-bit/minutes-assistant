import { describe, expect, it, vi } from 'vitest'

import { ApiError, customFetch } from '@/shared/api/mutator'

describe('customFetch（API を呼ぶ共通の入口）', () => {
  it('Cookie を付けて送り、成功したら中身を返す', async () => {
    const fetchMock = vi.fn(
      async () => new Response(JSON.stringify({ status: 'ok' }), { status: 200 }),
    )
    vi.stubGlobal('fetch', fetchMock)

    const data = await customFetch<{ status: string }>('/api/v1/health', { method: 'GET' })

    expect(data).toEqual({ status: 'ok' })
    expect(fetchMock).toHaveBeenCalledWith(
      '/api/v1/health',
      expect.objectContaining({ credentials: 'include' }),
    )
  })

  it('失敗したら、API のエラーの形のまま ApiError を投げる', async () => {
    const body = { error: { code: 'MEETING_NOT_FOUND', message: '会議が見つかりません' } }
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => new Response(JSON.stringify(body), { status: 404 })),
    )

    const error = await customFetch('/api/v1/meetings/1').catch((e: unknown) => e)

    expect(error).toBeInstanceOf(ApiError)
    expect(error).toMatchObject({ status: 404, message: '会議が見つかりません', body })
  })
})
