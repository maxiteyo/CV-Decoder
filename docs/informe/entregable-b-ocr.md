# Entregable B — Fallback OCR y ejecución reproducible con Docker

**Fecha de medición:** 2026-12-16
**Rama:** `mejoras-suppia`
**Alcance:** prioridad 2 del plan (`B1` módulo OCR, `B2` evaluación, `B3` Docker).
**Reporte generado:** `models/ocr_eval_report.json` (artefacto local, ignorado por Git).

---

## 1. Qué se implementó

El pipeline normal sigue extrayendo texto con `pdfminer.six` y `pdfplumber`.
El OCR es un **fallback condicional**, no el camino principal:

1. Si el texto extraído tiene **menos de 30 palabras** o un **ratio alfanumérico
   menor que 0.5**, se intenta recuperar el PDF con OCR.
2. Se renderizan hasta **3 páginas** a **200 DPI** con `pypdfium2`.
3. Se aplica `pytesseract.image_to_string(..., lang="eng+spa")` (Tesseract con
   idiomas inglés y español).
4. Si el texto recuperado sigue sin alcanzar el umbral de parseabilidad, la API
   responde `422 PDF_SIN_TEXTO`. Si lo alcanza, continúa el diagnóstico normal y
   marca el origen del texto.

La API expone en `dimensiones.parseabilidad`:

```json
{
  "fuente_texto": "ocr_fallback",
  "requirio_ocr": true,
  "advertencia_ats": "El PDF no contenía capa de texto. Fue recuperado mediante OCR, pero un sistema ATS tradicional sin OCR podría rechazarlo."
}
```

Los PDFs con texto normal mantienen `fuente_texto: "pdf_texto"`,
`requirio_ocr: false` y `advertencia_ats: null`.

Archivos principales:

- `src/parsing/ocr.py`: `MAX_PAGINAS_OCR=3`, `DPI_OCR=200`,
  `IDIOMA_OCR="eng+spa"`, `ADVERTENCIA_ATS_OCR`, `ocr_disponible()`,
  `renderizar_paginas()` y `ocr_pdf()`.
- `src/parsing/quality.py`: `necesita_ocr()`.
- `src/api/main.py`: integración del fallback en `_procesar_pdf`, manejo de
  errores y metadatos.
- `src/api/schemas.py`: campos nuevos en `ParseabilidadOut`.
- `scripts/eval_ocr.py`: evaluación sintética y real.
- `Dockerfile`, `docker-compose.yml`, `.dockerignore`: empaquetado reproducible.

---

## 2. Metodología de evaluación

### 2.1 CVs sintéticos: fidelidad de lectura y variación del puntaje

Se evaluaron **20 CVs sintéticos** usando dos versiones del mismo CV:

- **Nativo:** PDF `simple`, con capa de texto; se usa como referencia exacta.
- **Escaneado:** PDF `escaneado`, donde el mismo contenido se convierte en
  imagen sin capa de texto y activa el OCR.

Para cada CV se comparó el texto OCR contra el texto nativo con `jiwer`:

- **CER** (Character Error Rate) y **WER** (Word Error Rate).
- **Variación de `puntaje_match`**: MAE entre la puntuación con PDF nativo y con
  PDF escaneado.
- **Secciones**: si se conservan las 4 secciones (Contacto, Experiencia,
  Educación, Habilidades) y cuántas se detectan en cada versión.

Las ofertas asociadas provienen de 18 pares calificados reales del benchmark y
2 casos (`dataturks_0144`, `dataturks_0155`) usan ofertas reutilizadas de forma
determinística para completar los 20 CVs. Las métricas de este bloque miden
fidelidad de OCR y sensibilidad del scoring, no calidad semántica de la oferta.

### 2.2 PDFs reales escaneados

El benchmark contiene 26 filas `categoria=escaneado` en
`data/benchmarks/pdfs_reales/labels.csv`; al eliminar 3 duplicados
(`duplicado_de` no vacío) quedan **23 PDFs reales escaneados únicos**.

