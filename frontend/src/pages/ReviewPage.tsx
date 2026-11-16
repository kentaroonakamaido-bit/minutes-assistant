import Typography from '@mui/material/Typography'
import { useParams } from 'react-router-dom'

// 抽出結果の確認と修正の画面（/meetings/{id}）。機能 C（抽出と確認・修正）の担当が、Section 15.1 で作る。
// 「抽出する」ボタンで抽出を始め（POST /api/v1/meetings/{meeting_id}/extract）、AI の結果を下書きとして並べる。
// 担当者と期限を直して「確定する」（POST /api/v1/meetings/{meeting_id}/confirm）
export default function ReviewPage() {
  const { meetingId } = useParams()

  return (
    <>
      <Typography variant="h5" component="h1" gutterBottom>
        抽出結果の確認と修正（会議 {meetingId}）
      </Typography>
      <Typography color="text.secondary">
        ここに抽出結果の確認と修正の画面が入ります（「抽出する」ボタンも、この画面に置きます）
      </Typography>
    </>
  )
}
