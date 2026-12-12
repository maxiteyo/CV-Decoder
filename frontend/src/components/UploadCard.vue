<script setup>
import { computed, ref } from 'vue'
import AppAccordion from './ui/AppAccordion.vue'
import AppButton from './ui/AppButton.vue'
import AppCard from './ui/AppCard.vue'
import AppChip from './ui/AppChip.vue'
import AppProgressBar from './ui/AppProgressBar.vue'

const props = defineProps({
  maxSize: { type: Number, required: true },
  motores: { type: Array, default: () => ['tfidf'] },
  procesando: { type: Boolean, default: false },
  errorApi: { type: String, default: '' }
})

const emit = defineEmits(['procesar'])

const archivo = ref(null)
const oferta = ref('')
const motor = ref('tfidf')
const arrastrando = ref(false)
const errorArchivo = ref('')
const inputFile = ref(null)

const MIN_PALABRAS = 50

const maxSizeMB = computed(() => Math.round(props.maxSize / (1024 * 1024)))
const palabrasOferta = computed(() => contarPalabras(oferta.value))
const progresoOferta = computed(() => Math.min(100, Math.round((palabrasOferta.value / MIN_PALABRAS) * 100)))
const ofertaCompleta = computed(() => palabrasOferta.value >= MIN_PALABRAS)
const archivoValido = computed(() =>
  Boolean(
    archivo.value &&
    esPdf(archivo.value) &&
    archivo.value.size <= props.maxSize
  )
)
const puedeProcesar = computed(() => archivoValido.value && ofertaCompleta.value && !props.procesando)

const motivoBloqueo = computed(() => {
  if (props.procesando) return 'Analizando el CV y comparándolo con la oferta.'
  if (!archivo.value) return 'Agregá tu CV en PDF para continuar.'
  if (!archivoValido.value) return 'Revisá el archivo: debe ser un PDF de hasta 5 MB.'
  if (!ofertaCompleta.value) {
    const faltan = MIN_PALABRAS - palabrasOferta.value
    return `Faltan ${faltan} ${faltan === 1 ? 'palabra' : 'palabras'} en la oferta.`
  }
  return ''
})

const errorApiArchivo = computed(() => {
  const mensaje = (props.errorApi || '').toLowerCase()
  if (!mensaje) return ''
  return mensaje.includes('pdf') || mensaje.includes('escaneo') || mensaje.includes('texto usable')
    ? props.errorApi
    : ''
})

const errorApiOferta = computed(() => {
  const mensaje = (props.errorApi || '').toLowerCase()
  if (!mensaje) return ''
  return mensaje.includes('oferta') ? props.errorApi : ''
})

const errorApiGeneral = computed(() => {
  if (!props.errorApi) return ''
  return errorApiArchivo.value || errorApiOferta.value ? '' : props.errorApi
})

function contarPalabras(texto) {
  return texto.trim().split(/\s+/).filter(Boolean).length
}

function esPdf(file) {
  return file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf')
}

function onFileSelect(event) {
  const file = event.target.files?.[0]
  if (file) validarArchivo(file)
  event.target.value = ''
}

function onDrop(event) {
  event.preventDefault()
  arrastrando.value = false
  if (props.procesando) return
  const file = event.dataTransfer.files[0]
  if (file) validarArchivo(file)
}

function onDragOver(event) {
  event.preventDefault()
  if (!props.procesando) arrastrando.value = true
}

function onDragLeave(event) {
  event.preventDefault()
  arrastrando.value = false
}

