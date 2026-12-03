export function errorText(error: unknown): string {
  const data = (error as { data?: { detail?: unknown } })?.data
  const detail = data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return 'Please check what you typed.'
  return 'Something went wrong. Please try again.'
}

export function api<T>(path: string, method: 'GET' | 'POST' = 'GET', body?: object): Promise<T> {
  return $fetch<T>(`/api${path}`, { method, body, credentials: 'same-origin' }).catch((error) => {
    const data = (error as { data?: { code?: string, detail?: string } })?.data
    if (data?.code === 'key') useSetup().show(data.detail || '')
    throw error
  })
}
