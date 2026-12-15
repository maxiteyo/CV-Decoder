<script setup>
import { ref, computed, watch, onBeforeUnmount } from 'vue'
import AppCard from './ui/AppCard.vue'
import AppButton from './ui/AppButton.vue'
import AppChip from './ui/AppChip.vue'
import ejemploPregenerado from '../data/informe_ejemplo.json'

const props = defineProps({
  archivo: {
    type: Object,
    default: null
  },
  oferta: {
    type: String,
    default: ''
  }
})

const INFORME_URL = import.meta.env.VITE_INFORME_URL || '/api/v1/informe'

const cargando = ref(false)
const modoCargando = ref(null)
const segundos = ref(0)
const error = ref(null)

// Caché por pestaña para no perder un informe ya generado al cambiar de vista
const cache = ref({
  llm: null,
  plantilla: null,
  ejemplo_llm: {
    informe: ejemploPregenerado.llm.informe,
    validacion: ejemploPregenerado.llm.validacion,
    etiqueta: 'Ejemplo pre-generado (LLM)'
  },
  ejemplo_plantilla: {
    informe: ejemploPregenerado.plantilla.informe,
    validacion: ejemploPregenerado.plantilla.validacion,
    etiqueta: 'Ejemplo pre-generado (Plantilla)'
  }
})

const vistaActiva = ref(null)
let timerId = null

watch(
  () => [props.archivo, props.oferta],
  () => {
    cache.value.llm = null
    cache.value.plantilla = null
    if (vistaActiva.value === 'llm' || vistaActiva.value === 'plantilla') {
      vistaActiva.value = null
    }
  }
)

onBeforeUnmount(() => {
  detenerTimer()
})

function iniciarTimer() {
  detenerTimer()
  segundos.value = 0
  timerId = window.setInterval(() => {
    segundos.value += 1
  }, 1000)
}

function detenerTimer() {
  if (timerId !== null) {
    window.clearInterval(timerId)
    timerId = null
  }
}

const tiempoFormateado = computed(() => {
  const m = String(Math.floor(segundos.value / 60)).padStart(2, '0')
  const s = String(segundos.value % 60).padStart(2, '0')
  return `${m}:${s}`
})

const activo = computed(() => (vistaActiva.value ? cache.value[vistaActiva.value] : null))
const informe = computed(() => activo.value?.informe || null)
const validacion = computed(() => activo.value?.validacion || null)
const meta = computed(() => informe.value?.meta || null)

const textoMotivoDegradacion = computed(() => {
  const m = meta.value?.motivo_degradacion
  if (!m) return ''
  const mapa = {
    timeout: 'el LLM superó el tiempo límite (7 min en CPU)',
    sin_conexion: 'Ollama no estaba iniciado en localhost:11434',
    json_invalido: 'el modelo devolvió un JSON incompleto',
    esquema_invalido: 'la salida del modelo no cumplió el esquema esperado'
  }
  return mapa[m] || m
})

const pestanasDisponibles = computed(() => {
  const lista = []
  if (cache.value.llm) lista.push({ id: 'llm', label: 'Tu CV · LLM local' })
  if (cache.value.plantilla) lista.push({ id: 'plantilla', label: 'Tu CV · Plantilla' })
  lista.push({ id: 'ejemplo_llm', label: 'Ejemplo pre-generado (LLM)' })
  lista.push({ id: 'ejemplo_plantilla', label: 'Ejemplo pre-generado (Plantilla)' })
  return lista
})

async function generarEnVivo(modo) {
  if (!props.archivo || !props.oferta) {
    error.value = 'No hay un CV y oferta cargados para generar el informe en vivo.'
    return
  }
  cargando.value = true
  modoCargando.value = modo
  error.value = null
  iniciarTimer()

  try {
    const formData = new FormData()
    formData.append('cv', props.archivo)
    formData.append('oferta', props.oferta)
    formData.append('modo', modo)

    const resp = await fetch(INFORME_URL, {
      method: 'POST',
      body: formData
    })
    const data = await resp.json()
    if (!resp.ok) {
      throw new Error(data?.error?.mensaje || data?.detail || `Error ${resp.status}`)
    }
    cache.value[modo] = {
      informe: data.informe,
      validacion: data.validacion,
      etiqueta: modo === 'llm' ? 'Tu CV · LLM local' : 'Tu CV · Plantilla sin LLM'
    }
    vistaActiva.value = modo
  } catch (err) {
    error.value = err.message
  } finally {
    detenerTimer()
    cargando.value = false
    modoCargando.value = null
  }
}
</script>

