<script setup lang="ts">
defineProps<{ label: string, value: string | number }>()
</script>

<template>
  <div class="stat">
    <span>{{ label }}</span>
    <strong>{{ value }}</strong>
  </div>
</template>

<style scoped>
.stat {
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid var(--line);
  border-radius: 12px;
  padding: 1rem;
  display: grid;
  gap: 0.3rem;
}
span { color: var(--muted); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.08em; }
strong { font-size: 1.6rem; color: var(--gold-2); }
</style>
