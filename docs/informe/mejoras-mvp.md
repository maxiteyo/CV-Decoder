# Mejoras internas del MVP

> **Alcance.** Estas mejoras se hicieron después de la devolución del MVP, pero
> **no forman parte de la entrega final**. Quedan como base para seguir
> mejorando el MVP en otra instancia. La entrega final se enfoca en otra mejora,
> que se define aparte.

Este documento registra qué se cambió, cómo se verifica y qué quedó pendiente.
Está pensado para que cualquiera del equipo (o una IA que lea el repo) pueda
continuar sin reconstruir el contexto.

- **Fecha de esta revisión:** 2026-12-03
- **Estado:** integrado en `main`
- **Métrica principal del MVP:** F1 macro de detección de secciones = **0.9532**
- **Métrica secundaria:** F1 del NER = **0.4679** (no es la métrica del producto)

---

## 1. Resumen de las 9 recomendaciones del MVP

Estas recomendaciones surgieron de la devolución del MVP. Se trabajaron como
mejoras internas; no son el alcance de la entrega final.

| # | Recomendación del profesor | Estado | Dónde está |
|---|---|---|---|
| 1 | Separar calibración/test y usar un calificador externo | **Parcial**: el código soporta `split`; faltan los datos de Sofía | `scripts/fit_calibration.py`, `scripts/eval_match.py`, este doc |
| 2 | Las skills deben tener evidencia en la experiencia | **Hecho** | `src/core/diagnostico.py` (`_evidencia_habilidades`), tests |
| 3 | Revisar el scoring: bono/seniority, cap y techo de similitud | **Hecho** | `src/core/diagnostico.py`, `src/models/calibration.py` |
| 4 | Tests de las reglas, no solo de las funciones | **Hecho** | `tests/test_reglas_scoring.py`, `tests/test_calibration.py` |
| 5 | Reproducibilidad: modelo, léxico y datos | **Hecho en código**: release + snapshot + CI; los datos crudos siguen fuera de Git | `scripts/download_model.py`, `src/data_loader/lexicon_skills.json`, `.github/workflows/ci.yml` |
| 6 | CI en Ubuntu y Windows | **Hecho** | `.github/workflows/ci.yml` |
| 7 | Medir la dependencia del NER | **Pendiente** (Sofía): ablación con y sin NER | Plan en `PLAN-MEJORAS-MVP.md` |
| 8 | Datos sintéticos / pares buenos | **Pendiente** (Sofía): benchmark de pares buenos | Plan en `PLAN-MEJORAS-MVP.md` |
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

> **Estado de los datos:** las anclas actuales son **provisionales**. Se
> calcularon con los 50 pares disponibles, sin split externo. Si se retoma el
> plan y Sofía entrega el CSV con `split` y pares buenos, se vuelve a correr
> `scripts/fit_calibration.py` y se reserva el test.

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
67 passed
```

En un clon limpio (sin `data/`, con el modelo descargado del release): **67
passed en ~14 s**.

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

---

## 6. Métricas después de los cambios

Medición sobre los 50 pares disponibles (sin split externo todavía):

| Métrica | Valor |
|---|---:|
| Spearman del match | **0.9510** [IC 95%: 0.901–0.967] |
| Spearman de similitud | **0.9530** |
| Pearson del match | **0.8028** |
| MAE del match | **3.91** |
| RMSE del match | **9.43** |
| Sesgo | **+3.13** |
| Pares de otra área (humano < 20) | máximo **20.0** |
| Falsos positivos > 30 | **0** |
| F1 macro de secciones | **0.9532** |
| F1 del NER | **0.4679** |

Reproducir:

```bash
uv run python scripts/fit_calibration.py
uv run python scripts/eval_match.py --split all
```

> El Spearman se mantiene alto porque la calibración es monótona. Lo que cambia
> es la escala y el MAE, no el orden. El objetivo del punto 1 no era subir el
> número, sino medirlo de forma honesta en un split que no se haya usado para
> elegir parámetros.

---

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
- Mínimo para arrancar: 4 filas de calibración y 4 de test.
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

### 7.3. Plan B si no llegan los datos

- Partir los 50 pares actuales en 30 calibración / 20 test.
- Documentar que **no hubo calificador externo** y que el rango de notas sigue
  truncado (41/50 negativos).
- Reportar el Spearman en test y declararlo como limitación.
- No inventar un calificador externo.

### 7.4. Tareas que quedarían pendientes

- **#1:** conseguir el calificador externo y ampliar los pares buenos.
- **#7:** ablación del NER (con NER vs. solo reglas/diccionario). Hoy el NER
  aporta entidades, pero el producto también usa diccionario y encabezados.
- **#8:** benchmark sintético de CVs/ofertas para estresar el scoring.

Todo el detalle de esas tres tareas está en
`PLAN-MEJORAS-MVP.md` (ignorado por Git, es interno).

---

## 8. Archivos tocados

| Archivo | Qué hace |
|---|---|
| `src/core/diagnostico.py` | Evidencia de skills, orden bono/seniority/cap, alertas |
| `src/models/calibration.py` | Anclas, interpolación monótona y carga del JSON |
| `src/models/calibracion.json` | Anclas provisionales versionadas |
| `src/api/schemas.py` | `evidencia_skills`, `alertas`, `calibracion` |
| `src/api/main.py` | Expone los campos nuevos en la respuesta |
| `src/data_loader/skills_lexicon.py` | Fallback al snapshot del léxico |
| `src/data_loader/lexicon_skills.json` | Snapshot versionado (811 skills) |
| `scripts/fit_calibration.py` | Calcula anclas con el split de calibración |
| `scripts/eval_match.py` | Evalúa por split; reporta anclas usadas |
| `scripts/download_model.py` | Descarga y verifica el modelo del release |
| `scripts/build_skill_lexicon.py` | Regenera el snapshot del léxico |
| `tests/test_reglas_scoring.py` | 21 tests de reglas + propiedades |
| `tests/test_calibration.py` | 8 tests de anclas y monotonía |
| `tests/test_lexicon.py` | 3 tests del snapshot |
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
> Por eso agregamos `split` al evaluador y separamos el ajuste de anclas. Hoy
> los datos externos todavía no están; las métricas actuales son provisionales
> y el test reservado se reportaría una sola vez si se retoma el plan.

**“¿Por qué no embeddings?”**

> Los probamos: TF-IDF ordena con Spearman ~0.95; embeddings multilingües
> dieron 0.28 y por fragmentos 0.50. No es una opinión, está medido con el
> mismo benchmark.