<template>
  <AppCard class="informe-panel">
    <div class="informe-header">
      <div class="informe-heading">
        <span class="informe-eyebrow">Mejora · Informe explicativo</span>
        <h2 class="informe-title">
          Explicación del resultado con citas literales
        </h2>
        <p class="informe-subtitle">
          El puntaje nunca cambia: el informe redacta la evidencia del motor determinista y respalda cada afirmación con fragmentos del CV y la oferta.
        </p>
      </div>

      <div class="informe-actions">
        <AppButton
          variant="primary"
          :disabled="cargando || !archivo"
          @click="generarEnVivo('llm')"
        >
          {{ cache.llm ? 'Regenerar con LLM' : 'Generar con LLM (Ollama)' }}
        </AppButton>
        <AppButton
          variant="secondary"
          :disabled="cargando || !archivo"
          @click="generarEnVivo('plantilla')"
        >
          {{ cache.plantilla ? 'Regenerar Plantilla' : 'Generar con Plantilla (instantáneo)' }}
        </AppButton>
      </div>
    </div>

    <div
      v-if="cargando"
      class="informe-loading"
      role="status"
      aria-live="polite"
    >
      <span
        class="spinner"
        aria-hidden="true"
      />
      <div>
        <p class="loading-title">
          {{ modoCargando === 'llm'
            ? 'Generando informe con Ollama local...'
            : 'Generando informe determinista...' }}
          <span class="loading-timer">{{ tiempoFormateado }}</span>
        </p>
        <p
          v-if="modoCargando === 'llm'"
          class="loading-hint"
        >
          En CPU puede tardar entre 2 y 7 minutos según el largo del CV. Si supera el límite, se muestra la plantilla automáticamente.
        </p>
      </div>
    </div>

    <p
      v-if="error"
      class="informe-error"
    >
      {{ error }}
    </p>

    <div
      class="informe-tabs"
      role="tablist"
      aria-label="Informes disponibles"
    >
      <button
        v-for="tab in pestanasDisponibles"
        :key="tab.id"
        type="button"
        role="tab"
        class="tab-btn"
        :class="{ 'is-active': vistaActiva === tab.id }"
        :aria-selected="vistaActiva === tab.id"
        @click="vistaActiva = tab.id"
      >
        {{ tab.label }}
      </button>
    </div>

    <div
      v-if="informe"
      class="informe-body"
    >
      <div
        v-if="meta?.degradado"
        class="informe-fallback-banner"
      >
        <strong>Aviso de respaldo automático:</strong> se mostró la plantilla determinista porque {{ textoMotivoDegradacion }}. El puntaje del diagnóstico sigue intacto.
      </div>

      <div class="informe-meta">
        <AppChip variant="neutral">
          {{ activo.etiqueta }}
        </AppChip>
        <AppChip
          v-if="meta"
          variant="neutral"
        >
          Modelo: {{ meta.modelo }} · {{ meta.version_prompt }}
        </AppChip>
        <AppChip
          v-if="validacion"
          :variant="validacion.citas_validas_pct >= 80 ? 'success' : 'warning'"
        >
          Citas verificadas: {{ validacion.citas_validas }}/{{ validacion.citas }} ({{ validacion.citas_validas_pct }} %)
        </AppChip>
        <AppChip
          v-if="meta?.latencia_ms"
          variant="neutral"
        >
          Tiempo: {{ (meta.latencia_ms / 1000).toFixed(1) }} s
        </AppChip>
      </div>

      <div class="informe-block">
        <h3 class="block-title">
          Resumen general
        </h3>
        <p class="block-text">
          {{ informe.resumen.texto }}
        </p>
        <ul
          v-if="informe.resumen.citas?.length"
          class="citas-list"
        >
          <li
            v-for="(c, i) in informe.resumen.citas"
            :key="i"
          >
            <span class="fuente">{{ c.fuente === 'cv' ? 'CV' : 'Oferta' }}</span>
            “{{ c.fragmento }}”
          </li>
        </ul>
      </div>

      <div
        v-if="informe.requisitos_cubiertos?.length"
        class="informe-block"
      >
        <h3 class="block-title">
          Requisitos cubiertos ({{ informe.requisitos_cubiertos.length }})
        </h3>
        <div
          v-for="(item, i) in informe.requisitos_cubiertos"
          :key="i"
          class="item-row"
        >
          <p class="item-text">
            <strong class="item-skill">{{ item.skill }}</strong> — {{ item.texto }}
          </p>
          <div
            v-for="(c, j) in item.citas"
            :key="j"
            class="cita-inline"
          >
            <span class="fuente">{{ c.fuente === 'cv' ? 'CV' : 'Oferta' }}</span>
            “{{ c.fragmento }}”
          </div>
        </div>
      </div>

      <div
        v-if="informe.requisitos_faltantes?.length"
        class="informe-block"
      >
        <h3 class="block-title">
          Requisitos faltantes ({{ informe.requisitos_faltantes.length }})
        </h3>
        <div
          v-for="(item, i) in informe.requisitos_faltantes"
          :key="i"
          class="item-row"
        >
          <p class="item-text">
            <strong class="item-skill item-skill--missing">{{ item.skill }}</strong> — {{ item.texto }}
          </p>
          <div
            v-for="(c, j) in item.citas"
            :key="j"
            class="cita-inline"
          >
            <span class="fuente">{{ c.fuente === 'cv' ? 'CV' : 'Oferta' }}</span>
            “{{ c.fragmento }}”
          </div>
        </div>
      </div>

      <div
        v-if="informe.recomendaciones?.length"
        class="informe-block"
      >
        <h3 class="block-title">
          Recomendaciones accionables ({{ informe.recomendaciones.length }})
        </h3>
        <div
          v-for="(item, i) in informe.recomendaciones"
          :key="i"
          class="item-row"
        >
          <p class="item-text">
            <strong class="item-skill">{{ item.requisito }}</strong> — {{ item.texto }}
          </p>
          <div
            v-for="(c, j) in item.citas"
            :key="j"
            class="cita-inline"
          >
            <span class="fuente">{{ c.fuente === 'cv' ? 'CV' : 'Oferta' }}</span>
            “{{ c.fragmento }}”
          </div>
        </div>
      </div>
    </div>

    <p
      v-else-if="!cargando"
      class="informe-empty"
    >
      Elegí una pestaña de arriba para ver un ejemplo pre-generado al instante, o generá el informe en vivo para el CV que acabás de analizar.
    </p>
  </AppCard>
