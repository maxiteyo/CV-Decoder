# Comandos de referencia — CV-Decoder

Documento interno para el equipo. Comandos para desarrollo, test, build y defensa.

---

## 1. Entorno y dependencias

```bash
# Instalar todo (Python + Node)
uv sync --extra dev
cd frontend && npm install
cd ..

# Solo Python (si ya tenés Node)
uv sync --extra dev

# Solo Node
cd frontend && npm install
```

---

## 2. Desarrollo diario

### Backend (API + landing + demo build) — Terminal 1
```bash
# Servidor completo (API + landing + demo build) — PUERTO 8000
uv run python scripts/serve_demo.py

# Con auto-reload (desarrollo backend)
uv run python scripts/serve_demo.py --reload

# En otro puerto
uv run python scripts/serve_demo.py --port 8080
```

### Frontend (Vite dev server) — Terminal 2
```bash
cd frontend
npm run dev          # http://localhost:5173/ (proxy a :8000/api)
```

### Flujo recomendado
1. Terminal 1: `uv run python scripts/serve_demo.py` (backend en :8000)
2. Terminal 2: `cd frontend && npm run dev` (frontend en :5173)
3. Abrir http://localhost:5173/ → usa proxy a :8000 para la API

### Informe explicativo con LLM (rama `feat/informe-llm`) — Terminal 3
```bash
# 1. Descargar modelo (solo la primera vez)
ollama pull qwen2.5:3b-instruct

# 2. Levantar servidor local de Ollama (puerto 11434)
ollama serve

# 3. Evaluar plantilla (sin LLM) y LLM sobre los 15 pares congelados
uv run python scripts/eval_informe.py --modo plantilla
uv run python scripts/eval_informe.py --modo llm

# 4. Evaluar robustez (4 casos adversariales: stuffing e inyecciones)
uv run python scripts/eval_robustez.py --modo plantilla
uv run python scripts/eval_robustez.py --modo llm
```
> Si Ollama no está corriendo, `POST /api/v1/informe` **no se cae**: degrada automáticamente a la plantilla determinista con `degradado: true`.

---

## 3. Tests y calidad

```bash
# Tests Python (100 tests)
uv run pytest -q
uv run pytest -v           # Verbose
uv run pytest tests/test_reglas_scoring.py -v   # Solo scoring

# Tests frontend
cd frontend
npm run lint               # ESLint
# npm run test             # Si se agrega vitest
```

---

## 4. Build y producción

### Frontend
```bash
cd frontend
npm run build         # Genera ../docs/demo/ (para Pages + serve_demo.py)
npm run preview       # Previa local del build (puerto 4173)
```

### Servidor de demo completo (un solo comando)
```bash
# 1. Build frontend
cd frontend && npm run build && cd ..

# 2. Servir todo en :8000
uv run python scripts/serve_demo.py --no-reload
```
Esto sirve:
- `/` → landing (`docs/index.html`)
- `/demo/` → app Vue (`docs/demo/`)
- `/api/v1/*` → API real
- `/docs` → Swagger
- `/health` → health check

---

## 5. Evaluación y métricas

```bash
# Match contra notas humanas (50 pares, split calibracion/test)
uv run python scripts/eval_match.py --split calibracion
uv run python scripts/eval_match.py --split test
uv run python scripts/eval_match.py --split all

# Solo similitud TF-IDF
uv run python scripts/eval_similarity.py

# Recalibrar anclas (solo split calibracion)
uv run python scripts/fit_calibration.py --split calibracion

# Ablación NER (requiere datos reales locales)
uv run python scripts/ablation_sections.py --split test

# Bootstrap (verifica entorno + tests)
uv run python scripts/bootstrap.py
```

---

## 6. Datos y modelos

```bash
# Descargar modelo NER entrenado (12 MB, desde GitHub Releases)
uv run python scripts/download_model.py

# Reentrenar NER (requiere en_core_web_sm + datos DataTurks)
uv run python -m spacy download en_core_web_sm
uv run python scripts/build_ner_dataset.py --sources dataturks --schema coarse
uv run python scripts/train_ner.py --epochs 25 --base sm

# Generar benchmark sintético versionado
uv run python scripts/make_synthetic_benchmark.py

# Split calibración/test (protege test congelado)
uv run python scripts/split_pairs.py --calibracion 30 --test 20
```

---

