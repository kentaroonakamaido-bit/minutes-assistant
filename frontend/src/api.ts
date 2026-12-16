// API を呼ぶところ。
// どの呼び出しにも X-Member-Id（いまだれとして見ているか）を付けます。
// Google ログインを入れたら、このヘッダーをやめて、Cookie に入った合言葉（JWT）に差し替えます。

import type { MeetingDetail, MeetingSummary, Member, Sample, Stats, Task } from './types'

/** API が返したエラーの中身（detail）を、そのまま画面に出すための入れもの */
export class ApiError extends Error {}

async function request<T>(path: string, memberId: number | null, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers)
  headers.set('Content-Type', 'application/json')
  if (memberId !== null) headers.set('X-Member-Id', String(memberId))

  const res = await fetch(`/api${path}`, { ...init, headers })
  if (res.status === 204) return undefined as T
  const text = await res.text()
  const body = text ? JSON.parse(text) : null
  if (!res.ok) {
    throw new ApiError(body?.detail ? String(body.detail) : `エラーが起きました（${res.status}）`)
  }
  return body as T
}

export const api = {
  members: () => request<Member[]>('/members', null),

  samples: () => request<Sample[]>('/samples', null),
  sample: (name: string) => request<Sample>(`/samples/${encodeURIComponent(name)}`, null),

  meetings: (memberId: number) => request<MeetingSummary[]>('/meetings', memberId),
  meeting: (memberId: number, id: number) => request<MeetingDetail>(`/meetings/${id}`, memberId),

  createMeeting: (
    memberId: number,
    payload: { title: string; held_on: string; transcript: string; member_ids: number[] },
  ) =>
    request<MeetingDetail>('/meetings', memberId, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  confirmMeeting: (memberId: number, id: number) =>
    request<MeetingDetail>(`/meetings/${id}/confirm`, memberId, { method: 'POST' }),

  deleteMeeting: (memberId: number, id: number) =>
    request<void>(`/meetings/${id}`, memberId, { method: 'DELETE' }),

  tasks: (memberId: number, params: { onlyMine?: boolean; done?: boolean } = {}) => {
    const query = new URLSearchParams()
    if (params.onlyMine) query.set('only_mine', 'true')
    if (params.done !== undefined) query.set('done', String(params.done))
    const suffix = query.toString() ? `?${query}` : ''
    return request<Task[]>(`/tasks${suffix}`, memberId)
  },

  updateTask: (
    memberId: number,
    id: number,
    payload: {
      title?: string
      assignee_id?: number
      due_on?: string
      done?: boolean
      clear_assignee?: boolean
      clear_due?: boolean
    },
  ) =>
    request<Task>(`/tasks/${id}`, memberId, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),

  deleteTask: (memberId: number, id: number) =>
    request<void>(`/tasks/${id}`, memberId, { method: 'DELETE' }),

  stats: (memberId: number) => request<Stats>('/stats', memberId),
}