function validarArchivo(file) {
  errorArchivo.value = ''
  if (!esPdf(file)) {
    errorArchivo.value = 'El archivo debe ser un PDF.'
    archivo.value = null
    return
  }
  if (file.size > props.maxSize) {
    errorArchivo.value = `El archivo supera los ${maxSizeMB.value} MB.`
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
  <div class="upload-view">
    <div class="page-heading upload-heading">
      <h1 class="page-title">
        Analizá tu CV contra una oferta
      </h1>
      <p class="page-subtitle">
        En menos de un minuto vas a saber qué tan bien encaja tu CV con la búsqueda y qué mejorar primero.
      </p>
    </div>

    <div class="upload-grid">
      <AppCard class="upload-card">
        <div class="step-heading">
          <span
            class="step-number"
            aria-hidden="true"
          >1</span>
          <h2 class="step-title">
            Tu CV
          </h2>
        </div>

        <div
          v-if="!archivo"
          class="dropzone"
          :class="{
            'is-dragging': arrastrando,
            'has-error': errorArchivo,
            'is-disabled': procesando
          }"
          @drop="onDrop"
          @dragover="onDragOver"
          @dragleave="onDragLeave"
        >
          <input
            id="cv-file"
            ref="inputFile"
            type="file"
            accept="application/pdf,.pdf,application/x-pdf,.PDF"
            class="file-input"
            :disabled="procesando"
            aria-label="Elegir archivo de CV en PDF"
            @change="onFileSelect"
          >

          <span
            class="dropzone-icon"
            aria-hidden="true"
          >
            <svg
              width="24"
              height="24"
              viewBox="0 0 24 24"
              fill="none"
            >
              <path
                d="M12 16V6m0 0-4 4m4-4 4 4M5 18.5h14"
                stroke="currentColor"
                stroke-width="1.8"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
          </span>
          <p class="dropzone-title">
            Arrastrá tu CV acá
          </p>
          <p class="dropzone-help">
            Solo PDF con texto seleccionable · máx. {{ maxSizeMB }} MB
          </p>
          <span class="dropzone-button">
            Elegir archivo
          </span>
        </div>

        <div
          v-else
          class="file-card"
        >
          <span
            class="pdf-icon"
            aria-hidden="true"
          >PDF</span>
          <div class="file-data">
            <p class="file-name">
              {{ archivo.name }}
            </p>
            <p class="file-size">
              {{ formatearTamaño(archivo.size) }}
            </p>
          </div>
          <AppButton
            variant="ghost"
            icon-only
            aria-label="Quitar archivo"
            :disabled="procesando"
            @click.stop="quitarArchivo"
          >
            ×
          </AppButton>
        </div>

        <p
          v-if="errorArchivo || errorApiArchivo"
          class="field-error"
          role="alert"
        >
          {{ errorArchivo || errorApiArchivo }}
        </p>
      </AppCard>

      <AppCard class="upload-card">
        <div class="step-heading">
          <span
            class="step-number"
            aria-hidden="true"
          >2</span>
          <h2 class="step-title">
            La oferta laboral
          </h2>
        </div>

        <label
          class="sr-only"
          for="oferta-input"
        >Texto de la oferta laboral</label>
        <textarea
          id="oferta-input"
          v-model="oferta"
          class="offer-textarea"
          :disabled="procesando"
          placeholder="Pegá el texto completo de la oferta: descripción del puesto, requisitos, tecnologías, años de experiencia, etc."
        />

        <div class="offer-counter">
          <span :class="{ 'is-complete': ofertaCompleta }">
            {{ palabrasOferta }} / {{ MIN_PALABRAS }} palabras
          </span>
          <span class="offer-hint">
            Mínimo {{ MIN_PALABRAS }}
          </span>
        </div>
        <AppProgressBar
          :value="progresoOferta"
          :tone="ofertaCompleta ? 'success' : 'primary'"
          :height="6"
        />

        <p
          v-if="errorApiOferta"
          class="field-error"
          role="alert"
        >
          {{ errorApiOferta }}
        </p>
      </AppCard>
    </div>

    <p
      v-if="errorApiGeneral"
      class="error-banner"
      role="alert"
    >
      {{ errorApiGeneral }}
    </p>

    <AppCard class="actions-card">
      <div class="actions-row">
        <AppAccordion
          id="opciones-avanzadas"
          class="advanced"
        >
          <template #header>
            <span class="advanced-title">Opciones avanzadas</span>
          </template>

          <div class="advanced-body">
            <fieldset class="motor-fieldset">
              <legend class="motor-legend">
                Motor de similitud
              </legend>
              <div class="motor-options">
                <label
                  v-for="m in motores"
                  :key="m"
                  class="motor-option"
                >
                  <input
                    :id="`motor-${m}`"
                    v-model="motor"
                    type="radio"
                    :value="m"
                    name="motor"
                    :disabled="procesando"
                  >
                  <span>{{ m.toUpperCase() }}</span>
                  <AppChip
                    v-if="m === 'tfidf'"
                    variant="success"
                  >
                    TF-IDF · recomendado
                  </AppChip>
                </label>
              </div>
            </fieldset>

            <p class="privacy-note">
              <span
                class="privacy-icon"
                aria-hidden="true"
              >
                <svg
                  width="15"
                  height="15"
                  viewBox="0 0 24 24"
                  fill="none"
                >
                  <rect
                    x="5"
                    y="10"
                    width="14"
                    height="10"
                    rx="2"
                    stroke="currentColor"
                    stroke-width="1.8"
                  />
                  <path
                    d="M8 10V7a4 4 0 1 1 8 0v3"
                    stroke="currentColor"
                    stroke-width="1.8"
                    stroke-linecap="round"
                  />
                </svg>
              </span>
              Tu CV se procesa localmente y no se guarda.
            </p>
          </div>
        </AppAccordion>

        <div class="action-submit">
          <AppButton
            size="lg"
            :loading="procesando"
            :disabled="!puedeProcesar"
            @click="enviar"
          >
            Analizar CV
          </AppButton>
          <p
            v-if="!puedeProcesar"
            class="action-help"
            aria-live="polite"
          >
            {{ motivoBloqueo }}
          </p>
        </div>
      </div>
    </AppCard>
  </div>
</template>

<style scoped>
.upload-view {
  --control-height: clamp(180px, 23vh, 250px);
}

.upload-heading {
  max-width: 900px;
}

.upload-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 24px;
  margin-top: clamp(16px, 2.6vh, 24px);
}

