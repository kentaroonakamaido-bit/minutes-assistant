/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Vite（開発サーバとビルド）と Vitest（npm test）の設定
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
    // 画面から /api/... を呼ぶと、手元の FastAPI（8000番）へ中継する。
    // 公開したあとは、FastAPI が画面と API の両方を返すので、中継は要らない
    proxy: {
      '/api': 'http://localhost:8000',
    },
  },
  test: {
    environment: 'jsdom',
    include: ['tests/**/*.test.{ts,tsx}'],
  },
})
