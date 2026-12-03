<script setup lang="ts">
import type { GameView } from '~/composables/useGame'

useSeoMeta({ title: 'Lobby – Legend Guess' })

const { player, refresh } = useAuth()
const current = ref<GameView | null>(null)
onMounted(async () => {
  await refresh()
  current.value = await api<GameView | null>('/games/current').catch(() => null)
})
const stats = computed(() => player.value?.stats)
const winRate = computed(() => stats.value?.played ? Math.round((stats.value.wins / stats.value.played) * 100) : 0)
</script>

<template>
  <div v-if="player" class="lobby">
    <section class="hero panel">
      <span class="tag">ID {{ player.game_id }}</span>
      <h1>Welcome back, {{ player.username }}</h1>
      <p class="muted">A Mobile Legends hero has been picked. Ask yes/no questions about role, weapon and looks, use your hint after 10, and name the hero before you hit 20.</p>
      <div class="actions">
        <NuxtLink v-if="current" to="/play" class="btn">Continue game ({{ current.used }}/{{ current.max }})</NuxtLink>
        <NuxtLink :to="{ path: '/play', query: { new: '1' } }" :class="current ? 'btn ghost' : 'btn'">New game</NuxtLink>
        <NuxtLink to="/leaderboard" class="btn violet">Leaderboard</NuxtLink>
      </div>
    </section>
    <section v-if="stats" class="grid">
      <StatCard label="Total score" :value="stats.score" />
      <StatCard label="Wins" :value="stats.wins" />
      <StatCard label="Games played" :value="stats.played" />
      <StatCard label="Win rate" :value="`${winRate}%`" />
      <StatCard label="Best win" :value="stats.best ? `${stats.best} questions` : '–'" />
    </section>
    <section class="panel ranks">
      <h3>Win titles</h3>
      <ul>
        <li><b class="savage">SAVAGE</b> win in 3 questions or fewer</li>
        <li><b>MANIAC</b> win in 6 or fewer</li>
        <li><b>TRIPLE KILL</b> win in 10 or fewer</li>
        <li><b>DOUBLE KILL</b> win in 15 or fewer</li>
        <li><b>LEGENDARY</b> 3 wins in a row</li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.lobby { display: grid; gap: 1.5rem; }
.hero h1 { font-size: clamp(1.6rem, 4vw, 2.4rem); margin-top: 0.8rem; }
.actions { display: flex; gap: 0.75rem; flex-wrap: wrap; margin-top: 1.2rem; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 1rem; }
.ranks ul { margin: 0; padding-left: 1.2rem; display: grid; gap: 0.4rem; color: var(--muted); }
.ranks b { color: var(--gold-2); letter-spacing: 0.08em; margin-right: 0.4rem; }
.ranks b.savage { color: var(--red); text-shadow: 0 0 12px rgba(244, 63, 94, 0.6); }
</style>
