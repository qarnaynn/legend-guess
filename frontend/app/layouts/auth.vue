<template>
  <div class="auth">
    <div class="logo"><img src="/logo.svg" alt=""><h1>LEGEND GUESS</h1><p>Guess the Mobile Legends hero in 20 questions.</p></div>
    <slot />
  </div>
</template>

<style scoped>
.auth { min-height: 100vh; display: grid; place-content: center; padding: 2rem 1rem; gap: 1.5rem; }
.logo { text-align: center; }
.logo img { width: 84px; height: 84px; filter: drop-shadow(0 0 30px rgba(224, 169, 59, 0.55)); }
.logo h1 { margin: 1rem 0 0.3rem; font-weight: 900; letter-spacing: 0.18em; background: linear-gradient(180deg, var(--gold-2), var(--gold)); -webkit-background-clip: text; background-clip: text; color: transparent; }
.logo p { margin: 0; color: var(--muted); }
</style>
