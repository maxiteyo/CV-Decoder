<script setup>
import { ref, computed } from 'vue'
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
    ? 'Ejemplo pre-generado (LLM local · cv_ejemplo.pdf)'
    : 'Ejemplo pre-generado (Plantilla sin LLM · cv_ejemplo.pdf)'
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
      ? 'Generado en vivo (LLM local / fallback)'
      : 'Generado en vivo (Plantilla sin LLM)'
  } catch (err) {
    error.value = err.message
  } finally {
    cargando.value = false
  }
}
</script>

<template>
  <section class="informe-card">
    <div class="informe-header">
      <div>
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
        <button
          type="button"
          class="btn-primary"
          :disabled="cargando || !archivo"
          @click="generarEnVivo"
        >
          {{ cargando ? 'Generando informe...' : 'Generar en vivo' }}
        </button>
        <button
          type="button"
          class="btn-secondary"
          :disabled="cargando"
          @click="cargarEjemplo('llm')"
        >
          Ver ejemplo pre-generado (LLM)
        </button>
        <button
          type="button"
          class="btn-secondary"
          :disabled="cargando"
          @click="cargarEjemplo('plantilla')"
        >
          Ver ejemplo (Plantilla)
        </button>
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
        <span class="badge">{{ origen }}</span>
        <span
          v-if="meta"
          class="badge"
        >
          Modelo: {{ meta.modelo }} ({{ meta.version_prompt }})
        </span>
        <span
          v-if="validacion"
          class="badge badge-ok"
        >
          Citas válidas: {{ validacion.citas_validas }}/{{ validacion.citas }} ({{ validacion.citas_validas_pct }} %)
        </span>
        <span
          v-if="meta?.degradado"
          class="badge badge-warn"
        >
          Degradado a plantilla ({{ meta.motivo_degradacion }})
        </span>
      </div>

      <div class="informe-block">
        <h3>Resumen</h3>
        <p>{{ informe.resumen.texto }}</p>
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
        <h3>Requisitos cubiertos</h3>
        <div
          v-for="(item, i) in informe.requisitos_cubiertos"
          :key="i"
          class="item-row"
        >
          <strong>{{ item.skill }}:</strong> {{ item.texto }}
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
        <h3>Requisitos faltantes</h3>
        <div
          v-for="(item, i) in informe.requisitos_faltantes"
          :key="i"
          class="item-row"
        >
          <strong>{{ item.skill }}:</strong> {{ item.texto }}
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
        <h3>Recomendaciones</h3>
        <div
          v-for="(item, i) in informe.recomendaciones"
          :key="i"
          class="item-row"
        >
          <strong>{{ item.requisito }}:</strong> {{ item.texto }}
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
  </section>
</template>

<style scoped>
.informe-card {
  margin-top: 1.5rem;
  padding: 1.5rem;
  border-radius: 14px;
  border: 1px solid #e2e8f0;
  background: #ffffff;
}
.informe-header {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 1rem;
  align-items: flex-start;
}
.informe-title {
  margin: 0;
  font-size: 1.15rem;
  font-weight: 700;
}
.informe-subtitle {
  margin: 0.35rem 0 0;
  font-size: 0.9rem;
  color: #475569;
}
.informe-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  align-items: center;
}
.informe-select {
  padding: 0.45rem 0.65rem;
  border-radius: 8px;
  border: 1px solid #cbd5e1;
  background: #fff;
  font-size: 0.85rem;
}
.btn-primary,
.btn-secondary {
  padding: 0.45rem 0.85rem;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 600;
  cursor: pointer;
  border: 1px solid transparent;
}
.btn-primary {
  background: #0f172a;
  color: #ffffff;
}
.btn-primary:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
.btn-secondary {
  background: #f1f5f9;
  color: #0f172a;
  border-color: #cbd5e1;
}
.informe-error {
  margin-top: 0.75rem;
  color: #b91c1c;
  font-size: 0.9rem;
}
.informe-body {
  margin-top: 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}
.informe-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}
.badge {
  font-size: 0.78rem;
  padding: 0.2rem 0.55rem;
  border-radius: 999px;
  background: #f1f5f9;
  color: #334155;
}
.badge-ok {
  background: #dcfce7;
  color: #166534;
}
.badge-warn {
  background: #fef3c7;
  color: #92400e;
}
.informe-block h3 {
  margin: 0 0 0.4rem;
  font-size: 0.95rem;
  color: #0f172a;
}
.informe-block p {
  margin: 0 0 0.4rem;
  line-height: 1.5;
}
.citas-list {
  margin: 0.25rem 0 0;
  padding-left: 1.1rem;
  font-size: 0.85rem;
  color: #475569;
}
.item-row {
  margin-bottom: 0.65rem;
  font-size: 0.9rem;
}
.cita-inline {
  margin-top: 0.15rem;
  font-size: 0.82rem;
  color: #475569;
}
.fuente {
  font-weight: 700;
  color: #0f172a;
}
</style>
