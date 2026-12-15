<script setup>
import { ref, onMounted } from 'vue'
import { useToast } from 'primevue/usetoast'
import UploadCard from './components/UploadCard.vue'
import ResultDashboard from './components/ResultDashboard.vue'
import InformePanel from './components/InformePanel.vue'
import AppChip from './components/ui/AppChip.vue'

const toast = useToast()

const estado = ref('inicio')
const resultado = ref(null)
const error = ref(null)
const ultimoArchivo = ref(null)
const ultimaOferta = ref('')

const API_URL = import.meta.env.VITE_API_URL || '/api/v1/analyze-cv'
const HEALTH_URL = import.meta.env.VITE_HEALTH_URL || '/health'
const MAX_PDF_SIZE = 5 * 1024 * 1024
const MOTORES_DISPONIBLES = ['tfidf']

async function procesarCV(archivo, oferta, motor = 'tfidf') {
  estado.value = 'procesando'
  error.value = null
  resultado.value = null
  ultimoArchivo.value = archivo
  ultimaOferta.value = oferta

  try {
    const formData = new FormData()
    formData.append('cv', archivo)
    formData.append('oferta', oferta)
    formData.append('motor', motor)

    const response = await fetch(API_URL, {
      method: 'POST',
      body: formData
    })

    const texto = await response.text()
    let data = null
    try {
      data = texto ? JSON.parse(texto) : null
    } catch {
      data = null
    }

    if (!response.ok) {
      throw new Error(
        data?.error?.mensaje ||
        data?.detail ||
        `Error ${response.status} del servidor`
      )
    }

    if (!data) {
      throw new Error('La API devolvió una respuesta vacía o inválida')
    }

    resultado.value = data
    estado.value = 'resultado'
    toast.add({
      severity: 'success',
      summary: 'Análisis completado',
      detail: `Match: ${data.puntaje_match} (${data.nivel_match})`,
      life: 4000
    })
  } catch (err) {
    estado.value = 'inicio'
    error.value = err.message
    toast.add({
      severity: 'error',
      summary: 'Error al procesar',
      detail: err.message,
      life: 6000
    })
  }
}

function reiniciar() {
  estado.value = 'inicio'
  resultado.value = null
  error.value = null
}

onMounted(() => {
  fetch(HEALTH_URL)
    .then(r => r.json())
    .then(d => console.log('API lista:', d))
    .catch(() => {
      toast.add({
        severity: 'warn',
        summary: 'API no disponible',
        detail: 'Asegurate de que el backend esté corriendo en localhost:8000',
        life: 8000
      })
    })
})
</script>

<template>
  <div
    class="app-shell"
    :class="{ 'is-upload': estado === 'inicio' || estado === 'procesando' }"
  >
    <header class="app-header">
      <div class="header-inner">
        <a
          class="brand"
          href="/"
          aria-label="CV-Decoder, inicio"
        >
          <span
            class="brand-mark"
            aria-hidden="true"
          >
            <svg
              width="18"
              height="18"
              viewBox="0 0 24 24"
              fill="none"
            >
              <path
                d="M7 3.75h7l4 4V20.25H7V3.75Z"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linejoin="round"
              />
              <path
                d="M14 3.75V8h4M9.5 12h5M9.5 15.5h5"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
              />
            </svg>
          </span>
          <span class="brand-name">CV-Decoder</span>
        </a>
      </div>
    </header>

    <main class="app-main">
      <section
        v-if="estado === 'inicio' || estado === 'procesando'"
        class="animate-fade-in"
      >
        <UploadCard
          :max-size="MAX_PDF_SIZE"
          :motores="MOTORES_DISPONIBLES"
          :procesando="estado === 'procesando'"
          :error-api="error"
          @procesar="procesarCV"
        />
      </section>

      <section
        v-else-if="estado === 'resultado' && resultado"
        class="animate-fade-in"
      >
        <ResultDashboard
          :data="resultado"
          @reiniciar="reiniciar"
        />
        <InformePanel
          :archivo="ultimoArchivo"
          :oferta="ultimaOferta"
        />
      </section>
    </main>

    <footer class="app-footer">
      <span>CV-Decoder · Inteligencia Artificial · IUA 2026</span>
      <AppChip variant="neutral">
        MVP local
      </AppChip>
      <a
        href="https://github.com/maxiteyo/CV-Decoder"
        target="_blank"
        rel="noopener"
      >
        GitHub
      </a>
    </footer>

    <Toast />
  </div>
</template>
