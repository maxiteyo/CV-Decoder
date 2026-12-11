<script setup>
import { computed } from 'vue'
import DimensionBars from './DimensionBars.vue'
import SkillEvidence from './SkillEvidence.vue'
import RequirementsPanel from './RequirementsPanel.vue'

const props = defineProps({
  data: { type: Object, required: true }
})

const d = computed(() => props.data)

const nivelMatch = computed(() => d.value?.nivel_match || 'desconocido')

// La API usa: bajo | medio | bueno | muy bueno
const badgeColor = computed(() => ({
  'muy bueno': 'success',
  bueno: 'success',
  medio: 'warn',
  bajo: 'danger'
}[nivelMatch.value] || 'info'))

const dimensiones = computed(() => {
  const dim = d.value?.dimensiones
  if (!dim) return []
  return [
    { key: 'parseabilidad', label: 'Parseabilidad', icon: 'pi pi-file-text', color: '#2563eb' },
    { key: 'secciones', label: 'Secciones', icon: 'pi pi-list', color: '#059669' },
    { key: 'keyword_gap', label: 'Brecha de habilidades', icon: 'pi pi-search', color: '#d97706' },
    { key: 'similitud', label: 'Similitud textual', icon: 'pi pi-sitemap', color: '#7c3aed' }
  ].map(item => ({
    ...item,
    value: dim[item.key]?.puntaje ?? 0,
    detalle: dim[item.key]?.detalle || {}
  }))
})

const chartData = computed(() => ({
  labels: dimensiones.value.map(d => d.label),
  datasets: [{
    label: 'Puntaje (0-100)',
    data: dimensiones.value.map(d => d.value),
    backgroundColor: dimensiones.value.map(d => d.color + '40'),
    borderColor: dimensiones.value.map(d => d.color),
    borderWidth: 2,
    pointBackgroundColor: dimensiones.value.map(d => d.color),
    pointBorderColor: '#fff',
    pointRadius: 4,
    pointHoverRadius: 6
  }]
}))

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  scales: {
    r: {
      angleLines: { color: '#e2e8f0' },
      grid: { color: '#e2e8f0' },
      pointLabels: { font: { size: 12 }, color: '#1e293b' },
      suggestedMin: 0,
      suggestedMax: 100,
      ticks: { display: false }
    }
  },
  plugins: {
    legend: { display: false },
    tooltip: {
      callbacks: {
        label: ctx => `${ctx.dataset.label}: ${ctx.raw.toFixed(1)}`
      }
    }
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
}

function abrirSwagger() {
  window.open('/docs', '_blank')
}
</script>

