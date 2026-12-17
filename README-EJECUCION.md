# Ejecución y prueba de los entregables A y B

Guía práctica para entrenar, levantar la API, correr los tests y probar el
meta-modelo supervisado y el fallback OCR. Para ejecutar todo desde cero y ver
el frontend paso a paso, ver [`GUIA-PRUEBA-COMPLETA.md`](GUIA-PRUEBA-COMPLETA.md).
El plan completo y las decisiones están en `README-MEJORAS-SUPPIA.md`; la parte
que depende de datos humanos está en `INSTRUCCIONES-BLOQUEO-DATOS.md`, el
informe del meta-modelo en `docs/informe/entregable-a-meta-modelo.md` y el del
OCR en `docs/informe/entregable-b-ocr.md`.

Todos los comandos se corren desde la raíz del repositorio (`CV-Decoder`).

## 0. Requisitos

- Python 3.12 y `uv`.
- Dependencias de desarrollo:

```bash
uv sync --extra dev
```

- Para el fallback OCR local, el binario Tesseract con inglés y español
  (Docker ya lo incluye):

```bash
# Debian/Ubuntu
sudo apt-get update && sudo apt-get install -y tesseract-ocr tesseract-ocr-eng tesseract-ocr-spa
# macOS (Homebrew)
brew install tesseract tesseract-lang
```

- Modelo NER descargado (el proyecto ya lo distribuye como release):

```bash
uv run python scripts/download_model.py
```

- Datos de entrenamiento locales (no están versionados en Git; tienen que estar
  en tu copia):

```text
data/benchmarks/pares_calificados.csv
data/benchmarks/externo/pares_externos.csv
```

Si en una máquina limpia faltan los datos, no se puede entrenar ni evaluar; los
scripts avisan con el archivo que falta.

## 1. Entrenar el meta-modelo (A3)

```bash
uv run python scripts/train_meta_scorer.py
```

El script:

- carga los **80 pares** de entrenamiento (50 originales + 30 externos);
- extrae las 8 features de `src/models/learned_scorer.py`;
- entrena Ridge con `GroupKFold(n_splits=5)` y búsqueda de `alpha`;
- entrena un `RandomForestRegressor(max_depth=3, n_estimators=50)` como
  contraste;
- guarda los artefactos locales (ignorados por Git).

Salida esperada (última corrida en este equipo):

```text
Pares: 80 | CVs: 55 | folds: 5
Ridge alpha=10.0
  CV Ridge: {'spearman': 0.7718, 'pearson': 0.5881, 'mae': 9.1602, 'rmse': 14.2124}
  CV Árbol: {'spearman': 0.7409, 'pearson': 0.5202, 'mae': 9.9288, 'rmse': 15.5879}
```

Archivos generados:

- `models/meta_scorer_ridge.joblib` (versionado)
- `models/meta_scorer_arbol.joblib` (versionado)
- `models/meta_scorer_train_report.json` (local, ignorado)

Estas métricas son de **validación cruzada sobre entrenamiento**, no del test
final. Los dos `.joblib` se versionan para que la API/Docker arranque en un clon
limpio; el reporte de entrenamiento queda local. No reentrenes después de correr
la evaluación final, porque cambiaría el modelo evaluado.

## 2. Levantar la API y probar `scorer`

```bash
uv run uvicorn src.api.main:app --reload
```

Abrí:

- Swagger: <http://127.0.0.1:8000/docs>
- Estado: <http://127.0.0.1:8000/health>

La API carga al arrancar el modelo NER y el meta-modelo Ridge. Si falta el
`.joblib` de Ridge, el arranque falla con el mensaje que indica correr
`scripts/train_meta_scorer.py`.

En Swagger, `POST /api/v1/analyze-cv` acepta:

- `cv`: PDF del CV.
- `oferta`: texto completo de la oferta (mínimo 20 palabras).
- `motor`: `tfidf` (por defecto), `embeddings` o `embeddings_fragmentos`.
- `scorer`: `heuristico` (por defecto) o `ridge` (experimental).

