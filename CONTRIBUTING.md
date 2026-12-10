# Cómo contribuir

Este repositorio es un trabajo final académico, pero sigue las mismas
convenciones que un proyecto real. La idea es que cualquier cambio se pueda
revisar, reproducir y revertir sin adivinar.

## Entorno

Se usa [uv](https://docs.astral.sh/uv/) porque resuelve las dependencias a partir
de `uv.lock` y funciona igual en Linux, macOS y Windows.

```bash
uv run python scripts/bootstrap.py
# o, a mano:
uv sync --extra dev --extra notebooks
uv run python scripts/download_model.py
uv run pytest -q
```

No hace falta activar `.venv`: `uv run` se encarga. Si preferís `pip`, existe
`requirements.txt` con versiones fijadas, pero el camino soportado es `uv`.

## Ramas

- `main`: siempre verde y con el modelo descargable.
- `mejora/<tema>`: una rama por bloque de trabajo (por ejemplo
  `mejora/03-scoring`).
- `fix/<tema>`: correcciones puntuales.

No se trabaja directamente sobre `main`.

## Commits

Se usa [Conventional Commits](https://www.conventionalcommits.org/es/v1.0.0/):

```text
<tipo>(<alcance>): <resumen en imperativo>

<cuerpo opcional: qué cambia y por qué>
```

Tipos habituales:

| Tipo | Cuándo |
|---|---|
| `feat` | funcionalidad nueva |
| `fix` | corrección de un comportamiento |
| `test` | tests nuevos o ajustados |
| `docs` | sólo documentación |
| `refactor` | cambio interno sin cambiar el comportamiento |
| `chore` | tooling, dependencias, CI |

Ejemplos reales del repo:

```text
feat(scoring): evidencia de skills, orden bono-seniority y calibración empírica
fix(scoring): filtrado de skills de lista y anclas recalculadas
feat(ci): workflow Ubuntu/Windows y snapshot del léxico
```

## Antes de abrir un pull request

1. `uv run pytest -q` tiene que pasar completo.
2. Si cambió el scoring, correr también (sin regenerar el split congelado):

   ```bash
   uv run python scripts/fit_calibration.py \
     --archivo data/benchmarks/pares_calificados.csv --split calibracion
   uv run python scripts/eval_match.py \
     --archivo data/benchmarks/pares_calificados.csv --split calibracion
   ```

   El test congelado no se toca para elegir parámetros; se abre una sola vez.
   `scripts/split_pairs.py` solo se corre al crear un benchmark nuevo, porque
   no pisa un split existente salvo `--forzar`.

3. Si cambió el léxico de habilidades:

   ```bash
   uv run python scripts/build_skill_lexicon.py
   ```

4. Actualizar `CHANGELOG.md` si el cambio es visible para el usuario.
5. No commitear datos reales, PDFs, modelos ni planillas de calificación. Están
   en `.gitignore` por privacidad y por tamaño.

## Tests

- `tests/test_reglas_scoring.py`: reglas del match (cap, bono, seniority,
  evidencia).
- `tests/test_calibration.py`: anclas, monotonía y metadata.
- `tests/test_lexicon.py`: snapshot del diccionario.
- `tests/test_diagnostico.py`: motor completo sobre CVs sintéticos.
- `tests/test_api.py`: endpoints con PDFs generados en el momento.
- `tests/test_quality.py`: parseabilidad y robustez.
- `tests/test_split.py`: split por CV, estratificado y reproducible.
- `tests/test_eval_match_split.py`: filtro por split y mínimo de test.
- `tests/test_bootstrap.py`: verificaciones de instalación limpia.
- `tests/test_synthetic_benchmark.py`: contrato y smoke test del set sintético.
- `tests/test_sections_ablation.py`: flags de ablación del NER.
- `tests/test_external_validation.py`: anonimización, promedio y acuerdo.

Los tests que dependen del modelo se saltean si `models/ner_dataturks_sm/` no
existe. Para correrlos todos:

```bash
uv run python scripts/download_model.py
uv run pytest -q
```

## Estilo

- Python 3.12, tipado explícito en las funciones públicas.
- Docstrings en español, cortos y con el “por qué”.
- Nombres de variables en español cuando representan conceptos del dominio
  (`puntaje_match`, `ajuste_seniority`); en inglés cuando son técnicos
  (`DataFrame`, `token`).
- Nada de rutas absolutas en el código ni en la documentación.

## Datos y privacidad

Los CVs reales y las calificaciones humanas no se versionan. Si necesitás
compartir un caso para depurar, anonimizá nombre, email y teléfono antes de
pegarlo en un issue.
