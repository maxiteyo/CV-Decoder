# Modelos entrenados

## Meta-modelo supervisado (versionado)

Los artefactos chicos del meta-modelo se versionan para que la API y Docker
puedan arrancar en un clon limpio sin tener los datos de entrenamiento locales.
Son exactamente los modelos usados en la evaluación final (no reentrenar sin
volver a evaluar en una nueva iteración).

| Archivo | SHA-256 | Generado por |
|---|---|---|
| `meta_scorer_ridge.joblib` | `cdc5159117f03e0c61c847f28c524e0b03664fa763a575bcaed83201eb000a8d` | `scripts/train_meta_scorer.py` |
| `meta_scorer_arbol.joblib` | `5afc20f710370e860217a650e57939693a542bcc04c7ed218ca5fad7e8d685db` | `scripts/train_meta_scorer.py` |

Los reportes de entrenamiento/evaluación (`models/*_report.json`) siguen siendo
locales e ignorados por Git; se pueden compartir aparte si hace falta evidencia.

## Modelo NER oficial (no versionado)

El modelo NER pesa ~12 MB y se distribuye como *release* de GitHub.

| Archivo | Release | SHA-256 |
|---|---|---|
| `ner_dataturks_sm/` | `v1.0.0-modelo` | `81d3a908bda8ab81c817cc7842ffe3b5067c803f56417213bbfd8f98999a819e` |

Para instalarlo desde un clon limpio:

```bash
uv run python scripts/download_model.py
```

El script:

1. descarga `ner_dataturks_sm-v1.zip` desde el release;
2. verifica el SHA-256 antes de descomprimir;
3. deja el modelo en `models/ner_dataturks_sm/`;
4. es idempotente: si ya existe, no vuelve a descargar.

## Reproducirlo desde cero

El NER se puede reentrenar con:

```bash
uv run python scripts/build_ner_dataset.py --sources dataturks --schema fine
uv run python scripts/train_ner.py
```

El reporte de métricas queda en `models/ner_dataturks_sm_report.json`.
