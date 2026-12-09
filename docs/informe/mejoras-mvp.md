# Mejoras internas del MVP

> **Alcance.** Estas mejoras se hicieron después de la devolución del MVP, pero
> **no forman parte de la entrega final**. Quedan como base para seguir
> mejorando el MVP en otra instancia. La entrega final se enfoca en otra mejora,
> que se define aparte.

Este documento registra qué se cambió, cómo se verifica y qué quedó pendiente.
Está pensado para que cualquiera del equipo (o una IA que lea el repo) pueda
continuar sin reconstruir el contexto.

- **Fecha de esta revisión:** 2026-12-04
- **Estado:** integrado en `main`
- **Métrica principal del MVP:** F1 macro de detección de secciones = **0.9532**
- **Métrica secundaria:** F1 del NER = **0.4679** (no es la métrica del producto)

---

## 1. Resumen de las 9 recomendaciones del MVP

Estas recomendaciones surgieron de la devolución del MVP. Se trabajaron como
mejoras internas; no son el alcance de la entrega final.

| # | Recomendación del profesor | Estado | Dónde está |
|---|---|---|---|
| 1 | Separar calibración/test y usar un calificador externo | **Hecho con plan B**: split 30/20 y test congelado; falta calificador externo | `scripts/split_pairs.py`, `scripts/fit_calibration.py`, `scripts/eval_match.py`, este doc |
| 2 | Las skills deben tener evidencia en la experiencia | **Hecho** | `src/core/diagnostico.py` (`_evidencia_habilidades`), tests |
| 3 | Revisar el scoring: bono/seniority, cap y techo de similitud | **Hecho** | `src/core/diagnostico.py`, `src/models/calibration.py` |
| 4 | Tests de las reglas, no solo de las funciones | **Hecho** | `tests/test_reglas_scoring.py`, `tests/test_calibration.py` |
| 5 | Reproducibilidad: modelo, léxico y datos | **Hecho**: release + snapshot + bootstrap + CI; los datos reales siguen fuera de Git | `scripts/download_model.py`, `scripts/bootstrap.py`, `src/data_loader/lexicon_skills.json`, `.github/workflows/ci.yml` |
| 6 | CI en Ubuntu y Windows | **Hecho** | `.github/workflows/ci.yml` |
| 7 | Medir la dependencia del NER | **Hecho**: ablación de secciones y score | `scripts/ablation_sections.py`, `docs/informe/ablacion-ner.md` |
| 8 | Datos sintéticos / pares buenos | **Hecho**: set sintético versionado + generador + smoke test | `data/benchmarks_sample/`, `scripts/make_synthetic_benchmark.py` |
| 9 | Higiene: rutas, Windows, changelog, commits | **Hecho** | `README.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `.env.example` |

---

## 2. Qué cambió en el scoring (punto 3)

### 2.1. Fórmula anterior

```text
match = min(100, similitud * ajuste_seniority + bono_skills)
match = min(match, cap)
```

Problemas:

- El bono se sumaba **después** del ajuste por seniority: un CV con déficit de
  años podía recuperar puntos con skills.
- El `min(100)` tapaba el bono antes de aplicar el cap.
- La similitud usaba un techo fijo (`0.16`): cualquier coseno mayor o igual a
  0.16 daba 100 y dejaba de ordenar.

### 2.2. Fórmula nueva

```text
base      = similitud_calibrada
con_bono  = min(100, base + bono_skills)
ajustado  = con_bono * ajuste_seniority
match     = min(ajustado, cap)   # si hay cap
```

Orden: **bono → seniority → cap**. El cap es lo último y manda sobre todo.

- `bono_skills`: 4+ skills compartidas con evidencia → 8 por skill, máximo 40.
- `cap`: cobertura de obligatorios <15% → 25; <30% → 55; <50% → 75; ≥50% → sin cap.
- `ajuste_seniority`: entre 0.5 y 1.0; nunca bonifica.

### 2.3. Calibración de la similitud

El techo fijo se reemplazó por anclas empíricas en
`src/models/calibration.py`:

| Ancla | Se calcula con | Puntaje |
|---|---|---:|
| `a1` | máximo coseno de los pares aleatorios (nota humana < 20) | 20 |
| `a2` | mediana de los pares buenos (nota humana ≥ 20) | 80 |
| `a3` | máximo observado, con piso en 0.16 | 95 |

Entre anclas se interpola linealmente. Por encima de `a3` hay una asíntota suave
que nunca llega exactamente a 100. La curva es monótona: **no cambia el orden**
(Spearman), solo la escala.

Archivo versionado: `src/models/calibracion.json` (incluye split, cantidad de
pares, fuente y fecha). Si el archivo no existe, el sistema usa el techo lineal
histórico como fallback y los tests no se rompen.

> **Estado de los datos:** las anclas actuales se calcularon **solo con el
> split de calibración** (30 pares: 24 aleatorios y 6 buenos). El test quedó
> reservado (20 pares) y se midió una sola vez. Sigue faltando el calificador
> externo: el `calificador` de los pares actuales es `equipo`. El JSON
> versionado lo deja explícito con `split="calibracion"`.

---

## 3. Evidencia de skills (punto 2)

Antes, cualquier skill detectada en el CV contaba para cobertura, cap y bono.
Ahora se separa por sección:

| Dónde aparece | ¿Cuenta para cobertura/bono? |
|---|---|
| Experiencia | **Sí** (evidencia fuerte) |
| Resumen / proyectos (`otros`) | **Sí** (evidencia fuerte) |
| Educación | **No** para cobertura/bono (sí se muestra) |
| Solo en la lista de Habilidades | **No** |
| Sin sección de Experiencia detectada | Fallback: se usa todo el texto y se marca `confianza: "baja"` |

Salida nueva en el JSON:

```json
"evidencia_skills": {
  "en_experiencia": ["python", "sql"],
  "en_resumen": [],
  "en_educacion": ["sql"],
  "solo_en_lista": ["docker"],
  "confianza": "alta"
},
"alertas": ["POSIBLE_KEYWORD_STUFFING"]
```

La alerta `POSIBLE_KEYWORD_STUFFING` se activa cuando al menos la mitad de las
skills de la oferta aparecen solo en la lista (o cuando hay 8+ así y ninguna en
experiencia). Es informativa: el castigo real es el cap.

### 3.1. Caso de prueba: la contadora

Un CV de contadora que copia en `Skills` las 10 skills de una oferta de Data
Engineer:

- cobertura de obligatorios: **0%** → cap **25**;
- bono: **0**;
- match final: **25.0** (antes podía llegar a 100);
- alerta: `POSIBLE_KEYWORD_STUFFING`;
- ATS: sigue midiendo el documento, no la oferta.

El mismo CV con esas skills demostradas en la experiencia sube el match y pierde
la alerta. Está cubierto por tests.

---

## 4. Tests (punto 4)

### 4.1. Reglas cubiertas

`tests/test_reglas_scoring.py` (21 tests):

1. cap <15% → 25 aplicado al final;
2. cap <30% → 55;
3. cap <50% → 75;
4. cobertura ≥50% → sin cap;
5. bono 4+ → 8 por skill, máximo 40;
6. el bono se suma antes del ajuste por seniority;
7. seniority nunca bonifica;
8. seniority castiga déficit de años;
9. match y ATS siempre en [0, 100];
10. ATS no depende de la oferta (es independiente del match);
11. skills solo en lista no dan cobertura ni bono.

Además:

- `tests/test_calibration.py`: monotonía, rango, anclas, 0.226 ≠ 100, metadata.
- `tests/test_lexicon.py`: snapshot del léxico y paridad con las fuentes.
- Tests de propiedad con `hypothesis`: monotonía de `calibrar`, rango del bono,
  monotonía del cap, ajuste de seniority en [0.5, 1.0].

### 4.2. Cómo verificar que los tests “muerden”

- Si se elimina el `min(..., cap)` final, falla
  `test_cap_gradual_se_aplica_al_resultado_final`.
- Si se invierte el orden bono/seniority, falla
  `test_bono_se_suma_antes_del_ajuste_seniority`.
- Si se acepta una skill solo en lista, fallan
  `test_skills_solo_en_lista_no_cuentan_para_cobertura_ni_bono` y
  `test_contadora_que_copia_la_oferta_no_llega_a_match_alto`.

### 4.3. Estado actual

```text
98 passed
```

En un clon limpio (sin `data/`, con el modelo descargado del release): **98
passed en ~9 s**. Incluye los tests nuevos de split, bootstrap, set sintético, ablación y
validación externa.

---

## 5. Reproducibilidad y CI (puntos 5, 6 y 9)

### 5.1. Modelo NER

- Release: `v1.0.0-modelo`
- Asset: `ner_dataturks_sm-v1.zip` (~9.8 MB)
- SHA-256: `81d3a908bda8ab81c817cc7842ffe3b5067c803f56417213bbfd8f98999a819e`
- Instalación: `uv run python scripts/download_model.py`
- El script verifica el hash antes de descomprimir y es idempotente.

### 5.2. Léxico de habilidades

Las fuentes crudas (`data/raw/referencias`) no se versionan. Para que un clon
limpio y el CI tengan el mismo diccionario, se versionó un snapshot:

- `src/data_loader/lexicon_skills.json` (811 habilidades, ~12 KB).
- Si las fuentes existen, se construye desde ellas y un test verifica que el
  snapshot no haya quedado viejo.
- Para regenerarlo: `uv run python scripts/build_skill_lexicon.py`.

### 5.3. CI

`.github/workflows/ci.yml` corre en `ubuntu-latest` y `windows-latest`:

1. checkout;
2. `astral-sh/setup-uv` con caché;
3. `uv python install 3.12`;
4. `uv sync --extra dev --frozen`;
5. `uv run python scripts/download_model.py`;
6. `uv run pytest -q`.

Se dispara en cada push a `main`, en cada pull request y también a mano
(`workflow_dispatch`). La primera corrida verificada en ambos sistemas pasó
completa. No usa rutas absolutas ni `source .venv/bin/activate`.

### 5.4. Higiene

- Rutas `/home/...` eliminadas de la documentación.
- Comandos cross-platform con `uv run`.
- `CHANGELOG.md`, `CONTRIBUTING.md`, `.env.example`.
- `.hypothesis/` agregado a `.gitignore`.
- Los datos reales siguen fuera de Git.

### 5.5. Split calibración/test (punto 1)

`scripts/split_pairs.py` arma el CSV `data/benchmarks/pares_calificados.csv`
(fuera de Git) con las columnas del contrato:

```text
par_id, cv_id, oferta_id, oferta_titulo, cv_texto, oferta_texto,
puntaje_humano, calificador, split, tipo, fecha, comentario
```

Reglas implementadas:

- agrupa por `cv_id`: un CV no puede caer a la vez en calibración y test;
- estratifica por banda de nota y por si el CV tiene algún par bueno;
- semilla 42, resultado reproducible;
- no pisa un split existente salvo `--forzar` (protege el test congelado);
- exige al menos 10 pares en test.

Split actual:

| Split | Pares | CVs | Buenos | Aleatorios | Nota máx. |
|---|---:|---:|---:|---:|---:|
| Calibración | 30 | 18 | 6 | 24 | 47 |
| Test | 20 | 7 | 3 | 17 | 28 |

`eval_match.py --split test` ahora falla con código 2 si el CSV no trae split o
si el test tiene menos de 10 pares. También escribe reportes separados
(`models/match_report_calibracion.json` y `models/match_report_test.json`).

> **Limitación:** no hubo calificador externo. Los pares siguen calificados por
> el equipo y el rango está truncado (41/50 notas < 20). El test se reporta una
> sola vez y no se usa para elegir anclas.

### 5.6. Bootstrap de un comando (punto 5c)

`scripts/bootstrap.py` verifica Python 3.12 y `uv`, corre
`uv sync --extra dev --frozen`, descarga el modelo del release, comprueba el
snapshot del diccionario y ejecuta `pytest`.

```bash
uv run python scripts/bootstrap.py
uv run python scripts/bootstrap.py --check        # solo verifica
uv run python scripts/bootstrap.py --sin-tests
uv run python scripts/bootstrap.py --sin-modelo
```

Funciona igual en Linux, macOS y Windows. `.env.example` documenta que la API y
los tests no necesitan variables de entorno.

### 5.7. Set sintético versionado (punto 8)

`data/benchmarks_sample/` está versionado y es 100 % sintético:

| Archivo | Contenido |
|---|---|
| `cvs/` | 12 CVs en texto, con secciones y casos límite |
| `ofertas/` | 12 ofertas sintéticas |
| `pares_calificados.csv` | 36 pares (12 buenos, 12 medios y 12 malos; en `tipo`, los 24 no buenos se agrupan como `aleatorio`) con split 18/18 |
| `README.md` | Procedencia, comandos y limitaciones |

El generador es `scripts/make_synthetic_benchmark.py` (semilla 42, sin
dependencias nuevas). Incluye a propósito un CV con skills solo en la lista
(`qa_stuffed`), uno con skills demostradas en experiencia y uno sin sección de
Habilidades (`nurse`). No contiene PII: nombres, empresas, teléfonos y correos
`@example.com` son ficticios.

`tests/test_synthetic_benchmark.py` verifica el contrato del CSV, la ausencia de
solapamiento de CVs y corre un smoke test de `eval_match.py` sobre el set.

> El set sintético **no reemplaza al benchmark real** ni se usa para reportar el
> número final: sirve para reproducibilidad y CI.

### 5.8. Ablación del NER (punto 7)

`scripts/ablation_sections.py` mide cinco variantes de detección de secciones y
el cambio de ATS/match al apagar el NER. La tabla completa está en
[`ablacion-ner.md`](ablacion-ner.md).

Resumen sobre el test de DataTurks (34 CVs):

| Variante | F1 macro |
|---|---:|
| NER + encabezados + diccionario + reglas | 0.9527 |
| Sin NER | 0.8238 |
| Solo NER | 0.7108 |
| Sin encabezados | 0.9263 |
| Sin reglas | 0.9561 |

Sobre el test real de pares (20 pares): el ATS medio baja **8.12 puntos** al
apagar el NER (98.75 → 90.62), mientras que el match **no cambia** (15.66 →
15.66). La conclusión es la esperada: el NER aporta a secciones/ATS; el match se
sostiene con TF-IDF + diccionario + reglas.

---

## 6. Métricas después de los cambios

Medición con split real local (30 calibración / 20 test), sin calificador
externo. El test se congeló después de esta corrida.

**Calibración (30 pares, 18 CVs):**

| Métrica | Valor |
|---|---:|
| Spearman del match | **0.9720** [IC 95%: 0.924–0.984] |
| Pearson del match | **0.8029** |
| MAE del match | **3.90** |
| RMSE del match | **10.25** |
| Sesgo | **+3.08** |
| Falsos positivos > 30 | **0** |

**Test reservado (20 pares, 7 CVs):**

| Métrica | Valor |
|---|---:|
| Spearman del match | **0.9052** [IC 95%: 0.679–0.956] |
| Pearson del match | **0.8032** |
| MAE del match | **3.92** |
| RMSE del match | **8.03** |
| Sesgo | **+3.21** |
| Pares de otra área (humano < 20) | máximo **18.5** |
| Falsos positivos > 30 | **0** |
| Pares buenos (sin nota) | mínimo **19.0** (sigue bajo el objetivo > 50) |

**Otras métricas:**

| Métrica | Valor |
|---|---:|
| F1 macro de secciones | **0.9532** |
| F1 del NER | **0.4679** |

Reproducir:

```bash
uv run python scripts/split_pairs.py          # solo si se regenera el split
uv run python scripts/fit_calibration.py \
  --archivo data/benchmarks/pares_calificados.csv --split calibracion
