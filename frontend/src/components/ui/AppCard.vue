<script setup>
defineProps({
  as: { type: String, default: 'section' },
  padded: { type: Boolean, default: true }
})
</script>

<template>
  <component
    :is="as"
    class="ui-card"
    :class="{ 'ui-card--flush': !padded }"
  >
    <slot />
  </component>
</template>

<style scoped>
.ui-card {
  min-width: 0;
  padding: 24px;
  background: var(--color-surface);
  border: 1px solid var(--color-border-soft);
  border-radius: var(--radius-card);
  box-shadow: var(--shadow-card);
}

.ui-card--flush {
  padding: 0;
}

@media (min-width: 900px) {
  .ui-card {
    padding: 28px;
  }
}
</style>
