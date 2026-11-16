import { QueryClient } from '@tanstack/react-query'

import { ApiError } from '@/shared/api/mutator'

// API から読んだデータの置き場所（TanStack Query）。
// 失敗したら1回だけやり直す。ただし 4xx（ログインしていない、見つからない、など）は、やり直しても同じなのでやり直さない
export const createQueryClient = () =>
  new QueryClient({
    defaultOptions: {
      queries: {
        retry: (failureCount, error) =>
          failureCount < 1 && !(error instanceof ApiError && error.status < 500),
        refetchOnWindowFocus: false,
      },
    },
  })