uv run python scripts/eval_match.py \
  --archivo data/benchmarks/pares_calificados.csv --split calibracion
uv run python scripts/eval_match.py \
  --archivo data/benchmarks/pares_calificados.csv --split test
```

> El test no se vuelve a tocar después de reportar estos números. El Spearman de
> calibración es más alto porque es el conjunto con el que se ajustaron las
> anclas; el número honesto para reportar es el de test (**0.9052**), con el IC
> ancho por la muestra chica.

## 7. Pendientes si se retoma el plan

Nada de esta sección bloquea la entrega final: son tareas que quedaron abiertas
en el MVP y que se retomarían sólo si se decide continuar con estas mejoras.

### 7.1. Datos que faltarían

Un CSV (fuera de Git, por privacidad) con:

```csv
par_id,cv_id,oferta_id,oferta_titulo,cv_texto,oferta_texto,puntaje_humano,calificador,split,tipo,fecha,comentario
```

Reglas:

- `split` ∈ `calibracion` / `test`.
- `tipo` ∈ `aleatorio` / `bueno`.
- `calificador`: `equipo`, `externo_1`, etc.
- Mínimo para arrancar: 4 filas de calibración y 10 de test (`eval_match.py`
  rechaza un test con menos de 10 pares).
- Ideal: sumar ~20 pares buenos (mismo oficio, skills compartidas) con nota
  humana, preferentemente de un calificador externo.

Si le resulta más fácil, el handoff mínimo puede ser solo:

```csv
par_id,puntaje_humano,calificador,tipo
```

Y Máximo hace el merge con los textos y arma el `split`.

### 7.2. Qué hacer si llega el CSV

1. Guardarlo como `data/benchmarks/pares_calificados.csv` (no commitear).
2. Ajustar anclas **solo** con calibración:

   ```bash
   uv run python scripts/fit_calibration.py \
     --archivo data/benchmarks/pares_calificados.csv \
     --split calibracion
   ```

3. Medir una sola vez en test:

   ```bash
   uv run python scripts/eval_match.py \
     --archivo data/benchmarks/pares_calificados.csv \
     --split test
   ```

4. Actualizar `README.md`, `docs/index.html` y este documento con los números
   de esa evaluación.
5. No volver a tocar el test después de reportarlo.

### 7.3. Plan B ejecutado

Como no llegó el calificador externo ni 20 pares buenos nuevos, se aplicó el
plan B:

- los 50 pares actuales se partieron en **30 calibración / 20 test**;
- no hay CVs compartidos entre splits;
- el test se midió una sola vez y quedó congelado;
- se documenta que **no hubo calificador externo** y que el rango de notas sigue
  truncado (41/50 notas < 20);
- no se inventó ningún calificador.

### 7.4. Qué queda realmente pendiente

- **#1:** conseguir un calificador **estrictamente externo** y, si se quiere
  cumplir el objetivo original, sumar ~11 pares buenos más (hoy hay 9, no 20).
  Cuando lleguen, se regenera el split, se reajustan las anclas solo con
  calibración y se abre el test una única vez.
- **#7 y #8:** ya están implementados; no bloquean la entrega. La ablación del
  NER está en `docs/informe/ablacion-ner.md` y el set sintético en
  `data/benchmarks_sample/`.

### 7.5. Herramientas listas para la validación externa

Para no empezar de cero, quedaron dos scripts:

```bash
# Genera 20 pares buenos + 10 controles, anonimizados y con planilla ciega
uv run python scripts/prepare_external_validation.py

