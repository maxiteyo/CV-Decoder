<script setup>
import { computed } from 'vue'
import AppChip from './ui/AppChip.vue'
import AppProgressBar from './ui/AppProgressBar.vue'

const props = defineProps({
  requisitos: { type: Object, default: () => ({}) }
})

const grupos = computed(() => {
  const req = props.requisitos || {}
  const obligatoriosCumplidos = req.obligatorios_cumplidos || []
  const obligatoriosFaltantes = req.obligatorios_faltantes || []
  const deseablesCumplidos = req.deseables_cumplidos || []
  const deseablesFaltantes = req.deseables_faltantes || []

  const lista = []

  if (obligatoriosCumplidos.length + obligatoriosFaltantes.length) {
    lista.push({
      key: 'obligatorios',
      label: 'Obligatorios',
      cumplidos: obligatoriosCumplidos,
      faltantes: obligatoriosFaltantes,
      chipVariant: 'danger'
    })
  }

  if (deseablesCumplidos.length + deseablesFaltantes.length) {
    lista.push({
      key: 'deseables',
      label: 'Deseables',
      cumplidos: deseablesCumplidos,
      faltantes: deseablesFaltantes,
      chipVariant: 'warning'
    })
  }

  return lista
})

const beneficios = computed(() => props.requisitos?.beneficios || [])

function total(grupo) {
  return grupo.cumplidos.length + grupo.faltantes.length
}

function porcentaje(grupo) {
  const todo = total(grupo)
  return todo ? Math.round((grupo.cumplidos.length / todo) * 100) : 0
}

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
</script>

<template>
  <div>
    <h2 class="card-title">
      Requisitos de la oferta
    </h2>

    <div
      v-if="!grupos.length"
      class="empty-state"
    >
      No se detectaron requisitos obligatorios ni deseables en la oferta.
    </div>

    <div
      v-for="grupo in grupos"
      :key="grupo.key"
      class="req-group"
    >
      <div class="req-head">
        <h3 class="req-label">
          {{ grupo.label }}
        </h3>
        <span
          class="req-count"
          :style="{ color: color(porcentaje(grupo)) }"
        >
          {{ grupo.cumplidos.length }} de {{ total(grupo) }} cumplidos
        </span>
      </div>

      <AppProgressBar
        :value="porcentaje(grupo)"
        :tone="tono(porcentaje(grupo))"
        :height="8"
      />

      <div
        v-if="grupo.cumplidos.length"
        class="chip-row"
      >
        <span class="chip-row-label">Cumplidos</span>
        <AppChip
          v-for="req in grupo.cumplidos"
          :key="`ok-${grupo.key}-${req}`"
          variant="success"
          check
        >
          {{ req }}
        </AppChip>
      </div>

      <div
        v-if="grupo.faltantes.length"
        class="chip-row"
      >
        <span class="chip-row-label">Faltantes</span>
        <AppChip
          v-for="req in grupo.faltantes"
          :key="`falta-${grupo.key}-${req}`"
          :variant="grupo.chipVariant"
        >
          {{ req }}
        </AppChip>
      </div>

      <p
        v-else
        class="req-ok"
      >
        Sin faltantes detectados.
      </p>
    </div>

    <div
      v-if="beneficios.length"
      class="benefits"
    >
      <div class="benefits-head">
        <h3 class="benefits-title">
          Beneficios
        </h3>
        <span class="benefits-note">No afectan el match</span>
      </div>
      <div class="chip-row">
        <AppChip
          v-for="beneficio in beneficios"
          :key="beneficio"
          variant="neutral"
        >
          {{ beneficio }}
        </AppChip>
      </div>
    </div>
  </div>
</template>

<style scoped>
.empty-state {
  margin-top: 14px;
  color: var(--color-text-soft);
  font-size: 14px;
}

.req-group {
  padding: 18px 0;
  border-top: 1px solid var(--color-border-soft);
}

.req-group:first-of-type {
  margin-top: 16px;
}

.req-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 10px;
}

.req-label {
  margin: 0;
  color: var(--color-text);
  font-size: 14px;
  font-weight: 700;
}

.req-count {
  flex: none;
  font-size: 13px;
  font-weight: 600;
}

.chip-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 12px;
}

.chip-row-label {
  width: 100%;
  color: var(--color-text-soft);
  font-size: 12px;
  font-weight: 600;
  letter-spacing: .04em;
  text-transform: uppercase;
}

.req-ok {
  margin: 12px 0 0;
  color: var(--color-success-text);
  font-size: 13px;
  font-weight: 600;
}

.benefits {
  margin-top: 8px;
  padding-top: 18px;
  border-top: 1px solid var(--color-border-soft);
}

.benefits-head {
  display: flex;
  align-items: baseline;
  gap: 8px;
  flex-wrap: wrap;
}

.benefits-title {
  margin: 0;
  color: var(--color-text);
  font-size: 14px;
  font-weight: 700;
}

.benefits-note {
  color: var(--color-text-soft);
  font-size: 12px;
}
</style>
