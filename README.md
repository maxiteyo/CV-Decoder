<div align="center">

# CV-Decoder

### Diagnóstico de CVs y optimización ATS multilingüe para postulantes y equipos de selección.

[![Python](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Status](https://img.shields.io/badge/status-MVP-orange.svg)]()
[![CI](https://github.com/maxiteyo/CV-Decoder/actions/workflows/ci.yml/badge.svg)](https://github.com/maxiteyo/CV-Decoder/actions/workflows/ci.yml)

[Demo en vivo](https://maxiteyo.github.io/CV-Decoder/) · [Repositorio](https://github.com/maxiteyo/CV-Decoder) · [Reportar un bug](https://github.com/maxiteyo/CV-Decoder/issues)

</div>

---

## Tabla de contenidos

- [Demo](#demo)
- [Sobre el proyecto](#sobre-el-proyecto)
  - [Contexto académico](#contexto-académico)
  - [Construido con](#construido-con)
- [El dataset](#el-dataset)
- [Metodología](#metodología)
- [Resultados](#resultados)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Instalación](#instalación)
- [Uso](#uso)
- [Roadmap](#roadmap)
- [Autores](#autores)
- [Licencia](#licencia)
- [Agradecimientos y referencias](#agradecimientos-y-referencias)

---

## Demo

El MVP devuelve un diagnóstico estructurado en JSON a partir de un CV en PDF y el texto de una oferta laboral.

- **Demo estática (GitHub Pages):** https://maxiteyo.github.io/CV-Decoder/ — landing, arquitectura, métricas y capturas de la demo.
- **Demo interactiva (local):** interfaz web en Vue 3 + PrimeVue para subir PDF, pegar oferta y ver el diagnóstico completo con radar de dimensiones, skills con evidencia, requisitos y metadatos.

![Pantalla de resultados de la demo](docs/img/demo-dashboard.png)
![Requisitos, habilidades con evidencia y detalles técnicos](docs/img/demo-requisitos.png)

**Para probar la demo interactiva con Docker (recomendado):**

1. Construí y levantá el servicio (incluye frontend, API, Tesseract con inglés/español y dependencias fijadas por `uv.lock`):
   ```bash
   docker compose up --build
   ```
2. Abrí <http://localhost:8000/demo/>; Swagger queda en <http://localhost:8000/docs> y el estado en <http://localhost:8000/health>.
3. Subí `data/ejemplos/cv_ejemplo.pdf` (CV sintético, sin datos personales) y pegá el contenido de `data/ejemplos/oferta_ejemplo.txt` en el campo de la oferta. La interfaz pide al menos 50 palabras; el ejemplo tiene 134.
4. Presioná **Analizar**. Deberías ver **ATS 100**, **match 100** con el scorer por defecto (`heuristico`), **5/7 requisitos obligatorios** y **0/3 deseables**. Es un par sintético del mismo perfil, pensado para verificar que el flujo funciona de punta a punta; no sirve para evaluar el modelo. En la API, `scorer=ridge` da match 59.9 (opción experimental).

Los modelos y datos locales se montan como volúmenes desde el host; si faltan, ver [Instalación](#instalación) y [Datos y modelo](#datos-y-modelo).

**Para probar la demo interactiva sin Docker:**

1. Instalá las dependencias (una sola vez). Para OCR local también hace falta el binario de Tesseract:
   ```bash
   # Debian/Ubuntu (Linux)
   sudo apt-get update && sudo apt-get install -y tesseract-ocr tesseract-ocr-eng tesseract-ocr-spa
   # macOS (Homebrew)
   brew install tesseract tesseract-lang

   uv sync --extra dev
   cd frontend && npm install && cd ..
   ```
2. Generá la build del frontend (queda en `docs/demo/`):
   ```bash
   cd frontend && npm run build && cd ..
   ```
3. Levantá la API, la landing y la demo en un solo proceso:
   ```bash
   uv run python scripts/serve_demo.py --no-reload
   ```
4. Abrí <http://localhost:8000/demo/> en el navegador.
5. Subí `data/ejemplos/cv_ejemplo.pdf` (CV sintético, sin datos personales) y pegá el contenido de `data/ejemplos/oferta_ejemplo.txt` en el campo de la oferta. La interfaz pide al menos 50 palabras; el ejemplo tiene 134.
6. Presioná **Analizar**. Deberías ver **ATS 100**, **match 100** con el scorer por defecto (`heuristico`), **5/7 requisitos obligatorios** y **0/3 deseables**. Es un par sintético del mismo perfil, pensado para verificar que el flujo funciona de punta a punta; no sirve para evaluar el modelo. En la API, `scorer=ridge` da match 59.9 (opción experimental).

Si la página carga pero el análisis falla, revisá que la API siga corriendo en el puerto 8000. Si `/demo/` devuelve 404, falta el paso 2 (o en Docker, la build del frontend).

**PDFs escaneados (fallback OCR):** si el PDF tiene menos de 30 palabras o un ratio alfanumérico menor que 0.5, la API intenta recuperarlo con OCR sobre las primeras 3 páginas a 200 DPI (`eng+spa`). Si el texto recuperado sigue siendo insuficiente, responde `422 PDF_SIN_TEXTO`. Cuando el rescate funciona, el diagnóstico sigue el pipeline normal y `dimensiones.parseabilidad` informa `fuente_texto: "ocr_fallback"`, `requirio_ocr: true` y una advertencia ATS. Detalle y medición en [`docs/informe/entregable-b-ocr.md`](docs/informe/entregable-b-ocr.md).

Para desarrollo con recarga en caliente, usá dos terminales:
```bash
uv run python scripts/serve_demo.py          # Terminal 1: API + landing en :8000
cd frontend && npm run dev                   # Terminal 2: Vite en :5173
```

La API se puede probar también con Swagger en `http://127.0.0.1:8000/docs`; las instrucciones están en [Uso](#uso).

---

## Sobre el proyecto

CV-Decoder es un sistema de Procesamiento de Lenguaje Natural (NLP) que audita un currículum en PDF contra una oferta de trabajo. El objetivo es responder dos preguntas que suelen mezclarse en las herramientas ATS: si el CV está bien armado como documento y si se adecúa realmente al puesto al que se postula.

El sistema extrae texto del PDF, mide su parseabilidad, detecta secciones, reconoce entidades y habilidades, y compara el contenido del CV con la oferta. A partir de eso devuelve dos puntajes independientes: `puntaje_ats` (calidad del documento) y `puntaje_match` (compatibilidad con la vacante), acompañados por el detalle de requisitos cumplidos, requisitos faltantes, similitud y nivel de compatibilidad.

El enfoque prioriza explicabilidad y reproducibilidad: usa TF-IDF calibrado como motor principal de similitud, spaCy para entidades y reglas explícitas para requisitos, secciones, seniority y brecha de habilidades. Los embeddings multilingües se evaluaron, pero se descartaron porque ordenaban peor los pares calificados por personas.

**Estado actual:** MVP funcional con API REST. Después de la devolución se hicieron mejoras internas de scoring, evidencia de skills y reproducibilidad; están documentadas en [`docs/informe/mejoras-mvp.md`](docs/informe/mejoras-mvp.md) y **no forman parte de la entrega final**. La entrega final en la rama `mejoras-suppia` agrega el meta-modelo supervisado (Entregable A, ver [`docs/informe/entregable-a-meta-modelo.md`](docs/informe/entregable-a-meta-modelo.md)) y el fallback OCR con Docker (Entregable B, ver [`docs/informe/entregable-b-ocr.md`](docs/informe/entregable-b-ocr.md)).

### Contexto académico

- **Asignatura:** Inteligencia Artificial (2026)
- **Institución:** Centro Regional Universitario Córdoba - IUA | Universidad de la Defensa Nacional
- **Cohorte / año:** 2026
- **Docente:** Ing. González, Hernando Alexis
- **Modalidad:** grupal

### Construido con

**Backend / IA:**
- [Python 3.12](https://www.python.org/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [spaCy](https://spacy.io/)
- [scikit-learn](https://scikit-learn.org/)
- [pdfminer.six](https://pdfminersix.readthedocs.io/) y [pdfplumber](https://github.com/jsvine/pdfplumber)
- [pypdfium2](https://github.com/pypdfium2-team/pypdfium2) + [pytesseract](https://github.com/madmaze/pytesseract) + [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) (fallback OCR)
- [pandas](https://pandas.pydata.org/) y [NumPy](https://numpy.org/)
- [pytest](https://pytest.org/)
- [uv](https://docs.astral.sh/uv/)
- [Docker](https://docs.docker.com/) + Docker Compose (ejecución recomendada)

**Frontend (demo interactiva):**
- [Vue 3](https://vuejs.org/) + [Vite 6](https://vitejs.dev/)
- [PrimeVue 4](https://primevue.org/) + [Aura Theme](https://primevue.org/theming/)
- [PrimeIcons](https://primevue.org/icons/) + [Chart.js 4](https://www.chartjs.org/)
- [Pinia](https://pinia.vuejs.org/) (state mínimo)

---

## El dataset

El proyecto combina datasets públicos de Kaggle con un benchmark interno construido por el equipo. Los archivos pesados y los CVs reales no se versionan: se descargan o regeneran siguiendo la [guía de uso](docs/informe/guia-de-uso.md).

| Campo | Detalle |
|---|---|
| Fuente | [DataTurks Resume NER](https://www.kaggle.com/datasets/dataturks/resume-entities-for-ner), [LinkedIn Job Postings](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings), [1.3M LinkedIn Jobs & Skills](https://www.kaggle.com/datasets/asaniczka/1-3m-linkedin-jobs-and-skills-2024) y benchmark interno del equipo. |
| Registros | Aproximadamente 220 CVs anotados para NER; 221 PDFs reales y 60 PDFs sintéticos de control en el benchmark; 12 CVs, 12 ofertas y 36 pares sintéticos versionados en `data/benchmarks_sample/`; ofertas y habilidades en archivos CSV. |
| Variables | Texto del CV, tokens y etiquetas NER, texto de la oferta, habilidades y puntaje humano de compatibilidad. |
| Variable objetivo | Etiquetas de entidades para la extracción; puntaje de compatibilidad CV-oferta para el match. |
| Período / cobertura | Los datasets públicos no declaran un período uniforme; el benchmark interno corresponde a 2026. |
| Licencia del dataset | Cada dataset público se rige por los términos de su ficha de Kaggle. El benchmark interno es de uso académico y no se redistribuye porque contiene CVs reales. |

Los PDFs reales del benchmark pueden contener datos personales. Por eso `data/raw/`, `data/processed/` y `data/benchmarks/` están ignorados en Git; el repositorio solo conserva la estructura de carpetas y las instrucciones de reproducción.

Para que la evaluación se pueda repetir desde un clon, `data/benchmarks_sample/` sí está versionado: es 100 % sintético, sin PII, y se regenera con `scripts/make_synthetic_benchmark.py`. No reemplaza al benchmark real; sirve para CI y para reproducir el pipeline.

---

## Metodología

El pipeline completo recibe un PDF y una oferta, y produce un JSON con dos puntajes y cuatro dimensiones de diagnóstico:

```text
PDF + oferta
  -> lectura y control de parseabilidad
  -> detección de secciones del CV
  -> extracción de entidades y habilidades
  -> separación de requisitos obligatorios y deseables
  -> similitud CV-oferta
  -> ajuste por seniority y cobertura
  -> puntaje ATS + puntaje match + explicación
```

![Diagrama del pipeline](docs/img/pipeline.png)

### Análisis exploratorio

Los datasets originales vienen en JSON jerárquicos y CSV. El EDA incluyó aplanamiento con `pandas.json_normalize`, revisión de documentos vacíos o corruptos, sanitización de etiquetas HTML y caracteres no imprimibles, y deduplicación para evitar filtración de información entre entrenamiento y prueba.

También se midió la calidad de los PDFs: cantidad de páginas vacías, texto no extraíble, PDFs escaneados y distribución de idiomas. Esa revisión derivó en el control de parseabilidad y en el fallback OCR condicional para PDFs sin capa de texto.

### Preprocesamiento

- Extracción de texto con `pdfminer.six` y control de páginas/imágenes con `pdfplumber`.
- Fallback OCR condicional si el texto extraído tiene <30 palabras o ratio alfanumérico <0.5: se renderizan hasta 3 páginas a 200 DPI con `pypdfium2` y se leen con `pytesseract` (`eng+spa`). Si sigue sin alcanzar el umbral, la API responde `422 PDF_SIN_TEXTO`; si se recupera, el diagnóstico continúa y se marca `fuente_texto="ocr_fallback"`.
- Limpieza de texto, normalización de espacios y eliminación de caracteres problemáticos.
- Separación de secciones mediante encabezados y heurísticas.
- Normalización de habilidades y sinónimos para comparar términos equivalentes.
- Deduplicación y separación de datos para evitar que un mismo CV aparezca en entrenamiento y evaluación.

### Modelos

- **NER:** modelo de spaCy entrenado con el esquema fine de DataTurks para reconocer entidades del CV.
- **Similitud:** TF-IDF con stopwords en español e inglés, calibrado con un techo de coseno. Es el motor oficial porque obtuvo el mejor ordenamiento contra las notas humanas.
- **Embeddings:** se probaron modelos multilingües de `sentence-transformers`, tanto por documento como por fragmentos. Se descartaron porque su Spearman fue menor.
- **Secciones:** detección de Experiencia, Educación, Habilidades y Contacto para el puntaje ATS y como señal explicativa del match.
- **Requisitos:** separación de obligatorios, deseables y beneficios; los beneficios no afectan el match.
- **Scoring:** `puntaje_ats = 50% parseabilidad + 50% secciones`; `puntaje_match` combina similitud de texto completo, similitud por secciones, bono por skills compartidas y ajuste moderado por seniority. Los requisitos obligatorios faltantes aplican un límite gradual.

### Validación

La evaluación principal se hizo con 50 pares CV-oferta calificados a mano por el equipo (25 CVs, notas humanas de 1 a 47). Se separaron por CV en **30 pares de calibración / 20 de test**; las anclas se ajustaron solo con calibración y el test se midió una sola vez. Se midió correlación de Spearman, Pearson, MAE, RMSE, sesgo, distribución de puntajes y falsos positivos. Además se probaron 10 pares del mismo oficio como control del techo de similitud, todavía sin nota humana. El detalle técnico está en [Resultados de la Etapa B](docs/informe/etapa-b-resultados.md), en [Mejoras internas del MVP](docs/informe/mejoras-mvp.md) y en [Ablación del NER](docs/informe/ablacion-ner.md).

---

## Resultados

El motor del MVP ordena los pares de forma muy cercana a las calificaciones humanas y mantiene separados los CVs de otras áreas.

| Métrica | Baseline | MVP mejorado |
|---|---:|---:|
| Spearman del match (test reservado) | 0,61 (fórmula inicial de cuatro dimensiones) | **0,9052** [IC 95%: 0,679–0,956] |
| Spearman del match (calibración) | No medido en la fórmula inicial | **0,9720** [IC 95%: 0,924–0,984] |
| Spearman de similitud | No medido en la fórmula inicial | **0,9521** |
| F1 de secciones | No medido en la fórmula inicial | **0,953** |
| Parseabilidad correcta | No medido en la fórmula inicial | **100%** en 210 PDFs reales únicos y 60 sintéticos |
| MAE del match (test) | No aplica | **3,92** |
| Pearson del match (test) | No aplica | **0,8032** |
| Pares buenos del benchmark | No aplica | mínimo **19,0**; **pendiente de ampliar** |
| Pares de otras áreas (humano < 20) | No aplica | máximo **18,5**; 0 falsos positivos > 30 |

> Estas métricas son del **MVP con mejoras internas**, no de la entrega final.
> El test quedó **congelado** después de esta medición: 20 pares, 7 CVs. No hubo
> calificador externo independiente y la muestra sigue siendo chica, por eso el
> IC es ancho. Ver [`docs/informe/mejoras-mvp.md`](docs/informe/mejoras-mvp.md).

**Validación complementaria (2026-12-08).** Se calificaron a ciegas 30 pares
(9 buenos y 21 controles) por un integrante del equipo con opinión externa; no es
un calificador externo independiente. Las notas 1–10 se normalizaron a 0–100.
Resultado: **Spearman 0.4931** [IC 95%: 0.128–0.747], MAE **19.58**, 2 falsos
positivos > 30. No se usó para recalibrar ni se tocó el test congelado. Se
reporta como validación complementaria y limitación, no como el número principal.

**Entregable A — evaluación final del meta-modelo (2026-12-16).** Sobre 27 pares
ciegos (20 limpios + 7 adversarios), 12 CVs y 4 ofertas. Ridge ordenó mejor los
pares limpios (Spearman **0.8686**, MAE **16.335**), pero empeoró al incluir
keyword stuffing (Spearman global **0.3819**, delta de manipulación medio
**24.26**). La heurística fue más robusta (delta **10.34**, mediana 0) y tuvo
mejor MAE global (**18.10**); el árbol tuvo el mejor Spearman global (**0.4439**)
pero MAE **21.63**. Test congelado con SHA-256
`5ac74911b663110e86f692d15e87d615a585359fbef9c83894303a5860c43fa5`. Detalle,
coeficientes y límites en
[`docs/informe/entregable-a-meta-modelo.md`](docs/informe/entregable-a-meta-modelo.md).

**Entregable B — evaluación del OCR (2026-12-16).** Sobre 20 CVs sintéticos
(`simple` nativo vs. `escaneado` como imagen): CER medio **0.1407** (mediana
0.0602), WER medio **0.3298** (mediana 0.2772), variación de `puntaje_match`
MAE **1.325** y **16/20** conservan las 4 secciones. Sobre los 23 PDFs reales
escaneados únicos: **21/23 (91.3%)** rescatados con 0 errores de OCR; la
parseabilidad media pasa de **0.87** a **93.33** (mediana 0 → 100). La latencia
mediana de extracción es **4004 ms con OCR** frente a **10.8 ms nativa**
(mediana de los 21 rescatados: 4154 ms). Detalle, límites y reproducción en
[`docs/informe/entregable-b-ocr.md`](docs/informe/entregable-b-ocr.md).

![Resultados de la evaluación](docs/img/resultados.png)

Lectura crítica:

- La muestra humana es chica: 50 pares sobre 25 CVs, separados en 30 de calibración y 20 de test. El test tiene 7 CVs y un IC amplio. No hubo calificador externo.
- El NER está entrenado principalmente en inglés; el español se cubre con normalización y diccionario bilingüe, pero no con un modelo NER específico.
- El score del MVP es una calibración heurística explicable, no un clasificador entrenado con etiquetas masivas.
- Las anclas se ajustaron solo con los 30 pares de calibración. El test no se usa para elegir parámetros y no se vuelve a tocar después de reportarlo.
- Una skill que solo aparece en la lista de Habilidades no cuenta para cobertura ni bono: se exige evidencia en experiencia o proyectos. El caso queda marcado con `POSIBLE_KEYWORD_STUFFING`.
- Los CVs reales no se redistribuyen, así que la reproducción completa requiere descargar los datos y volver a generar el benchmark.

### Dependencia del NER

| Componente | Peso | NER | Diccionario | Reglas | TF-IDF |
|---|---|---|---|---|---|
| ATS parseabilidad | 50% del ATS | No | No | Umbrales | No |
| ATS secciones | 50% del ATS | Parcial | Sí (Habilidades) | Encabezados, email/teléfono | No |
| Match similitud | Base del match | No | No | Segmentación | Sí |
| Match cobertura/cap | Compuerta | No | Sí | Segmentación | No |
| Match bono | Hasta +40 | No | Sí | Evidencia en experiencia | No |
| Match seniority | 0.5–1.0 | No | No | Regex | No |

La ablación muestra que apagar el NER baja el ATS medio **8,12 puntos** en el test real, pero el match **no cambia** (15,66 → 15,66). El NER aporta entidades y secciones; el match se sostiene con TF-IDF, diccionario y reglas. Detalle en [`docs/informe/ablacion-ner.md`](docs/informe/ablacion-ner.md).

---

## Estructura del proyecto

```text
.
├── README.md
├── README-MEJORAS.md        # Plan y cierre de las fases de scoring
├── CHANGELOG.md             # Historial de cambios
├── CONTRIBUTING.md          # Convenciones de commits y PRs
├── .github/workflows/       # CI en Ubuntu y Windows
├── pyproject.toml           # Dependencias y configuración del paquete
├── uv.lock                  # Resolución reproducible de dependencias
├── requirements.txt         # Alternativa con versiones fijadas (pip)
├── LICENSE
├── .gitignore
├── src/                     # Código fuente modular
│   ├── api/                 # FastAPI y esquemas Pydantic
│   ├── core/                # Motor de diagnóstico y carga de modelos
│   ├── data_loader/         # Lectura, limpieza y snapshot del léxico
│   ├── evaluation/          # Split calibración/test y métricas
│   ├── models/              # Similitud TF-IDF, embeddings y calibración
│   ├── parsing/             # Lectura de PDFs y parseabilidad
│   └── utils/               # Utilidades y semillas
├── scripts/                 # Datos, entrenamiento, bootstrap y evaluación
├── notebooks/               # Flujo completo reproducible
├── tests/                   # Pruebas automáticas con pytest
├── data/
│   ├── raw/                 # Datasets originales (no versionados)
│   ├── processed/           # Datos procesados (no versionados)
│   ├── benchmarks/          # PDFs y planillas reales (no versionados)
│   └── benchmarks_sample/   # Set sintético versionado (sin PII)
├── models/                  # NER no versionado; meta-modelo versionado (ver README)
└── docs/
    ├── index.html           # Demo estática para GitHub Pages
    ├── assets/style.css
    ├── img/                 # Capturas y gráficos
    └── informe/             # Documentación técnica, ablación y mejoras del MVP
```

---

## Instalación

### Prerrequisitos

- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Git
- Python 3.12
- [Node.js](https://nodejs.org/) 18 o superior — **solo para la demo interactiva**; el núcleo, los tests y la API funcionan sin Node.
- Tesseract OCR con idiomas `eng` y `spa` para el fallback OCR local (Docker ya lo incluye).
- [Docker](https://docs.docker.com/) con Compose (opcional, recomendado para ejecutar todo sin instalar Node ni Tesseract).

### Pasos

**Docker (recomendado).** Construye el frontend y levanta API + landing + demo + Tesseract en un contenedor con dependencias fijadas por `uv.lock`:

```bash
docker compose up --build
```

Luego abrí <http://localhost:8000/demo/>, <http://localhost:8000/docs> y <http://localhost:8000/health>. El contenedor monta `./models` y `./data` desde el host. En un clon limpio, el meta-modelo ya viene versionado, pero antes de iniciar hay que descargar el NER:

```bash
uv run python scripts/download_model.py
```

**Instalación local.** La forma rápida, desde un clon limpio:

```bash
git clone https://github.com/maxiteyo/CV-Decoder.git
cd CV-Decoder
uv run python scripts/bootstrap.py
```

`bootstrap.py` verifica Python 3.12 y `uv`, sincroniza dependencias
(`uv sync --extra dev --frozen`), descarga el modelo NER, comprueba el
diccionario y corre los tests. Opciones útiles:

```bash
uv run python scripts/bootstrap.py --check      # solo verifica
uv run python scripts/bootstrap.py --sin-tests
uv run python scripts/bootstrap.py --sin-modelo
```

Si preferís hacerlo a mano:

```bash
# 1. Instalar el proyecto y las dependencias de desarrollo
uv sync --extra dev --extra notebooks

# 2. Descargar el modelo NER desde el release (verifica el SHA-256)
uv run python scripts/download_model.py
```

`uv run` funciona igual en Linux, macOS y Windows: no hace falta activar el
entorno manualmente. `.env.example` documenta que la API y los tests no necesitan
variables de entorno.

Si se van a usar los motores de embeddings, instalar además:

```bash
uv sync --extra dev --extra embeddings
```

### Datos y modelo

Los datos pesados no están en Git. La descarga y regeneración está documentada en la [guía de uso](docs/informe/guia-de-uso.md). El modelo NER entrenado tampoco se versiona: se baja del release `v1.0.0-modelo` con `scripts/download_model.py`. Si preferís reentrenarlo:

```bash
uv run python scripts/build_ner_dataset.py --sources dataturks --schema fine
uv run python scripts/train_ner.py
```

---

## Uso

### Notebook del flujo completo

```bash
uv run jupyter notebook notebooks/01_pipeline_completo.ipynb
```

La notebook muestra carga de un PDF, extracción de texto, parseabilidad, secciones, similitud, scoring y evaluación.

### API local

```bash
uv run uvicorn src.api.main:app --reload
```

Luego abrir:

- Swagger: `http://127.0.0.1:8000/docs`
- Estado del servicio: `http://127.0.0.1:8000/health`

### Diagnóstico por consola

```bash
uv run python scripts/demo_diagnostico.py \
  --pdf "data/benchmarks/pdfs_reales/cv (5).pdf" \
  --par par_005
```

Ejemplo de campos de salida:

```json
{
  "puntaje_global": 25.0,
  "puntaje_ats": 87.5,
  "puntaje_match": 25.0,
  "nivel_match": "medio",
  "requisitos": {
    "cap_match": 25.0,
    "bono_skills": 0.0,
    "cobertura_obligatorios": 0.0
  },
  "similitud": {
    "puntaje": 38.9,
    "fuente": "texto_completo"
  }
}
```

### Cliente de la API

Con la API corriendo en otra terminal:

```bash
uv run python scripts/cliente_api.py \
  --pdf "data/benchmarks/pdfs_reales/cv (5).pdf" \
  --par par_005
```

### Pruebas

```bash
uv run pytest -q
```

Resultado esperado: **todos los tests en verde** (scoring, calibración, split, set sintético, API, calidad y léxico).

### Evaluación y reproducibilidad

```bash
# Split calibración/test (protege el test congelado)
uv run python scripts/split_pairs.py

# Ajustar anclas SOLO con calibración
uv run python scripts/fit_calibration.py \
  --archivo data/benchmarks/pares_calificados.csv --split calibracion

# Medir calibración y test por separado
uv run python scripts/eval_match.py \
  --archivo data/benchmarks/pares_calificados.csv --split calibracion
uv run python scripts/eval_match.py \
  --archivo data/benchmarks/pares_calificados.csv --split test

# Set sintético versionado (sin PII)
uv run python scripts/make_synthetic_benchmark.py
uv run python scripts/eval_match.py \
  --archivo data/benchmarks_sample/pares_calificados.csv --split all

# Ablación del NER y tabla de dependencias
uv run python scripts/ablation_sections.py

# Validación complementaria ciega (30 pares; en esta corrida 9 buenos + 21 controles)
uv run python scripts/prepare_external_validation.py
# Enviar solo data/benchmarks/externo/planilla_ciega.csv al calificador
# Si usó escala 1–10, normalizar con --escala-max 10
uv run python scripts/import_external_ratings.py \
  --candidatos data/benchmarks/externo/candidatos.csv \
  --entrada data/benchmarks/externo/planilla_ciega_completada.csv \
  --escala-max 10 \
  --calificador 'ciego_interno+opinion_externa'
uv run python scripts/eval_match.py \
  --archivo data/benchmarks/externo/pares_externos.csv \
  --buenos /dev/null \
  --split test --json models/match_report_externo.json
```

La guía paso a paso de la validación externa está en
[README de validación externa](docs/informe/README-validacion-externa.md).
La guía general, los errores frecuentes y los detalles de cada endpoint están en
[docs/informe/guia-de-uso.md](docs/informe/guia-de-uso.md) y
[docs/informe/etapa-c-api.md](docs/informe/etapa-c-api.md).

---

## Roadmap

- [x] Interfaz web interactiva (Vue 3 + PrimeVue) servida junto a la API en local.
- [ ] NER específico para español y mejor cobertura multilingüe.
- [ ] Modelo de scoring entrenado con un set de pares más grande.
- [x] OCR para PDFs escaneados (fallback con Tesseract y evaluación CER/WER).
- [ ] Más familias de puestos y taxonomía de roles.

---

## Autores

- **Máximo Teyo** — [GitHub](https://github.com/maxiteyo) · [LinkedIn](https://www.linkedin.com/in/maximoteyo/)
- **Sofía Milagros Suppia** — [GitHub](https://github.com/SofiaSuppia) · [LinkedIn](https://www.linkedin.com/in/sofiasuppia/)

---

## Licencia

Este proyecto está bajo la licencia [MIT](LICENSE). Los datasets conservan sus propias licencias y condiciones de uso; los CVs reales del benchmark no se redistribuyen.

---

## Agradecimientos y referencias

- [DataTurks Resume Entities for NER](https://www.kaggle.com/datasets/dataturks/resume-entities-for-ner)
- [LinkedIn Job Postings](https://www.kaggle.com/datasets/arshkon/linkedin-job-postings)
- [1.3M LinkedIn Jobs & Skills](https://www.kaggle.com/datasets/asaniczka/1-3m-linkedin-jobs-and-skills-2024)
- [spaCy](https://spacy.io/), [scikit-learn](https://scikit-learn.org/), [FastAPI](https://fastapi.tiangolo.com/), [pdfminer.six](https://pdfminersix.readthedocs.io/) y [pdfplumber](https://github.com/jsvine/pdfplumber)
- Cátedra de Inteligencia Artificial (2026), IUA | Universidad de la Defensa Nacional.
