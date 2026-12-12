# Rediseño visual del frontend

Actualización: 2026-12-11

Este documento registra el rediseño de las tres vistas de CV-Decoder con tema
oscuro. El trabajo fue exclusivamente de presentación: no se modificaron
endpoints, scoring, NER, contratos JSON ni datos del backend.

## Stack

- Vue 3.5 con Composition API y `<script setup>`.
- Vite 6.
- PrimeVue 4 + tema Aura, usado para `Toast` y `Chart` (radar).
- Chart.js 4.
- CSS propio con tokens; no se agregó Tailwind ni otra dependencia.

## Archivos nuevos

- `frontend/src/components/ui/AppCard.vue`: tarjeta `#0B0F1A`, borde sutil, radio 16 px y padding 24–28 px.
- `frontend/src/components/ui/AppButton.vue`: botón primario/secundario/ghost, altura mínima 44 px, estado `loading`.
- `frontend/src/components/ui/AppChip.vue`: chips semánticos, variante punteada y check opcional.
- `frontend/src/components/ui/AppProgressBar.vue`: barra de 8 px con color automático por valor y animación de llenado.
- `frontend/src/components/ui/AppAccordion.vue`: acordeón accesible con `aria-expanded`, `aria-controls` y chevron de 44 px.
- `frontend/src/components/ui/ScoreRing.vue`: anillo SVG de 180 px, animación de 800 ms y color semántico.
- `frontend/src/components/TechnicalDetails.vue`: tarjeta-acordeón de detalles técnicos.

## Archivos modificados

- `frontend/src/style.css`: sistema de diseño compartido, layout, tipografía, responsive y foco visible.
- `frontend/src/App.vue`: header común, marca, estados de carga/error y footer.
- `frontend/src/components/UploadCard.vue`: vista 1 completa.
- `frontend/src/components/ResultDashboard.vue`: vista 2, hero del puntaje, acciones y layout.
- `frontend/src/components/DimensionBars.vue`: barras semánticas sin decimales.
- `frontend/src/components/RequirementsPanel.vue`: progreso por obligatorios/deseables y chips.
- `frontend/src/components/SkillEvidence.vue`: evidencia con check y skills sin respaldo con borde punteado.
- `frontend/src/main.js`: se dejaron registrados solo `Toast` y `Chart` de PrimeVue.
- `frontend/index.html`: fuente Inter, `theme-color` oscuro, clase `dark-mode` y favicon lima.
- `docs/demo/`: build regenerada para `serve_demo.py` y GitHub Pages.

## Sistema de diseño aplicado

- Fuente Inter 400/600/700; cuerpo 14–15 px y labels nunca menores a 12 px.
- Fondo `#030407` con radial azul arriba a la derecha, radial lima abajo a la izquierda y grilla de 48 px, todo en CSS puro.
- Tarjetas `#0B0F1A`, borde `1px rgba(255,255,255,.08)`, radio 16 px, padding 24–28 px.
- Contenedor máximo 1100 px, separación de 24 px entre tarjetas y una columna en `< 768px`.
- Texto `#F1F5F9`; secundario `#98A2B3`; bordes `#263044`; pistas `#1C2333`.
- Azul de marca `#1558C9` solo en rellenos y bordes; para texto azul se usa `#A9C8FF`.
- Lima `#D4FF24` en botón primario (texto `#030407`), logo, números de paso, puntos y radar; focus visible en lima.
- Semántica: cumplido `#34D399`, intermedio `#FBBF24`, crítico `#FF5A5A` (texto `#FF8A80`). Chips con el color de estado al 13 % de opacidad.
- Caja “Qué hacer ahora”: fondo `rgba(21,88,201,.25)`, borde `#1558C9` y título lima.
- Zona de carga: borde `2px dashed #1558C9` y fondo `rgba(21,88,201,.12)`.
- Textarea: fondo `#060913` y borde `#2A3550`; botón deshabilitado `#1C2333` con texto `#98A2B3`.
- Header con logo y “CV-Decoder”; el badge “MVP Local” se movió al footer.
- Controles nativos y `aria-label` en botones de solo ícono.

## Vista 1: Cargar CV

