import { useEffect, useState } from 'react'

import { ApiError, api } from './api'
import { formatDate, isOverdue } from './format'
import type { Task } from './types'

type Props = {
  viewerId: number
  /** 完了・未完了を切り替えたときに、上の数字も作り直してもらう */
  onChanged: () => void
}

/** 確定したやることの一覧（RFP の M-3 の後半） */
export default function TasksView({ viewerId, onChanged }: Props) {
  const [tasks, setTasks] = useState<Task[]>([])
  const [onlyMine, setOnlyMine] = useState(false)
  const [hideDone, setHideDone] = useState(true)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  // この数を1つ増やすと、下の useEffect がもう一度走って、一覧を読み直す
  const [version, setVersion] = useState(0)

  useEffect(() => {
    let alive = true
    void (async () => {
      try {
        const found = await api.tasks(viewerId, { onlyMine, done: hideDone ? false : undefined })
        if (!alive) return
        setTasks(found)
        setError('')
      } catch (e) {
        if (alive) setError(e instanceof ApiError ? e.message : 'やることを読み込めませんでした')
      } finally {
        if (alive) setLoading(false)
      }
    })()
    return () => {
      alive = false
    }
  }, [viewerId, onlyMine, hideDone, version])

  async function toggleDone(task: Task) {
    try {
      await api.updateTask(viewerId, task.id, { done: !task.done })
      setVersion((v) => v + 1)
      onChanged()
    } catch (e) {
      setError(e instanceof ApiError ? e.message : '直せませんでした')
    }
  }

  return (
    <div className="card">
      <div className="meeting-row" style={{ marginBottom: 10 }}>
        <h2 style={{ margin: 0 }}>やること</h2>
        <div className="spacer" />
        <div className="checkbox-list">
          <label>
            <input
              type="checkbox"
              checked={onlyMine}
              onChange={(e) => setOnlyMine(e.target.checked)}
            />
            自分の分だけ
          </label>
          <label>
            <input
              type="checkbox"
              checked={hideDone}
              onChange={(e) => setHideDone(e.target.checked)}
            />
            未完了だけ
          </label>
        </div>
      </div>

      {error && <div className="notice error">{error}</div>}

      {loading ? (
        <p className="muted">読み込んでいます…</p>
      ) : tasks.length === 0 ? (
        <p className="muted">
          当てはまるやることはありません。会議を取り込んで確定すると、ここに並びます。
        </p>
      ) : (
        <ul className="list">
          {tasks.map((task) => (
            <li key={task.id}>
              <div className="meeting-row">
                <input
                  type="checkbox"
                  checked={task.done}
                  onChange={() => toggleDone(task)}
                  aria-label={`${task.title} を完了にする`}
                />
                <span className={task.done ? 'done-title' : 'title'}>{task.title}</span>
                <span className="badge">{task.assignee_name ?? '担当者なし'}</span>
                {task.due_on && !task.done && isOverdue(task.due_on) ? (
                  <span className="badge overdue">期限ぎれ {formatDate(task.due_on)}</span>
                ) : (
                  <span className="badge">{formatDate(task.due_on)}</span>
                )}
                <div className="spacer" />
                <span className="muted">
                  {task.meeting_title}（{formatDate(task.meeting_held_on)}）
                </span>
              </div>
              {task.evidence && <p className="evidence">{task.evidence}</p>}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
