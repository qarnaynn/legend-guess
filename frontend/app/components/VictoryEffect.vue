<script setup lang="ts">
const props = defineProps<{ won: boolean, title: string, score: number, streak: number, answer: string }>()
const emit = defineEmits<{ close: [], again: [] }>()

const savage = computed(() => props.won && props.title === 'SAVAGE')
const legendary = computed(() => props.won && props.streak >= 3)
const portrait = ref(props.answer ? `/heroes/${props.answer.toLowerCase()}.png` : '')
watch(() => props.answer, value => { portrait.value = value ? `/heroes/${value.toLowerCase()}.png` : '' })
const shards = Array.from({ length: 36 }, (_, index) => ({
  angle: `${(360 / 36) * index + Math.random() * 8}deg`,
  distance: `${38 + Math.random() * 30}vmin`,
  size: `${6 + Math.random() * 10}px`,
  delay: `${0.35 + Math.random() * 0.25}s`,
}))

function tone(context: AudioContext, start: number, end: number, seconds: number, type: OscillatorType, volume: number, at = 0) {
  const oscillator = context.createOscillator()
  const gain = context.createGain()
  const time = context.currentTime + at
  oscillator.type = type
  oscillator.frequency.setValueAtTime(start, time)
  oscillator.frequency.exponentialRampToValueAtTime(end, time + seconds)
  gain.gain.setValueAtTime(volume, time)
  gain.gain.exponentialRampToValueAtTime(0.001, time + seconds)
  oscillator.connect(gain).connect(context.destination)
  oscillator.start(time)
  oscillator.stop(time + seconds)
}

function playSound() {
  const Context = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext
  if (!Context) return
  const context = new Context()
  if (props.won) {
    tone(context, 180, 40, 0.6, 'sawtooth', 0.35, 0.3)
    tone(context, 90, 30, 0.9, 'sine', 0.6, 0.3)
    tone(context, 660, 1320, 0.5, 'triangle', 0.15, 0.45)
    tone(context, 880, 1760, 0.6, 'triangle', 0.12, 0.6)
  } else {
    tone(context, 220, 55, 1.2, 'sawtooth', 0.25, 0.2)
    tone(context, 110, 40, 1.4, 'sine', 0.4, 0.2)
  }
  setTimeout(() => context.close(), 2500)
}

function onKey(event: KeyboardEvent) {
  if (event.key === 'Escape') emit('close')
}