Ejemplo con `curl` usando `scorer=heuristico` (por defecto):

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/analyze-cv" \
  -F "cv=@/ruta/a/tu/cv.pdf;type=application/pdf" \
  -F "oferta=We are looking for a Data Analyst with strong Python and SQL skills to build dashboards and work with stakeholders. Experience with Excel is required and Docker is a plus." \
  -F "scorer=heuristico"
```

Para comparar con el meta-modelo Ridge (opción experimental), repetí el pedido cambiando el último campo:

```bash
  -F "scorer=ridge"
```

Qué mirar en la respuesta JSON:

- `metadatos.scorer`: debe decir `heuristico` o `ridge` según lo pedido.
- `puntaje_match` y `puntaje_global`: son iguales; con `heuristico` salen de
  las reglas, calibración y cap por requisitos faltantes, con `ridge` del
  meta-modelo supervisado.
- `nivel_match`: se recalcula con el puntaje devuelto.
- `dimensiones`, `requisitos`, `evidencia_skills` y `alertas`: se mantienen del
  diagnóstico heurístico para explicar el resultado.
- `metadatos.tiempo_ms`: tiempo total de lectura del PDF + diagnóstico.

Si el PDF es un escaneo sin capa de texto, la API activa el fallback OCR
(Entregable B): intenta leer hasta 3 páginas a 200 DPI con `eng+spa`. Si lo
recuperado sigue teniendo <30 palabras devuelve `422 PDF_SIN_TEXTO`; si se
rescata, responde normalmente con `dimensiones.parseabilidad.fuente_texto="ocr_fallback"`,
`requirio_ocr=true` y `advertencia_ats`.

## 3. Correr los tests

Suite completa:

```bash
uv run pytest -q
```

Resultado esperado en esta rama: **137 passed**.

Pruebas específicas de la prioridad 1 y OCR/API:

```bash
uv run pytest \
  tests/test_learned_scorer.py \
  tests/test_train_meta_scorer.py \
  tests/test_eval_meta_scorer.py \
  tests/test_ocr.py \
  tests/test_eval_ocr.py \
  tests/test_api.py -q
