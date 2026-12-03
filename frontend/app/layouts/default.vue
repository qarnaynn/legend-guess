<script setup lang="ts">
const { player, logout } = useAuth()
const setup = useSetup()
</script>

<template>
  <div class="shell">
    <header class="bar">
      <NuxtLink to="/" class="brand"><img src="/logo.svg" alt=""> LEGEND GUESS</NuxtLink>
      <nav>
        <NuxtLink to="/">Lobby</NuxtLink>
        <NuxtLink to="/play">Play</NuxtLink>
        <NuxtLink to="/leaderboard">Leaderboard</NuxtLink>
        <NuxtLink to="/profile">Profile</NuxtLink>
        <a href="#" @click.prevent="setup.show()">Settings</a>
      </nav>
      <div v-if="player" class="me">
        <div class="who">
          <strong>{{ player.username }}</strong>
          <small>ID {{ player.game_id }}</small>
        </div>
        <button class="btn ghost" @click="logout">Log out</button>
      </div>
    </header>
    <main class="page"><slot /></main>
  </div>
</template>

<style scoped>
.bar {
  position: sticky;
  top: 0;
  z-index: 10;
  display: flex;
  align-items: center;
  gap: 1.5rem;
  padding: 0.8rem 1.5rem;
  background: rgba(11, 9, 32, 0.85);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--line);
}
.brand { font-weight: 900; letter-spacing: 0.12em; color: var(--text); text-decoration: none; display: flex; gap: 0.5rem; align-items: center; }
.brand img { width: 34px; height: 34px; }
nav { display: flex; gap: 1.2rem; flex: 1; flex-wrap: wrap; }
nav a { color: var(--muted); text-decoration: none; font-weight: 700; }
nav a.router-link-exact-active { color: var(--gold-2); }
.me { display: flex; align-items: center; gap: 0.8rem; }
.who { display: grid; text-align: right; }
.who small { color: var(--cyan); font-family: ui-monospace, monospace; }
.me .btn { padding: 0.5rem 0.9rem; font-size: 0.75rem; }
.page { max-width: 980px; margin: 0 auto; padding: 2rem 1.25rem 4rem; }
@media (max-width: 720px) {
  .bar { flex-wrap: wrap; gap: 0.75rem; }
  .who { display: none; }
}
</style>
