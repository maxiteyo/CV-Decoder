<script setup>
import { ref, computed } from 'vue'

const props = defineProps({
  maxSize: { type: Number, required: true },
  motores: { type: Array, default: () => ['tfidf'] }
})

const emit = defineEmits(['procesar'])

const archivo = ref(null)
const oferta = ref('')
const motor = ref('tfidf')
const arrastrando = ref(false)
const errorArchivo = ref('')
const inputFile = ref(null)

// La API exige un mínimo de 20 palabras en la oferta.
const MIN_PALABRAS = 20

const maxSizeMB = computed(() => Math.round(props.maxSize / (1024 * 1024)))
const palabrasOferta = computed(() => contarPalabras(oferta.value))
const ofertaValida = computed(() => palabrasOferta.value >= MIN_PALABRAS)
const archivoValido = computed(() =>
  Boolean(
    archivo.value &&
    esPdf(archivo.value) &&
    archivo.value.size <= props.maxSize
  )
)
const puedeProcesar = computed(() => archivoValido.value && ofertaValida.value)

function contarPalabras(texto) {
  return texto.trim().split(/\s+/).filter(Boolean).length
}

function esPdf(file) {
  return file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf')
}

function abrirSelector() {
  inputFile.value?.click()
}

function onFileSelect(event) {
  const file = event.target.files?.[0]
  if (file) validarArchivo(file)
}

function onDrop(event) {
  event.preventDefault()
  arrastrando.value = false
  const file = event.dataTransfer.files[0]
  if (file) validarArchivo(file)
}

function onDragOver(event) {
  event.preventDefault()
  arrastrando.value = true
}

function onDragLeave(event) {
  event.preventDefault()
  arrastrando.value = false
}

function validarArchivo(file) {
  errorArchivo.value = ''
  if (!esPdf(file)) {
    errorArchivo.value = 'El archivo debe ser un PDF'
    archivo.value = null
    return
  }
  if (file.size > props.maxSize) {
    errorArchivo.value = `El archivo supera los ${maxSizeMB.value} MB`
    archivo.value = null
    return
  }
  archivo.value = file
}

function quitarArchivo() {
  archivo.value = null
  errorArchivo.value = ''
  if (inputFile.value) inputFile.value.value = ''
}

