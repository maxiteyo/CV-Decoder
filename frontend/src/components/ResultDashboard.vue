<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import DimensionBars from './DimensionBars.vue'
import SkillEvidence from './SkillEvidence.vue'
import RequirementsPanel from './RequirementsPanel.vue'
import TechnicalDetails from './TechnicalDetails.vue'
import AppButton from './ui/AppButton.vue'
import AppCard from './ui/AppCard.vue'
import AppChip from './ui/AppChip.vue'
import ScoreRing from './ui/ScoreRing.vue'

const props = defineProps({
  data: { type: Object, required: true }
})

const emit = defineEmits(['reiniciar'])

const d = computed(() => props.data)
const menuAbierto = ref(false)
const menuRef = ref(null)

const puntaje = computed(() => Number(d.value?.puntaje_match) || 0)
const tono = computed(() => (puntaje.value >= 70 ? 'success' : puntaje.value >= 40 ? 'warning' : 'danger'))
const nivelVisual = computed(() => (puntaje.value >= 70 ? 'alto' : puntaje.value >= 40 ? 'medio' : 'bajo'))
const badgeLabel = computed(() => `Match ${nivelVisual.value}`)
const scorer = computed(() => d.value?.metadatos?.scorer || 'no informado')
const capMatch = computed(() => d.value?.requisitos?.cap_match)
const alertas = computed(() => d.value?.alertas || [])
const tieneKeywordStuffing = computed(() => alertas.value.includes('POSIBLE_KEYWORD_STUFFING'))
const superaCap = computed(() => (
  capMatch.value !== null &&
  capMatch.value !== undefined &&
  puntaje.value > Number(capMatch.value) + 0.05
))

const faltantesObligatorios = computed(() => d.value?.requisitos?.obligatorios_faltantes || [])
const faltantesDeseables = computed(() => d.value?.requisitos?.deseables_faltantes || [])

const titulo = computed(() => {
  if (puntaje.value >= 70) return 'Tu CV cubre la mayor parte de lo que pide esta oferta'
  if (puntaje.value >= 40) return 'Tu CV encaja parcialmente con esta oferta'
  return 'Tu CV cubre muy pocos requisitos de esta oferta'
})

const causa = computed(() => {
  const obligatorios = faltantesObligatorios.value.length
  if (obligatorios) {
    const sustantivo = obligatorios === 1 ? 'requisito obligatorio' : 'requisitos obligatorios'
    return `La oferta pide ${obligatorios} ${sustantivo} que no aparecen con evidencia en tu CV: ${listaNatural(faltantesObligatorios.value, 3)}.`
  }

  const deseables = faltantesDeseables.value.length
  if (deseables) {
    return `Los requisitos obligatorios están cubiertos. Todavía faltan ${deseables} deseables, como ${listaNatural(faltantesDeseables.value, 2)}.`
  }

  return 'El CV cubre los requisitos obligatorios y las habilidades principales de la oferta.'
})

const accion = computed(() => {
  if (faltantesObligatorios.value.length) {
    return `Agregá evidencia concreta de ${listaNatural(faltantesObligatorios.value, 3)} en tu experiencia o en logros medibles.`
  }
  if (faltantesDeseables.value.length) {
    return `Sumá ejemplos de ${listaNatural(faltantesDeseables.value, 2)} para diferenciarte de otros postulantes.`
  }
  return 'Mantené el CV como está y postulá: no hay faltantes obligatorios detectados.'
})

const dimensiones = computed(() => {
  const dim = d.value?.dimensiones
  if (!dim) return []
  return [
    { key: 'parseabilidad', label: 'Parseabilidad', value: dim.parseabilidad?.puntaje ?? 0, detalle: dim.parseabilidad?.detalle || {} },
    { key: 'secciones', label: 'Secciones', value: dim.secciones?.puntaje ?? 0, detalle: dim.secciones?.detalle || {} },
    { key: 'keyword_gap', label: 'Brecha', value: dim.keyword_gap?.puntaje ?? 0, detalle: dim.keyword_gap || {} },
    { key: 'similitud', label: 'Similitud', value: dim.similitud?.puntaje ?? 0, detalle: dim.similitud?.detalle || {} }
  ]
})