.upload-card {
  display: flex;
  flex-direction: column;
}

.step-heading {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 18px;
}

.step-number {
  width: 28px;
  height: 28px;
  flex: none;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: var(--color-lime);
  color: #030407;
  font-size: 13px;
  font-weight: 700;
}

.step-title {
  margin: 0;
  font-size: 18px;
  line-height: 1.25;
  font-weight: 700;
  letter-spacing: -.015em;
}

.dropzone,
.file-card {
  min-height: var(--control-height);
  border-radius: 16px;
}

.dropzone {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 24px;
  background: rgba(21, 88, 201, .12);
  border: 2px dashed var(--color-primary);
  text-align: center;
  cursor: pointer;
  transition: background-color .18s ease, border-color .18s ease;
}

.file-input {
  position: absolute;
  inset: 0;
  z-index: 2;
  width: 100%;
  height: 100%;
  opacity: 0;
  cursor: pointer;
}

.dropzone:focus-within {
  outline: 2px solid var(--color-lime);
  outline-offset: 2px;
}

.dropzone:hover,
.dropzone.is-dragging {
  background: rgba(21, 88, 201, .2);
  border-color: var(--color-blue-text);
  border-style: solid;
}

.dropzone.is-disabled {
  cursor: wait;
  opacity: .72;
}

.dropzone.is-disabled .file-input {
  cursor: wait;
}

.dropzone.has-error {
  border-color: var(--color-danger);
  background: var(--color-danger-bg);
}

.dropzone-icon {
  width: 52px;
  height: 52px;
  display: grid;
  place-items: center;
  margin-bottom: 4px;
  border-radius: 50%;
  background: rgba(21, 88, 201, .25);
  color: var(--color-blue-text);
}

.dropzone-title {
  margin: 0;
  font-size: 16px;
  font-weight: 600;
}

.dropzone-help {
  margin: 0 0 10px;
  color: var(--color-text-soft);
  font-size: 13px;
}

.dropzone-button {
  min-height: 44px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0 18px;
  border: 1px solid var(--color-border);
  border-radius: 11px;
  background: var(--color-surface);
  color: var(--color-blue-text);
  font-size: 14px;
  font-weight: 600;
  pointer-events: none;
}

