<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  id: { type: String, default: '' },
  defaultOpen: { type: Boolean, default: false },
  ariaLabel: { type: String, default: '' }
})

const abierto = ref(props.defaultOpen)
const autoId = `ui-accordion-${Math.random().toString(36).slice(2, 9)}`
const baseId = computed(() => props.id || autoId)
const panelId = computed(() => `${baseId.value}-panel`)
const headerId = computed(() => `${baseId.value}-header`)

function alternar() {
  abierto.value = !abierto.value
}
</script>

<template>
  <div class="ui-accordion">
    <button
      :id="headerId"
      type="button"
      class="ui-accordion__header"
      :aria-expanded="abierto"
      :aria-controls="panelId"
      :aria-label="ariaLabel || undefined"
      @click="alternar"
    >
      <span class="ui-accordion__header-content">
        <slot
          name="header"
          :open="abierto"
        />
      </span>
      <span
        class="ui-accordion__chevron"
        :class="{ 'is-open': abierto }"
        aria-hidden="true"
      />
    </button>

    <div
      v-show="abierto"
      :id="panelId"
      class="ui-accordion__panel"
      role="region"
      :aria-labelledby="headerId"
    >
      <slot :open="abierto" />
    </div>
  </div>
</template>

<style scoped>
.ui-accordion {
  width: 100%;
}

.ui-accordion__header {
  width: 100%;
  min-height: 44px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--color-text);
  text-align: left;
}

.ui-accordion__header-content {
  flex: 1;
  min-width: 0;
}

.ui-accordion__chevron {
  width: 44px;
  height: 44px;
  flex: none;
  display: grid;
  place-items: center;
  border-radius: 10px;
  color: var(--color-text-soft);
  transition: background-color .18s ease;
}

.ui-accordion__chevron::before {
  content: '';
  width: 9px;
  height: 9px;
  border-right: 2px solid currentColor;
  border-bottom: 2px solid currentColor;
  transform: rotate(45deg) translate(-1px, -1px);
  transition: transform .2s ease;
}

.ui-accordion__chevron.is-open::before {
  transform: rotate(225deg) translate(-1px, -1px);
}

.ui-accordion__header:hover .ui-accordion__chevron {
  background: var(--color-track);
}

.ui-accordion__panel {
  margin-top: 16px;
  padding-top: 20px;
  border-top: 1px solid var(--color-border-soft);
}
</style>
