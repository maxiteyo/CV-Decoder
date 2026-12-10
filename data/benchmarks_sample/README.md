# Benchmark sintético mínimo

Este directorio permite repetir una evaluación desde un clon limpio sin usar
CVs reales ni datos personales.

- **100% sintético.** Los nombres, correos (`@example.com`), teléfonos y
  empresas son ficticios.
- **Generado por** `scripts/make_synthetic_benchmark.py` con semilla 42.
- **No reemplaza al benchmark real.** Sirve para reproducibilidad, smoke tests y
  CI; el número final del producto se mide sobre el test real.
- **Notas sintéticas.** La columna `puntaje_humano` es un consenso del generador
  (`calificador = sintetico`), no una calificación humana.
- **Split.** Los pares se separan por `cv_id`; ningún CV aparece a la vez en
  calibración y test.

## Archivos

| Archivo | Contenido |
|---|---|
| `cvs/` | 12 CVs sintéticos en texto, con secciones Contacto/Experiencia/Educación/Habilidades. |
| `ofertas/` | 12 ofertas sintéticas del mismo conjunto de perfiles. |
| `pares_calificados.csv` | 36 pares: 12 buenos, 12 medios y 12 malos, con `split`. En `tipo`, los 24 no buenos se agrupan como `aleatorio`. |

Casos incluidos a propósito:

- un CV con skills solo en la lista de Habilidades (`qa_stuffed`),
- un CV con skills demostradas en la experiencia,
- un CV sin sección de Habilidades (`nurse`), para ver un ATS más bajo.

## Reproducir

```bash
uv run python scripts/make_synthetic_benchmark.py
uv run python scripts/eval_match.py \
  --archivo data/benchmarks_sample/pares_calificados.csv \
  --split all
```

> Si `data/benchmarks/pares_buenos.csv` no existe, el evaluador omite esa
> sección. Para calibrar con el set sintético se puede usar el mismo CSV, pero el
> resultado no debe reportarse como métrica real.