Para cada uno se midió:

- Si la API lo rescata (`parseable_antes=false` → `parseable_despues=true`).
- La parseabilidad antes y después del fallback.
- Cuántos pasan de parseabilidad 0 a texto diagnóstico usable.
- Errores de OCR y tiempo de extracción con OCR frente a lectura nativa.

Configuración común del reporte: `max_paginas=3`, `dpi=200`,
`idioma="eng+spa"`. La corrida final se hizo dentro de la imagen Docker con
Tesseract **5.5.0** y dependencias exactas de `uv.lock`.

---

## 3. Resultados

### 3.1 CVs sintéticos (n=20)

| Métrica | Resultado |
|---|---:|
| OCR utilizable | 20/20 (1.0) |
| CER media | 0.1407 |
| CER mediana | 0.0602 |
| CER mínima / máxima | 0.0237 / 0.6151 |
| WER media | 0.3298 |
| WER mediana | 0.2772 |
| WER mínima / máxima | 0.1971 / 0.7226 |
| Variación `puntaje_match`: MAE | 1.325 (n=20) |
| Variación `puntaje_match`: máximo absoluto | 6.1 |
| Conservan las 4 secciones | 16/20 |
| Secciones detectadas promedio: nativo / OCR | 3.95 / 3.75 |
| Coincidencia media de secciones | 3.8 / 4 |

**Peores casos de lectura** (CER alto, por truncamiento de páginas o pérdida de
texto en el renderizado):

| CV | CER | Palabras nativas | Palabras OCR | Secciones detectadas nativo → OCR |
|---|---:|---:|---:|---:|
| `dataturks_0070` | 0.6151 | 1853 | 647 | 4 → 3 |
| `dataturks_0216` | 0.5582 | 1276 | 503 | 4 → 4 |
| `dataturks_0167` | 0.4604 | 1226 | 615 | 3 → 3 |

Los cuatro casos que no conservaron las 4 secciones fueron: `dataturks_0026`
(4 → 2), `dataturks_0023` (4 → 3), `dataturks_0070` (4 → 3) y
`dataturks_0167` (ya detectaba 3 en nativo y mantuvo 3 con OCR). La mayoría de
los CVs mantiene lectura útil, pero los documentos largos y densos concentran
los errores. Como el OCR solo procesa 3 páginas, un CV nativo de muchas páginas
puede quedar subrepresentado.

### 3.2 PDFs reales escaneados (n=23)

| Métrica | Resultado |
|---|---:|
| PDFs reales escaneados únicos | 23 |
| Rescatados | 21/23 (91.3%) |
| Pasaron de parseabilidad 0 | 21/23 |
| Errores de OCR | 0 |
| Parseabilidad antes: media / mediana | 0.87 / 0.0 |
| Parseabilidad antes: mín. / máx. | 0.0 / 10.0 |
| Parseabilidad después: media / mediana | 93.33 / 100.0 |
| Parseabilidad después: mín. / máx. | 10.0 / 100.0 |

Tiempos de extracción (ms):

| Grupo | n | Media | Mediana | Mín. | Máx. |
|---|---:|---:|---:|---:|---:|
| Nativo | 23 | 34.1 | 10.8 | 4.2 | 458.2 |
| OCR (todos) | 23 | 5602.1 | 4003.6 | 773.5 | 29542.5 |
| OCR (rescatados) | 21 | 6045.0 | 4153.5 | 1495.8 | 29542.5 |

La mediana de OCR es ~370 veces la mediana nativa. El costo es esperable por el
renderizado de páginas a 200 DPI y Tesseract en CPU; el máximo ~29.5 s
corresponde a documentos procesados hasta el tope de 3 páginas.

**PDFs no rescatados:**

- `cv (1153).pdf`: 0 → 11 palabras, parseabilidad 0 → 36.7; sigue por debajo
  del umbral de 30 palabras, por eso no es usable (`rescate=false`).
- `cv (195).pdf`: 3 → 3 palabras, parseabilidad 10 → 10; el OCR no encuentra
  texto adicional.

