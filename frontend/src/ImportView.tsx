import { useEffect, useState } from 'react'

import { ApiError, api } from './api'
import type { MeetingDetail, Member, Sample } from './types'
import { todayIso } from './format'

type Props = {
  viewerId: number
  members: Member[]
  /** 取り込みが終わったら、できた会議をレビュー画面に渡す */
  onCreated: (meeting: MeetingDetail) => void
}

/** 文字起こしを取り込む画面（RFP の M-1） */
export default function ImportView({ viewerId, members, onCreated }: Props) {
  const [samples, setSamples] = useState<Sample[]>([])
  const [title, setTitle] = useState('')
  const [heldOn, setHeldOn] = useState(todayIso())
  const [transcript, setTranscript] = useState('')
  const [memberIds, setMemberIds] = useState<number[]>([])
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api.samples().then(setSamples).catch(() => setSamples([]))
  }, [])

  /** 見本を選ぶと、会議の名前・日付・参加者・文字起こしが入る */
  async function loadSample(name: string) {
    if (!name) return
    setError('')
    try {
      const sample = await api.sample(name)
      setTitle(sample.title)
      setHeldOn(sample.held_on)
      setTranscript(sample.transcript ?? '')
      const byName = new Map(members.map((m) => [m.name, m.id]))
      setMemberIds(sample.participants.map((p) => byName.get(p)).filter((id): id is number => !!id))
    } catch (e) {
      setError(e instanceof ApiError ? e.message : '見本を読み込めませんでした')
    }
  }

  function toggleMember(id: number) {
    setMemberIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))
  }

  async function submit() {
    setError('')
    if (!title.trim() || !transcript.trim()) {
      setError('会議の名前と、文字起こしを入れてください')
      return
    }
    setBusy(true)
    try {
      const meeting = await api.createMeeting(viewerId, {
        title: title.trim(),
        held_on: heldOn,
        transcript,
        member_ids: memberIds,
      })
      onCreated(meeting)
    } catch (e) {
      setError(e instanceof ApiError ? e.message : '取り込みに失敗しました')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="card">
      <h2>文字起こしを取り込む</h2>
      <p className="muted">
        文字起こしを貼って「AI に読ませる」を押すと、やること・決まったこと・要約を取り出します。
        取り出した結果は、次の画面で1件ずつ確かめてから確定します。
      </p>

      {error && <div className="notice error">{error}</div>}

      <div className="row">
        <div>
          <label htmlFor="sample">見本から読み込む（samples/transcripts/）</label>
          <select
            id="sample"
            defaultValue=""
            onChange={(e) => loadSample(e.target.value)}
            disabled={busy}
          >
            <option value="">選んでください</option>
            {samples.map((s) => (
              <option key={s.name} value={s.name}>
                {s.held_on} {s.title}
              </option>
            ))}
          </select>
        </div>
      </div>

      <h3>会議のこと</h3>
      <div className="row">
        <div>
          <label htmlFor="title">会議の名前</label>
          <input
            id="title"
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="プロダクト定例"
            disabled={busy}
          />
        </div>
        <div className="shrink">
          <label htmlFor="held-on">開いた日</label>
          <input
            id="held-on"
            type="date"
            value={heldOn}
            onChange={(e) => setHeldOn(e.target.value)}
            disabled={busy}
          />
        </div>
      </div>

      <h3>参加者（この人たちだけが、この会議を見られます）</h3>
      <div className="checkbox-list">
        {members.map((m) => (
          <label key={m.id}>
            <input
              type="checkbox"
              checked={memberIds.includes(m.id)}
              onChange={() => toggleMember(m.id)}
              disabled={busy}
            />
            {m.name}
          </label>
        ))}
      </div>

      <h3>文字起こし</h3>
      <textarea
        aria-label="文字起こし"
        value={transcript}
        onChange={(e) => setTranscript(e.target.value)}
        placeholder="Google Meet の文字起こしを、そのまま貼り付けてください"
        disabled={busy}
      />
      <p className="muted">{transcript.length.toLocaleString()} 文字</p>

      <button className="primary" onClick={submit} disabled={busy}>
        {busy ? 'AI が読んでいます…' : 'AI に読ませる'}
      </button>
    </div>
  )
}
