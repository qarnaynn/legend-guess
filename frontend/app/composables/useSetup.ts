export interface SetupStatus {
  needed: boolean
  practice: boolean
  key: string
  model: string
  email: string
  email_ready: boolean
  default_model: string
}

export function useSetup() {
  const status = useState<SetupStatus | null>('setup-status', () => null)
  const open = useState<boolean>('setup-open', () => false)
  const reason = useState<string>('setup-reason', () => '')

  async function load() {
    status.value = await $fetch<SetupStatus>('/api/setup').catch(() => null)
    if (status.value?.needed) open.value = true
    return status.value
  }

  function show(message = '') {
    reason.value = message
    open.value = true
  }

  function close() {
    if (status.value?.needed) return
    reason.value = ''
    open.value = false
  }

  return { status, open, reason, load, show, close }
}
