<script setup lang="ts">
definePageMeta({ layout: 'auth' })
useSeoMeta({ title: 'New password – Legend Guess' })

const route = useRoute()
const token = computed(() => String(route.query.token || ''))
const form = reactive({ password: '', confirm: '' })
const done = ref(false)
const error = ref('')
const busy = ref(false)

async function submit() {
  error.value = ''
  if (form.password !== form.confirm) {
    error.value = 'The two passwords are not the same.'
    return
  }
  busy.value = true
  try {
    await api('/auth/reset', 'POST', { token: token.value, password: form.password })
    done.value = true
    useAuth().player.value = null
    await useRouter().replace({ query: {} })
  } catch (problem) {
    error.value = errorText(problem)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="panel card">
    <h2>Choose a new password</h2>
    <p v-if="done" class="message ok">Your password was changed. Please log in again.</p>
    <p v-else-if="!token" class="message error">This link is not complete. Ask for a new one.</p>
    <template v-else>
      <p v-if="error" class="message error">{{ error }}</p>
      <form @submit.prevent="submit">
        <label class="field"><span>New password (at least 8 characters)</span><PasswordInput v-model="form.password" autocomplete="new-password" /></label>
        <label class="field"><span>Type it again</span><PasswordInput v-model="form.confirm" autocomplete="new-password" /></label>
        <button class="btn wide" :disabled="busy">Save new password</button>
      </form>
    </template>
    <p class="links"><NuxtLink to="/login">Go to log in</NuxtLink> · <NuxtLink to="/forgot">Ask for a new link</NuxtLink></p>
  </section>
</template>

<style scoped>
.card { width: min(420px, 92vw); }
.wide { width: 100%; }
.links { text-align: center; margin: 1rem 0 0; }
</style>
