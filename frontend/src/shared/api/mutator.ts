// API を呼ぶ共通の入口。orval が作ったフックと関数（src/services/api/generated.ts）は、すべてここを通る。
// - Cookie（ログインの JWT）を付けて送る（credentials: 'include'）
// - 失敗したら ApiError を投げる。body は API のエラーの形 {"error": {"code", "message"}}

// API の住所。手元の開発では .env.development の http://localhost:8000。
// 本番と compose では空（画面と同じオリジンの /api/v1/... を nginx が API に回す）
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? ''

export type ApiErrorBody = {
  error: {
    code: string
    message: string
    fields?: { field: string; message: string }[] | null
  }
}

export class ApiError<T = ApiErrorBody> extends Error {
  readonly status: number
  readonly body: T | null

  constructor(status: number, body: T | null, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.body = body
  }
}

// orval は、この型をフックのエラーの型に使う（例 useGetMe の error は ApiError<ErrorResponse>）
export type ErrorType<Error> = ApiError<Error>

export const customFetch = async <T>(url: string, options: RequestInit = {}): Promise<T> => {
  const res = await fetch(`${API_BASE_URL}${url}`, { ...options, credentials: 'include' })
  const body = res.status === 204 ? null : await res.json().catch(() => null)
  if (!res.ok) {
    const message = (body as ApiErrorBody | null)?.error?.message ?? `API のエラー（${res.status}）`
    throw new ApiError(res.status, body, message)
  }
  return body as T
}
