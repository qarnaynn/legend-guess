<script setup lang="ts">
import type { GameView } from '~/composables/useGame'

useSeoMeta({ title: 'Play – Legend Guess' })

const route = useRoute()
const { refresh } = useAuth()
const game = ref<GameView | null>(null)
const text = ref('')
const error = ref('')
const busy = ref(false)
const effect = ref(false)
const historyBox = ref<HTMLElement | null>(null)

const left = computed(() => (game.value ? game.value.max - game.value.used : 0))
const danger = computed(() => left.value <= 5)

async function load() {
  error.value = ''
  try {
    const current = route.query.new ? null : await api<GameView | null>('/games/current')
    game.value = current || await api<GameView>('/games', 'POST')
    if (route.query.new) await navigateTo('/play', { replace: true })
  } catch (problem) {
    error.value = errorText(problem)
  }
}

async function send(action: 'ask' | 'guess' | 'hint') {
  if (!game.value || busy.value) return
  error.value = ''
  busy.value = true
  try {
    const path = `/games/${game.value.id}/${action}`
    game.value = action === 'hint' ? await api<GameView>(path, 'POST') : await api<GameView>(path, 'POST', { text: text.value.trim() })
    if (action !== 'hint') text.value = ''
    if (game.value.status !== 'playing') {
      effect.value = true
      refresh()
    }
  } catch (problem) {
    error.value = errorText(problem)
  } finally {
    busy.value = false
    await nextTick()
    historyBox.value?.scrollTo({ top: historyBox.value.scrollHeight, behavior: 'smooth' })
  }
}

async function newGame() {
  effect.value = false
  game.value = await api<GameView>('/games', 'POST')
}

onMounted(load)
</script>

<template>
  <div class="play">
    <p v-if="error" class="message error">{{ error }}</p>
    <section v-if="game" class="panel board">
      <header class="top">
        <div>
          <span class="muted">Category</span>
          <h2 class="category">{{ game.category }}</h2>
        </div>
        <div class="counter" :class="{ danger }">
          <strong>{{ left }}</strong>
          <span>questions left</span>
        </div>
      </header>
      <div class="meter"><div :style="{ width: `${(game.used / game.max) * 100}%` }" :class="{ danger }" /></div>

      <ol ref="historyBox" class="history">
        <li v-if="!game.history.length" class="empty muted">Ask your first yes/no question, like “Is it a tank?”</li>
        <li v-for="(line, index) in game.history" :key="index" :class="line.kind">
          <span v-if="line.text" class="you">{{ line.kind === 'guess' ? 'Guess' : 'You' }}: {{ line.text }}</span>
          <span class="host">{{ line.reply }}</span>
        </li>
      </ol>

      <form v-if="game.status === 'playing'" class="move" @submit.prevent="send('ask')">
        <input v-model="text" class="input" maxlength="200" placeholder="Ask a yes/no question, or type your guess" autocomplete="off">
        <div class="buttons">
          <button class="btn" :disabled="busy || text.trim().length < 2">Ask</button>
          <button type="button" class="btn violet" :disabled="busy || text.trim().length < 2" @click="send('guess')">Guess</button>
          <button v-if="game.hint_ready" type="button" class="btn ghost hint" :disabled="busy" @click="send('hint')">Use hint</button>
          <span v-else-if="game.used < 10" class="muted lock">Hint unlocks after 10 questions</span>
        </div>
      </form>
      <div v-else class="over">
        <p>{{ game.status === 'won' ? 'You won!' : 'You lost.' }} The hero was <b>{{ game.answer }}</b>. Score <b>{{ game.score }}</b>.</p>
        <div class="buttons">
          <button class="btn" @click="newGame">Play again</button>
          <NuxtLink to="/leaderboard" class="btn violet">Leaderboard</NuxtLink>
        </div>
      </div>
    </section>

    <VictoryEffect v-if="effect && game" :won="game.status === 'won'" :title="game.title" :score="game.score"
                   :streak="game.streak" :answer="game.answer || ''" @close="effect = false" @again="newGame" />
  </div>
</template>

<style scoped>
.top { display: flex; justify-content: space-between; align-items: flex-end; gap: 1rem; }
.category { text-transform: uppercase; letter-spacing: 0.15em; color: var(--gold-2); margin: 0.2rem 0 0; }
.counter { text-align: right; }
.counter strong { font-size: 2.6rem; line-height: 1; display: block; color: var(--cyan); }
.counter span { color: var(--muted); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.08em; }
.counter.danger strong { color: var(--red); animation: pulse 1s infinite; }
.meter { height: 10px; background: #0f0c26; border-radius: 99px; overflow: hidden; margin: 1rem 0 1.2rem; }
.meter div { height: 100%; background: linear-gradient(90deg, var(--cyan), var(--violet)); transition: width 0.4s; }
.meter div.danger { background: linear-gradient(90deg, var(--gold), var(--red)); }
.history { list-style: none; padding: 0; margin: 0 0 1.2rem; max-height: 46vh; overflow-y: auto; display: grid; gap: 0.6rem; }
.history li { background: rgba(255, 255, 255, 0.03); border: 1px solid var(--line); border-radius: 12px; padding: 0.7rem 0.9rem; display: grid; gap: 0.25rem; animation: rise 0.3s ease-out; }
.history li.empty { border-style: dashed; }
.history .you { color: var(--muted); }
.history .host { font-weight: 800; }
.history li.guess { border-color: rgba(139, 92, 246, 0.5); }
.history li.hint { border-color: rgba(251, 191, 36, 0.5); }
.history li.hint .host { color: var(--gold-2); }
.history li.end .host { color: var(--red); }
.buttons { display: flex; gap: 0.6rem; flex-wrap: wrap; align-items: center; margin-top: 0.8rem; }
.hint { border-color: var(--gold); color: var(--gold-2); animation: glow 1.5s infinite; }
.lock { font-size: 0.85rem; }
.over p { font-size: 1.1rem; }
@keyframes pulse { 50% { opacity: 0.5; } }
@keyframes rise { from { opacity: 0; transform: translateY(8px); } }
@keyframes glow { 50% { box-shadow: 0 0 18px rgba(251, 191, 36, 0.6); } }
</style>
