// API の約束（backend/openapi.json）から、画面側の型と、TanStack Query のフック（useGetMe など）を作る（npm run gen:api）。
// 作られる src/services/api/generated.ts は、手で直さない。約束を変えるときは backend を直して書き出し直す
import { defineConfig } from 'orval'

export default defineConfig({
  minutes: {
    input: '../backend/openapi.json',
    output: {
      target: './src/services/api/generated.ts',
      client: 'react-query',
      httpClient: 'fetch',
      clean: true,
      formatter: 'prettier',
      override: {
        // すべての呼び出しを mutator.ts の customFetch に通す（Cookie を付ける、エラーをそろえる）
        mutator: { path: './src/shared/api/mutator.ts', name: 'customFetch' },
        // 成功したときの中身（JSON）をそのまま返す。失敗は mutator が ApiError で投げる
        fetch: { includeHttpResponseReturnType: false },
      },
    },
  },
})
