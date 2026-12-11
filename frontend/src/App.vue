<script setup>
import { ref, onMounted } from 'vue'
import { useToast } from 'primevue/usetoast'
import UploadCard from './components/UploadCard.vue'
import ResultDashboard from './components/ResultDashboard.vue'

const toast = useToast()

// Estado de la aplicación
const estado = ref('inicio') // 'inicio' | 'procesando' | 'resultado' | 'error'
const resultado = ref(null)
const error = ref(null)

// Configuración
// Por defecto usa el mismo origen (FastAPI sirve la demo y la API).
// Se puede apuntar a otra API con VITE_API_URL / VITE_HEALTH_URL.
const API_URL = import.meta.env.VITE_API_URL || '/api/v1/analyze-cv'
const HEALTH_URL = import.meta.env.VITE_HEALTH_URL || '/health'
const MAX_PDF_SIZE = 5 * 1024 * 1024 // 5 MB
const MOTORES_DISPONIBLES = ['tfidf'] // Solo TF-IDF en la demo

async function procesarCV(archivo, oferta, motor = 'tfidf') {
  estado.value = 'procesando'
  error.value = null
  resultado.value = null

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
    estado.value = 'error'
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
  // Verificar que la API responde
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
  <div class="app-layout">
    <header class="app-header">
      <div class="header-content">
        <h1 class="app-title">
          CV-Decoder Demo
        </h1>
        <div style="display: flex; gap: 0.5rem; align-items: center;">
          <span
            class="p-tag p-tag-info"
            style="font-size: 0.75rem;"
          >MVP Local</span>
        </div>
      </div>
    </header>

    <main class="app-main">
      <section
        v-if="estado === 'inicio'"
        class="animate-fade-in"
      >
        <h2 class="section-title">
          Analizar CV contra una oferta
        </h2>
        <UploadCard
          :max-size="MAX_PDF_SIZE"
          :motores="MOTORES_DISPONIBLES"
          @procesar="procesarCV"
        />
      </section>

      <section
        v-else-if="estado === 'procesando'"
        class="animate-fade-in"
      >
        <div style="text-align: center; padding: 3rem;">
          <ProgressSpinner
            :stroke-width="4"
            size="60"
          />
          <p style="margin-top: 1.5rem; color: var(--text-color-secondary);">
            Procesando CV y comparando con la oferta...
          </p>
          <p style="font-size: 0.875rem; color: var(--text-color-secondary);">
            Esto puede tardar unos segundos
          </p>
        </div>
      </section>

      <section
        v-else-if="estado === 'resultado' && resultado"
        class="animate-fade-in"
      >
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.5rem; flex-wrap: wrap; gap: 1rem;">
          <h2
            class="section-title"
            style="margin: 0;"
          >
            Resultado del diagnóstico
          </h2>
          <Button
            label="Nuevo análisis"
            icon="pi pi-plus"
            class="p-button-outlined"
            @click="reiniciar"
          />
        </div>
        <ResultDashboard :data="resultado" />
      </section>

      <section
        v-else-if="estado === 'error'"
        class="animate-fade-in"
      >
        <div style="text-align: center; padding: 3rem;">
          <div style="font-size: 3rem; margin-bottom: 1rem;">
            ⚠️
          </div>
          <h2 style="margin: 0 0 1rem; color: #ef4444;">
            Error al procesar
          </h2>
          <p style="color: var(--text-color-secondary); max-width: 400px; margin: 0 auto 2rem;">
            {{ error }}
          </p>
          <Button
            label="Volver a intentar"
            icon="pi pi-arrow-left"
            @click="reiniciar"
          />
        </div>
      </section>
    </main>

    <footer class="app-footer">
      CV-Decoder · Inteligencia Artificial · IUA 2026 ·
      <a
        href="https://github.com/maxiteyo/CV-Decoder"
        target="_blank"
        rel="noopener"
        style="color: var(--primary-color); text-decoration: none;"
      >
        GitHub
      </a>
    </footer>

    <Toast />
  </div>
</template>

<style scoped>
/* Estilos globales ya están en style.css */
</style>