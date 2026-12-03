export interface Line {
  kind: 'question' | 'guess' | 'hint' | 'end'
  text: string
  reply: string
}

export interface GameView {
  id: string
  category: string
  history: Line[]
  used: number
  max: number
  status: 'playing' | 'won' | 'lost'
  hint_ready: boolean
  answer: string | null
  score: number
  title: string
  streak: number
}

export interface Rank {
  rank: number
  username: string
  game_id: string
  score: number
  wins: number
  played: number
  best: number | null
}
