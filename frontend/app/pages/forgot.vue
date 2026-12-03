<script setup lang="ts">
definePageMeta({ layout: 'auth' })
useSeoMeta({ title: 'Forgot password – Legend Guess' })

const email = ref('')
const sent = ref(false)
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  busy.value = true
  try {
    await api('/auth/forgot', 'POST', { email: email.value })
    sent.value = true
  } catch (problem) {
    error.value = errorText(problem)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="panel card">
    <h2>Forgot password</h2>
    <p v-if="sent" class="message ok">If this e-mail has an account, a reset link is on its way. It works once, for 30 minutes.</p>
    <template v-else>
      <p class="muted">Enter your e-mail and we will send you a link to choose a new password.</p>
      <p v-if="error" class="message error">{{ error }}</p>
      <form @submit.prevent="submit">
        <label class="field"><span>E-mail</span><input v-model="email" class="input" type="email" autocomplete="email" required></label>
        <button class="btn wide" :disabled="busy">Send reset link</button>
      </form>
    </template>
    <p class="links"><NuxtLink to="/login">Back to log in</NuxtLink></p>
  </section>
</template>

<style scoped>
.card { width: min(420px, 92vw); }
.wide { width: 100%; }
.links { text-align: center; margin: 1rem 0 0; }
</style>
