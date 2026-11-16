// 色・文字・角の丸み・余白の決まり（デザイントークン）。
// 画面のコードには色や大きさを直接書かず、MUI のテーマ（theme.ts）を通してここの値を使う
export const tokens = {
  color: {
    primary: '#4f46e5', // ボタン、選んでいるもの
    background: '#f6f7f9', // 画面の地
    surface: '#ffffff', // カードなどの面
    text: '#1f2933',
    textMuted: '#5f6b7a',
    success: '#1a7f37', // 完了
    warning: '#9a6700', // 期限が近い、担当者が空
    danger: '#c62828', // 期限切れ、エラー
  },
  font: {
    family: '"Hiragino Sans", "Noto Sans JP", "Yu Gothic UI", system-ui, sans-serif',
    size: 14,
  },
  radius: 8,
  spacing: 8,
} as const