- Título de 32 px y subtítulo orientado al beneficio.
- Dos tarjetas iguales con pasos numerados en círculo lima.
- Zona de arrastre de 250 px, borde azul punteado, estado de arrastre y estado de archivo cargado.
- Selector de archivo nativo cubriendo toda la zona, validación de PDF y tamaño, y botón para quitar el archivo.
- Textarea de 250 px, contador `X / 50` y barra de 6 px que pasa a verde al completar.
- “Opciones avanzadas” cerrado por defecto; dentro quedaron el motor TF-IDF y la nota de privacidad.
- Botón “Analizar CV” de 52 px con spinner, bloqueo y ayuda contextual.
- Alturas fluidas: en desktop/laptop la vista 1 completa cabe sin scroll desde 1280×720; en mobile el apilado conserva scroll vertical.
- Los errores de PDF se muestran debajo del archivo; los de oferta, debajo del textarea; los errores generales, como banner rojo.
- El backend sigue aceptando ofertas desde 20 palabras. La UI exige 50 como criterio visual para mejorar la calidad del texto pegado; no se modificó la API.

## Vista 2: Resultado

- Acciones en el header: “Nuevo análisis” y menú `⋯` con “Descargar JSON” y “Ver en Swagger”.
- Hero con anillo SVG animado, puntaje central y badge “Match alto/medio/bajo”.
- Título interpretativo, causa principal y caja “Qué hacer ahora” generadas a partir de los requisitos faltantes existentes.
- Radar de 4 ejes conservado con etiquetas de 12 px, relleno y puntos lima, y grilla `#263044`.
- Barras horizontales de 8 px con valor redondeado y color semántico.
- Requisitos: “X de Y cumplidos”, barra de progreso, chips de cumplidos y faltantes; beneficios conservados.
- Habilidades: chips verdes con check para evidencia y chips punteados para “Solo en lista, sin respaldo”.

## Vista 3: Detalles técnicos

- Acordeón cerrado por defecto con resumen `archivo · páginas · palabras · tiempo`.
- Cuatro tarjetas de resumen: obligatorios, deseables, cobertura total y cap match.
- Tres columnas: metadatos, calibración de similitud y seniority/otros.
- Filas etiqueta/valor de 14 px, separadores `rgba(255,255,255,.08)` y títulos de grupo en mayúscula.
- Los campos vacíos se ocultan y se informa cuántos y cuáles fueron.

## Decisiones para no romper la lógica

- El `nivel_match` original no se altera; la vista usa un badge visual alto/medio/bajo según `puntaje_match`.
- El mockup decía “Gap match”; se interpretó como el campo existente `cap_match`.
- El mockup indicaba “A/T (91 pts)”; la calibración vigente usa `a3 = 0.16`, que corresponde a 95 pts. Se muestra “A/T (95 pts)” para no falsear los datos.
- El mockup pedía dos filas de habilidades. Se mantuvieron las dos principales y se agregó “También en resumen o educación” para no perder datos que antes se mostraban.
- El botón de archivo y el menú de acciones usan componentes reales y conservan las funciones existentes.
- No se tocaron `src/api`, `src/core`, `scripts`, modelos ni JSON de resultados.

## Verificación

```bash
cd frontend
npm ci
npm run lint
npm run build
```

Resultado:

- ESLint: sin errores.
- Build: correcta; regeneró `docs/demo/`.
- Prueba headless de la vista 1 en desktop y mobile: renderiza sin errores de consola ni overflow horizontal.
- Prueba headless de la vista 2 con un CV real en desktop y mobile: resultado, radar, chips y detalles técnicos renderizan sin errores.
- Verificación de contraste: todos los pares de texto principales superan 4.5:1 (secundario `#98A2B3` sobre tarjeta `#0B0F1A`: 7.43:1).
- Verificación de alto: vista 1 sin scroll en 1280×720, 1366×768, 1440×900 y 1920×1080.

## Desarrollo local

```bash
# Terminal 1
uv run python scripts/serve_demo.py

# Terminal 2
cd frontend
npm run dev
```

Abrir `http://localhost:5173/`. Para la demo compilada, abrir `http://localhost:8000/demo/`.