</template>

<style scoped>
.informe-panel {
  margin-top: 24px;
}

.informe-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 16px;
  align-items: flex-start;
}

.informe-heading {
  max-width: 560px;
}

.informe-eyebrow {
  display: inline-block;
  font-size: 12px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--color-lime);
  margin-bottom: 4px;
}

.informe-title {
  margin: 0;
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--color-text);
}

.informe-subtitle {
  margin: 6px 0 0;
  font-size: 0.9rem;
  color: var(--color-text-soft);
}

.informe-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.informe-loading {
  margin-top: 16px;
  padding: 14px 16px;
  border-radius: var(--radius-control);
  background: var(--color-primary-soft);
  border: 1px solid var(--color-primary-border);
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.spinner {
  width: 18px;
  height: 18px;
  margin-top: 2px;
  flex: none;
  border-radius: 50%;
  border: 2px solid rgba(169, 200, 255, 0.3);
  border-top-color: var(--color-lime);
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.loading-title {
  margin: 0;
  font-size: 0.92rem;
  font-weight: 600;
  color: var(--color-text);
}

.loading-timer {
  margin-left: 8px;
  font-variant-numeric: tabular-nums;
  color: var(--color-lime);
}

.loading-hint {
  margin: 4px 0 0;
  font-size: 0.84rem;
  color: var(--color-text-soft);
}

.informe-error {
  margin: 14px 0 0;
  padding: 10px 14px;
  border-radius: var(--radius-control);
  background: var(--color-danger-bg);
  color: var(--color-danger-text);
  font-size: 0.9rem;
}

.informe-tabs {
  margin-top: 18px;
  padding-top: 16px;
  border-top: 1px solid var(--color-border-soft);
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.tab-btn {
  padding: 7px 14px;
  border-radius: var(--radius-pill);
  border: 1px solid var(--color-border);
  background: var(--color-surface-input);
  color: var(--color-text-soft);
  font-size: 0.84rem;
  font-weight: 600;
  transition: border-color 0.15s, color 0.15s, background 0.15s;
}

.tab-btn:hover {
  border-color: var(--color-blue-text);
  color: var(--color-text);
}

.tab-btn.is-active {
  background: var(--color-lime-soft);
  border-color: var(--color-lime);
  color: var(--color-lime);
}

.informe-fallback-banner {
  padding: 12px 14px;
  border-radius: var(--radius-control);
  background: var(--color-warning-bg);
  border: 1px solid rgba(251, 191, 36, 0.35);
  color: var(--color-warning-text);
  font-size: 0.88rem;
  line-height: 1.45;
}

.informe-body {
  margin-top: 16px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.informe-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.informe-block {
  padding: 16px;
  border-radius: var(--radius-control);
  background: var(--color-surface-muted);
  border: 1px solid var(--color-border);
}

.block-title {
  margin: 0 0 10px;
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--color-text);
}

.block-text {
  margin: 0 0 8px;
  color: var(--color-text);
  line-height: 1.55;
}

.citas-list {
  margin: 8px 0 0;
  padding-left: 0;
  list-style: none;
  font-size: 0.85rem;
  color: var(--color-text-soft);
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.item-row {
  padding: 10px 0;
  border-top: 1px solid var(--color-border-soft);
}

.item-row:first-of-type {
  padding-top: 0;
  border-top: none;
}

.item-text {
  margin: 0;
  font-size: 0.92rem;
  color: var(--color-text);
}

.item-skill {
  color: var(--color-blue-text);
}

.item-skill--missing {
  color: var(--color-warning-text);
}

.cita-inline {
  margin-top: 5px;
  font-size: 0.83rem;
  color: var(--color-text-soft);
}

.fuente {
  display: inline-block;
  margin-right: 6px;
  padding: 1px 6px;
  border-radius: 6px;
  background: var(--color-lime-soft);
  color: var(--color-lime);
  font-size: 0.75rem;
  font-weight: 700;
  text-transform: uppercase;
}

.informe-empty {
  margin: 14px 0 0;
  font-size: 0.88rem;
  color: var(--color-text-soft);
}
</style>
