import { createTheme } from '@mui/material/styles'

import { tokens } from './tokens'

// MUI のテーマ。部品（Button、Card など）は、ここで決めた色と文字で表示される
export const theme = createTheme({
  palette: {
    primary: { main: tokens.color.primary },
    success: { main: tokens.color.success },
    warning: { main: tokens.color.warning },
    error: { main: tokens.color.danger },
    background: { default: tokens.color.background, paper: tokens.color.surface },
    text: { primary: tokens.color.text, secondary: tokens.color.textMuted },
  },
  typography: { fontFamily: tokens.font.family, fontSize: tokens.font.size },
  shape: { borderRadius: tokens.radius },
  spacing: tokens.spacing,
})
