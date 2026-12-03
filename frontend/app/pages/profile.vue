<script setup lang="ts">
useSeoMeta({ title: 'Profile – Legend Guess' })

const { player, refresh } = useAuth()
const username = ref(player.value?.username || '')
const passwords = reactive({ current: '', next: '', confirm: '' })
const nameNote = ref<{ kind: string, text: string } | null>(null)
const passNote = ref<{ kind: string, text: string } | null>(null)
const copied = ref(false)

async function saveUsername() {
  nameNote.value = null
  try {
    await api('/account/username', 'POST', { username: username.value })
    await refresh()
    nameNote.value = { kind: 'ok', text: 'Username saved.' }
  } catch (problem) {
    nameNote.value = { kind: 'error', text: errorText(problem) }
  }
}

async function savePassword() {
  passNote.value = null
  if (passwords.next !== passwords.confirm) {
    passNote.value = { kind: 'error', text: 'The two new passwords are not the same.' }
    return
  }
  try {
    await api('/account/password', 'POST', { current: passwords.current, new: passwords.next })
    Object.assign(passwords, { current: '', next: '', confirm: '' })
    passNote.value = { kind: 'ok', text: 'Password changed. Other devices were logged out.' }
  } catch (problem) {
    passNote.value = { kind: 'error', text: errorText(problem) }
  }
}

async function copyId() {
  if (!player.value) return
  await navigator.clipboard.writeText(player.value.game_id).catch(() => null)
  copied.value = true
  setTimeout(() => (copied.value = false), 1500)
}
</script>

<template>
  <div v-if="player" class="profile">
    <section class="panel">
      <h1>Profile</h1>
      <div class="id">
        <div><span class="muted">In-game ID</span><strong>{{ player.game_id }}</strong></div>
        <button class="btn ghost" @click="copyId">{{ copied ? 'Copied' : 'Copy' }}</button>
      </div>
      <p class="muted">E-mail: {{ player.email }} · Joined {{ player.created_at.slice(0, 10) }}</p>
    </section>

    <section class="panel">
      <h3>Username</h3>
      <p v-if="nameNote" class="message" :class="nameNote.kind">{{ nameNote.text }}</p>
      <form class="inline" @submit.prevent="saveUsername">
        <input v-model="username" class="input" pattern="[A-Za-z0-9_]{3,20}" required>
        <button class="btn">Save</button>
      </form>
    </section>

    <section class="panel">
      <h3>Change password</h3>
      <p v-if="passNote" class="message" :class="passNote.kind">{{ passNote.text }}</p>
      <form @submit.prevent="savePassword">
        <label class="field"><span>Current password</span><PasswordInput v-model="passwords.current" autocomplete="current-password" /></label>
        <label class="field"><span>New password (at least 8 characters)</span><PasswordInput v-model="passwords.next" autocomplete="new-password" /></label>
        <label class="field"><span>Type the new password again</span><PasswordInput v-model="passwords.confirm" autocomplete="new-password" /></label>
        <button class="btn">Change password</button>
      </form>
    </section>
  </div>
</template>

<style scoped>
.profile { display: grid; gap: 1.5rem; max-width: 560px; margin: 0 auto; }
.id { display: flex; justify-content: space-between; align-items: center; gap: 1rem; padding: 1rem; border-radius: 12px; background: #0f0c26; border: 1px solid var(--line); margin-bottom: 1rem; }
.id div { display: grid; }
.id strong { font-family: ui-monospace, monospace; font-size: 1.6rem; color: var(--cyan); letter-spacing: 0.08em; }
.inline { display: flex; gap: 0.6rem; }
</style>