const chartData = computed(() => ({
  labels: dimensiones.value.map(dim => dim.label),
  datasets: [{
    label: 'Puntaje (0-100)',
    data: dimensiones.value.map(dim => dim.value),
    backgroundColor: 'rgba(212, 255, 36, .16)',
    borderColor: '#D4FF24',
    borderWidth: 2,
    pointBackgroundColor: '#D4FF24',
    pointBorderColor: '#030407',
    pointBorderWidth: 2,
    pointRadius: 4,
    pointHoverRadius: 6,
    fill: true
  }]
}))

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  animation: { duration: 800 },
  scales: {
    r: {
      beginAtZero: true,
      min: 0,
      max: 100,
      angleLines: { color: '#263044' },
      grid: { color: '#263044' },
      pointLabels: {
        color: '#98A2B3',
        font: { family: 'Inter', size: 12, weight: '600' }
      },
      ticks: { display: false }
    }
  },
  plugins: {
    legend: { display: false },
    tooltip: {
      backgroundColor: '#0B0F1A',
      borderColor: '#263044',
      borderWidth: 1,
      titleColor: '#F1F5F9',
      bodyColor: '#F1F5F9',
      callbacks: {
        label: ctx => `${ctx.dataset.label}: ${Math.round(ctx.raw)}`
      }
    }
  }
}

function listaNatural(items, maximo) {
  const visibles = items.slice(0, maximo)
  const resto = items.length - visibles.length
  if (!visibles.length) return ''
  if (!resto) return visibles.join(', ')
  return `${visibles.join(', ')} y ${resto} más`
}

function alternarMenu() {
  menuAbierto.value = !menuAbierto.value
}

function cerrarMenuFuera(event) {
  if (menuRef.value && !menuRef.value.contains(event.target)) {
    menuAbierto.value = false
  }
}

function descargarJSON() {
  const blob = new Blob([JSON.stringify(props.data, null, 2)], {
    type: 'application/json'
  })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `cv-decoder-resultado-${Date.now()}.json`
  a.click()
  URL.revokeObjectURL(url)
  menuAbierto.value = false
}

function abrirSwagger() {
  window.open('/docs', '_blank', 'noopener')
  menuAbierto.value = false
}

onMounted(() => document.addEventListener('click', cerrarMenuFuera))
onBeforeUnmount(() => document.removeEventListener('click', cerrarMenuFuera))
</script>

<template>
  <div class="result-view">
    <div class="result-topbar">
      <div>
        <h1 class="page-title">
          Resultado del diagnóstico
        </h1>
        <p class="page-subtitle">
          Una lectura rápida del encaje entre tu CV y la oferta.
        </p>
      </div>

      <div class="result-actions">
        <AppButton @click="emit('reiniciar')">
          <template #icon>
            +
          </template>
          Nuevo análisis
        </AppButton>

        <div
          ref="menuRef"
          class="menu-wrap"
          @keydown.esc="menuAbierto = false"
        >
          <AppButton
            variant="secondary"
            icon-only
            aria-label="Más acciones"
            aria-haspopup="menu"
            :aria-expanded="menuAbierto"
            @click="alternarMenu"
          >
            <span class="menu-dots">⋯</span>
          </AppButton>

          <div
            v-if="menuAbierto"
            class="actions-menu"
            role="menu"
          >
            <button
              type="button"
              role="menuitem"
              @click="descargarJSON"
            >
              Descargar JSON
            </button>
            <button
              type="button"
              role="menuitem"
              @click="abrirSwagger"
            >
              Ver en Swagger
            </button>
          </div>
        </div>
      </div>
    </div>

    <div class="view-stack">
      <AppCard class="score-card">
        <div class="score-hero">
          <ScoreRing :score="puntaje" />

          <div class="score-copy">
            <AppChip
              class="match-chip"
              :variant="tono"
            >
              {{ badgeLabel }}
            </AppChip>
            <h2 class="score-title">
              {{ titulo }}
            </h2>
            <p class="score-cause">
              {{ causa }}
            </p>

            <p class="score-meta">
              Scorer: <strong>{{ scorer }}</strong>
            </p>

            <div
              v-if="tieneKeywordStuffing || superaCap"
              class="score-warning"
              role="status"
            >
              <strong>Advertencia</strong>
              <p v-if="superaCap">
                El puntaje ({{ puntaje }}) supera el tope por requisitos
                faltantes ({{ capMatch }}). El diagnóstico no es consistente;
                revisá los requisitos o usá el scorer heurístico.
              </p>
              <p v-if="tieneKeywordStuffing">
                Se detectaron habilidades de la oferta solo en la lista de
                skills, sin evidencia en experiencia o proyectos.
              </p>
            </div>

            <div class="next-step">
              <span class="next-step-label">Qué hacer ahora</span>
              <p>{{ accion }}</p>
            </div>
          </div>
        </div>
      </AppCard>

      <AppCard>
        <div class="section-heading">
          <h2 class="card-title">
            Dimensiones del diagnóstico
          </h2>
        </div>

        <div class="dimensions-layout">
          <div class="radar-box">
            <Chart
              type="radar"
              :data="chartData"
              :options="chartOptions"
            />
          </div>
          <DimensionBars :dimensiones="dimensiones" />
        </div>
      </AppCard>

      <div class="result-columns">
        <AppCard>
          <RequirementsPanel :requisitos="d.requisitos" />
        </AppCard>
        <AppCard>
          <SkillEvidence :evidencia="d.evidencia_skills" />
        </AppCard>
      </div>

      <TechnicalDetails :data="d" />
    </div>
  </div>
