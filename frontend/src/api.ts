// API を呼ぶところ。
// ログインの印は httpOnly の Cookie に入っていて、同じサイト宛ての fetch には自動で付きます。
// JavaScript から合言葉を読むことはできません（盗まれないようにするため）。

import type { Me, MeetingDetail, MeetingSummary, Member, Sample, Stats, Task } from './types'

/** API が返したエラー。status で「ログインしていない（401）」などを見分ける */
export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers)
  headers.set('Content-Type', 'application/json')

  const res = await fetch(`/api${path}`, { ...init, headers })
  if (res.status === 204) return undefined as T
  const text = await res.text()
  const body = text ? JSON.parse(text) : null
  if (!res.ok) {
    const detail = body?.detail ? String(body.detail) : `エラーが起きました（${res.status}）`
    throw new ApiError(detail, res.status)
  }
  return body as T
}

export const api = {
  // ---- ログイン ----
  authConfig: () => request<{ google_login_enabled: boolean }>('/auth/config'),
  me: () => request<Me>('/auth/me'),
  devMembers: () => request<Member[]>('/auth/dev-members'),
  devLogin: (memberId: number) =>
    request<Me>('/auth/dev-login', {
      method: 'POST',
      body: JSON.stringify({ member_id: memberId }),
    }),
  bind: (memberId: number) =>
    request<Me>('/auth/bind', { method: 'POST', body: JSON.stringify({ member_id: memberId }) }),
  logout: () => request<void>('/auth/logout', { method: 'POST' }),

  // ---- 中身 ----
  members: () => request<Member[]>('/members'),

  samples: () => request<Sample[]>('/samples'),
  sample: (name: string) => request<Sample>(`/samples/${encodeURIComponent(name)}`),

  meetings: () => request<MeetingSummary[]>('/meetings'),
  meeting: (id: number) => request<MeetingDetail>(`/meetings/${id}`),

  createMeeting: (payload: {
    title: string
    held_on: string
    transcript: string
    member_ids: number[]
  }) => request<MeetingDetail>('/meetings', { method: 'POST', body: JSON.stringify(payload) }),

  confirmMeeting: (id: number) =>
    request<MeetingDetail>(`/meetings/${id}/confirm`, { method: 'POST' }),

  deleteMeeting: (id: number) => request<void>(`/meetings/${id}`, { method: 'DELETE' }),

  tasks: (params: { onlyMine?: boolean; done?: boolean } = {}) => {
    const query = new URLSearchParams()
    if (params.onlyMine) query.set('only_mine', 'true')
    if (params.done !== undefined) query.set('done', String(params.done))
    const suffix = query.toString() ? `?${query}` : ''
    return request<Task[]>(`/tasks${suffix}`)
  },

  updateTask: (
    id: number,
    payload: {
      title?: string
      assignee_id?: number
      due_on?: string
      done?: boolean
      clear_assignee?: boolean
      clear_due?: boolean
    },
  ) => request<Task>(`/tasks/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),

  deleteTask: (id: number) => request<void>(`/tasks/${id}`, { method: 'DELETE' }),

  stats: () => request<Stats>('/stats'),
}
