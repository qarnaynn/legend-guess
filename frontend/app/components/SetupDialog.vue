<script setup lang="ts">
const { status, open, reason, close } = useSetup()
const form = reactive({ key: '', model: '', address: '', password: '', server: '', port: '' })
const advanced = ref(false)
const other = ref(false)
const keyOk = ref(false)
const mailOk = ref(false)
const busy = ref('')
const error = ref('')
const note = ref('')

const hasSavedKey = computed(() => Boolean(status.value?.key))
const canSave = computed(() => keyOk.value || (hasSavedKey.value && !reason.value && !form.key && !form.model))
const guessed = computed(() => {
  const domain = form.address.split('@')[1]?.toLowerCase() || ''
  if (['gmail.com', 'googlemail.com'].includes(domain)) return 'Gmail'
  if (['outlook.com', 'hotmail.com', 'live.com'].includes(domain)) return 'Outlook'
  if (domain === 'yahoo.com') return 'Yahoo'
  return ''
})

watch(open, (value) => {
  if (!value) return
  Object.assign(form, { key: '', model: status.value?.model || '', address: status.value?.email || '', password: '', server: '', port: '' })
  keyOk.value = false
  mailOk.value = false
  error.value = ''
  note.value = ''
}, { immediate: true })

watch(() => [form.key, form.model], () => { keyOk.value = false })
watch(() => [form.address, form.password, form.server, form.port], () => { mailOk.value = false })

function mailBody() {
  return { address: form.address, password: form.password, server: other.value ? form.server : '', port: other.value && form.port ? Number(form.port) : null }
}

async function call(name: string, path: string, body: object) {
  busy.value = name
  error.value = ''
  note.value = ''
  try {
    return await $fetch<SetupStatus & { ok?: boolean }>(`/api/setup/${path}`, { method: 'POST', body })
  } catch (problem) {
    error.value = errorText(problem)
    return null
  } finally {
    busy.value = ''
  }
}

async function testKey() {
  if (await call('key', 'test-key', { key: form.key, model: form.model })) {
    keyOk.value = true
    note.value = 'Key works.'
  }
}

async function testMail() {
  if (await call('mail', 'test-email', mailBody())) {
    mailOk.value = true
    note.value = `Test email sent to ${form.address}.`
  }
}

async function save(skipEmail: boolean) {
  const body = { key: form.key, model: form.model, skip_email: skipEmail, ...(skipEmail ? {} : mailBody()) }
  const found = await call('save', 'save', body)
  if (!found) return
  status.value = found
  reason.value = ''
  open.value = false
}
</script>

<template>
  <div v-if="open" class="veil" role="dialog" aria-modal="true" aria-labelledby="setup-title">
    <section class="panel box">
      <header>
        <h2 id="setup-title">Game settings</h2>
        <button v-if="!status?.needed" class="x" aria-label="Close" @click="close">✕</button>
      </header>
      <p v-if="reason" class="message error">{{ reason }}</p>
      <p v-if="error" class="message error">{{ error }}</p>
      <p v-else-if="note" class="message ok">{{ note }}</p>

      <h3>OpenAI API key <small>required</small></h3>
      <p class="muted small">The game uses your own key. OpenAI charges your account for each game. <a href="https://platform.openai.com/api-keys" target="_blank" rel="noopener">Where do I get a key?</a></p>
      <label class="field">
        <span>API key{{ hasSavedKey ? ` (saved: ${status?.key})` : '' }}</span>
        <PasswordInput v-model="form.key" :required="false" autocomplete="off" :placeholder="hasSavedKey ? 'Leave empty to keep the saved key' : 'sk-...'" />
      </label>
      <button type="button" class="link" @click="advanced = !advanced">{{ advanced ? '▾' : '▸' }} Advanced</button>
      <label v-if="advanced" class="field">
        <span>Model</span>
        <input v-model="form.model" class="input" :placeholder="status?.default_model || 'gpt-6-luna'">
      </label>
      <button class="btn violet" :disabled="busy !== '' || (!form.key && !hasSavedKey)" @click="testKey">
        {{ busy === 'key' ? 'Testing…' : keyOk ? 'Key works ✓' : 'Test key' }}
      </button>

      <h3>Email <small>optional</small></h3>
      <p class="muted small">Only needed if you want <b>Forgot password</b> to work. Use an <b>app password</b>, not your normal email password (Gmail: Google Account → Security → 2-Step Verification → App passwords). Without email, a forgotten password cannot be recovered.</p>
      <label class="field">
        <span>Email address{{ guessed ? ` (${guessed})` : '' }}</span>
        <input v-model="form.address" class="input" type="email" autocomplete="email">
      </label>
      <label class="field">
        <span>Email app password</span>
        <PasswordInput v-model="form.password" :required="false" autocomplete="off" :placeholder="status?.email_ready ? 'Leave empty to keep the saved one' : ''" />
      </label>
      <button type="button" class="link" @click="other = !other">{{ other ? '▾' : '▸' }} Other provider</button>
      <div v-if="other" class="pair">
        <label class="field"><span>Server</span><input v-model="form.server" class="input" placeholder="smtp.example.com"></label>
        <label class="field"><span>Port</span><input v-model="form.port" class="input" inputmode="numeric" placeholder="465"></label>
      </div>
      <button class="btn ghost" :disabled="busy !== '' || !form.address" @click="testMail">
        {{ busy === 'mail' ? 'Sending…' : mailOk ? 'Email works ✓' : 'Test email' }}
      </button>

      <footer>
        <button class="btn ghost" :disabled="!canSave || busy !== ''" @click="save(true)">Skip email</button>
        <button class="btn" :disabled="!canSave || busy !== ''" @click="save(false)">{{ busy === 'save' ? 'Saving…' : 'Save and play' }}</button>
      </footer>
    </section>
  </div>
</template>

<style scoped>
.veil { position: fixed; inset: 0; z-index: 80; display: grid; place-items: center; padding: 1rem; background: rgba(3, 6, 18, 0.82); backdrop-filter: blur(4px); overflow-y: auto; }
.box { width: min(520px, 100%); max-height: 94vh; overflow-y: auto; }
header { display: flex; justify-content: space-between; align-items: center; }
h3 { margin: 1.3rem 0 0.3rem; font-size: 1rem; color: var(--gold-2); }
h3 small { color: var(--muted); font-weight: 600; margin-left: 0.4rem; }
.small { font-size: 0.85rem; margin: 0 0 0.8rem; }
.x { background: none; border: 0; color: var(--muted); font-size: 1.2rem; cursor: pointer; }
.link { display: block; background: none; border: 0; color: var(--cyan); cursor: pointer; padding: 0; margin: -0.4rem 0 0.8rem; font-size: 0.85rem; }
.pair { display: grid; grid-template-columns: 2fr 1fr; gap: 0.6rem; }
footer { display: flex; justify-content: flex-end; gap: 0.6rem; margin-top: 1.5rem; padding-top: 1rem; border-top: 1px solid var(--line); }
.message.ok { background: rgba(52, 211, 153, 0.12); color: #6ee7b7; border: 1px solid rgba(52, 211, 153, 0.35); }
</style>
