import Typography from '@mui/material/Typography'

// 議事録の取り込みの画面（/meetings/new）。機能 B（議事録の取り込み）の担当が、Section 15.1 で作る。
// 会議シリーズ・開催日・参加者を選び、文字起こしを貼って保存する（POST /api/v1/meetings）。
// 保存できたら、返ってきた id で確認と修正の画面（/meetings/{id}）へ移る
export default function ImportPage() {
  return (
    <>
      <Typography variant="h5" component="h1" gutterBottom>
        議事録の取り込み
      </Typography>
      <Typography color="text.secondary">ここに議事録の取り込みの画面が入ります</Typography>
    </>
  )
}