# Importa una o dos planillas completadas y promedia las notas.
# Si el calificador usó escala 1–10, agregar --escala-max 10.
uv run python scripts/import_external_ratings.py \
  --candidatos data/benchmarks/externo/candidatos.csv \
  --entrada data/benchmarks/externo/planilla_ciega_completada.csv \
  --escala-max 10
```

`prepare_external_validation.py` usa CVs de dev/test que no estén en el
benchmark actual, excluye ofertas ya usadas y escribe en
`data/benchmarks/externo/` (ignorado por Git):

- `candidatos.csv`: textos anonimizados + metadata.
- `revision.csv`: resumen sin textos para revisar los pares.
- `planilla_ciega.csv`: lo único que se comparte con el calificador externo.
- `README.md`: instrucciones y escala 0–100.

El resultado se evalúa como **validación complementaria separada**, sin
recalibrar ni tocar el test congelado. Si hay dos calificadores, el importador
reporta Spearman y diferencia absoluta media entre ellos. La guía paso a paso
está en [`README-validacion-externa.md`](README-validacion-externa.md).

#### Resultado de la corrida complementaria (2026-12-08)

Se completó la planilla ciega de 30 pares. La llenó un integrante del equipo con
opinión externa, así que se registra como **ciego interno + opinión externa**,
no como calificador externo independiente. Las notas estaban en escala 1–10 y se
normalizaron a 0–100 con `--escala-max 10`.

Composición: **9 pares buenos y 21 controles**, 30 CVs distintos, todos en
`split=test`. No se regeneró el split ni se recalibró nada.

| Métrica | Resultado |
|---|---:|
| Spearman | **0.4931** [IC 95%: 0.128–0.747] |
| Pearson | 0.4063 (p = 0.0259) |
| MAE / RMSE / sesgo | **19.58** / 25.23 / +3.90 |
| Pares / CVs | 30 / 30 |
| Falsos positivos > 30 | 2 |
| Máximo en otra área (humano < 20) | 45.3 |
| Match medio buenos vs controles | 49.68 vs 30.48 |
| AUC buenos vs controles | 0.754 (Mann-Whitney p = 0.015) |
| `Fase 4` | **PENDIENTE** (Spearman < 0.85 y máximo en otra área > 30) |

El resultado es más bajo que el test interno congelado (0.9052). Se reporta tal
cual: la validación complementaria no se usó para elegir parámetros ni para
recalibrar. El reporte local queda en `models/match_report_externo.json` y el CSV
en `data/benchmarks/externo/pares_externos.csv` (ambos fuera de Git).

---

## 8. Archivos tocados

| Archivo | Qué hace |
|---|---|
| `src/core/diagnostico.py` | Evidencia de skills, orden bono/seniority/cap, flags de ablación del NER |
| `src/models/calibration.py` | Anclas, interpolación monótona y carga del JSON |
| `src/models/calibracion.json` | Anclas calculadas solo con calibración |
| `src/evaluation/split.py` | Split estratificado por CV y banda de nota |
| `scripts/split_pairs.py` | Genera `pares_calificados.csv` con `split` y protege el test |
| `scripts/fit_calibration.py` | Calcula anclas con el split de calibración |
| `scripts/eval_match.py` | Evalúa por split; falla si el test tiene < 10 pares |
| `scripts/bootstrap.py` | Instalación verificada de un comando (Python, uv, modelo, tests) |
| `scripts/make_synthetic_benchmark.py` | Genera el set sintético versionado |
| `scripts/ablation_sections.py` | Ablación de secciones y del score con/sin NER |
| `scripts/prepare_external_validation.py` | Genera pares externos anonimizados y planilla ciega |
| `scripts/import_external_ratings.py` | Importa notas externas, promedia y mide acuerdo |
| `data/benchmarks_sample/` | 12 CVs, 12 ofertas y 36 pares sintéticos con split |
| `docs/informe/ablacion-ner.md` | Tablas de ablación y dependencias del NER |
| `src/api/schemas.py` | `evidencia_skills`, `alertas`, `calibracion` |
| `src/api/main.py` | Expone los campos nuevos en la respuesta |
| `src/data_loader/skills_lexicon.py` | Fallback al snapshot del léxico |
| `src/data_loader/lexicon_skills.json` | Snapshot versionado (811 skills) |
| `scripts/download_model.py` | Descarga y verifica el modelo del release |
| `scripts/build_skill_lexicon.py` | Regenera el snapshot del léxico |
| `tests/test_split.py` | Split sin solapamiento, determinista y estratificado |
| `tests/test_eval_match_split.py` | Filtro por split y mínimo de test |
| `tests/test_bootstrap.py` | Verificaciones del bootstrap |
| `tests/test_synthetic_benchmark.py` | Contrato y smoke test del set sintético |
| `tests/test_sections_ablation.py` | Flags de ablación sin NER |
| `.github/workflows/ci.yml` | CI Ubuntu + Windows |
| `README.md`, `docs/index.html` | Métricas y comandos actualizados |
| `CHANGELOG.md`, `CONTRIBUTING.md`, `.env.example` | Higiene y convenciones |

---

## 9. Cheat sheet para explicar estas mejoras

**“¿Esto es la entrega final?”**

> No. Son mejoras internas del MVP, hechas después de la devolución. La entrega
> final se enfoca en otra mejora. Este documento queda como base para retomar el
> MVP más adelante.

**“¿Por qué el match no es la similitud?”**

> Porque la similitud léxica se puede inflar copiando la oferta. El match exige
> que las skills estén respaldadas por la experiencia o los proyectos. Si no,
> la cobertura de obligatorios queda en 0 y se aplica el cap de 25. El ATS mide
> otra cosa: el CV como documento.

**“¿Por qué el bono va antes de seniority?”**

> Porque el déficit de años tiene que castigar también el bono. Antes un CV de
> 4 años contra una oferta “Senior 8+” podía llegar a 100 por el bono. Ahora el
> ajuste se aplica sobre el total y el cap se aplica último.

**“¿Qué cambió con el techo 0.16?”**

> Dejó de ser un corte duro. Ahora es un piso de escala: las anclas se calculan
> con los pares de calibración y por encima del máximo observado la curva sigue
> subiendo suavemente. Dos cosenos distintos ya no empatan en 100, y el orden
> (Spearman) se mantiene porque la curva es monótona.

**“¿El Spearman 0.95 no era optimista?”**

> Sí, porque se medía sobre los mismos 50 pares que se usaron para calibrar.
> Por eso separamos calibración/test: 30 pares para ajustar las anclas y 20
> reservados para medir una sola vez. En calibración da 0.972; en el test
> reservado, 0.905. Sigue faltando el calificador externo y la muestra es chica,
> así que el IC es ancho y se reporta como limitación.

**“¿Por qué no embeddings?”**

> Los probamos: TF-IDF ordena con Spearman ~0.95; embeddings multilingües
> dieron 0.28 y por fragmentos 0.50. No es una opinión, está medido con el
> mismo benchmark.
