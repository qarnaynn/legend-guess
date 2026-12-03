<script setup lang="ts">
definePageMeta({ layout: 'auth' })
useSeoMeta({ title: 'Log in – Legend Guess' })

const { login, register } = useAuth()
const setup = useSetup()
const mode = ref<'login' | 'register'>('login')
const form = reactive({ email: '', username: '', password: '', confirm: '' })
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  if (mode.value === 'register' && form.password !== form.confirm) {
    error.value = 'The two passwords are not the same.'
    return
  }
  busy.value = true
  try {
    if (mode.value === 'login') await login(form.email, form.password)
    else await register(form.email, form.username, form.password)
    await navigateTo('/')
  } catch (problem) {
    error.value = errorText(problem)
  } finally {
    busy.value = false
  }
}

function switchTo(next: 'login' | 'register') {
  mode.value = next
  error.value = ''
}
</script>

<template>
  <section class="panel card">
    <div class="tabs">
      <button :class="{ on: mode === 'login' }" @click="switchTo('login')">Log in</button>
      <button :class="{ on: mode === 'register' }" @click="switchTo('register')">Create account</button>
    </div>
    <p v-if="error" class="message error">{{ error }}</p>
    <form @submit.prevent="submit">
      <label class="field"><span>E-mail</span><input v-model="form.email" class="input" type="email" autocomplete="email" required></label>
      <label v-if="mode === 'register'" class="field">
        <span>Username (3–20 letters, numbers or _)</span>
        <input v-model="form.username" class="input" autocomplete="username" pattern="[A-Za-z0-9_]{3,20}" required>
      </label>
      <label class="field">
        <span>Password{{ mode === 'register' ? ' (at least 8 characters)' : '' }}</span>
        <PasswordInput v-model="form.password" :autocomplete="mode === 'login' ? 'current-password' : 'new-password'" />
      </label>
      <label v-if="mode === 'register'" class="field">
        <span>Type the password again</span>
        <PasswordInput v-model="form.confirm" autocomplete="new-password" />
      </label>
      <button class="btn wide" :disabled="busy">{{ mode === 'login' ? 'Log in' : 'Create account' }}</button>
    </form>
    <p v-if="mode === 'login' && setup.status.value?.email_ready" class="links"><NuxtLink to="/forgot">Forgot password?</NuxtLink></p>
    <p v-else-if="mode === 'login'" class="links muted">Password reset is off. Add an email in <a href="#" @click.prevent="setup.show()">Settings</a>.</p>
    <p v-if="mode === 'register'" class="links muted">You get a unique in-game ID when your account is created.</p>
    <p v-if="mode === 'register' || setup.status.value?.email_ready" class="links"><a href="#" @click.prevent="setup.show()">Settings</a></p>
  </section>
</template>

<style scoped>
.card { width: min(420px, 92vw); }
.tabs { display: grid; grid-template-columns: 1fr 1fr; gap: 0.4rem; margin-bottom: 1.2rem; background: #0f0c26; padding: 0.3rem; border-radius: 12px; }
.tabs button { border: 0; padding: 0.65rem; border-radius: 9px; background: transparent; color: var(--muted); font-weight: 800; cursor: pointer; }
.tabs button.on { background: var(--panel-2); color: var(--gold-2); }
.wide { width: 100%; }
.links { text-align: center; margin: 1rem 0 0; font-size: 0.9rem; }
</style>