## 7. Validación externa

```bash
# Preparar 30 pares ciegos (20 buenos + 10 controles)
uv run python scripts/prepare_external_validation.py

# Importar calificaciones (escala 1-10 → 0-100)
uv run python scripts/import_external_ratings.py --escala-max 10

# Evaluar resultado
uv run python scripts/eval_match.py --archivo data/benchmarks/externo/pares_externos.csv --split test
```

---

## 8. Para la defensa (18/12)

### Setup rápido en máquina de la defensa
```bash
# 1. Clonar repo
git clone https://github.com/maxiteyo/CV-Decoder.git
cd CV-Decoder

# 2. Instalar Python (3.12 requerido)
uv sync --extra dev
uv run python scripts/download_model.py

# 3. Frontend: el build ya está commiteado en docs/demo/
#    Solo hace falta Node si van a modificar el front:
#    cd frontend && npm install && npm run build && cd ..

# 4. Levantar demo
uv run python scripts/serve_demo.py --no-reload
# → Abrir http://localhost:8000/demo/
```

> Si el build de `docs/demo/` está actualizado en el repo, **no necesitás Node
> en la máquina de la defensa**. Node solo hace falta para desarrollo o para
> regenerar la build.

### URLs para mostrar
| Qué | URL |
|---|---|
| Landing + arquitectura | http://localhost:8000/ |
| Demo interactiva | http://localhost:8000/demo/ |
| Swagger (contrato API) | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |

### Video de respaldo (recomendado)
Grabá la demo local funcionando antes de la defensa (OBS, QuickTime o similar):
1. Levantá `uv run python scripts/serve_demo.py --no-reload`.
2. Subí un PDF y pegá una oferta.
3. Mostrá el diagnóstico completo (score, radar, skills, requisitos y metadatos).

> `scripts/demo_diagnostico.py` también sirve para generar una salida por consola,
> pero necesita la planilla y los PDFs de `data/benchmarks/`, que no se versionan.
> No lo uses como respaldo en una máquina limpia.

---

## 9. GitHub Pages (opcional)

```bash
# Build ya genera docs/demo/
cd frontend && npm run build && cd ..

# Commitear docs/
git add docs/
git commit -m "chore: actualizar demo para GitHub Pages"
git push origin main

# Pages sirve en: https://maxiteyo.github.io/CV-Decoder/
# Demo en: https://maxiteyo.github.io/CV-Decoder/demo/
# (La API no corre en Pages; necesita backend hosteado)
```

---

## 10. Troubleshooting rápido

| Problema | Solución |
|---|---|
| `ModuleNotFoundError: spacy` | `uv sync --extra dev` |
| `en_core_web_sm not found` | `uv run python -m spacy download en_core_web_sm` |
| Modelo NER no encontrado | `uv run python scripts/download_model.py` |
| Puerto 8000 ocupado | `uv run python scripts/serve_demo.py --port 8080` |
| Frontend no conecta a API | Verificar proxy en `vite.config.js` o que `serve_demo.py` corre |
| CORS error | En desarrollo usar proxy Vite; en `serve_demo.py` mismo origen → sin CORS |
| Tests fallan | `uv run pytest -q -x` para ver primer fallo |
| `npm run build` falla | `rm -rf node_modules package-lock.json && npm install` |

---

## 11. Estructura clave de carpetas

```
CV-Decoder/
├── frontend/              # Vue 3 + PrimeVue
│   ├── src/
│   └── package.json
├── docs/
│   ├── index.html         # Landing
│   └── demo/              # Build Vue (generado)
├── scripts/
│   ├── serve_demo.py      # Servidor unificado (API + landing + demo)
│   ├── eval_match.py      # Métricas match
│   ├── fit_calibration.py # Recalibrar anclas
│   └── download_model.py  # Modelo NER desde Releases
├── src/
│   ├── api/main.py        # FastAPI + endpoints
│   └── core/diagnostico.py # Motor de scoring
├── data/benchmarks/       # CSVs (no versionados salvo _sample)
└── models/                # Modelos + reportes (no versionados salvo README)
```

---

## 12. Contactos

- **Máximo** (backend, scoring, NER, evaluación): scoring, API, métricas, modelo
- **Sofía** (frontend, evaluación, validación): Vue, PrimeVue, landing, demo, validación externa

---

*Última actualización: 2026-12-11*