function formatearTamaño(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

function enviar() {
  if (puedeProcesar.value) {
    emit('procesar', archivo.value, oferta.value.trim(), motor.value)
  }
}
</script>

<template>
  <Card
    class="card-elevated"
    style="max-width: 720px; margin: 0 auto;"
  >
    <template #header>
      <div style="display: flex; align-items: center; gap: 0.75rem;">
        <span style="font-size: 1.5rem;">📤</span>
        <div>
          <h3 style="margin: 0; font-size: 1.125rem;">
            Cargar CV y oferta
          </h3>
          <p style="margin: 0; font-size: 0.875rem; color: var(--text-color-secondary);">
            Subí el PDF del CV y pegá el texto de la oferta laboral
          </p>
        </div>
      </div>
    </template>

    <template #content>
      <div style="display: flex; flex-direction: column; gap: 1.5rem;">
        <!-- PDF Upload -->
        <div>
          <label style="display: block; font-weight: 500; margin-bottom: 0.5rem;">
            CV en PDF <span style="color: #ef4444;">*</span>
          </label>

          <input
            ref="inputFile"
            type="file"
            accept="application/pdf,.pdf"
            class="hidden"
            @change="onFileSelect"
          >

          <div
            v-if="!archivo"
            class="upload-zone"
            :class="{ 'p-highlight': arrastrando, 'p-invalid': errorArchivo }"
            role="button"
            tabindex="0"
            @click="abrirSelector"
            @keydown.enter.prevent="abrirSelector"
            @keydown.space.prevent="abrirSelector"
            @drop="onDrop"
            @dragover="onDragOver"
            @dragleave="onDragLeave"
          >
            <div style="font-size: 2.5rem; margin-bottom: 0.75rem;">
              📄
            </div>
            <p style="margin: 0 0 0.5rem; font-weight: 500;">
              Arrastrá tu CV (PDF) aquí o clickeá para seleccionar
            </p>
            <p style="margin: 0; font-size: 0.875rem; color: var(--text-color-secondary);">
              Máximo {{ maxSizeMB }} MB · Solo PDF con capa de texto
            </p>
          </div>

          <div
            v-else
            class="upload-zone"
            style="border-style: solid; border-color: var(--primary-color); background: #eff6ff; display: flex; align-items: center; justify-content: space-between; padding: 1rem 1.5rem; text-align: left;"
          >
            <div style="display: flex; align-items: center; gap: 1rem; min-width: 0;">
              <span style="font-size: 2rem;">📄</span>
              <div style="min-width: 0;">
                <p style="margin: 0; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
                  {{ archivo.name }}
                </p>
                <p style="margin: 0; font-size: 0.875rem; color: var(--text-color-secondary);">
                  {{ formatearTamaño(archivo.size) }}
                </p>
              </div>
            </div>
            <Button
              icon="pi pi-times"
              severity="secondary"
              text
              aria-label="Quitar archivo"
              @click.stop="quitarArchivo"
            />
          </div>

          <p
            v-if="errorArchivo"
            style="margin: 0.5rem 0 0; font-size: 0.8125rem; color: #ef4444; display: flex; align-items: center; gap: 0.375rem;"
          >
            <span>⚠</span> {{ errorArchivo }}
          </p>
        </div>

        <Divider />

        <!-- Oferta -->
        <div>
          <label style="display: block; font-weight: 500; margin-bottom: 0.5rem;">
            Texto de la oferta laboral <span style="color: #ef4444;">*</span>
          </label>
          <Textarea
            v-model="oferta"
            rows="6"
            placeholder="Pegá aquí el texto completo de la oferta laboral: descripción del puesto, requisitos, tecnologías, años de experiencia solicitados, etc."
            :auto-resize="true"
            style="width: 100%;"
          />
          <p style="margin: 0.5rem 0 0; font-size: 0.8125rem; color: var(--text-color-secondary);">
            Mínimo {{ MIN_PALABRAS }} palabras · {{ palabrasOferta }} palabras
          </p>
        </div>

        <Divider />

        <!-- Motor (solo informativo en demo) -->
        <div>
          <label style="display: block; font-weight: 500; margin-bottom: 0.5rem;">
            Motor de similitud
          </label>
          <div style="display: flex; align-items: center; gap: 1rem; flex-wrap: wrap;">
            <div
              v-for="m in motores"
              :key="m"
              style="display: flex; align-items: center; gap: 0.5rem;"
            >
              <input
                :id="`motor-${m}`"
                v-model="motor"
                type="radio"
                :value="m"
                name="motor"
              >
              <label
                :for="`motor-${m}`"
                style="cursor: pointer; font-size: 0.875rem;"
              >
                {{ m.toUpperCase() }}
                <span
                  v-if="m === 'tfidf'"
                  class="p-tag p-tag-info"
                  style="margin-left: 0.375rem; font-size: 0.625rem;"
                >Oficial</span>
              </label>
            </div>
          </div>
          <p style="margin: 0.5rem 0 0; font-size: 0.8125rem; color: var(--text-color-secondary);">
            La demo usa TF-IDF calibrado (motor oficial). Embeddings disponibles solo en entorno local.
          </p>
        </div>

        <!-- Botón procesar -->
        <div style="display: flex; justify-content: center; margin-top: 0.5rem;">
          <Button
            label="Analizar CV"
            icon="pi pi-search"
            :disabled="!puedeProcesar"
            size="large"
            style="min-width: 220px;"
            @click="enviar"
          />
        </div>

        <p
          v-if="!puedeProcesar && (archivo || oferta)"
          style="margin: 0.75rem 0 0; text-align: center; font-size: 0.8125rem; color: var(--text-color-secondary);"
        >
          Completá ambos campos para habilitar el análisis
        </p>
      </div>
    </template>
  </Card>
</template>