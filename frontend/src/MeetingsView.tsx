import { formatDate } from './format'
import type { MeetingSummary, Stats } from './types'

type Props = {
  meetings: MeetingSummary[]
  stats: Stats | null
  onOpen: (id: number) => void
  onImport: () => void
}

/** 会議の一覧と、うまくいっているかの数字 */
export default function MeetingsView({ meetings, stats, onOpen, onImport }: Props) {
  return (
    <>
      {stats && (
        <div className="stats">
          <div className="stat">
            <div className={`value${stats.overdue_tasks > 0 ? ' alert' : ''}`}>
              {stats.overdue_tasks}
            </div>
            <div className="label">期限ぎれ</div>
          </div>
          <div className="stat">
            <div className="value">{stats.due_this_week}</div>
            <div className="label">今週が期限</div>
          </div>
          <div className="stat">
            <div className="value">{stats.open_tasks}</div>
            <div className="label">未完了のやること</div>
          </div>
          <div className="stat">
            <div className="value">{stats.draft_meetings}</div>
            <div className="label">確認待ちの会議</div>
          </div>
          <div className="stat">
            <div className="value">{stats.human_edit_rate}%</div>
            <div className="label">AI の結果を人が直した割合</div>
          </div>
        </div>
      )}

      <div className="card">
        <div className="meeting-row" style={{ marginBottom: 10 }}>
          <h2 style={{ margin: 0 }}>参加した会議</h2>
          <div className="spacer" />
          <button className="primary" onClick={onImport}>
            文字起こしを取り込む
          </button>
        </div>

        {meetings.length === 0 ? (
          <p className="muted">
            まだ会議がありません。「文字起こしを取り込む」から、見本を読み込んでみてください。
          </p>
        ) : (
          <ul className="list">
            {meetings.map((m) => (
              <li key={m.id}>
                <div className="meeting-row">
                  <button className="link" onClick={() => onOpen(m.id)}>
                    <span className="title">{m.title}</span>
                  </button>
                  <span className="badge">{formatDate(m.held_on)}</span>
                  {m.status === 'draft' ? (
                    <span className="badge warn">確認待ち {m.needs_review_count}件</span>
                  ) : (
                    <span className="badge ok">確定済み</span>
                  )}
                  <div className="spacer" />
                  <span className="muted">
                    やること {m.task_count}件
                    {m.status === 'confirmed' && ` / 未完了 ${m.open_task_count}件`}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </>
  )
}
