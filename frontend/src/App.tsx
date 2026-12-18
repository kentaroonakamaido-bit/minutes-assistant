import { useCallback, useEffect, useState } from 'react'

import { ApiError, api } from './api'
import BindView from './BindView'
import ImportView from './ImportView'
import LoginView from './LoginView'
import MeetingsView from './MeetingsView'
import ReviewView from './ReviewView'
import TasksView from './TasksView'
import type { Me, MeetingDetail, MeetingSummary, Member, Stats } from './types'

type View = 'meetings' | 'import' | 'tasks' | 'review'

export default function App() {
  const [me, setMe] = useState<Me | null>(null)
  // ログインしているかを確かめ終わったか
  const [checked, setChecked] = useState(false)

  const [members, setMembers] = useState<Member[]>([])
  const [view, setView] = useState<View>('meetings')
  const [meetings, setMeetings] = useState<MeetingSummary[]>([])
  const [stats, setStats] = useState<Stats | null>(null)
  const [current, setCurrent] = useState<MeetingDetail | null>(null)
  const [error, setError] = useState('')

  // 画面を開いたときに、ログインしているかを確かめる
  useEffect(() => {
    let alive = true
    void (async () => {
      try {
        const found = await api.me()
        if (alive) setMe(found)
      } catch {
        if (alive) setMe(null)
      } finally {
        if (alive) setChecked(true)
      }
    })()
    return () => {
      alive = false
    }
  }, [])

  // この数を1つ増やすと、下の useEffect がもう一度走って、一覧と数字を読み直す
  const [version, setVersion] = useState(0)
  const reload = useCallback(() => setVersion((v) => v + 1), [])

  const signedIn = me?.member != null

  useEffect(() => {
    if (!signedIn) return
    let alive = true
    void (async () => {
      try {
        const [list, numbers, roster] = await Promise.all([
          api.meetings(),
          api.stats(),
          api.members(),
        ])
        if (!alive) return
        setMeetings(list)
        setStats(numbers)
        setMembers(roster)
        setError('')
      } catch (e) {
        if (!alive) return
        // ログインが切れていたら、ログインの画面に戻す
        if (e instanceof ApiError && e.status === 401) setMe(null)
        else setError(e instanceof ApiError ? e.message : '読み込めませんでした')
      }
    })()
    return () => {
      alive = false
    }
  }, [signedIn, version])

  async function logout() {
    await api.logout().catch(() => undefined)
    setMe(null)
    setCurrent(null)
    setView('meetings')
  }

  async function openMeeting(id: number) {
    try {
      setCurrent(await api.meeting(id))
      setView('review')
    } catch (e) {
      setError(e instanceof ApiError ? e.message : '会議を開けませんでした')
    }
  }

  if (!checked) {
    return (
      <main>
        <p className="muted">読み込んでいます…</p>
      </main>
    )
  }

  if (me === null) {
    return <LoginView onLoggedIn={setMe} />
  }

  if (me.member === null) {
    return <BindView me={me} onBound={setMe} onLogout={logout} />
  }

  const viewer = me.member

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
            <span>
              {viewer.name}
              {me.auth_mode === 'dev' && <span className="badge warn">手元用ログイン</span>}
            </span>
            <button className="link" onClick={logout}>
              ログアウト
            </button>
          </div>
        </div>
      </header>

      <main>
        {error && <div className="notice error">{error}</div>}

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

        {view === 'tasks' && <TasksView onChanged={reload} />}
      </main>
    </>
  )
}
