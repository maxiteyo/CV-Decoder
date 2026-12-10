# Historial de cambios

Todas las fechas están en formato `AAAA-MM-DD`. El proyecto sigue una versión
simplificada de [SemVer](https://semver.org/lang/es/): mientras sea MVP, los
cambios incompatibles suben el número del medio.

> **Alcance:** los cambios de `[Sin publicar]` son mejoras internas del MVP
> posteriores a la devolución. **No forman parte de la entrega final**; quedan
> como base para seguir mejorando el producto. Ver
> [`docs/informe/mejoras-mvp.md`](docs/informe/mejoras-mvp.md).

## [Sin publicar]

### Agregado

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
