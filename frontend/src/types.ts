// API がやりとりする JSON の形（backend/app/schemas.py と同じもの）

export type Member = {
  id: number
  name: string
  role: string
}

/** いまログインしている人。member が空なら、名簿のだれかに結びつける操作が要る */
export type Me = {
  member: Member | null
  email: string
  /** google：Google ログイン / dev：手元用のログイン */
  auth_mode: string
  /** member が空のときに選べる、まだだれにも結びついていない名簿の人 */
  candidates: Member[]
}

export type Task = {
  id: number
  meeting_id: number
  title: string
  assignee_id: number | null
  assignee_name: string | null
  /** AI が文字起こしから読み取った、そのままの呼び名（例：健太くん） */
  assignee_raw: string
  due_on: string | null
  /** AI が読み取った、そのままの期限の言い方（例：木曜までに） */
  due_raw: string
  evidence: string
  needs_review: boolean
  review_note: string
  confirmed: boolean
  done: boolean
  edited_by_human: boolean
  meeting_title: string | null
  meeting_held_on: string | null
  /** 担当者の候補が複数あるときの選択肢（例：佐藤 健太 / 佐藤 めぐみ） */
  candidates: Member[]
}

export type Decision = {
  id: number
  content: string
  evidence: string
}

export type MeetingSummary = {
  id: number
  title: string
  held_on: string
  status: 'draft' | 'confirmed'
  extractor: string
  task_count: number
  needs_review_count: number
  open_task_count: number
}

export type MeetingDetail = MeetingSummary & {
  summary: string
  transcript: string
  members: Member[]
  tasks: Task[]
  decisions: Decision[]
}

export type Sample = {
  name: string
  title: string
  held_on: string
  participants: string[]
  transcript: string | null
}

export type Stats = {
  total_tasks: number
  open_tasks: number
  overdue_tasks: number
  due_this_week: number
  human_edit_rate: number
  confirmed_meetings: number
  draft_meetings: number
}