```

Resultado esperado: **51 passed**. Cubren:

- extracción de las 8 features y caso de keyword stuffing
  (`test_learned_scorer.py`);
- entrenamiento Ridge + árbol con `GroupKFold` sobre datos sintéticos
  (`test_train_meta_scorer.py`);
- validación del test final, métricas y delta de manipulación
  (`test_eval_meta_scorer.py`);
- OCR fallback, renderizado y disponibilidad (`test_ocr.py`);
- CER/WER, secciones, rescate y tiempos (`test_eval_ocr.py`);
- API con scorer por defecto heurístico, `scorer=ridge` opcional, scorer
  inválido y metadatos OCR (`test_api.py`).

## 4. Evaluación final (A4): completada

El test final está congelado con 27 pares (20 limpios + 7 adversarios), 12 CVs y
4 ofertas, con calificación ciega de `CL`. SHA-256:
`5ac74911b663110e86f692d15e87d615a585359fbef9c83894303a5860c43fa5`.

La validación se ejecutó antes de la evaluación:

```bash
uv run python scripts/eval_meta_scorer.py --test-final data/benchmarks/test_final.csv --solo-validar
```

Con el reporte ausente, la corrida única fue:

```bash
uv run python scripts/eval_meta_scorer.py --test-final data/benchmarks/test_final.csv
```

Resultados (27 pares):

| Método | Spearman global | MAE global | Spearman limpios | MAE limpios | Delta manipulación |
|---|---:|---:|---:|---:|---:|
| Heurística | 0.4278 | 18.1000 | 0.6752 | 16.9850 | **10.3429** |
| Ridge | 0.3819 | 21.2444 | **0.8686** | **16.3350** | 24.2571 |
| Árbol | **0.4439** | 21.6296 | 0.8269 | 17.9850 | 23.4429 |

Ridge es el mejor en pares limpios, pero sube el puntaje en los 7 adversarios y
pierde en el global. La heurística es más robusta ante keyword stuffing. Tras
ver ese resultado, la entrega cambió el default de producto a `heuristico` y
dejó `ridge` como opción experimental; no se reentrenó el modelo ni se repitió
A4, y el test final sigue congelado. El caso ilustrativo está en
`docs/informe/caso-limitacion-ridge.md`.

Esto genera `models/meta_scorer_eval_report.json` con Spearman, Pearson, MAE,
RMSE, `Delta_manipulacion` (adversario menos base), coeficientes de Ridge,
importancias del árbol y el detalle por par. El reporte incluye el hash SHA-256
del test final y no se sobrescribe sin `--forzar`. No volver a correrlo sobre el
mismo test para elegir features o hiperparámetros.

`--parcial` permite pruebas técnicas con pocos pares, pero invalida los
mínimos del protocolo y no debe usarse para la entrega.

## 5. Ejecutar y evaluar OCR (Entregable B)

### Docker (recomendado)

```bash
docker compose build api
docker compose up -d api
curl -fsS http://127.0.0.1:8000/health
# Abrir: http://127.0.0.1:8000/demo/ y http://127.0.0.1:8000/docs
docker compose logs -f api
```

El contenedor usa `uv sync --frozen --no-dev` sobre `uv.lock`, sirve la build
de `frontend/` en `/demo/`, e instala `tesseract-ocr`, `tesseract-ocr-eng` y
`tesseract-ocr-spa`. Monta `./models` y `./data` desde el host.

### Evaluación OCR

```bash
docker compose run --rm --user "$(id -u):$(id -g)" api python scripts/eval_ocr.py
```

Genera `models/ocr_eval_report.json` (ignorado por Git) y resume CER/WER,
variación de `puntaje_match`, secciones conservadas, tasa de rescate y tiempos
en los 23 PDFs reales escaneados únicos. Resultados de la última corrida:

- 20 CVs sintéticos: CER medio 0.1407 / mediana 0.0602; WER medio 0.3298 /
  mediana 0.2772; variación de puntaje MAE 1.325; 16/20 conservan las 4
  secciones.
- 23 PDFs reales escaneados: 21 rescatados (91.3%); 21 pasan de parseabilidad
  0; 0 errores OCR; parseabilidad media 0.87 → 93.33 (mediana 0 → 100); tiempo
  mediano nativo 10.8 ms vs. OCR 4003.6 ms.

Alternativa local con Tesseract instalado:

```bash
uv run python scripts/eval_ocr.py
```

Endpoint de prueba con PDF escaneado real (ejemplo):

```bash
curl -sS -X POST http://127.0.0.1:8000/api/v1/analyze-cv \
  -F "cv=@data/benchmarks/pdfs_reales/cv (1038).pdf;type=application/pdf" \
  -F "oferta=<data/ejemplos/oferta_ejemplo.txt" \
  -F "scorer=heuristico"
```

Debe devolver HTTP 200 con `dimensiones.parseabilidad.fuente_texto` igual a
`ocr_fallback`, `requirio_ocr: true` y `advertencia_ats`; `metadatos.paginas`
muestra las páginas procesadas. El rango de referencia para un CV de 3 páginas
en este equipo fue ~14 s.

## 6. Resumen del estado actual

- A1–A4 están cerrados: test final congelado y evaluado una única vez. Ridge
  ganó en pares limpios pero fue más vulnerable al keyword stuffing; heurística
  y árbol quedaron como alternativas más robustas.
- B1 (OCR fallback + metadatos), B2 (`scripts/eval_ocr.py`) y B3 (Docker
  reproducible) están implementados y medidos.
- La suite completa pasa: **137 passed**.
- Docker construido y probado con `/health`, `/docs`, `/demo/` y un POST OCR
  real; Tesseract 5.5.0 con idiomas `eng`, `spa` y `osd`.
