# Historial de cambios

Todas las fechas están en formato `AAAA-MM-DD`. El proyecto sigue una versión
simplificada de [SemVer](https://semver.org/lang/es/): mientras sea MVP, los
cambios incompatibles suben el número del medio.

> **Alcance:** el historial incluye mejoras internas del MVP posteriores a la
> devolución (no forman parte de la entrega final) y, marcados como Entregable A
> y Entregable B, los aportes de la entrega final en la rama `mejoras-suppia`.
> Ver [`docs/informe/mejoras-mvp.md`](docs/informe/mejoras-mvp.md),
> [`docs/informe/entregable-a-meta-modelo.md`](docs/informe/entregable-a-meta-modelo.md)
> y [`docs/informe/entregable-b-ocr.md`](docs/informe/entregable-b-ocr.md).

## [Sin publicar]

### Agregado

#### Entregable A — meta-modelo supervisado (prioridad 1)

- Features tabulares `src/models/learned_scorer.py`, entrenamiento Ridge y árbol
  con `GroupKFold` (`scripts/train_meta_scorer.py`) y evaluación contra
  `test_final.csv` (`scripts/eval_meta_scorer.py`).
- Parámetro `scorer: "heuristico" | "ridge"` en `POST /api/v1/analyze-cv` y
  documentación del protocolo de bloqueo de datos. Tras A4, el default quedó
  en `heuristico` (con cap por requisitos faltantes) y Ridge como opción
  experimental; el frontend muestra scorer, alertas y advertencia si el puntaje
  supera `cap_match`.
- Caso ilustrativo anonimizado de extrapolación de Ridge en
  `docs/informe/caso-limitacion-ridge.md` y resumen en el informe A.
- Artefactos `models/meta_scorer_ridge.joblib` y
  `models/meta_scorer_arbol.joblib` versionados para que la API/Docker arranque
  en un clon limpio; el NER sigue descargándose del release y los reportes
  quedan locales.
- Test final congelado: 27 pares (20 limpios + 7 adversarios), 12 CVs y 4
  ofertas, con calificación ciega; SHA-256
  `5ac74911b663110e86f692d15e87d615a585359fbef9c83894303a5860c43fa5`.
- Evaluación única (2026-12-16): Ridge Spearman global 0.3819 / MAE 21.2444,
  heurística 0.4278 / 18.1000 y árbol 0.4439 / 21.6296. Ridge fue mejor en
  limpios (Spearman 0.8686) pero más vulnerable al keyword stuffing (delta medio
  24.26 vs. 10.34 de la heurística). Reporte local
  `models/meta_scorer_eval_report.json`; interpretación en
  `docs/informe/entregable-a-meta-modelo.md`.

#### Entregable B — OCR fallback y Docker (prioridad 2)

- Fallback OCR condicional en `src/parsing/ocr.py` (`pypdfium2` a 200 DPI,
  máximo 3 páginas, `pytesseract` con `eng+spa`) integrado en
  `src/parsing/quality.py` y `src/api/main.py`; rechazo `422 PDF_SIN_TEXTO` si
  el texto recuperado sigue siendo insuficiente.
- Campos `fuente_texto`, `requirio_ocr` y `advertencia_ats` en
  `dimensiones.parseabilidad` (`src/api/schemas.py`).
- Evaluador `scripts/eval_ocr.py` con CER/WER (`jiwer`), variación de
  `puntaje_match`, secciones, tasa de rescate y latencias; reporte local
  `models/ocr_eval_report.json`.
- `Dockerfile` multi-stage (Node 22 + Python 3.12 slim con Tesseract
  `tesseract-ocr`, `tesseract-ocr-eng`, `tesseract-ocr-spa` y dependencias
  fijadas por `uv.lock`), `docker-compose.yml` y `.dockerignore`.
- Pruebas `tests/test_ocr.py`, `tests/test_eval_ocr.py` y cobertura OCR en
  `tests/test_api.py`; suite completa en **137 passed**.
- Documentación en `docs/informe/entregable-b-ocr.md`, `README.md`,
  `README-EJECUCION.md` y `README-MEJORAS-SUPPIA.md`.

#### Mejoras internas del MVP

- Campo `evidencia_skills` en la respuesta de la API: separa las habilidades por
  sección y marca cuáles tienen respaldo real.
- Alerta `POSIBLE_KEYWORD_STUFFING` cuando las skills aparecen solo en la lista.
- Calibración empírica de la similitud con anclas versionadas
  (`src/models/calibracion.json`).
- Script `scripts/fit_calibration.py` para recalcular anclas con un split.
- Script `scripts/download_model.py` para bajar el modelo NER desde el release
  y verificar su SHA-256.
- Script `scripts/split_pairs.py` y `src/evaluation/split.py` para separar
  calibración/test por CV y banda de nota.
- Script `scripts/bootstrap.py` para instalar y verificar el proyecto desde un
  clon limpio.
- Benchmark sintético versionado en `data/benchmarks_sample/` con generador
  `scripts/make_synthetic_benchmark.py`.
- Script `scripts/ablation_sections.py` y documento
  `docs/informe/ablacion-ner.md` con la ablación del NER y la tabla de
  dependencias.
- Scripts `scripts/prepare_external_validation.py` e
  `scripts/import_external_ratings.py` para armar, importar y promediar una
  validación externa ciega.
- Normalización opcional de escalas 1–10 a 0–100 con `--escala-max 10` en el
  importador de notas.
- Corrida de validación complementaria (30 pares: 9 buenos y 21 controles)
  completada por un integrante con opinión externa. Se documenta como **ciego
  interno + opinión externa**, no como calificador externo independiente:
  Spearman 0.4931, MAE 19.58, 2 falsos positivos > 30.
- Tests del split, del bootstrap, del set sintético y de los flags de ablación.
- Script `scripts/build_skill_lexicon.py` y snapshot
  `src/data_loader/lexicon_skills.json` para que un clon limpio tenga el mismo
  diccionario.
- CI en GitHub Actions para Ubuntu y Windows.
- Tests de reglas de scoring, propiedades con `hypothesis`, calibración y léxico.

### Cambiado

- El orden del match es ahora **bono → seniority → cap**: el bono se suma antes
  del ajuste por seniority y el cap se aplica último.
- La similitud de la sección Habilidades usa solo las skills con evidencia en
  experiencia, resumen o proyectos.
- El techo fijo de similitud (`0.16`) pasó a ser un piso de escala; por encima
  del máximo observado la curva sigue subiendo de forma suave.
- Los comandos de instalación y uso migraron a `uv`, que funciona igual en
  Linux, macOS y Windows.
- Las anclas se ajustan solo con el split de calibración; el test queda
  congelado y `eval_match.py --split test` falla si tiene menos de 10 pares.
- `README.md`, `docs/index.html` y la guía de uso reportan métricas de
  calibración/test y la ablación del NER.

### Corregido

- El bono por skills ya no puede compensar un déficit de seniority.
- Las skills copiadas en la lista de Habilidades ya no cuentan para cobertura ni
  para el bono.
- Se eliminaron rutas absolutas `/home/...` de la documentación.
- `.hypothesis/` quedó fuera de Git.

## [0.1.0] - 2026-11

- MVP funcional: parseo de PDF, detección de secciones, extracción de entidades,
  similitud TF-IDF y API REST con FastAPI.
- Benchmark de 50 pares CV-oferta calificados a mano.
- Modelo NER entrenado con DataTurks (F1 de test 0.4679, métrica secundaria).
- F1 macro de detección de secciones: 0.9532.
