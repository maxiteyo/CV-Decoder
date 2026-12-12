<script setup>
import AppProgressBar from './ui/AppProgressBar.vue'

defineProps({
  dimensiones: { type: Array, required: true }
})

function tono(valor) {
  if (valor >= 70) return 'success'
  if (valor >= 40) return 'warning'
  return 'danger'
}

function color(valor) {
  if (valor >= 70) return 'var(--color-success-text)'
  if (valor >= 40) return 'var(--color-warning-text)'
  return 'var(--color-danger-text)'
}

function detalleResumen(detalle) {
  if (!detalle || typeof detalle !== 'object') return ''
  return Object.entries(detalle)
    .filter(([, valor]) => valor !== null && valor !== undefined && valor !== '')
    .map(([clave, valor]) => `${clave}: ${Array.isArray(valor) ? valor.join(', ') : valor}`)
    .join(' · ')
}
</script>

<template>
  <div class="dimension-list">
    <div
      v-for="dim in dimensiones"
      :key="dim.key"
      class="dimension-row"
      :title="detalleResumen(dim.detalle)"
    >
      <div class="dimension-meta">
        <span class="dimension-name">{{ dim.label }}</span>
        <strong
          class="dimension-value"
          :style="{ color: color(dim.value) }"
        >
          {{ Math.round(dim.value) }}
        </strong>
      </div>
      <AppProgressBar
        :value="dim.value"
        :tone="tono(dim.value)"
        :height="8"
      />
    </div>
  </div>
</template>

<style scoped>
.dimension-list {
  display: flex;
  flex-direction: column;
  gap: 20px;
}

.dimension-row {
  min-width: 0;
}

.dimension-meta {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 8px;
}

.dimension-name {
  color: var(--color-text);
  font-size: 14px;
  font-weight: 600;
}

.dimension-value {
  flex: none;
  font-size: 14px;
  font-weight: 700;
}
</style>
