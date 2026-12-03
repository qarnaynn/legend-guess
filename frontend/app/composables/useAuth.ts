export interface Stats {
  score: number
  wins: number
  played: number
  best: number | null
}

export interface Player {
  id: number
  email: string
  username: string
  game_id: string
  created_at: string
  stats?: Stats
}

export function useAuth() {
  const player = useState<Player | null>('player', () => null)
  const loaded = useState<boolean>('player-loaded', () => false)

  async function refresh() {
    player.value = await api<Player | null>('/auth/me').catch(() => null)
    loaded.value = true
    return player.value
  }

  async function login(email: string, password: string) {
    await api<Player>('/auth/login', 'POST', { email, password })
    return refresh()
  }

  async function register(email: string, username: string, password: string) {
    await api<Player>('/auth/register', 'POST', { email, username, password })
    return refresh()
  }

  async function logout() {
    await api('/auth/logout', 'POST').catch(() => null)
    player.value = null
    await navigateTo('/login')
  }

  return { player, loaded, refresh, login, register, logout }
}
