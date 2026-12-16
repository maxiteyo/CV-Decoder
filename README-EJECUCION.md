# Ejecución y prueba de la prioridad 1 (Entregable A)

Guía práctica para entrenar, levantar la API, correr los tests y probar el
meta-modelo supervisado. El plan completo y las decisiones están en
`README-MEJORAS-SUPPIA.md`; la parte que depende de datos humanos está en
`INSTRUCCIONES-BLOQUEO-DATOS.md`.

Todos los comandos se corren desde la raíz del repositorio (`CV-Decoder`).

## 0. Requisitos

- Python 3.12 y `uv`.
- Dependencias de desarrollo:

```bash
uv sync --extra dev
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

- `models/meta_scorer_ridge.joblib`
- `models/meta_scorer_arbol.joblib`
- `models/meta_scorer_train_report.json`
- `data/processed/meta_scorer_train_features.csv`

Estas métricas son de **validación cruzada sobre entrenamiento**, no del test
final. El `.joblib` no se versiona: se regenera con este comando. No reentrenes
después de correr la evaluación final, porque cambiaría el modelo evaluado.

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
- `scorer`: `ridge` (por defecto) o `heuristico`.

Ejemplo con `curl` usando `scorer=ridge` (por defecto):

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/analyze-cv" \
  -F "cv=@/ruta/a/tu/cv.pdf;type=application/pdf" \
  -F "oferta=We are looking for a Data Analyst with strong Python and SQL skills to build dashboards and work with stakeholders. Experience with Excel is required and Docker is a plus." \
  -F "scorer=ridge"
```

Para comparar con la heurística actual, repetí el pedido cambiando el último
campo:

```bash
  -F "scorer=heuristico"
```

Qué mirar en la respuesta JSON:

- `metadatos.scorer`: debe decir `ridge` o `heuristico` según lo pedido.
- `puntaje_match` y `puntaje_global`: son iguales; con `ridge` salen del
  meta-modelo, con `heuristico` de las reglas y calibración actuales.
- `nivel_match`: se recalcula con el puntaje devuelto.
- `dimensiones`, `requisitos`, `evidencia_skills` y `alertas`: se mantienen del
  diagnóstico heurístico para explicar el resultado.
- `metadatos.tiempo_ms`: tiempo total de lectura del PDF + diagnóstico.

Si el PDF es un escaneo sin capa de texto, la API sigue devolviendo `422
PDF_SIN_TEXTO`; el fallback de OCR es parte del Entregable B (prioridad 2) y
todavía no está implementado.

## 3. Correr los tests

Suite completa:

```bash
uv run pytest -q
```

Resultado esperado en esta rama: **120 passed**.

Pruebas específicas de la prioridad 1:

```bash
uv run pytest \
  tests/test_learned_scorer.py \
  tests/test_train_meta_scorer.py \
  tests/test_eval_meta_scorer.py \
  tests/test_api.py -q
```

Resultado esperado: **34 passed**. Cubren:

- extracción de las 8 features y caso de keyword stuffing
  (`test_learned_scorer.py`);
- entrenamiento Ridge + árbol con `GroupKFold` sobre datos sintéticos
  (`test_train_meta_scorer.py`);
- validación del test final, métricas y delta de manipulación
  (`test_eval_meta_scorer.py`);
- API con scorer por defecto Ridge, `scorer=heuristico` y scorer inválido
  (`test_api.py`).

## 4. Evaluación final (A4): bloqueada hasta tener `test_final.csv`

El test final está documentado en `INSTRUCCIONES-BLOQUEO-DATOS.md`. Hasta que
exista `data/benchmarks/test_final.csv` con las notas humanas ciegas, no se
puede ejecutar la evaluación definitiva.

Validar un borrador sin evaluar ni escribir reporte:

```bash
uv run python scripts/eval_meta_scorer.py --solo-validar
```

Cuando esté congelado, correr **una sola vez**:

```bash
uv run python scripts/eval_meta_scorer.py
```

Esto genera `models/meta_scorer_eval_report.json` con Spearman, Pearson, MAE,
RMSE, `Delta_manipulacion` (adversario menos base), coeficientes de Ridge,
importancias del árbol y el detalle por par. El reporte incluye el hash SHA-256
del test final y no se sobrescribe sin `--forzar`.

`--parcial` permite pruebas técnicas con pocos pares, pero invalida los
mínimos del protocolo y no debe usarse para la entrega.

## 5. Resumen del estado actual

- A2, A3, A4 y la integración en la API están implementados.
- La suite completa pasa: **120 passed**.
- A1 está documentado y el evaluador tiene `--solo-validar`; falta armar,
  etiquetar a ciegas y congelar `test_final.csv`.
- Entregable B (OCR fallback + Docker) queda para la prioridad 2.