</template>

<style scoped>
.result-topbar {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 24px;
  margin-bottom: 24px;
}

.result-topbar .page-subtitle {
  margin-top: 6px;
}

.result-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: none;
}

.menu-wrap {
  position: relative;
}

.menu-dots {
  font-size: 22px;
  line-height: 1;
  transform: translateY(-1px);
}

.actions-menu {
  position: absolute;
  top: calc(100% + 8px);
  right: 0;
  z-index: 20;
  min-width: 184px;
  padding: 6px;
  border: 1px solid var(--color-border-soft);
  border-radius: 12px;
  background: var(--color-surface);
  box-shadow: var(--shadow-menu);
}

.actions-menu button {
  width: 100%;
  padding: 10px 12px;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--color-text);
  font-size: 14px;
  text-align: left;
}

.actions-menu button:hover {
  background: var(--color-track);
}

.score-hero {
  display: flex;
  align-items: center;
  gap: 36px;
}

.score-copy {
  min-width: 0;
  flex: 1;
}

.match-chip {
  margin-bottom: 12px;
}

.score-title {
  margin: 0;
  color: var(--color-text);
  font-size: 24px;
  line-height: 1.25;
  font-weight: 700;
  letter-spacing: -.025em;
}

.score-cause {
  margin: 10px 0 0;
  color: var(--color-text-soft);
  font-size: 15px;
  line-height: 1.6;
}

.score-meta {
  margin: 10px 0 0;
  color: var(--color-text-soft);
  font-size: 13px;
}

.score-meta strong {
  color: var(--color-text);
}

.score-warning {
  margin-top: 14px;
  padding: 12px 14px;
  border: 1px solid var(--color-warning);
  border-radius: 12px;
  background: var(--color-warning-bg);
  color: var(--color-warning-text);
  font-size: 13px;
  line-height: 1.5;
}

.score-warning strong {
  display: block;
  margin-bottom: 4px;
}

.score-warning p {
  margin: 0;
}

.score-warning p + p {
  margin-top: 6px;
}

.next-step {
  margin-top: 18px;
  padding: 14px 16px;
  border: 1px solid var(--color-primary);
  border-radius: 12px;
  background: rgba(21, 88, 201, .25);
}

.next-step-label {
  display: block;
  margin-bottom: 4px;
  color: var(--color-lime);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: .06em;
  text-transform: uppercase;
}

.next-step p {
  margin: 0;
  color: var(--color-text);
  font-size: 14px;
  line-height: 1.5;
}

.section-heading {
  margin-bottom: 20px;
}

.dimensions-layout {
  display: grid;
  grid-template-columns: minmax(0, .9fr) minmax(0, 1.1fr);
  align-items: center;
  gap: 32px;
}

.radar-box {
  width: 100%;
  max-width: 340px;
  height: 240px;
  min-width: 0;
  margin: 0 auto;
}

@media (max-width: 899px) {
  .result-topbar {
    align-items: stretch;
    flex-direction: column;
  }

  .result-actions {
    justify-content: flex-start;
  }

  .dimensions-layout {
    grid-template-columns: 1fr;
  }

  .radar-box {
    height: 230px;
  }
}

@media (max-width: 767px) {
  .score-hero {
    align-items: flex-start;
    flex-direction: column;
    gap: 24px;
  }

  .score-hero :deep(.score-ring) {
    align-self: center;
  }

  .score-title {
    font-size: 21px;
  }

  .result-actions {
    width: 100%;
  }

  .result-actions :deep(.ui-button--primary) {
    flex: 1;
  }
}
</style>
