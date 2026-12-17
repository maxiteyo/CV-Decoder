<script setup>
import { computed } from 'vue'
import AppAccordion from './ui/AppAccordion.vue'
import AppCard from './ui/AppCard.vue'

const props = defineProps({
  data: { type: Object, required: true }
})

const metadatos = computed(() => props.data?.metadatos || {})
const requisitos = computed(() => props.data?.requisitos || {})
const dimensiones = computed(() => props.data?.dimensiones || {})
const seniority = computed(() => props.data?.seniority || {})
const calibracion = computed(() => dimensiones.value.similitud?.calibracion || null)

const resumen = computed(() => {
  const partes = [
    metadatos.value.archivo,
    metadatos.value.paginas != null ? `${metadatos.value.paginas} pág.` : null,
    metadatos.value.palabras != null ? `${metadatos.value.palabras} palabras` : null,
    metadatos.value.tiempo_ms != null ? `${metadatos.value.tiempo_ms} ms` : null
  ]
  return partes.filter(Boolean).join(' · ')
})

const obligatoriosCumplidos = computed(() => requisitos.value.obligatorios_cumplidos?.length || 0)
const obligatoriosFaltantes = computed(() => requisitos.value.obligatorios_faltantes?.length || 0)
const deseablesCumplidos = computed(() => requisitos.value.deseables_cumplidos?.length || 0)
const deseablesFaltantes = computed(() => requisitos.value.deseables_faltantes?.length || 0)
const totalObligatorios = computed(() => obligatoriosCumplidos.value + obligatoriosFaltantes.value)
const totalDeseables = computed(() => deseablesCumplidos.value + deseablesFaltantes.value)

const resumenCards = computed(() => {
  const cobertura = Number(requisitos.value.cobertura_total) || 0
  const cap = requisitos.value.cap_match

  return [
    {
      label: 'Obligatorios',
      value: `${obligatoriosCumplidos.value} / ${totalObligatorios.value}`,
      tone: tonoPorcentaje(porcentaje(obligatoriosCumplidos.value, totalObligatorios.value))
    },
    {
      label: 'Deseables',
      value: `${deseablesCumplidos.value} / ${totalDeseables.value}`,
      tone: tonoPorcentaje(porcentaje(deseablesCumplidos.value, totalDeseables.value))
    },
    {
      label: 'Cobertura total',
      value: `${cobertura.toFixed(1)}%`,
      tone: tonoPorcentaje(cobertura)
    },
    {
      label: 'Cap match',
      value: cap == null ? '—' : `${Number(cap).toFixed(1)}`,
      tone: cap == null ? 'neutral' : tonoPorcentaje(Number(cap))
    }
  ]
})

const metadatosItems = computed(() => [
  item('Archivo', metadatos.value.archivo),
  item('Páginas', metadatos.value.paginas),
  item('Palabras', metadatos.value.palabras),
  item('Motor de similitud', metadatos.value.motor_similitud),
  item('Scorer', metadatos.value.scorer),
  item('Tiempo de procesamiento', metadatos.value.tiempo_ms, metadatos.value.tiempo_ms != null ? `${metadatos.value.tiempo_ms} ms` : null),
  item('Secciones detectadas', requisitos.value.secciones_detectadas)
])

const calibracionItems = computed(() => [
  item('A/T (20 pts)', calibracion.value?.a1),
  item('A/T (80 pts)', calibracion.value?.a2),
  item('A/T (95 pts)', calibracion.value?.a3),
  item('Split', calibracion.value?.split),
  item('Similitud cruda', dimensiones.value.similitud?.crudo),
  item('Fuente', dimensiones.value.similitud?.fuente)
])

const seniorityItems = computed(() => [
  item('Años CV', seniority.value.anos_cv),
  item('Años pedidos', seniority.value.anos_pedidos),
  item('Nivel CV', seniority.value.nivel_cv),
  item('Nivel oferta', seniority.value.nivel_oferta),
  item('Ajuste aplicado', seniority.value.ajuste, seniority.value.ajuste != null ? `${Math.round(seniority.value.ajuste * 100)}%` : null)
])

const otrosItems = computed(() => [
  item('Cobertura obligatorios', requisitos.value.cobertura_obligatorios, requisitos.value.cobertura_obligatorios != null ? `${Number(requisitos.value.cobertura_obligatorios).toFixed(1)}%` : null),
  item('Bonus skills', requisitos.value.bono_skills)
])

const columnas = computed(() => [
  {
    key: 'metadatos',
    titulo: 'Metadatos',
    bloques: [{ titulo: '', items: metadatosItems.value }]
  },
  {
    key: 'calibracion',
    titulo: 'Calibración de similitud',
    bloques: [{ titulo: '', items: calibracionItems.value }]
  },
  {
    key: 'seniority',
    titulo: 'Seniority',
    bloques: [
      { titulo: '', items: seniorityItems.value },
      { titulo: 'Otros', items: otrosItems.value }
    ]
  }
])

const todosLosItems = computed(() =>
  columnas.value.flatMap(columna => columna.bloques.flatMap(bloque => bloque.items))
)

const ocultos = computed(() =>
  todosLosItems.value
    .filter(entrada => !tieneValor(entrada.raw))
    .map(entrada => entrada.label)
)

const columnasVisibles = computed(() =>
  columnas.value
    .map(columna => ({
      ...columna,
      bloques: columna.bloques
        .map(bloque => ({
          ...bloque,
          items: bloque.items.filter(entrada => tieneValor(entrada.raw))
        }))
        .filter(bloque => bloque.items.length)
    }))
    .filter(columna => columna.bloques.length)
)