onMounted(() => {
  playSound()
  window.addEventListener('keydown', onKey)
})
onBeforeUnmount(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <div class="overlay" :class="{ won, lost: !won, savage, legendary }" role="dialog" aria-modal="true" :aria-label="title">
    <div class="flash" />
    <div class="rays" />
    <div class="stage">
      <div class="emblem">
        <div class="ring" />
        <div class="crest">
          <img v-if="portrait" :src="portrait" alt="" @error="portrait = ''">
          <span v-else>{{ won ? '★' : '✕' }}</span>
        </div>
      </div>
      <div class="banner">
        <span class="wing left" />
        <h1 class="title" :data-text="title">{{ title }}</h1>
        <span class="wing right" />
      </div>
      <p v-if="legendary" class="legend">LEGENDARY · {{ streak }} WIN STREAK</p>
      <p class="sub">
        <template v-if="won">+{{ score }} PTS · The hero was <b>{{ answer }}</b></template>
        <template v-else>The hero was <b>{{ answer }}</b></template>
      </p>
      <div class="actions">
        <button class="btn" @click="emit('again')">Play again</button>
        <button class="btn ghost" @click="emit('close')">Close</button>
      </div>
    </div>
    <span v-for="(shard, index) in shards" :key="index" class="shard"
          :style="{ '--a': shard.angle, '--d': shard.distance, '--s': shard.size, '--t': shard.delay }" />
  </div>
</template>

<style scoped>
.overlay {
  --main: #ffe08a;
  --deep: #f59e0b;
  --glow: rgba(251, 191, 36, 0.7);
  position: fixed;
  inset: 0;
  z-index: 100;
  display: grid;
  place-items: center;
  overflow: hidden;
  background: radial-gradient(circle at center, rgba(40, 20, 90, 0.85), rgba(5, 3, 15, 0.97) 70%);
  animation: shake 0.45s 0.35s both;
}
.overlay.savage { --main: #ffd1d1; --deep: #f43f5e; --glow: rgba(244, 63, 94, 0.8); }
.overlay.legendary { --main: #e9d5ff; --deep: #a855f7; --glow: rgba(168, 85, 247, 0.8); }
.overlay.lost {
  --main: #e5e7eb; --deep: #6b7280; --glow: rgba(244, 63, 94, 0.35);
  background: radial-gradient(circle at center, rgba(60, 10, 20, 0.85), rgba(5, 3, 8, 0.97) 70%);
}
.flash { position: absolute; inset: 0; background: white; opacity: 0; animation: flash 0.6s 0.35s ease-out; pointer-events: none; }
.lost .flash { background: #7f1d1d; }
.rays {
  position: absolute; width: 180vmax; height: 180vmax;
  background: repeating-conic-gradient(from 0deg, var(--glow) 0deg 6deg, transparent 6deg 18deg);
  mask-image: radial-gradient(circle, black 0%, transparent 55%);
  opacity: 0; animation: rays-in 0.6s 0.4s forwards, spin 18s linear infinite;
}
.lost .rays { display: none; }
.stage { position: relative; text-align: center; padding: 1rem; }
.emblem { position: relative; width: 150px; height: 150px; margin: 0 auto 0.5rem; animation: drop 0.55s cubic-bezier(0.2, 1.6, 0.4, 1) both; }
.ring {
  position: absolute; inset: 0; border-radius: 50%;
  border: 4px solid var(--deep); box-shadow: 0 0 30px var(--glow), inset 0 0 30px var(--glow);
  animation: spin 6s linear infinite;
  border-top-color: transparent; border-bottom-color: transparent;
}
.crest {
  position: absolute; inset: 22px;
  clip-path: polygon(50% 0, 100% 25%, 100% 75%, 50% 100%, 0 75%, 0 25%);
  background: linear-gradient(160deg, var(--main), var(--deep) 60%, #1b1300);
  display: grid; place-items: center;
}
.crest img { width: 100%; height: 100%; object-fit: cover; clip-path: inherit; }
.crest span { font-size: 3rem; color: #1b1300; text-shadow: 0 2px 0 rgba(255, 255, 255, 0.5); }
.title {
  position: relative;
  margin: 0;
  font-size: clamp(3rem, 13vw, 8.5rem);
  font-weight: 900;
  font-style: italic;
  letter-spacing: 0.04em;
  line-height: 1;
  background: linear-gradient(180deg, #fff 0%, var(--main) 35%, var(--deep) 70%, #3a1d00 100%);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  -webkit-text-stroke: 1.5px rgba(255, 255, 255, 0.35);
  filter: drop-shadow(0 0 24px var(--glow)) drop-shadow(0 6px 0 rgba(0, 0, 0, 0.6));
  animation: slam 0.5s 0.25s cubic-bezier(0.2, 1.4, 0.4, 1) both, throb 1.8s 1s ease-in-out infinite;
}
.title::after {
  content: attr(data-text);
  position: absolute; inset: 0;
  background: linear-gradient(110deg, transparent 40%, rgba(255, 255, 255, 0.9) 50%, transparent 60%);
  background-size: 250% 100%;
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  -webkit-text-stroke: 0;
  animation: shine 2.4s 1s ease-in-out infinite;
}
.savage .title { animation: slam 0.5s 0.25s cubic-bezier(0.2, 1.4, 0.4, 1) both, flicker 0.12s 0.9s 6, throb 1.8s 1.8s ease-in-out infinite; }
.lost .title { font-style: normal; animation: fall 0.9s 0.2s cubic-bezier(0.5, 0, 0.7, 1.4) both; }
.banner { position: relative; display: flex; align-items: center; justify-content: center; }
.wing {
  position: absolute; top: 50%; width: min(42vw, 520px); height: 46%;
  background: linear-gradient(90deg, transparent, var(--deep) 60%, var(--main));
  clip-path: polygon(0 40%, 100% 0, 92% 50%, 100% 100%, 0 60%);
  filter: drop-shadow(0 0 14px var(--glow));
  opacity: 0;
}
.wing.left { right: 50%; margin-right: 34%; animation: wing-left 0.45s 0.55s cubic-bezier(0.2, 1.3, 0.4, 1) forwards; }
.wing.right {
  left: 50%; margin-left: 34%;
  background: linear-gradient(270deg, transparent, var(--deep) 60%, var(--main));
  clip-path: polygon(100% 40%, 0 0, 8% 50%, 0 100%, 100% 60%);
  animation: wing-right 0.45s 0.55s cubic-bezier(0.2, 1.3, 0.4, 1) forwards;
}
.lost .wing { display: none; }
@keyframes wing-left { from { opacity: 0; transform: translate(-30vw, -50%); } to { opacity: 0.9; transform: translate(0, -50%); } }
@keyframes wing-right { from { opacity: 0; transform: translate(30vw, -50%); } to { opacity: 0.9; transform: translate(0, -50%); } }
.legend {
  display: inline-block; margin: 1rem 0 0; padding: 0.35rem 1rem; border-radius: 999px;
  font-weight: 900; letter-spacing: 0.25em; color: #f3e8ff;
  background: linear-gradient(90deg, #7c3aed, #c026d3); box-shadow: 0 0 25px rgba(192, 38, 211, 0.7);
  animation: pop 0.4s 1s both;
}
.sub { font-size: 1.2rem; color: #e0dcff; margin: 1rem 0 1.5rem; animation: pop 0.4s 0.9s both; }
.sub b { color: var(--main); text-transform: capitalize; }
.actions { display: flex; gap: 0.75rem; justify-content: center; animation: pop 0.4s 1.2s both; }
.shard {
  position: absolute; top: 50%; left: 50%;
  width: var(--s); height: calc(var(--s) * 2.6);
  background: linear-gradient(var(--main), var(--deep));
  clip-path: polygon(50% 0, 100% 50%, 50% 100%, 0 50%);
  box-shadow: 0 0 10px var(--glow);
  opacity: 0;
  transform: translate(-50%, -50%) rotate(var(--a));
  animation: burst 1.1s var(--t) cubic-bezier(0.1, 0.8, 0.3, 1) forwards;
}
.lost .shard { display: none; }
@keyframes slam {
  0% { transform: scale(4) rotate(-6deg); opacity: 0; filter: blur(12px); }
  70% { transform: scale(0.92) rotate(1deg); opacity: 1; filter: blur(0) drop-shadow(0 0 24px var(--glow)); }
  100% { transform: scale(1) rotate(0); opacity: 1; }
}
@keyframes throb { 50% { transform: scale(1.04); } }
@keyframes flicker { 50% { opacity: 0.4; transform: translateX(4px) skewX(-8deg); } }
@keyframes shine { 0% { background-position: 150% 0; } 60%, 100% { background-position: -100% 0; } }
@keyframes fall {
  0% { transform: translateY(-60vh) rotate(-8deg); opacity: 0; }
  60% { transform: translateY(0) rotate(3deg); opacity: 1; }
  80% { transform: translateY(-12px) rotate(-1deg); }
  100% { transform: translateY(0) rotate(0); opacity: 1; filter: grayscale(0.6); }
}
@keyframes drop { from { transform: translateY(-40px) scale(0.2); opacity: 0; } }
@keyframes pop { from { transform: scale(0.6); opacity: 0; } }
@keyframes flash { 0% { opacity: 0.9; } 100% { opacity: 0; } }
@keyframes rays-in { to { opacity: 0.55; } }
@keyframes spin { to { transform: rotate(360deg); } }
@keyframes shake {
  0%, 100% { transform: translate(0); }
  20% { transform: translate(-10px, 6px); }
  40% { transform: translate(9px, -7px); }
  60% { transform: translate(-6px, -4px); }
  80% { transform: translate(5px, 5px); }
}
@keyframes burst {
  0% { opacity: 1; transform: translate(-50%, -50%) rotate(var(--a)) translateY(0) scale(0.3); }
  70% { opacity: 1; }
  100% { opacity: 0; transform: translate(-50%, -50%) rotate(var(--a)) translateY(calc(var(--d) * -1)) scale(1); }
}
@media (prefers-reduced-motion: reduce) {
  .overlay, .rays, .ring, .title, .title::after, .shard, .emblem, .wing { animation: none !important; }
  .wing { opacity: 0.9; }
  .rays { opacity: 0.3; }
}
</style>
