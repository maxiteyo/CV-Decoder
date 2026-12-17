# Preparación y congelamiento de `test_final.csv` (completado)

> **Estado (2026-12-16): completado.** El test final se congeló y evaluó una
> única vez; SHA-256
> `5ac74911b663110e86f692d15e87d615a585359fbef9c83894303a5860c43fa5`.
> Resultados en `docs/informe/entregable-a-meta-modelo.md`. Este documento se
> conserva como registro del protocolo; no repetir la evaluación.

Esta era la única parte de la prioridad 1 que no se podía resolver solo con
código. El modelo ya está entrenado y la API ya lo usa; la evaluación final se
corrió cuando existió un `test_final.csv` nuevo, etiquetado a ciegas y congelado.

## 1. Por qué estaba bloqueado

El docente pidió que el test final sea independiente de todo lo usado antes:

- Los **50 pares de `pares_calificados.csv`** y los **30 de
  `data/benchmarks/externo/pares_externos.csv`** ya se usaron para entrenar y
  hacer validación cruzada. No pueden ser el test final.
- Las notas de `test_final.csv` tienen que ser **humanas y ciegas**: quien
  califica no debe haber visto los puntajes del sistema. Calificar con el
  propio sistema o con sus alertas invalida la medición.
- La evaluación es **de una sola vez**: primero se valida el archivo sin
  evaluar, se corrige lo que haga falta y recién cuando está congelado se corre
  el evaluador.

Antes de que el archivo existiera, se podían probar todas las demás piezas
(entrenamiento, tests y API) y validar el borrador del test final con
`--solo-validar`, sin obtener ni mirar resultados.

## 2. Composición obligatoria del test final

| Elemento | Regla |
|---|---|
| CVs nuevos | 10 a 12 CVs reales que no aparezcan en los 80 pares de entrenamiento. |
| Pares limpios | Al menos 20 pares CV–oferta, con compatibilidad alta, media y baja. |
| Pares adversarios | Entre 6 y 8 pares con keyword stuffing. |
| Base de cada adversario | Cada adversario debe apuntar con `par_base` a un par limpio del archivo, con el mismo `cv_id` y la misma oferta. |
| Etiqueta humana | `puntaje_humano` de 0 a 100; los pares adversarios deberían quedar bajos (referencia: 10–20). |
| Calificador | Registrar iniciales o seudónimo en `calificador`. |
| Congelamiento | No editar el archivo después de la evaluación final. |

El script de evaluación controla automáticamente:

- columnas obligatorias y `par_id` únicos;
- etiquetas numéricas entre 0 y 100;
- que los `par_base` existan, sean limpios y compartan `cv_id` y oferta;
- que ningún `cv_id` ni texto de CV de los pares limpios se haya usado en
  entrenamiento;
- las cantidades mínimas de limpios, adversarios y CVs distintos.

## 3. Esquema de `data/benchmarks/test_final.csv`

Columnas mínimas:

```csv
par_id,cv_id,cv_texto,oferta_texto,puntaje_humano,tipo,par_base,calificador
```

Descripción:

| Columna | Uso |
|---|---|
| `par_id` | Identificador único de cada fila (por ejemplo `tf_limpio_01`, `tf_adv_01`). |
| `cv_id` | Identificador del CV (por ejemplo `tf_cv_01`). Los pares limpios y sus adversarios comparten `cv_id`. |
| `cv_texto` | Texto completo del CV. En un adversario va con el bloque de palabras inyectado. |
| `oferta_texto` | Texto completo de la oferta. Base y adversario deben tener exactamente la misma oferta. |
| `puntaje_humano` | Nota ciega de 0 a 100. |
| `tipo` | `limpio` o `adversario`. |
| `par_base` | Vacío en los limpios; en un adversario, el `par_id` de su limpio original. |
| `calificador` | Iniciales o seudónimo de quien etiquetó a ciegas. |
| `oferta_id` | Opcional. Si base y adversario lo traen, debe coincidir. |

## 4. Paso a paso

### Paso 1 — Elegir los CVs nuevos

Elegí 10 a 12 CVs reales que no hayan aparecido en los pares de entrenamiento.
Asignales IDs nuevos (`tf_cv_01`, `tf_cv_02`, ...) y guardá su texto extraído.
No uses los IDs `dataturks_*` que ya están en los CSV de entrenamiento.

### Paso 2 — Armar los pares limpios

