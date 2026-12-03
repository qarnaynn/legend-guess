<script setup lang="ts">
const model = defineModel<string>({ default: '' })
withDefaults(defineProps<{ autocomplete?: string, required?: boolean, placeholder?: string }>(), { required: true, placeholder: '' })
const shown = ref(false)
</script>

<template>
  <div class="password">
    <input v-model="model" class="input" :type="shown ? 'text' : 'password'" :autocomplete="autocomplete" :required="required" :placeholder="placeholder">
    <button type="button" :aria-label="shown ? 'Hide password' : 'Show password'" @click="shown = !shown">
      {{ shown ? 'HIDE' : 'SHOW' }}
    </button>
  </div>
</template>
