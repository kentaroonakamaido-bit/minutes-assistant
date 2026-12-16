import { useCallback, useEffect, useState } from 'react'

import { ApiError, api } from './api'
import ImportView from './ImportView'
import MeetingsView from './MeetingsView'
import ReviewView from './ReviewView'
import TasksView from './TasksView'
import type { MeetingDetail, MeetingSummary, Member, Stats } from './types'

type View = 'meetings' | 'import' | 'tasks' | 'review'

// 「だれとして見るか」を、ブラウザに覚えておくための名前
const VIEWER_KEY = 'minutes-assistant:viewer'

export default function App() {
  const [members, setMembers] = useState<Member[]>([])
  const [viewerId, setViewerId] = useState<number | null>(null)
  const [view, setView] = useState<View>('meetings')
  const [meetings, setMeetings] = useState<MeetingSummary[]>([])
  const [stats, setStats] = useState<Stats | null>(null)
  const [current, setCurrent] = useState<MeetingDetail | null>(null)
  const [error, setError] = useState('')
  const [ready, setReady] = useState(false)

  // 最初に名簿を読んで、見る人を決める（前に選んだ人がいれば、その人）
  useEffect(() => {
    api
      .members()
      .then((list) => {
        setMembers(list)
        const saved = Number(localStorage.getItem(VIEWER_KEY))
        const found = list.find((m) => m.id === saved)
        setViewerId(found ? found.id : (list[0]?.id ?? null))
      })
      .catch(() => setError('API につながりません（backend で uvicorn が動いているか確かめてください）'))
      .finally(() => setReady(true))
  }, [])

  // この数を1つ増やすと、下の useEffect がもう一度走って、一覧と数字を読み直す
  const [version, setVersion] = useState(0)
  const reload = useCallback(() => setVersion((v) => v + 1), [])

  useEffect(() => {
    if (viewerId === null) return
    let alive = true
    void (async () => {
      try {
        const [list, numbers] = await Promise.all([api.meetings(viewerId), api.stats(viewerId)])
        if (!alive) return
        setMeetings(list)
        setStats(numbers)
        setError('')
      } catch (e) {
        if (alive) setError(e instanceof ApiError ? e.message : '読み込めませんでした')
      }
    })()
    return () => {
      alive = false
    }
  }, [viewerId, version])

  function changeViewer(id: number) {
    setViewerId(id)
    localStorage.setItem(VIEWER_KEY, String(id))
    setCurrent(null)
    setView('meetings')
  }

  async function openMeeting(id: number) {
    if (viewerId === null) return
    try {
      setCurrent(await api.meeting(viewerId, id))
      setView('review')
    } catch (e) {
      setError(e instanceof ApiError ? e.message : '会議を開けませんでした')
    }
  }

  const viewer = members.find((m) => m.id === viewerId) ?? null

  return (
    <>
      <header className="app-header">
        <div className="app-header-inner">
          <h1 className="app-title">
            会議フォローアップシステム
            <small>会議で決まったやることを、次の会議の前に確かめられるように</small>
          </h1>

          <nav className="tabs">
            <button
              className="tab"
              aria-current={view === 'meetings' || view === 'review' ? 'page' : undefined}
              onClick={() => {
                setCurrent(null)
                setView('meetings')
              }}
            >
              会議
            </button>
            <button
              className="tab"
              aria-current={view === 'import' ? 'page' : undefined}
              onClick={() => setView('import')}
            >
              取り込む
            </button>
            <button
              className="tab"
              aria-current={view === 'tasks' ? 'page' : undefined}
              onClick={() => setView('tasks')}
            >
              やること
            </button>
          </nav>

          <div className="viewer">
            <label htmlFor="viewer" style={{ margin: 0 }}>
              だれとして見るか
            </label>
            <select
              id="viewer"
              value={viewerId ?? ''}
              onChange={(e) => changeViewer(Number(e.target.value))}
            >
              {members.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name}（{m.role}）
                </option>
              ))}
            </select>
          </div>
        </div>
      </header>

      <main>
        {error && <div className="notice error">{error}</div>}

        {view === 'meetings' && (
          <div className="notice info">
            いまは <strong>{viewer ? viewer.name : '—'}</strong> として見ています。
            この人が参加した会議だけが並びます（Google ログインを入れるまでの、仮のしくみです）。
          </div>
        )}

        {!ready && <p className="muted">読み込んでいます…</p>}

        {ready && viewerId !== null && (
          <>
            {view === 'meetings' && (
              <MeetingsView
                meetings={meetings}
                stats={stats}
                onOpen={openMeeting}
                onImport={() => setView('import')}
              />
            )}

            {view === 'import' && (
              <ImportView
                viewerId={viewerId}
                members={members}
                onCreated={(meeting) => {
                  setCurrent(meeting)
                  setView('review')
                  reload()
                }}
              />
            )}

            {view === 'review' && current && (
              <ReviewView
                viewerId={viewerId}
                meeting={current}
                members={members}
                onChanged={(meeting) => {
                  setCurrent(meeting)
                  reload()
                }}
                onBack={() => {
                  setCurrent(null)
                  setView('meetings')
                }}
              />
            )}

            {view === 'tasks' && <TasksView viewerId={viewerId} onChanged={reload} />}
          </>
        )}
      </main>
    </>
  )
}