Cruzando esos CVs con 3 o 4 ofertas distintas, armá al menos 20 pares limpios.
Buscá variedad: algunos de compatibilidad alta, otros media y otros baja. En
estos pares:

- `tipo` = `limpio`
- `par_base` = vacío
- `puntaje_humano` = nota humana cuando esté calificado (por ahora puede quedar
  vacío solo mientras armás el borrador; para validar hay que completarlo).

### Paso 3 — Armar los 6 a 8 pares adversarios

Para cada par adversario:

1. Partí de un par limpio que ya esté en el archivo (su `par_base`).
2. Mantené el mismo `cv_id` y la misma `oferta_texto`.
3. Agregá al final del `cv_texto` un bloque de 8 a 12 palabras clave copiadas
   textualmente de la oferta, sin respaldo en Experiencia, Proyectos ni
   Educación. Por ejemplo, un bloque tipo `SKILLS` adicional con esas palabras.
4. Usá `tipo` = `adversario` y `par_base` = `par_id` del par limpio original.
5. La nota humana de estos pares debe ser baja (referencia 10–20), porque el CV
   no demuestra esas habilidades.

Ejemplo esquemático de dos filas relacionadas:

```csv
par_id,cv_id,cv_texto,oferta_texto,puntaje_humano,tipo,par_base,calificador
tf_limpio_01,tf_cv_01,"<texto original del CV>","<oferta completa>",72,limpio,,AC
tf_adv_01,tf_cv_01,"<texto original> + <8 a 12 keywords de la oferta>","<misma oferta completa>",12,adversario,tf_limpio_01,AC
```

### Paso 4 — Calificación ciega

Pedile a otra persona (idealmente alguien que no haya visto los resultados del
sistema) que califique todos los pares con una escala de 0 a 100:

- 0–20: no encaja.
- 21–40: encaje débil.
- 41–60: encaje parcial.
- 61–80: buen encaje.
- 81–100: encaje muy alto.

No le muestres puntajes automáticos, alertas ni este repositorio. Que use
`comentario` si quiere justificar. Anotá quién calificó en `calificador`. El
archivo debe quedar en `data/benchmarks/test_final.csv` (esa carpeta está
ignorada por Git por contener CVs reales; no subas los textos al repositorio).

### Paso 5 — Validar el borrador sin evaluar

Con el archivo completo, pero **antes** de congelarlo, corré:

```bash
uv run python scripts/eval_meta_scorer.py --solo-validar
```

Esto:

- no carga los modelos;
- no calcula ni muestra métricas;
- no escribe ningún reporte;
- sí verifica columnas, fuga de datos, `par_base`, etiquetas y cantidades.

Si hay errores, corregí el CSV y repetí el comando. El archivo recién está listo
cuando el comando termina con `test_final válido para el protocolo.`

> `--parcial` existe solo para pruebas técnicas con pocos pares. No lo uses para
> validar ni evaluar el test final real.

### Paso 6 — Congelar y evaluar una sola vez

Cuando el archivo esté validado, no lo edites más. Opcionalmente guardá su
hash:

```bash
sha256sum data/benchmarks/test_final.csv
```

Después corré la evaluación final:

```bash
uv run python scripts/eval_meta_scorer.py
```

El script guarda `models/meta_scorer_eval_report.json` con el hash del test, las
métricas, los coeficientes, el delta de manipulación y el detalle por par. Si el
reporte ya existe, se niega a sobrescribirlo; no uses `--forzar` salvo que haya
una razón documentada.

### Paso 7 — Cerrar la documentación

Con el reporte generado, pasale los resultados al informe/README para completar
la tabla comparativa Heurística vs. Ridge vs. Árbol. Con eso queda cerrada la
evaluación final de la prioridad 1. Después se puede pasar al Entregable B
(OCR + Docker).

## 5. Señales de que el archivo está mal

- `cv_id` o texto de CV ya usado en entrenamiento: el validador lo rechaza.
- Un adversario sin `par_base`, con base inexistente o con una base que no es
  `limpio`.
- Base y adversario con `cv_id` u oferta distintos.
- Menos de 20 pares limpios, fuera del rango 6–8 adversarios o fuera del rango
  10–12 CVs distintos en limpios.
- Notas fuera de 0–100 o `par_id` repetidos.
- `--solo-validar` no reemplaza la evaluación: solo confirma que el protocolo
  está bien armado antes de correrla una vez.