.file-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 20px;
  background: rgba(21, 88, 201, .16);
  border: 1px solid var(--color-primary);
}

.pdf-icon {
  width: 48px;
  height: 56px;
  flex: none;
  display: grid;
  place-items: center;
  border-radius: 10px;
  background: var(--color-danger-bg);
  color: var(--color-danger-text);
  font-size: 12px;
  font-weight: 700;
  letter-spacing: .04em;
}

.file-data {
  min-width: 0;
  flex: 1;
}

.file-name {
  margin: 0;
  overflow: hidden;
  color: var(--color-text);
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.file-size {
  margin: 4px 0 0;
  color: var(--color-text-soft);
  font-size: 13px;
}

.field-error {
  margin: 10px 0 0;
  padding: 10px 12px;
  border: 1px solid rgba(255, 90, 90, .35);
  border-radius: 10px;
  background: var(--color-danger-bg);
  color: var(--color-danger-text);
  font-size: 13px;
  font-weight: 600;
}

.error-banner {
  margin: 20px 0 0;
  padding: 12px 14px;
  border: 1px solid rgba(255, 90, 90, .35);
  border-radius: 12px;
  background: var(--color-danger-bg);
  color: var(--color-danger-text);
  font-size: 13px;
  font-weight: 600;
}

.offer-textarea {
  width: 100%;
  height: var(--control-height);
  min-height: var(--control-height);
  resize: vertical;
  padding: 14px 16px;
  border: 1px solid var(--color-input-border);
  border-radius: 12px;
  background: var(--color-surface-input);
  color: var(--color-text);
  font-size: 14px;
  line-height: 1.55;
  transition: border-color .18s ease, box-shadow .18s ease;
}

.offer-textarea::placeholder {
  color: var(--color-text-soft);
  opacity: .9;
}

.offer-textarea:focus {
  border-color: var(--color-primary);
  box-shadow: 0 0 0 3px rgba(212, 255, 36, .22);
  outline: 2px solid var(--color-lime);
  outline-offset: 1px;
}

.offer-textarea:disabled {
  background: var(--color-surface-muted);
  color: var(--color-text-soft);
}

.offer-counter {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin: 10px 0 8px;
  color: var(--color-text-soft);
  font-size: 13px;
}

.offer-counter .is-complete {
  color: var(--color-success-text);
  font-weight: 600;
}

.offer-hint {
  font-size: 12px;
}

.actions-card {
  margin-top: clamp(16px, 2.6vh, 24px);
}

.actions-row {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 32px;
}

.advanced {
  flex: 1;
  min-width: 0;
}

.advanced-title {
  color: var(--color-text);
  font-size: 14px;
  font-weight: 600;
}

.advanced-body {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.motor-fieldset {
  margin: 0;
  padding: 0;
  border: 0;
}

.motor-legend {
  margin-bottom: 8px;
  color: var(--color-text-soft);
  font-size: 13px;
  font-weight: 600;
}

.motor-options {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.motor-option {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  color: var(--color-text);
  font-size: 14px;
  cursor: pointer;
}

.motor-option input {
  width: 16px;
  height: 16px;
  accent-color: var(--color-primary);
}

.privacy-note {
  margin: 0;
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--color-text-soft);
  font-size: 13px;
}

.privacy-icon {
  display: inline-flex;
  color: var(--color-success-text);
}

.action-submit {
  width: 100%;
  max-width: 260px;
  flex: none;
}

.action-submit :deep(.ui-button) {
  width: 100%;
}

.action-help {
  margin: 8px 0 0;
  color: var(--color-text-soft);
  font-size: 12px;
  line-height: 1.4;
  text-align: center;
}

@media (max-width: 767px) {
  .upload-grid {
    grid-template-columns: 1fr;
    margin-top: 20px;
  }

  .actions-card {
    margin-top: 20px;
  }

  .actions-row {
    align-items: stretch;
    flex-direction: column;
    gap: 20px;
  }

  .action-submit {
    max-width: none;
  }
}
</style>
