<script setup>
import { computed } from 'vue'

const props = defineProps({
  requisitos: { type: Object, default: () => ({}) }
})

const obligatorios = computed(() => props.requisitos?.obligatorios_faltantes || [])
const obligatoriosCumplidos = computed(() => props.requisitos?.obligatorios_cumplidos || [])
const deseables = computed(() => props.requisitos?.deseables_faltantes || [])
const deseablesCumplidos = computed(() => props.requisitos?.deseables_cumplidos || [])
</script>

<template>
  <div>
    <h3 style="margin: 0 0 1rem; display: flex; align-items: center; gap: 0.5rem;">
      <span class="pi pi-clipboard" /> Requisitos de la oferta
    </h3>

    <!-- Obligatorios -->
    <div style="margin-bottom: 1.5rem;">
      <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.75rem; flex-wrap: wrap;">
        <span
          class="pi pi-exclamation-triangle"
          style="color: #ef4444;"
        />
        <span style="font-weight: 600; color: #ef4444;">Obligatorios</span>
        <span class="badge-count obligatorios">{{ obligatorios.length }} faltantes</span>
        <span class="badge-count cumplidos">{{ obligatoriosCumplidos.length }} cumplidos</span>
      </div>

      <div
        v-if="obligatoriosCumplidos.length"
        style="margin-bottom: 0.75rem;"
      >
        <span style="font-size: 0.8125rem; color: var(--text-color-secondary); margin-right: 0.5rem;">Cumplidos:</span>
        <Tag
          v-for="req in obligatoriosCumplidos"
          :key="req"
          :value="req"
          severity="success"
          style="margin: 0.125rem; font-size: 0.75rem;"
        />
      </div>

      <div
        v-if="obligatorios.length"
        style="display: flex; flex-wrap: wrap; gap: 0.375rem;"
      >
        <Tag
          v-for="req in obligatorios"
          :key="req"
          :value="req"
          severity="danger"
          style="font-size: 0.75rem;"
        />
      </div>

      <p
        v-else-if="!obligatoriosCumplidos.length"
        style="margin: 0; font-size: 0.8125rem; color: var(--text-color-secondary);"
      >
        No se detectaron requisitos obligatorios en la oferta
      </p>
    </div>

    <Divider />

    <!-- Deseables -->
    <div>
      <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.75rem; flex-wrap: wrap;">
        <span
          class="pi pi-star"
          style="color: #d97706;"
        />
        <span style="font-weight: 600; color: #d97706;">Deseables</span>
        <span class="badge-count deseables">{{ deseables.length }} faltantes</span>
        <span class="badge-count cumplidos">{{ deseablesCumplidos.length }} cumplidos</span>
      </div>

      <div
        v-if="deseablesCumplidos.length"
        style="margin-bottom: 0.75rem;"
      >
        <span style="font-size: 0.8125rem; color: var(--text-color-secondary); margin-right: 0.5rem;">Cumplidos:</span>
        <Tag
          v-for="req in deseablesCumplidos"
          :key="req"
          :value="req"
          severity="info"
          style="margin: 0.125rem; font-size: 0.75rem;"
        />
      </div>

      <div
        v-if="deseables.length"
        style="display: flex; flex-wrap: wrap; gap: 0.375rem;"
      >
        <Tag
          v-for="req in deseables"
          :key="req"
          :value="req"
          severity="warn"
          style="font-size: 0.75rem;"
        />
      </div>

      <p
        v-else-if="!deseablesCumplidos.length"
        style="margin: 0; font-size: 0.8125rem; color: var(--text-color-secondary);"
      >
        No se detectaron requisitos deseables en la oferta
      </p>
    </div>

    <!-- Nota sobre beneficios -->
    <div
      v-if="props.requisitos?.beneficios?.length"
      style="margin-top: 1.5rem; padding: 1rem; background: var(--surface-section); border-radius: var(--radius); border: 1px solid var(--surface-border);"
    >
      <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem;">
        <span
          class="pi pi-gift"
          style="color: #7c3aed;"
        />
        <span style="font-weight: 600; color: #7c3aed;">Beneficios (no afectan el match)</span>
      </div>
      <Tag
        v-for="b in props.requisitos.beneficios"
        :key="b"
        :value="b"
        severity="secondary"
        style="margin: 0.125rem; font-size: 0.75rem;"
      />
    </div>
  </div>
</template>