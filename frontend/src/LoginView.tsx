import { useEffect, useState } from 'react'

import { ApiError, api } from './api'
import type { Me, Member } from './types'

type Props = {
  onLoggedIn: (me: Me) => void
}

/**
 * ログインの画面（RFP の M-4）。
 * Google の設定が入っていれば「Google でログイン」だけを出します。
 * 入っていないあいだは、手元用のログイン（名簿から選ぶだけ）を出します。
 */
export default function LoginView({ onLoggedIn }: Props) {
  const [googleEnabled, setGoogleEnabled] = useState<boolean | null>(null)
  const [members, setMembers] = useState<Member[]>([])
  const [selected, setSelected] = useState<number | null>(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let alive = true
    void (async () => {
      try {
        const config = await api.authConfig()
        if (!alive) return
        setGoogleEnabled(config.google_login_enabled)
        if (!config.google_login_enabled) {
          // 手元用のログインでは、名簿から選ぶ。名簿はログイン前には読めないので、
          // 選ぶための一覧は dev-login の画面だけが使う簡単な形にしている
          const list = await api.devMembers()
          if (!alive) return
          setMembers(list)
          setSelected(list[0]?.id ?? null)
        }
      } catch (e) {
        if (alive) setError(e instanceof ApiError ? e.message : '設定を読み込めませんでした')
      }
    })()
    return () => {
      alive = false
    }
  }, [])

  async function devLogin() {
    if (selected === null) return
    setError('')
    try {
      onLoggedIn(await api.devLogin(selected))
    } catch (e) {
      setError(e instanceof ApiError ? e.message : 'ログインできませんでした')
    }
  }

  return (
    <div className="login">
      <div className="card login-card">
        <h1 className="login-title">会議フォローアップシステム</h1>
        <p className="muted">
          会議で決まったやることを、次の会議の前に確かめられるようにするアプリです。
          議事録には取引先との契約や人事の話が含まれるため、ログインした人だけが使えます。
        </p>

        {error && <div className="notice error">{error}</div>}

        {googleEnabled === null && <p className="muted">読み込んでいます…</p>}

        {googleEnabled === true && (
          <a className="google-button" href="/api/auth/login">
            Google でログイン
          </a>
        )}

        {googleEnabled === false && (
          <>
            <div className="notice info">
              Google ログインは、まだ設定されていません（backend/.env の GOOGLE_CLIENT_ID など）。
              設定が入るまでのあいだ、名簿から選んでログインできます。
            </div>
            <label htmlFor="dev-member">だれとしてログインしますか</label>
            <select
              id="dev-member"
              value={selected ?? ''}
              onChange={(e) => setSelected(Number(e.target.value))}
            >
              {members.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name}（{m.role}）
                </option>
              ))}
            </select>
            <button
              className="primary"
              style={{ marginTop: 12 }}
              onClick={devLogin}
              disabled={selected === null}
            >
              ログイン
            </button>
          </>
        )}
      </div>
    </div>
  )
}
