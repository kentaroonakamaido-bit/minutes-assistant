/// <reference types="vitest/config" />
import { fileURLToPath, URL } from 'node:url'

import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Vite（開発サーバとビルド）と Vitest（npm test）の設定
export default defineConfig({
  plugins: [react()],
  resolve: {
    // import の「@/」は src/ を指す（tsconfig.app.json の paths と同じ）
    alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) },
  },
  server: { port: 5173, strictPort: true },
  test: {
    environment: 'jsdom',
    setupFiles: ['./tests/setup.ts'],
    include: ['tests/**/*.test.{ts,tsx}'],
  },
})
