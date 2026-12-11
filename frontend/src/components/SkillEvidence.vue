<script setup>
import { computed } from 'vue'

const props = defineProps({
  evidencia: { type: Object, default: () => ({}) }
})

const secciones = computed(() => [
  { key: 'en_experiencia', label: 'En experiencia', icon: 'pi pi-briefcase', class: 'experiencia', color: '#059669' },
  { key: 'en_resumen', label: 'En resumen', icon: 'pi pi-align-left', class: 'resumen', color: '#2563eb' },
  { key: 'en_educacion', label: 'En educación', icon: 'pi pi-graduation-cap', class: 'educacion', color: '#d97706' },
  { key: 'solo_en_lista', label: 'Solo en lista', icon: 'pi pi-list', class: 'lista', color: '#64748b' }
])

function totalSkills() {
  return secciones.value.reduce((sum, s) => sum + (props.evidencia?.[s.key]?.length || 0), 0)
}
</script>

<template>
  <div>
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; flex-wrap: wrap; gap: 0.5rem;">
      <h3 style="margin: 0; display: flex; align-items: center; gap: 0.5rem;">
        <span class="pi pi-code" /> Habilidades con evidencia
      </h3>
      <span
        v-if="totalSkills() > 0"
        class="badge-count cumplidos"
      >{{ totalSkills() }} skills</span>
      <span
        v-else
        style="color: var(--text-color-secondary); font-size: 0.875rem;"
      >No se detectaron habilidades</span>
    </div>

    <div
      v-for="sec in secciones"
      :key="sec.key"
      style="margin-bottom: 1.5rem;"
    >
      <div
        v-if="evidencia[sec.key]?.length"
        style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem; flex-wrap: wrap;"
      >
        <span
          :style="{ color: sec.color }"
          class="pi"
          :class="sec.icon"
        />
        <span style="font-weight: 500; text-transform: capitalize;">{{ sec.label }}</span>
        <span
          class="badge-count"
          :class="sec.class"
        >{{ evidencia[sec.key].length }}</span>
      </div>

      <div
        v-if="evidencia[sec.key]?.length"
        style="display: flex; flex-wrap: wrap; gap: 0.375rem;"
      >
        <Tag
          v-for="skill in evidencia[sec.key]"
          :key="skill"
          :value="skill"
          :class="[`skill-tag`, sec.class]"
          style="cursor: default;"
        />
      </div>

      <p
        v-else
        style="margin: 0; font-size: 0.8125rem; color: var(--text-color-secondary); padding: 0.5rem 0;"
      >
        <span
          :style="{ color: sec.color }"
          class="pi"
          :class="sec.icon"
        />
        {{ sec.label }}: <em>ninguna</em>
      </p>
    </div>

    <div
      v-if="evidencia.confianza"
      style="padding-top: 1rem; border-top: 1px solid var(--surface-border); display: flex; align-items: center; gap: 0.5rem; font-size: 0.8125rem; color: var(--text-color-secondary);"
    >
      <span
        class="pi pi-shield"
        :style="{ color: evidencia.confianza === 'alta' ? '#059669' : evidencia.confianza === 'media' ? '#d97706' : '#ef4444' }"
      />
      <span>Confianza en extracción: <strong>{{ evidencia.confianza }}</strong></span>
    </div>
  </div>
</template>