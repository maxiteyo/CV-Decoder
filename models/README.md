# Modelos entrenados

La carpeta `models/` no se versiona en Git: el modelo NER pesa ~12 MB y se
distribuye como *release* de GitHub.

## Modelo oficial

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

El modelo se puede reentrenar con:

```bash
uv run python scripts/build_ner_dataset.py --sources dataturks --schema fine
uv run python scripts/train_ner.py
```

El reporte de métricas queda en `models/ner_dataturks_sm_report.json`.
