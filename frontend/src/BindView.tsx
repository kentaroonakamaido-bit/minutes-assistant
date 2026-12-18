import { useState } from 'react'

import { ApiError, api } from './api'
import type { Me } from './types'

type Props = {
  me: Me
  onBound: (me: Me) => void
  onLogout: () => void
}

/**
 * 初めてログインした人が、名簿の自分の行に、自分のメールアドレスを結びつける画面。
 * 本番では、あらかじめ Google Workspace の名簿からアドレスを入れておくので、この画面は出ません。
 */
export default function BindView({ me, onBound, onLogout }: Props) {
  const [selected, setSelected] = useState<number | null>(me.candidates[0]?.id ?? null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function bind() {
    if (selected === null) return
    setError('')
    setBusy(true)
    try {
      onBound(await api.bind(selected))
    } catch (e) {
      setError(e instanceof ApiError ? e.message : '結びつけられませんでした')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login">
      <div className="card login-card">
        <h1 className="login-title">はじめまして</h1>
        <p>
          <strong>{me.email}</strong> でログインしました。
          このアドレスが、名簿のだれのものかを教えてください。次からは選ばなくて済みます。
        </p>

        {error && <div className="notice error">{error}</div>}

        {me.candidates.length === 0 ? (
          <p className="muted">
            名簿に空いている人がいません。運営の方に、名簿を確かめてもらってください。
          </p>
        ) : (
          <>
            <label htmlFor="bind-member">名簿のあなた</label>
            <select
              id="bind-member"
              value={selected ?? ''}
              onChange={(e) => setSelected(Number(e.target.value))}
              disabled={busy}
            >
              {me.candidates.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name}（{m.role}）
                </option>
              ))}
            </select>
            <button
              className="primary"
              style={{ marginTop: 12 }}
              onClick={bind}
              disabled={busy || selected === null}
            >
              これで始める
            </button>
          </>
        )}

        <button className="link" style={{ marginTop: 12 }} onClick={onLogout}>
          ログアウト
        </button>
      </div>
    </div>
  )
}
