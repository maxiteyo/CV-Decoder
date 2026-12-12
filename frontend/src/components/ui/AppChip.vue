<script setup>
defineProps({
  as: { type: String, default: 'span' },
  variant: { type: String, default: 'neutral' },
  check: { type: Boolean, default: false }
})
</script>

<template>
  <component
    :is="as"
    class="ui-chip"
    :class="`ui-chip--${variant}`"
  >
    <span
      v-if="check"
      class="ui-chip__check"
      aria-hidden="true"
    >✓</span>
    <slot />
  </component>
</template>

<style scoped>
.ui-chip {
  max-width: 100%;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 13px;
  border: 1px solid transparent;
  border-radius: var(--radius-pill);
  font-size: 13px;
  font-weight: 600;
  line-height: 1.15;
  overflow-wrap: anywhere;
}

.ui-chip--success {
  background: var(--color-success-bg);
  color: var(--color-success-text);
}

.ui-chip--danger {
  background: var(--color-danger-bg);
  color: var(--color-danger-text);
}

.ui-chip--warning {
  background: var(--color-warning-bg);
  color: var(--color-warning-text);
}

.ui-chip--info {
  background: rgba(21, 88, 201, .18);
  color: var(--color-blue-text);
}

.ui-chip--neutral {
  background: var(--color-track);
  color: var(--color-text-soft);
}

.ui-chip--dashed {
  background: transparent;
  border-color: rgba(152, 162, 179, .55);
  border-style: dashed;
  color: var(--color-text-soft);
}

.ui-chip__check {
  font-size: 11px;
  line-height: 1;
}
</style>
