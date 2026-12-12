<script setup>
defineProps({
  variant: { type: String, default: 'primary' },
  size: { type: String, default: 'md' },
  type: { type: String, default: 'button' },
  disabled: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
  block: { type: Boolean, default: false },
  iconOnly: { type: Boolean, default: false }
})

defineEmits(['click'])
</script>

<template>
  <button
    :type="type"
    class="ui-button"
    :class="[
      `ui-button--${variant}`,
      `ui-button--${size}`,
      {
        'ui-button--block': block,
        'ui-button--icon': iconOnly
      }
    ]"
    :disabled="disabled || loading"
    :aria-busy="loading || undefined"
    @click="$emit('click', $event)"
  >
    <span
      v-if="loading"
      class="ui-button__spinner"
      aria-hidden="true"
    />
    <span
      v-else-if="$slots.icon"
      class="ui-button__icon"
      aria-hidden="true"
    >
      <slot name="icon" />
    </span>
    <span
      v-if="$slots.default"
      class="ui-button__label"
    >
      <slot />
    </span>
  </button>
</template>

<style scoped>
.ui-button {
  min-height: 44px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 0 18px;
  border: 1px solid transparent;
  border-radius: 11px;
  font-size: 14px;
  font-weight: 600;
  line-height: 1;
  white-space: nowrap;
  transition: background-color .18s ease, border-color .18s ease, color .18s ease, box-shadow .18s ease;
}

.ui-button--lg {
  min-height: 52px;
  padding: 0 24px;
  font-size: 16px;
}

.ui-button--icon {
  width: 44px;
  min-width: 44px;
  padding: 0;
}

.ui-button--block {
  width: 100%;
}

.ui-button--primary {
  background: var(--color-lime);
  color: #030407;
}

.ui-button--primary:hover:not(:disabled) {
  background: var(--color-lime-hover);
}

.ui-button--primary:disabled:not([aria-busy="true"]) {
  background: var(--color-track);
  color: var(--color-text-soft);
}

.ui-button--primary[aria-busy="true"] {
  background: var(--color-lime);
  color: #030407;
}

.ui-button--secondary {
  background: var(--color-surface);
  border-color: var(--color-border);
  color: var(--color-blue-text);
}

.ui-button--secondary:hover:not(:disabled) {
  background: var(--color-primary-soft);
  border-color: var(--color-primary);
}

.ui-button--secondary:disabled {
  border-color: var(--color-border);
  color: var(--color-text-soft);
  opacity: .7;
}

.ui-button--ghost {
  background: transparent;
  color: var(--color-text-soft);
}

.ui-button--ghost:hover:not(:disabled) {
  background: var(--color-track);
  color: var(--color-text);
}

.ui-button--ghost:disabled {
  opacity: .55;
}

.ui-button__icon {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
}

.ui-button__spinner {
  width: 16px;
  height: 16px;
  flex: none;
  border: 2px solid rgba(3, 4, 7, .3);
  border-top-color: #030407;
  border-radius: 50%;
  animation: spin .7s linear infinite;
}

.ui-button--secondary .ui-button__spinner,
.ui-button--ghost .ui-button__spinner {
  border-color: rgba(169, 200, 255, .25);
  border-top-color: var(--color-blue-text);
}
</style>