Esto confirma que el fallback reduce el rechazo, pero no lo elimina: documentos
con muy poco texto real o imágenes de baja calidad siguen devolviendo
`422 PDF_SIN_TEXTO` si no alcanzan el umbral.

### 3.3 Prueba de punta a punta en Docker

Se levantó el contenedor final y se verificó:

- `GET /health` → HTTP 200.
- `GET /docs` → HTTP 200.
- `GET /demo/` → HTTP 200.
- `POST /api/v1/analyze-cv` con `data/benchmarks/pdfs_reales/cv (1038).pdf`
  (escaneado real, 3 páginas) y `data/ejemplos/oferta_ejemplo.txt` →
  HTTP 200, `puntaje_ats=100`, parseabilidad 100,
  `fuente_texto="ocr_fallback"`, `requirio_ocr=true`, advertencia ATS presente,
  1256 palabras y ~14 s de latencia total.

---

## 4. Limitaciones y lectura crítica

- **Solo 3 páginas:** el tope protege la latencia, pero trunca CVs largos y
  explica parte del CER alto en sintéticos extensos.
- **Renderizado a 200 DPI:** buen compromiso entre velocidad y calidad; no se
  evaluaron tamaños alternativos ni preprocesamiento de imagen.
- **OCR dependiente del binario:** `pytesseract` requiere Tesseract instalado.
  Los tests unitarios mockean Tesseract; para ejecutar el fallback real en
  local hace falta el binario con `eng` y `spa`. Docker lo instala.
- **Variación del scoring pequeña en promedio, pero no nula:** MAE de 1.325
  puntos y máximo 6.1 en sintéticos; cambios de texto pueden afectar secciones,
  skills y similitud.
- **Universo acotado:** 23 PDFs reales escaneados únicos y 20 sintéticos. Es una
  medición descriptiva del fallback; no reemplaza el test final del meta-modelo
  ni constituye un calificador externo.
- **Tiempo de respuesta:** el OCR es mucho más lento que la extracción nativa;
  una API en producción necesitaría timeout explícito o cola asíncrona.

---

## 5. Cómo reproducir

### Docker (recomendado)

```bash
docker compose build api
docker compose up -d api
curl -fsS http://127.0.0.1:8000/health
# Demo:    http://127.0.0.1:8000/demo/
# Swagger: http://127.0.0.1:8000/docs

docker compose run --rm --user "$(id -u):$(id -g)" api python scripts/eval_ocr.py
```

El comando genera `models/ocr_eval_report.json` en el host. La imagen fija
dependencias con `uv sync --frozen --no-dev`, compila el frontend a
`docs/demo` e instala `tesseract-ocr`, `tesseract-ocr-eng` y
`tesseract-ocr-spa`.

### Local

Requisitos: Python 3.12, `uv` y Tesseract con idiomas `eng` y `spa`
(Debian/Ubuntu: `sudo apt-get install -y tesseract-ocr tesseract-ocr-eng tesseract-ocr-spa`).
Para comprobar el binario:

```bash
tesseract --version
tesseract --list-langs
```

Luego:

```bash
uv sync --extra dev
uv run python scripts/eval_ocr.py
uv run pytest -q
```

### Tests y archivos relacionados

- `tests/test_ocr.py`: umbral de activación, renderizado y OCR con mocks,
  disponibilidad de Tesseract y comportamiento ante fallos.
- `tests/test_eval_ocr.py`: métricas CER/WER, casos borde, agregación y
  escritura del reporte.
- `tests/test_api.py`: fallback OCR en `/api/v1/analyze-cv`, metadatos
  `fuente_texto` / `requirio_ocr` / `advertencia_ats`, y rechazo 422 cuando el
  OCR no alcanza el umbral.
- `models/ocr_eval_report.json`: salida detallada por CV/PDF (no versionada).

Última verificación de la rama: **137 passed** en `uv run pytest -q`, y prueba
Docker completa con los cuatro endpoints indicados arriba.
