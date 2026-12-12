<script setup>
import { computed, onMounted, ref } from 'vue'

const props = defineProps({
  score: { type: Number, default: 0 },
  size: { type: Number, default: 180 },
  stroke: { type: Number, default: 14 }
})

const montado = ref(false)

onMounted(() => {
  requestAnimationFrame(() => {
    montado.value = true
  })
})

const valor = computed(() => Math.min(100, Math.max(0, Number(props.score) || 0)))
const color = computed(() => (valor.value >= 70 ? 'var(--color-success)' : valor.value >= 40 ? 'var(--color-warning)' : 'var(--color-danger)'))
const radio = computed(() => (props.size - props.stroke) / 2)
const circunferencia = computed(() => 2 * Math.PI * radio.value)
const offset = computed(() => (montado.value ? circunferencia.value * (1 - valor.value / 100) : circunferencia.value))
</script>

<template>
  <div
    class="score-ring"
    :style="{ width: `${size}px`, height: `${size}px` }"
    role="img"
    :aria-label="`Puntaje ${Math.round(valor)} de 100`"
  >
    <svg
      :width="size"
      :height="size"
      :viewBox="`0 0 ${size} ${size}`"
      aria-hidden="true"
    >
      <circle
        :cx="size / 2"
        :cy="size / 2"
        :r="radio"
        fill="none"
        stroke="var(--color-track)"
        :stroke-width="stroke"
      />
      <circle
        class="score-ring__arc"
        :cx="size / 2"
        :cy="size / 2"
        :r="radio"
        fill="none"
        :stroke="color"
        :stroke-width="stroke"
        stroke-linecap="round"
        :stroke-dasharray="circunferencia"
        :stroke-dashoffset="offset"
        :transform="`rotate(-90 ${size / 2} ${size / 2})`"
      />
    </svg>
    <div class="score-ring__center">
      <strong>{{ Math.round(valor) }}</strong>
      <span>de 100</span>
    </div>
  </div>
</template>

<style scoped>
.score-ring {
  position: relative;
  flex: none;
  display: grid;
  place-items: center;
}

.score-ring svg {
  position: absolute;
  inset: 0;
}

.score-ring__arc {
  transition: stroke-dashoffset .8s cubic-bezier(.22, 1, .36, 1);
}

.score-ring__center {
  display: flex;
  flex-direction: column;
  align-items: center;
  line-height: 1;
}

.score-ring__center strong {
  color: var(--color-text);
  font-size: 44px;
  font-weight: 700;
  letter-spacing: -.04em;
}

.score-ring__center span {
  margin-top: 7px;
  color: var(--color-text-soft);
  font-size: 13px;
}
</style>
