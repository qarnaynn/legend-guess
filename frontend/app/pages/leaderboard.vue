<script setup lang="ts">
import type { Rank } from '~/composables/useGame'

useSeoMeta({ title: 'Leaderboard – Legend Guess' })

const { player } = useAuth()
const rows = ref<Rank[]>([])
const loading = ref(true)
onMounted(async () => {
  rows.value = await api<Rank[]>('/leaderboard').catch(() => [])
  loading.value = false
})
const medals = ['🥇', '🥈', '🥉']
</script>

<template>
  <section class="panel">
    <h1>Leaderboard</h1>
    <p class="muted">Ranked by total score, then wins, then the fewest questions in a single win.</p>
    <p v-if="loading" class="muted">Loading…</p>
    <p v-else-if="!rows.length" class="muted">No finished games yet. Be the first!</p>
    <div v-else class="table">
      <div class="row head">
        <span>#</span><span>Player</span><span>Score</span><span>Wins</span><span>Played</span><span>Best</span>
      </div>
      <div v-for="row in rows" :key="row.game_id" class="row" :class="{ me: row.game_id === player?.game_id, top: row.rank <= 3 }">
        <span class="rank">{{ medals[row.rank - 1] || row.rank }}</span>
        <span class="name"><strong>{{ row.username }}</strong><small>{{ row.game_id }}</small></span>
        <span class="score">{{ row.score }}</span>
        <span>{{ row.wins }}</span>
        <span>{{ row.played }}</span>
        <span>{{ row.best ? `${row.best} Q` : '–' }}</span>
      </div>
    </div>
  </section>
</template>

<style scoped>
.table { display: grid; gap: 0.4rem; margin-top: 1rem; }
.row { display: grid; grid-template-columns: 3rem 1fr 5rem 4rem 4.5rem 4rem; gap: 0.5rem; align-items: center; padding: 0.7rem 0.9rem; border-radius: 10px; background: rgba(255, 255, 255, 0.03); border: 1px solid var(--line); }
.row.head { background: none; border: 0; color: var(--muted); font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.08em; }
.row.top { border-color: rgba(251, 191, 36, 0.4); }
.row.me { background: rgba(139, 92, 246, 0.18); border-color: var(--violet); }
.rank { font-size: 1.2rem; font-weight: 900; text-align: center; }
.name { display: grid; }
.name small { color: var(--cyan); font-family: ui-monospace, monospace; font-size: 0.75rem; }
.score { color: var(--gold-2); font-weight: 900; }
@media (max-width: 600px) {
  .row { grid-template-columns: 2.5rem 1fr 4rem 3rem; }
  .row > :nth-child(5), .row > :nth-child(6) { display: none; }
}
</style>