<template>
  <div>
    <!-- Header con score principal -->
    <Card class="card-elevated animate-fade-in">
      <template #content>
        <div style="display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 1.5rem;">
          <div style="display: flex; align-items: center; gap: 1.5rem;">
            <div style="text-align: center; padding: 1.5rem; background: linear-gradient(135deg, var(--primary-color), #3b82f6); border-radius: var(--radius); color: white; min-width: 120px;">
              <div style="font-size: 2.5rem; font-weight: 700; line-height: 1;">
                {{ d.puntaje_match }}
              </div>
              <div style="font-size: 0.75rem; opacity: 0.9; text-transform: uppercase; letter-spacing: 0.05em;">
                Puntaje Match
              </div>
            </div>
            <div>
              <Tag
                :value="nivelMatch"
                :severity="badgeColor"
                style="font-size: 1rem; padding: 0.5rem 1rem;"
              />
              <p style="margin: 0.5rem 0 0; font-size: 0.875rem; color: var(--text-color-secondary);">
                ATS: <strong>{{ d.puntaje_ats }}</strong> ·
                Similitud: <strong>{{ d.dimensiones?.similitud?.puntaje ?? 0 }}</strong>
              </p>
            </div>
          </div>

          <div style="display: flex; gap: 0.5rem; flex-wrap: wrap;">
            <Button
              label="Descargar JSON"
              icon="pi pi-download"
              class="p-button-outlined"
              @click="descargarJSON"
            />
            <Button
              label="Ver en Swagger"
              icon="pi pi-external-link"
              class="p-button-outlined p-button-secondary"
              @click="abrirSwagger"
            />
          </div>
        </div>
      </template>
    </Card>

    <!-- Grid principal -->
    <div class="result-grid">
      <!-- Radar + Barras -->
      <Card class="card-elevated card-wide animate-fade-in">
        <template #header>
          <h3 style="margin: 0; display: flex; align-items: center; gap: 0.5rem;">
            <span class="pi pi-chart-radar" /> Dimensiones del diagnóstico
          </h3>
        </template>

        <template #content>
          <div class="chart-grid">
            <div class="chart-box">
              <Chart
                type="radar"
                :data="chartData"
                :options="chartOptions"
              />
            </div>
            <DimensionBars :dimensiones="dimensiones" />
          </div>
        </template>
      </Card>

      <!-- Skills evidencia -->
      <Card class="card-elevated animate-fade-in">
        <template #content>
          <SkillEvidence :evidencia="d.evidencia_skills" />
        </template>
      </Card>

      <!-- Requisitos -->
      <Card class="card-elevated animate-fade-in">
        <template #content>
          <RequirementsPanel :requisitos="d.requisitos" />
        </template>
      </Card>

      <!-- Metadatos + Alertas + Seniority -->
      <Card class="card-elevated card-wide animate-fade-in">
        <template #header>
          <h3 style="margin: 0; display: flex; align-items: center; gap: 0.5rem;">
            <span class="pi pi-info-circle" /> Detalles y metadatos
          </h3>
        </template>

        <template #content>
          <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1.5rem;">
            <!-- Metadatos -->
            <div>
              <h4 style="margin: 0 0 1rem; font-size: 0.875rem; font-weight: 600; color: var(--text-color-secondary); text-transform: uppercase; letter-spacing: 0.05em;">
                Metadatos
              </h4>
              <div class="metadata-grid">
                <div class="metadata-item">
                  <div class="metadata-label">
                    Archivo
                  </div>
                  <div class="metadata-value">
                    {{ d.metadatos?.archivo || '—' }}
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Páginas
                  </div>
                  <div class="metadata-value">
                    {{ d.metadatos?.paginas || '—' }}
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Palabras
                  </div>
                  <div class="metadata-value">
                    {{ d.metadatos?.palabras || '—' }}
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Motor similitud
                  </div>
                  <div class="metadata-value">
                    {{ d.metadatos?.motor_similitud || 'tfidf' }}
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Tiempo procesamiento
                  </div>
                  <div class="metadata-value">
                    {{ d.metadatos?.tiempo_ms || '—' }} ms
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Secciones detectadas
                  </div>
                  <div class="metadata-value">
                    <span v-if="d.requisitos?.secciones_detectadas?.length">
                      <Tag
                        v-for="s in d.requisitos.secciones_detectadas"
                        :key="s"
                        :value="s"
                        style="margin: 0.125rem; font-size: 0.6875rem;"
                      />
                    </span>
                    <span v-else>—</span>
                  </div>
                </div>
              </div>
            </div>

            <!-- Calibración -->
            <div v-if="d.dimensiones?.similitud?.calibracion">
              <h4 style="margin: 0 0 1rem; font-size: 0.875rem; font-weight: 600; color: var(--text-color-secondary); text-transform: uppercase; letter-spacing: 0.05em;">
                Calibración de similitud
              </h4>
              <div class="metadata-grid">
                <div class="metadata-item">
                  <div class="metadata-label">
                    a1 (20 pts)
                  </div>
                  <div class="metadata-value">
                    {{ d.dimensiones.similitud.calibracion.a1 }}
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    a2 (80 pts)
                  </div>
                  <div class="metadata-value">
                    {{ d.dimensiones.similitud.calibracion.a2 }}
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    a3 (95 pts)
                  </div>
                  <div class="metadata-value">
                    {{ d.dimensiones.similitud.calibracion.a3 }}
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Split
                  </div>
                  <div class="metadata-value">
                    {{ d.dimensiones.similitud.calibracion.split }}
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Similitud cruda
                  </div>
                  <div class="metadata-value">
                    {{ d.dimensiones.similitud.crudo }}
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Fuente
                  </div>
                  <div class="metadata-value">
                    {{ d.dimensiones.similitud.fuente }}
                  </div>
                </div>
              </div>
            </div>

            <!-- Seniority -->
            <div v-if="d.seniority">
              <h4 style="margin: 0 0 1rem; font-size: 0.875rem; font-weight: 600; color: var(--text-color-secondary); text-transform: uppercase; letter-spacing: 0.05em;">
                Seniority
              </h4>
              <div class="metadata-grid">
                <div class="metadata-item">
                  <div class="metadata-label">
                    Años CV
                  </div>
                  <div class="metadata-value">
                    {{ d.seniority.anos_cv ?? '—' }}
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Años pedidos
                  </div>
                  <div class="metadata-value">
                    {{ d.seniority.anos_pedidos ?? '—' }}
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Nivel CV
                  </div>
                  <div class="metadata-value">
                    {{ d.seniority.nivel_cv ?? '—' }}
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Nivel oferta
                  </div>
                  <div class="metadata-value">
                    {{ d.seniority.nivel_oferta ?? '—' }}
                  </div>
                </div>
                <div
                  class="metadata-item"
                  style="grid-column: span 2;"
                >
                  <div class="metadata-label">
                    Ajuste aplicado
                  </div>
                  <div
                    class="metadata-value"
                    :style="{ color: d.seniority.ajuste < 1 ? '#ef4444' : 'var(--text-color)' }"
                  >
                    {{ (d.seniority.ajuste * 100).toFixed(0) }}%
                  </div>
                </div>
              </div>
            </div>

            <!-- Alertas -->
            <div v-if="d.alertas?.length">
              <h4 style="margin: 0 0 1rem; font-size: 0.875rem; font-weight: 600; color: var(--text-color-secondary); text-transform: uppercase; letter-spacing: 0.05em;">
                Alertas
              </h4>
              <div style="display: flex; flex-wrap: wrap; gap: 0.5rem;">
                <Tag
                  v-for="a in d.alertas"
                  :key="a"
                  :value="a"
                  severity="warn"
                  style="font-size: 0.75rem;"
                />
              </div>
            </div>

            <!-- Cobertura requisitos -->
            <div>
              <h4 style="margin: 0 0 1rem; font-size: 0.875rem; font-weight: 600; color: var(--text-color-secondary); text-transform: uppercase; letter-spacing: 0.05em;">
                Cobertura
              </h4>
              <div class="metadata-grid">
                <div class="metadata-item">
                  <div class="metadata-label">
                    Obligatorios
                  </div>
                  <div class="metadata-value">
                    <span class="badge-count obligatorios">{{ d.requisitos?.obligatorios_cumplidos?.length || 0 }}</span>
                    /
                    <span class="badge-count obligatorios">{{ (d.requisitos?.obligatorios_cumplidos?.length || 0) + (d.requisitos?.obligatorios_faltantes?.length || 0) }}</span>
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Deseables
                  </div>
                  <div class="metadata-value">
                    <span class="badge-count deseables">{{ d.requisitos?.deseables_cumplidos?.length || 0 }}</span>
                    /
                    <span class="badge-count deseables">{{ (d.requisitos?.deseables_cumplidos?.length || 0) + (d.requisitos?.deseables_faltantes?.length || 0) }}</span>
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Cobertura obligatorios
                  </div>
                  <div
                    class="metadata-value"
                    :style="{ color: (d.requisitos?.cobertura_obligatorios || 0) >= 50 ? '#059669' : '#ef4444' }"
                  >
                    {{ (d.requisitos?.cobertura_obligatorios || 0).toFixed(1) }}%
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Cobertura total
                  </div>
                  <div class="metadata-value">
                    {{ (d.requisitos?.cobertura_total || 0).toFixed(1) }}%
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Cap match
                  </div>
                  <div class="metadata-value">
                    {{ d.requisitos?.cap_match ?? '—' }}
                  </div>
                </div>
                <div class="metadata-item">
                  <div class="metadata-label">
                    Bono skills
                  </div>
                  <div class="metadata-value">
                    {{ d.requisitos?.bono_skills ?? 0 }}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </template>
      </Card>
    </div>
  </div>
</template>

<style scoped>
.card-wide {
  grid-column: 1 / -1;
}

.chart-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 2rem;
  align-items: start;
}

.chart-grid > * {
  min-width: 0;
}

.chart-box {
  height: 300px;
  width: 100%;
  max-width: 340px;
  margin: 0 auto;
  min-width: 0;
}

@media (min-width: 900px) {
  .chart-grid {
    grid-template-columns: minmax(0, 1fr) minmax(0, 1.3fr);
  }
}
</style>