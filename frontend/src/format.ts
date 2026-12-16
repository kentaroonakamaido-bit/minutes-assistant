// 日付の見せ方をそろえるための、小さな部品

const WEEKDAYS = ['日', '月', '火', '水', '木', '金', '土']

/** 2026-11-17 → 11/17（火） */
export function formatDate(iso: string | null): string {
  if (!iso) return '—'
  const d = new Date(`${iso}T00:00:00`)
  if (Number.isNaN(d.getTime())) return iso
  return `${d.getMonth() + 1}/${d.getDate()}（${WEEKDAYS[d.getDay()]}）`
}

/** 今日より前かどうか（期限切れの印に使う） */
export function isOverdue(iso: string | null): boolean {
  if (!iso) return false
  return iso < todayIso()
}

/** 今日の日付を 2026-12-16 の形で返す（その場所の時刻で数える） */
export function todayIso(): string {
  const now = new Date()
  const month = String(now.getMonth() + 1).padStart(2, '0')
  const day = String(now.getDate()).padStart(2, '0')
  return `${now.getFullYear()}-${month}-${day}`
}
