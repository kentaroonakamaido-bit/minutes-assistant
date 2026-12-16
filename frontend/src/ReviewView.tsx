import { useState } from 'react'

import { ApiError, api } from './api'
import { formatDate } from './format'
import type { MeetingDetail, Member, Task } from './types'

type Props = {
  viewerId: number
  meeting: MeetingDetail
  members: Member[]
  onChanged: (meeting: MeetingDetail) => void
  onBack: () => void
}

/**
 * AI が取り出したものを、人が確かめて直す画面（RFP の M-3）。
 * 「要確認」が1件でも残っていると確定できません。
 */
export default function ReviewView({ viewerId, meeting, members, onChanged, onBack }: Props) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const remaining = meeting.tasks.filter((t) => t.needs_review).length
  const confirmed = meeting.status === 'confirmed'
  // 参加者だけを担当者の選択肢にする（会議に出ていない人を選べないようにする）
  const selectable = members.filter((m) => meeting.members.some((p) => p.id === m.id))

  async function reload() {
    onChanged(await api.meeting(viewerId, meeting.id))
  }

  async function patchTask(id: number, payload: Parameters<typeof api.updateTask>[2]) {
    setError('')
    try {
      await api.updateTask(viewerId, id, payload)
      await reload()
    } catch (e) {
      setError(e instanceof ApiError ? e.message : '直せませんでした')
    }
  }

  async function removeTask(id: number) {
    setError('')
    try {
      await api.deleteTask(viewerId, id)
      await reload()
    } catch (e) {
      setError(e instanceof ApiError ? e.message : '消せませんでした')
    }
  }

  async function confirm() {
    setError('')
    setBusy(true)
    try {
      onChanged(await api.confirmMeeting(viewerId, meeting.id))
    } catch (e) {
      setError(e instanceof ApiError ? e.message : '確定できませんでした')
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <button className="link" onClick={onBack}>
        ← 会議の一覧にもどる
      </button>

      <div className="card">
        <div className="meeting-row">
          <h2 style={{ margin: 0 }}>{meeting.title}</h2>
          <span className="badge">{formatDate(meeting.held_on)}</span>
          {confirmed ? (
            <span className="badge ok">確定済み</span>
          ) : (
            <span className="badge warn">確認待ち</span>
          )}
          <span className="badge">
            取り出し方：{meeting.extractor === 'claude' ? 'Claude' : 'ルール（AI なし）'}
          </span>
        </div>
        <p className="muted" style={{ marginTop: 8 }}>
          参加者：{meeting.members.map((m) => m.name).join('、')}
        </p>
        {meeting.summary && <p style={{ whiteSpace: 'pre-wrap' }}>{meeting.summary}</p>}
      </div>

      {error && <div className="notice error">{error}</div>}

      <div className="card">
        <h2>
          やること（{meeting.tasks.length}件
          {remaining > 0 && ` / 要確認 ${remaining}件`}）
        </h2>
        {!confirmed && (
          <p className="muted">
            AI が読み取った担当者と期限は、名簿とこの会議の日付で解決し直しています。
            決められなかったものに「要確認」が付いています。全部なおすと確定できます。
          </p>
        )}

        {meeting.tasks.length === 0 && <p className="muted">やることは見つかりませんでした。</p>}

        {meeting.tasks.map((task) => (
          <ReviewTask
            key={task.id}
            task={task}
            members={selectable}
            readOnly={confirmed}
            onPatch={(payload) => patchTask(task.id, payload)}
            onRemove={() => removeTask(task.id)}
          />
        ))}

        {!confirmed && (
          <div style={{ marginTop: 16, display: 'flex', alignItems: 'center', gap: 12 }}>
            <button className="primary" onClick={confirm} disabled={busy || remaining > 0}>
              確定してタスクにする
            </button>
            {remaining > 0 && (
              <span className="muted">要確認が {remaining} 件あるので、まだ確定できません</span>
            )}
          </div>
        )}
      </div>

      {meeting.decisions.length > 0 && (
        <div className="card">
          <h2>決まったこと（{meeting.decisions.length}件）</h2>
          <ul className="list">
            {meeting.decisions.map((d) => (
              <li key={d.id}>
                <div>{d.content}</div>
                {d.evidence && <p className="evidence">{d.evidence}</p>}
              </li>
            ))}
          </ul>
        </div>
      )}

      <details className="card">
        <summary className="muted">文字起こしの全文を見る</summary>
        <div className="transcript-box" style={{ marginTop: 10 }}>
          {meeting.transcript}
        </div>
      </details>
    </>
  )
}

type TaskProps = {
  task: Task
  members: Member[]
  readOnly: boolean
  onPatch: (payload: Parameters<typeof api.updateTask>[2]) => void
  onRemove: () => void
}

/** やること1件。要確認のものは色を変えて、理由と根拠を出す */
function ReviewTask({ task, members, readOnly, onPatch, onRemove }: TaskProps) {
  return (
    <div className={`task${task.needs_review ? ' needs-review' : ''}`}>
      <div className="task-head">
        <div className="task-title">{task.title}</div>
        {task.needs_review && <span className="badge warn">要確認</span>}
        {task.edited_by_human && <span className="badge">人が直した</span>}
        {!readOnly && (
          <button className="link danger" onClick={onRemove} title="このやることを消す">
            消す
          </button>
        )}
      </div>

      {task.needs_review && task.review_note && (
        <div className="task-note">{task.review_note}</div>
      )}

      {task.candidates.length > 0 && !readOnly && (
        <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap', marginBottom: 4 }}>
          {task.candidates.map((c) => (
            <button key={c.id} onClick={() => onPatch({ assignee_id: c.id })}>
              {c.name}（{c.role}）にする
            </button>
          ))}
        </div>
      )}

      <div className="task-fields">
        <div>
          <label>担当者</label>
          {readOnly ? (
            <div>{task.assignee_name ?? '（決まっていません）'}</div>
          ) : (
            <select
              value={task.assignee_id ?? ''}
              onChange={(e) =>
                onPatch(
                  e.target.value
                    ? { assignee_id: Number(e.target.value) }
                    : { clear_assignee: true },
                )
              }
            >
              <option value="">（決まっていません）</option>
              {members.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name}
                </option>
              ))}
            </select>
          )}
          {task.assignee_raw && <div className="raw">会議での言い方：{task.assignee_raw}</div>}
        </div>

        <div>
          <label>期限</label>
          {readOnly ? (
            <div>{formatDate(task.due_on)}</div>
          ) : (
            <input
              type="date"
              value={task.due_on ?? ''}
              onChange={(e) =>
                onPatch(e.target.value ? { due_on: e.target.value } : { clear_due: true })
              }
            />
          )}
          {task.due_raw && <div className="raw">会議での言い方：{task.due_raw}</div>}
        </div>
      </div>

      {task.evidence && <p className="evidence">{task.evidence}</p>}
    </div>
  )
}