function item(label, raw, valor = null) {
  return {
    label,
    raw,
    valor: valor ?? formatear(raw)
  }
}

function formatear(valor) {
  if (Array.isArray(valor)) return valor.join(', ')
  if (typeof valor === 'number') {
    return Number.isInteger(valor) ? String(valor) : String(Number(valor.toFixed(4)))
  }
  return valor
}

function tieneValor(valor) {
  if (valor === null || valor === undefined || valor === '') return false
  if (Array.isArray(valor)) return valor.length > 0
  return true
}

function porcentaje(cumplidos, total) {
  return total ? Math.round((cumplidos / total) * 100) : 0
}

function tonoPorcentaje(valor) {
  if (valor >= 70) return 'success'
  if (valor >= 40) return 'warning'
  return 'danger'
}
</script>

<template>
  <AppCard class="tech-card">
    <AppAccordion
      id="detalles-tecnicos"
      aria-label="Expandir o contraer detalles técnicos"
    >
      <template #header>
        <span class="tech-header">
          <span class="tech-title">Detalles técnicos</span>
          <span
            v-if="resumen"
            class="tech-summary"
          >{{ resumen }}</span>
        </span>
      </template>

      <div class="tech-body">
        <div class="summary-grid">
          <div
            v-for="card in resumenCards"
            :key="card.label"
            class="summary-card"
          >
            <span class="summary-label">{{ card.label }}</span>
            <strong
              class="summary-value"
              :class="`is-${card.tone}`"
            >{{ card.value }}</strong>
          </div>
        </div>

        <div class="tech-columns">
          <div
            v-for="columna in columnasVisibles"
            :key="columna.key"
            class="tech-column"
          >
            <h3 class="tech-group-title">
              {{ columna.titulo }}
            </h3>

            <div
              v-for="bloque in columna.bloques"
              :key="bloque.titulo || columna.key"
              class="tech-block"
            >
              <h4
                v-if="bloque.titulo"
                class="tech-subtitle"
              >
                {{ bloque.titulo }}
              </h4>
              <dl class="tech-table">
                <div
                  v-for="entrada in bloque.items"
                  :key="entrada.label"
                  class="tech-row"
                >
                  <dt>{{ entrada.label }}</dt>
                  <dd>{{ entrada.valor }}</dd>
                </div>
              </dl>
            </div>
          </div>
        </div>

        <p
          v-if="ocultos.length"
          class="hidden-note"
        >
          {{ ocultos.length === 1 ? 'Se ocultó 1 campo vacío' : `Se ocultaron ${ocultos.length} campos vacíos` }}:
          {{ ocultos.join(', ') }}.
        </p>
      </div>
    </AppAccordion>
  </AppCard>
</template>

<style scoped>
.tech-header {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  min-width: 0;
}

.tech-title {
  flex: none;
  color: var(--color-text);
  font-size: 18px;
  font-weight: 700;
  letter-spacing: -.015em;
}

.tech-summary {
  min-width: 0;
  overflow: hidden;
  color: var(--color-text-soft);
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.summary-card {
  min-width: 0;
  padding: 16px;
  border: 1px solid var(--color-border-soft);
  border-radius: 12px;
  background: var(--color-surface-muted);
}

.summary-label {
  display: block;
  margin-bottom: 6px;
  color: var(--color-text-soft);
  font-size: 12px;
  font-weight: 600;
  letter-spacing: .04em;
  text-transform: uppercase;
}

.summary-value {
  color: var(--color-text);
  font-size: 24px;
  line-height: 1.1;
  font-weight: 700;
}

.summary-value.is-success {
  color: var(--color-success-text);
}

.summary-value.is-warning {
  color: var(--color-warning-text);
}

.summary-value.is-danger {
  color: var(--color-danger-text);
}

.summary-value.is-neutral {
  color: var(--color-text-soft);
}

.tech-columns {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 32px;
  margin-top: 28px;
}

.tech-column {
  min-width: 0;
}

.tech-group-title {
  margin: 0 0 8px;
  color: var(--color-text-soft);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: .06em;
  text-transform: uppercase;
}

.tech-block + .tech-block {
  margin-top: 24px;
}

.tech-subtitle {
  margin: 0 0 4px;
  color: var(--color-text-soft);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: .06em;
  text-transform: uppercase;
}

.tech-table {
  margin: 0;
}

.tech-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 16px;
  padding: 12px 0;
  border-bottom: 1px solid var(--color-border-soft);
}

.tech-row:last-child {
  border-bottom: 0;
}

.tech-row dt {
  color: var(--color-text-soft);
  font-size: 14px;
}

.tech-row dd {
  margin: 0;
  color: var(--color-text);
  font-size: 14px;
  font-weight: 700;
  overflow-wrap: anywhere;
  text-align: right;
}

.hidden-note {
  margin: 24px 0 0;
  padding-top: 16px;
  border-top: 1px solid var(--color-border-soft);
  color: var(--color-text-soft);
  font-size: 12px;
}

@media (max-width: 899px) {
  .summary-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .tech-columns {
    grid-template-columns: 1fr;
    gap: 24px;
  }
}

@media (max-width: 767px) {
  .tech-header {
    align-items: flex-start;
    flex-direction: column;
    gap: 4px;
  }

  .tech-summary {
    white-space: normal;
  }

  .summary-grid {
    grid-template-columns: 1fr;
  }
}
</style>
