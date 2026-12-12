import { useEffect, useState } from 'react'

// API につながったかどうか。checking：確かめている / ok：つながった / error：つながらない
type ApiStatus = 'checking' | 'ok' | 'error'

const MESSAGES: Record<ApiStatus, string> = {
  checking: 'API につながるかを確かめています…',
  ok: 'API につながりました',
  error: 'API につながりません（backend で uvicorn が動いているかを確かめてください）',
}

// 最初から入っている、ただ1つの画面。ここから、自分たちの画面に作り替える
export default function App() {
  const [status, setStatus] = useState<ApiStatus>('checking')

  useEffect(() => {
    // 画面を開いたときに1回、API（GET /api/health）を呼ぶ
    fetch('/api/health')
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(String(res.status)))))
      .then((body: { status?: string }) => setStatus(body.status === 'ok' ? 'ok' : 'error'))
      .catch(() => setStatus('error'))
  }, [])

  return (
    <main style={{ fontFamily: 'sans-serif', maxWidth: 640, margin: '80px auto', padding: '0 16px' }}>
      <h1>会議フォローアップシステム</h1>
      <p>{MESSAGES[status]}</p>
    </main>
  )
}
