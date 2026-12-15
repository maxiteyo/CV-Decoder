<script setup>
import { ref, computed } from 'vue'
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
const error = ref(null)
const modoSeleccionado = ref('llm')
const origen = ref(null)
const informe = ref(null)
const validacion = ref(null)

const meta = computed(() => informe.value?.meta || null)

function cargarEjemplo(modo = 'llm') {
  error.value = null
  const bloque = ejemploPregenerado[modo]
  informe.value = bloque.informe
  validacion.value = bloque.validacion
  origen.value = modo === 'llm'
    ? 'Ejemplo pre-generado · LLM local'
    : 'Ejemplo pre-generado · Plantilla sin LLM'
}

async function generarEnVivo() {
  if (!props.archivo || !props.oferta) {
    error.value = 'No hay CV/oferta cargados para generar el informe en vivo.'
    return
  }
  cargando.value = true
  error.value = null
  try {
    const formData = new FormData()
    formData.append('cv', props.archivo)
    formData.append('oferta', props.oferta)
    formData.append('modo', modoSeleccionado.value)

    const resp = await fetch(INFORME_URL, {
      method: 'POST',
      body: formData
    })
    const data = await resp.json()
    if (!resp.ok) {
      throw new Error(data?.error?.mensaje || data?.detail || `Error ${resp.status}`)
    }
    informe.value = data.informe
    validacion.value = data.validacion
    origen.value = modoSeleccionado.value === 'llm'
      ? 'Generado en vivo · LLM local'
      : 'Generado en vivo · Plantilla sin LLM'
  } catch (err) {
    error.value = err.message
  } finally {
    cargando.value = false
  }
}
</script>

<template>
  <AppCard class="informe-panel">
    <div class="informe-header">
      <div class="informe-heading">
        <span class="informe-eyebrow">Mejora · Informe citado</span>
        <h2 class="informe-title">
          Informe explicativo con citas verificables
        </h2>
        <p class="informe-subtitle">
          El puntaje no cambia: el LLM solo redacta la evidencia del motor determinista y cada afirmación lleva citas literales.
        </p>
      </div>

      <div class="informe-actions">
        <select
          v-model="modoSeleccionado"
          class="informe-select"
          :disabled="cargando"
          aria-label="Modo de generación"
        >
          <option value="llm">
            LLM local (Ollama)
          </option>
          <option value="plantilla">
            Plantilla (sin LLM)
          </option>
        </select>
        <AppButton
          variant="primary"
          :disabled="cargando || !archivo"
          @click="generarEnVivo"
        >
          {{ cargando ? 'Generando informe...' : 'Generar en vivo' }}
        </AppButton>
        <AppButton
          variant="secondary"
          :disabled="cargando"
          @click="cargarEjemplo('llm')"
        >
          Ejemplo pre-generado (LLM)
        </AppButton>
        <AppButton
          variant="secondary"
          :disabled="cargando"
          @click="cargarEjemplo('plantilla')"
        >
          Ejemplo (Plantilla)
        </AppButton>
      </div>
    </div>

    <p
      v-if="error"
      class="informe-error"
    >
      {{ error }}
    </p>

    <div
      v-if="informe"
      class="informe-body"
    >
      <div class="informe-meta">
        <AppChip variant="neutral">
          {{ origen }}
        </AppChip>
        <AppChip
          v-if="meta"
          variant="neutral"
        >
          {{ meta.modelo }} · {{ meta.version_prompt }}
        </AppChip>
        <AppChip
          v-if="validacion"
          :variant="validacion.citas_validas_pct >= 80 ? 'success' : 'warning'"
        >
          Citas válidas: {{ validacion.citas_validas }}/{{ validacion.citas }} ({{ validacion.citas_validas_pct }} %)
        </AppChip>
        <AppChip
          v-if="meta?.degradado"
          variant="warning"
        >
          Degradado a plantilla ({{ meta.motivo_degradacion }})
        </AppChip>
      </div>

      <div class="informe-block">
        <h3 class="block-title">
          Resumen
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
            <span class="fuente">[{{ c.fuente.toUpperCase() }}]</span> “{{ c.fragmento }}”
          </li>
        </ul>
      </div>

      <div
        v-if="informe.requisitos_cubiertos?.length"
        class="informe-block"
      >
        <h3 class="block-title">
          Requisitos cubiertos
        </h3>
        <div
          v-for="(item, i) in informe.requisitos_cubiertos"
          :key="i"
          class="item-row"
        >
          <p class="item-text">
            <strong class="item-skill">{{ item.skill }}:</strong> {{ item.texto }}
          </p>
          <div
            v-for="(c, j) in item.citas"
            :key="j"
            class="cita-inline"
          >
            <span class="fuente">[{{ c.fuente.toUpperCase() }}]</span> “{{ c.fragmento }}”
          </div>
        </div>
      </div>

      <div
        v-if="informe.requisitos_faltantes?.length"
        class="informe-block"
      >
        <h3 class="block-title">
          Requisitos faltantes
        </h3>
        <div
          v-for="(item, i) in informe.requisitos_faltantes"
          :key="i"
          class="item-row"
        >
          <p class="item-text">
            <strong class="item-skill">{{ item.skill }}:</strong> {{ item.texto }}
          </p>
          <div
            v-for="(c, j) in item.citas"
            :key="j"
            class="cita-inline"
          >
            <span class="fuente">[{{ c.fuente.toUpperCase() }}]</span> “{{ c.fragmento }}”
          </div>
        </div>
      </div>

      <div
        v-if="informe.recomendaciones?.length"
        class="informe-block"
      >
        <h3 class="block-title">
          Recomendaciones
        </h3>
        <div
          v-for="(item, i) in informe.recomendaciones"
          :key="i"
          class="item-row"
        >
          <p class="item-text">
            <strong class="item-skill">{{ item.requisito }}:</strong> {{ item.texto }}
          </p>
          <div
            v-for="(c, j) in item.citas"
            :key="j"
            class="cita-inline"
          >
            <span class="fuente">[{{ c.fuente.toUpperCase() }}]</span> “{{ c.fragmento }}”
          </div>
        </div>
      </div>
    </div>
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

.informe-select {
  padding: 9px 12px;
  border-radius: var(--radius-control);
  border: 1px solid var(--color-input-border);
  background: var(--color-surface-input);
  color: var(--color-text);
  font-size: 0.875rem;
}

.informe-error {
  margin: 14px 0 0;
  padding: 10px 14px;
  border-radius: var(--radius-control);
  background: var(--color-danger-bg);
  color: var(--color-danger-text);
  font-size: 0.9rem;
}

.informe-body {
  margin-top: 20px;
  padding-top: 20px;
  border-top: 1px solid var(--color-border-soft);
  display: flex;
  flex-direction: column;
  gap: 16px;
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
  padding-left: 18px;
  font-size: 0.85rem;
  color: var(--color-text-soft);
  display: flex;
  flex-direction: column;
  gap: 4px;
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

.cita-inline {
  margin-top: 4px;
  font-size: 0.83rem;
  color: var(--color-text-soft);
}

.fuente {
  font-weight: 700;
  color: var(--color-lime);
}
</style>
