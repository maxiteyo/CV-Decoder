<script setup>
import { computed } from 'vue'
import AppChip from './ui/AppChip.vue'

const props = defineProps({
  evidencia: { type: Object, default: () => ({}) }
})

const experiencia = computed(() => props.evidencia?.en_experiencia || [])
const otraEvidencia = computed(() => {
  const unicas = new Set([
    ...(props.evidencia?.en_resumen || []),
    ...(props.evidencia?.en_educacion || [])
  ])
  return [...unicas]
})
const soloLista = computed(() => props.evidencia?.solo_en_lista || [])
const total = computed(() => experiencia.value.length + otraEvidencia.value.length + soloLista.value.length)
const confianza = computed(() => props.evidencia?.confianza || '')
</script>

<template>
  <div>
    <h2 class="card-title">
      Habilidades detectadas
    </h2>

    <div
      v-if="!total"
      class="empty-state"
    >
      No se detectaron habilidades en el CV.
    </div>

    <div
      v-if="experiencia.length"
      class="skill-group"
    >
      <div class="skill-head">
        <h3 class="skill-title">
          Con evidencia en experiencia
        </h3>
        <span class="skill-count">{{ experiencia.length }}</span>
      </div>
      <div class="chip-row">
        <AppChip
          v-for="skill in experiencia"
          :key="`exp-${skill}`"
          variant="success"
          check
        >
          {{ skill }}
        </AppChip>
      </div>
    </div>

    <div
      v-if="otraEvidencia.length"
      class="skill-group"
    >
      <div class="skill-head">
        <h3 class="skill-title">
          También en resumen o educación
        </h3>
        <span class="skill-count">{{ otraEvidencia.length }}</span>
      </div>
      <div class="chip-row">
        <AppChip
          v-for="skill in otraEvidencia"
          :key="`otra-${skill}`"
          variant="success"
          check
        >
          {{ skill }}
        </AppChip>
      </div>
    </div>

    <div
      v-if="soloLista.length"
      class="skill-group"
    >
      <div class="skill-head">
        <h3 class="skill-title">
          Solo en lista, sin respaldo
        </h3>
        <span class="skill-count">{{ soloLista.length }}</span>
      </div>
      <div class="chip-row">
        <AppChip
          v-for="skill in soloLista"
          :key="`lista-${skill}`"
          variant="dashed"
        >
          {{ skill }}
        </AppChip>
      </div>
    </div>

    <div
      v-if="confianza"
      class="confidence"
    >
      <span
        class="confidence-dot"
        :class="`is-${confianza}`"
        aria-hidden="true"
      />
      Confianza en extracción:
      <strong>{{ confianza }}</strong>
    </div>
  </div>
</template>

<style scoped>
.empty-state {
  margin-top: 14px;
  color: var(--color-text-soft);
  font-size: 14px;
}

.skill-group {
  padding: 18px 0;
  border-top: 1px solid var(--color-border-soft);
}

.skill-group:first-of-type {
  margin-top: 16px;
}

.skill-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 10px;
}

.skill-title {
  margin: 0;
  color: var(--color-text);
  font-size: 14px;
  font-weight: 700;
}

.skill-count {
  flex: none;
  min-width: 24px;
  padding: 2px 8px;
  border-radius: var(--radius-pill);
  background: var(--color-track);
  color: var(--color-text-soft);
  font-size: 12px;
  font-weight: 600;
  text-align: center;
}

.chip-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.confidence {
  display: flex;
  align-items: center;
  gap: 7px;
  margin-top: 6px;
  padding-top: 16px;
  border-top: 1px solid var(--color-border-soft);
  color: var(--color-text-soft);
  font-size: 13px;
}

.confidence strong {
  color: var(--color-text);
}

.confidence-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--color-text-soft);
}

.confidence-dot.is-alta {
  background: var(--color-success);
}

.confidence-dot.is-baja {
  background: var(--color-warning);
}
</style>
