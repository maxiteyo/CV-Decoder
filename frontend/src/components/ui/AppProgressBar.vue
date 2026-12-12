<script setup>
import { computed, onMounted, ref } from 'vue'

const props = defineProps({
  value: { type: Number, default: 0 },
  tone: { type: String, default: 'auto' },
  height: { type: Number, default: 8 },
  animate: { type: Boolean, default: true }
})

const montado = ref(!props.animate)

onMounted(() => {
  if (props.animate) {
    requestAnimationFrame(() => {
      montado.value = true
    })
  }
})

const valor = computed(() => Math.min(100, Math.max(0, Number(props.value) || 0)))
const tonoAuto = computed(() => (valor.value >= 70 ? 'success' : valor.value >= 40 ? 'warning' : 'danger'))
const tono = computed(() => (props.tone === 'auto' ? tonoAuto.value : props.tone))
const color = computed(() => ({
  success: 'var(--color-success)',
  warning: 'var(--color-warning)',
  danger: 'var(--color-danger)',
  primary: 'var(--color-primary)',
  neutral: 'var(--color-text-soft)'
}[tono.value] || 'var(--color-primary)'))
const ancho = computed(() => (montado.value ? valor.value : 0))
</script>

<template>
  <div
    class="ui-progress"
    :style="{ height: `${height}px` }"
    role="progressbar"
    :aria-valuenow="Math.round(valor)"
    aria-valuemin="0"
    aria-valuemax="100"
  >
    <div
      class="ui-progress__fill"
      :style="{
        width: `${ancho}%`,
        background: color,
        transition: animate ? 'width .8s cubic-bezier(.22, 1, .36, 1)' : 'none'
      }"
    />
  </div>
</template>

<style scoped>
.ui-progress {
  width: 100%;
  overflow: hidden;
  border-radius: var(--radius-pill);
  background: var(--color-track);
}

.ui-progress__fill {
  height: 100%;
  border-radius: var(--radius-pill);
}
</style>
