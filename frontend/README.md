# CV-Decoder Frontend

Demo interactiva en Vue 3 + PrimeVue 4 para CV-Decoder.

> El detalle del rediseño visual, los tokens y las decisiones de diseño está en
> [`README-REDISENO.md`](./README-REDISENO.md).

## Stack

- **Vue 3** (Composition API, `<script setup>`)
- **Vite 6** (build y dev server)
- **PrimeVue 4** + **Aura theme** + **PrimeIcons**
- **Chart.js 4** (gráfico radar de dimensiones)
- **fetch nativo** (sin axios)

## Estructura

```
frontend/
├── index.html
├── package.json
├── vite.config.js
└── src/
    ├── main.js           # Entry point, config PrimeVue
    ├── App.vue           # App principal, routing de estados
    ├── style.css         # Estilos globales + tema
    └── components/
        ├── UploadCard.vue       # Carga PDF + oferta + motor
        ├── ResultDashboard.vue  # Dashboard completo de resultados
        ├── DimensionBars.vue    # Barras de progreso + radar
        ├── SkillEvidence.vue    # Skills por sección con evidencia
        └── RequirementsPanel.vue # Obligatorios / deseables / beneficios
```

## Comandos

```bash
# Desarrollo (dos terminales)
cd frontend
npm run dev          # Vite en http://localhost:5173/ (proxy a API en :8000)

# En otra terminal
uv run python scripts/serve_demo.py  # API + landing + demo build en :8000

# Producción (build + servidor único)
cd frontend
npm run build        # Genera ../docs/demo/
cd ..
uv run python scripts/serve_demo.py --no-reload  # Sirve todo en :8000
```

## URLs en desarrollo

| Servicio | URL |
|---|---|
| Vite dev server (frontend) | http://localhost:5173/ |
| API + landing + demo build | http://localhost:8000 |
| API endpoint | http://localhost:8000/api/v1/analyze-cv |
| Swagger docs | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |

## URLs en producción (servidor único)

| Servicio | URL |
|---|---|
| Landing | http://localhost:8000/ |
| Demo interactiva | http://localhost:8000/demo/ |
| API endpoint | http://localhost:8000/api/v1/analyze-cv |
| Swagger docs | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |

## Flujo de la demo

1. **Landing** (`/`) → botón "Probar demo" → `/demo/`
2. **UploadCard** → PDF (≤5 MB) + texto oferta (≥20 chars) → "Analizar"
3. **Procesando** → spinner + skeleton
4. **ResultDashboard** → score, radar, barras, skills con evidencia, requisitos, metadatos
5. **Botón "Nuevo análisis"** → vuelve al paso 2

## Motor de similitud

La demo usa **solo TF-IDF** (motor oficial). Los embeddings requieren `torch` + `sentence-transformers` y no están instalados en el entorno de demo.

## Errores manejados

| Código | Código API | Mensaje usuario |
|---|---|---|
| 400 | `VALIDACION` | "Faltan o son inválidos estos campos..." |
| 413 | `PDF_MUY_GRANDE` | "El PDF supera los 5 MB" |
| 415 | `FORMATO_NO_SOPORTADO` | "El archivo no es un PDF real" |
| 422 | `PDF_SIN_TEXTO` | "El PDF no tiene texto usable... Es un escaneo o una foto" |
| 422 | `OFERTA_MUY_CORTA` | "La oferta es muy corta (mínimo 20 caracteres)" |
| 500 | `ERROR_INTERNO` | "Ocurrió un error inesperado..." |

## Personalización del tema

Editar `src/style.css` → variables CSS en `:root`:

```css
:root {
  --primary-color: #2563eb;      /* Azul principal */
  --primary-color-hover: #1d4ed8;
  --surface-ground: #f8fafc;     /* Fondo general */
  --surface-card: #ffffff;       /* Fondo tarjetas */
  --text-color: #1e293b;         /* Texto principal */
  --radius: 8px;                 /* Border radius global */
}
```

Modo oscuro: agregar clase `.dark-mode` al `<html>` o `<body>`.

## Build para GitHub Pages

El `vite.config.js` usa `base: './'` (assets relativos) y `outDir: '../docs/demo/'`.
Así la misma build funciona en `/demo/` (local) y en `/CV-Decoder/demo/` (Pages).

```bash
npm run build
# Genera docs/demo/ con assets hasheados
# Commitear docs/demo/ para que Pages lo sirva
```

En Pages, la demo queda en `https://usuario.github.io/CV-Decoder/demo/`.
La API **no corre en Pages**: para que la demo funcione ahí hay que definir
`VITE_API_URL` (y `VITE_HEALTH_URL`) apuntando a un backend hosteado
(HF Spaces, Render, etc.) y rebuildear. Para la defensa local no hace falta.

## Tests

```bash
# Lint
npm run lint

# Type check (si se usa TypeScript en el futuro)
# npx vue-tsc --noEmit
```

## Dependencias principales

| Paquete | Versión | Uso |
|---|---|---|
| vue | ^3.5 | Framework |
| primevue | ^4.2 | UI components |
| @primevue/themes | ^4.2 | Tema Aura |
| primeicons | ^7.0 | Iconos |
| chart.js | ^4.4 | Gráfico radar |
| vite | ^6.0 | Build tool |
| @vitejs/plugin-vue | ^5.2 | Plugin Vue |