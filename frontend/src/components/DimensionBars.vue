<script setup>
defineProps({
  dimensiones: { type: Array, required: true }
})
</script>

<template>
  <div>
    <h4 style="margin: 0 0 1rem; font-size: 0.875rem; font-weight: 600; color: var(--text-color-secondary); text-transform: uppercase; letter-spacing: 0.05em;">
      Detalle por dimensión
    </h4>
    <div
      v-for="dim in dimensiones"
      :key="dim.key"
      class="dimension-bar"
    >
      <div class="dimension-label">
        <span
          class="dimension-name"
          style="display: flex; align-items: center; gap: 0.5rem;"
        >
          <span
            :style="{ color: dim.color }"
            class="pi"
            :class="dim.icon"
          />
          {{ dim.label }}
        </span>
        <span class="dimension-value">{{ dim.value.toFixed(1) }}</span>
      </div>
      <ProgressBar
        :value="dim.value"
        :show-value="false"
        :style="{ '--progress-bar-background': dim.color }"
        style="height: 8px; border-radius: 4px;"
      />
      <div
        v-if="dim.detalle && Object.keys(dim.detalle).length"
        style="margin-top: 0.5rem; font-size: 0.75rem; color: var(--text-color-secondary);"
      >
        <span
          v-for="(v, k) in dim.detalle"
          :key="k"
          style="margin-right: 1rem;"
        >
          {{ k }}: {{ typeof v === 'number' ? v.toFixed(1) : v }}
        </span>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Estilos para ProgressBar de PrimeVue con color custom */
:deep(.p-progressbar) {
  background: var(--surface-border);
  border-radius: 4px;
  overflow: hidden;
}

:deep(.p-progressbar-value) {
  background: var(--progress-bar-background, var(--primary-color));
  transition: width 0.5s ease-out;
}
</style>