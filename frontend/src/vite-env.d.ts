// import.meta.env の型。VITE_ で始まる値を足したら、ここにも足す
interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string
}
