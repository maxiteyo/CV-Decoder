# Pasos para la validación externa ciega

Esta guía explica qué hacer con los 30 pares que ya están preparados en
`data/benchmarks/externo/`. Inicialmente se generan 20 pares “buenos” y 10
controles; después de tu revisión pueden quedar menos buenos y más controles. El
objetivo es que una persona externa califique los 30 pares a ciegas, sin ver los
puntajes del sistema.

> **Importante:** esto es una **validación externa separada**. No reemplaza el
> test congelado de `pares_calificados.csv` y no se usa para recalibrar anclas.

---

## 0. Qué ya está hecho

Desde la raíz del repositorio:

```bash
cd CV-Decoder
```

Ya existen estos archivos:

| Archivo | Qué es | ¿Se comparte? |
|---|---|---|
| `data/benchmarks/externo/revision.csv` | Resumen corto para revisar los pares | No |
| `data/benchmarks/externo/candidatos.csv` | Textos anonimizados + metadata | **No** |
| `data/benchmarks/externo/planilla_ciega.csv` | Planilla para el calificador externo | **Sí, solo esta** |
| `data/benchmarks/externo/README.md` | Instrucciones resumidas | No |
| `scripts/prepare_external_validation.py` | Genera los pares y la planilla | No |
| `scripts/import_external_ratings.py` | Importa las notas y promedia calificadores | No |

Los textos ya están anonimizados: no hay nombres, emails, teléfonos ni URLs. Los
`par_id` son opacos (`externo_01`, `externo_02`, …), así el calificador no sabe
cuáles son buenos y cuáles son controles.

Verificá que estén los archivos:

```bash
ls -lh data/benchmarks/externo
```

Si no existen, generallos otra vez:

```bash
uv run python scripts/prepare_external_validation.py
```

No uses `--forzar` si ya revisaste los pares: borraría la revisión y volvería a
mezclar todo.

---

## 1. Revisá los pares “buenos”

### Qué abrir

Abrí este archivo con LibreOffice, Excel o Google Sheets:

```bash
libreoffice data/benchmarks/externo/revision.csv
```

Si no tenés LibreOffice:

```bash
xdg-open data/benchmarks/externo/revision.csv
```

También podés subirlo a Google Sheets: Archivo → Importar → Subir.

### Qué mirar

El archivo tiene estas columnas:

| Columna | Qué significa |
|---|---|
| `par_id` | Identificador opaco del par. No se cambia. |
| `tipo` | `bueno` o `aleatorio` (control). |
| `cv_id` | ID interno del CV. No se comparte con el externo. |
| `cv_designacion` | Puesto declarado en el CV. |
| `oferta_titulo` | Título de la oferta. |
| `skills_compartidas` | Skills detectadas en ambos textos. |
| `comentario` | Nota interna de construcción. |

Revisá especialmente las filas con `tipo=bueno`. Para que un par sea bueno
debería cumplir:

- mismo oficio o muy parecido;
- seniority razonable;
- al menos 3 skills compartidas;
- que el CV no sea solo una lista de palabras copiadas de la oferta.

Si un par “bueno” no te convence:

1. Cambiá `tipo` de `bueno` a `aleatorio` en `revision.csv`.
2. Hacé el mismo cambio en `candidatos.csv`.
3. No toques `planilla_ciega.csv`: el texto y el `par_id` siguen sirviendo.
4. Anotá el `par_id` si querés que después genere un reemplazo.

No borres filas de `planilla_ciega.csv` salvo que también las borres de
`candidatos.csv`; si no, el importador va a fallar por IDs faltantes.

### Revisión rápida de textos completos

Si querés ver el CV y la oferta completos de un par, abrí
`data/benchmarks/externo/candidatos.csv` y buscá el `par_id`. Está anonimizado,
pero no lo compartas con el calificador: tiene columnas internas como `tipo`.

---

## 2. Conseguí el calificador externo

Opciones, de mejor a peor:

1. Un profesor o ayudante de otra materia.
2. Un recruiter, analista de RRHH o alguien que lea CVs por trabajo.
3. Un estudiante de otra carrera o alguien ajeno al proyecto.
4. Alguien del grupo que **no haya visto** los resultados del sistema. En ese
   caso, documentalo como **“calificador ciego interno”**, no como externo.

Tiempo estimado: 45–60 minutos para 30 pares.

### Mensaje que podés enviar

> Hola, ¿me ayudás con una validación ciega para mi trabajo final? Son 30 pares
> de CV y oferta. Tenés que poner una nota de 0 a 100 según cuánto encaja cada CV
> con la oferta. Si te resulta más cómodo, podés usar una escala de 1 a 10 y
> después la normalizo. Te lleva 45–60 minutos. No uses herramientas ni mires el
> sistema antes de puntuar. Te paso una planilla anónima, sin datos personales.
> Lo importante es tu criterio, no que coincida con nada.

Si son dos calificadores, mandales la misma planilla por separado y pediles que
no comenten entre ellos hasta terminar.

---

## 3. Prepará la planilla en Google Sheets

### Qué abrir

Abrí solo este archivo:

```text
data/benchmarks/externo/planilla_ciega.csv
```

No abras ni compartas `candidatos.csv`.

### Cómo subirla

1. Entrá a Google Sheets y creá una hoja en blanco.
2. Archivo → Importar → Subir.
3. Elegí `data/benchmarks/externo/planilla_ciega.csv`.
4. En “Ubicación de importación”, elegí **Reemplazar hoja de cálculo**.
5. Cambiale el nombre a algo como `Validación externa CV-Decoder`.
6. Compartí el link con permiso de **edición**.

### Qué debe completar el calificador

La planilla tiene solo estas columnas:

```text
par_id | cv_texto | oferta_texto | puntaje_humano | comentario
```

Pedile que:

- complete `puntaje_humano` con un número entre 0 y 100;
- use `comentario` para justificar brevemente;
- no cambie `par_id`, `cv_texto` ni `oferta_texto`;
- no agregue columnas ni reordene filas.

Para evitar accidentes, podés proteger las primeras tres columnas:

1. Seleccioná las columnas A, B y C.
2. Datos → Proteger hojas y rangos.
3. Configurá “Mostrar un aviso” o “Restringir edición”.

Escala para el calificador:

| Nota | Interpretación |
|---:|---|
| 0–20 | No encaja. |
| 21–40 | Encaje débil. |
| 41–60 | Encaje parcial. |
| 61–80 | Buen encaje. |
| 81–100 | Encaje muy alto. |

---

## 4. Descargá la planilla completada

Cuando el calificador termine:

1. En Google Sheets: Archivo → Descargar → CSV.
2. Guardá el archivo en:
   ```text
   data/benchmarks/externo/planilla_ciega_completada.csv
   ```
3. Si hay dos calificadores, guardá dos archivos distintos:
   ```text
   data/benchmarks/externo/planilla_ciega_completada_1.csv
   data/benchmarks/externo/planilla_ciega_completada_2.csv
   ```

Antes de importar, verificá:

- que haya 30 filas de datos, sin contar el encabezado;
- que no haya `puntaje_humano` vacío;
- que todas las notas estén entre 0 y 100;
- que los `par_id` sigan siendo los mismos.

El importador también valida esto y te avisa si algo falta o está fuera de rango.
Si el calificador usó una escala 1–10, no hagas la conversión a mano: importá con
`--escala-max 10` y el script normaliza a 0–100.

---

## 5. Importá las notas

### Con un calificador

```bash
uv run python scripts/import_external_ratings.py \
  --candidatos data/benchmarks/externo/candidatos.csv \
  --entrada data/benchmarks/externo/planilla_ciega_completada.csv \
  --salida data/benchmarks/externo/pares_externos.csv
```

Si la planilla está en escala 1–10, agregá `--escala-max 10`:

```bash
uv run python scripts/import_external_ratings.py \
  --candidatos data/benchmarks/externo/candidatos.csv \
  --entrada data/benchmarks/externo/planilla_ciega_completada.csv \
  --escala-max 10 \
  --salida data/benchmarks/externo/pares_externos.csv
```

Si quien completó la planilla fue alguien del equipo (aunque haya consultado a
una persona externa), agregá también:

```bash
--calificador 'ciego_interno+opinion_externa'
```

No lo etiquetes como `externo_1` si no fue una calificación externa
independiente.

### Con dos calificadores

```bash
uv run python scripts/import_external_ratings.py \
  --candidatos data/benchmarks/externo/candidatos.csv \
  --entrada data/benchmarks/externo/planilla_ciega_completada_1.csv \
  --entrada data/benchmarks/externo/planilla_ciega_completada_2.csv \
  --salida data/benchmarks/externo/pares_externos.csv
```

Con dos planillas, el script:

- promedia las notas de cada par;
- etiqueta el calificador como `externo_1+externo_2`;
- reporta Spearman y diferencia absoluta media entre calificadores.

El resultado se guarda en `data/benchmarks/externo/pares_externos.csv`.

---

## 6. Evaluá el sistema contra las notas externas

Ejecutá:

```bash
uv run python scripts/eval_match.py \
  --archivo data/benchmarks/externo/pares_externos.csv \
  --split test \
  --json models/match_report_externo.json
```

Qué mirar en la salida:

- `Spearman`: si el sistema ordena parecido a la persona externa.
- `Pearson`: correlación lineal.
- `MAE` y `RMSE`: error promedio.
- `Pares`: deberían ser 30.
- `Falsos positivos > 30`: controles que el sistema puntuó demasiado alto.
- `Fase 4: PENDIENTE`: puede aparecer porque el benchmark interno sigue sin
  llegar al mínimo de pares buenos. **No significa que el comando falló.**

El comando puede devolver código 1 cuando la Fase 4 queda pendiente. El reporte
se escribe igual. Para leerlo:

```bash
uv run python -m json.tool models/match_report_externo.json | less
```

También podés abrir directamente:

```text
models/match_report_externo.json
```

---

## 7. Cómo interpretar el resultado

Reportá este número como **validación complementaria**, separado del test
congelado:

| Conjunto | Pares | Spearman | MAE | Qué mide |
|---|---:|---:|---:|---|
| Test interno congelado | 20 | 0.9052 | 3.92 | Rendimiento del MVP |
| Validación complementaria (ciego interno + opinión externa) | 30 | 0.4931 | 19.58 | Acuerdo con una calificación asistida, no externa independiente |

No mezcles ambos números en un solo Spearman. Tampoco uses estas notas para
recalibrar anclas, cambiar caps o elegir parámetros. La validación complementaria
se mira después de congelar el sistema y no reemplaza a un calificador externo
independiente.

Si el Spearman externo es más bajo que el interno, no es un fracaso: es
información honesta sobre cuánto generaliza el sistema a otro calificador. Lo
importante es reportar muestra, IC y limitaciones.

---

## 8. Actualizá la documentación

Cuando tengas los números, actualizá:

- `README.md`, sección **Resultados**.
- `docs/informe/mejoras-mvp.md`, sección **Métricas** o **Pendientes**.
- `docs/informe/guia-de-uso.md`, si agregás comandos nuevos.
- `docs/index.html`, si el número va a la demo pública.

Texto sugerido:

> Validación complementaria: 30 pares (9 buenos y 21 controles) calificados a
> ciegas por un integrante del equipo con opinión externa. Spearman = 0.4931,
> MAE = 19.58. No se usó para recalibrar; se reporta como validación separada del
> test congelado y no reemplaza a un calificador externo independiente.

Si no conseguiste calificador externo, escribí:

> Validación ciega interna: 30 pares calificados por una persona del grupo que no
> participó del scoring y no vio los resultados del sistema.

No lo llames “externo” si fue interno.

---

## 9. Checklist final

- [ ] Revisé `revision.csv` y los pares buenos son razonables.
- [ ] Conseguí un calificador externo o ciego interno.
- [ ] Subí **solo** `planilla_ciega.csv` a Google Sheets.
- [ ] El calificador completó las 30 notas entre 0 y 100 (o 1–10, normalizadas con `--escala-max 10`).
- [ ] Descargué el CSV como `planilla_ciega_completada.csv`.
- [ ] Corrí `scripts/import_external_ratings.py` sin errores.
- [ ] Corrí `scripts/eval_match.py` y se generó `models/match_report_externo.json`.
- [ ] Anoté Spearman, MAE, pares y limitaciones.
- [ ] Registré si fue un calificador externo independiente o ciego interno con opinión externa.
- [ ] Actualicé README y `docs/informe/mejoras-mvp.md`.
- [ ] No toqué el split congelado ni recalculé anclas con estas notas.

---

## 10. Problemas frecuentes

### “No existe data/benchmarks/externo/planilla_ciega.csv”

Corré desde la raíz del repo:

```bash
uv run python scripts/prepare_external_validation.py
```

### “Ya existe ... no lo piso sin --forzar”

Es intencional. Si ya revisaste los pares, no lo regeneres. Si querés empezar de
cero, usá `--forzar`, sabiendo que se pierde la revisión.

### “Faltan pares en la planilla”

La planilla debe tener los 30 `par_id`. No borres filas ni cambies IDs.

### “puntaje_humano inválido”

Usá un número entre 0 y 100. El script acepta coma o punto decimal.

### “El test tiene menos de 10 pares”

No debería pasar con 30 pares. Si pasa, revisá que el archivo importado tenga la
columna `split` con valor `test`. El importador la copia desde `candidatos.csv`.

### El comando de evaluación devuelve 1

Puede ser por “Fase 4: PENDIENTE”. Revisá igual el reporte JSON. El código 1 no
siempre significa que no se pudo evaluar.

---

## 11. Privacidad

- `data/benchmarks/` está ignorado por Git: no se sube al repositorio.
- No compartas `candidatos.csv` con el calificador: alcanza con
  `planilla_ciega.csv`.
- No agregues nombres, emails ni teléfonos a la planilla.
- No subas la planilla completada a GitHub ni a issues.
- Si necesitás mostrar un caso, usá el `par_id`, nunca el texto completo con
  datos personales.

---

## 12. Comandos rápidos

```bash
# 1. Ver archivos generados
ls -lh data/benchmarks/externo

# 2. Revisar candidatos
libreoffice data/benchmarks/externo/revision.csv

# 3. Importar una planilla completada
uv run python scripts/import_external_ratings.py \
  --candidatos data/benchmarks/externo/candidatos.csv \
  --entrada data/benchmarks/externo/planilla_ciega_completada.csv \
  --salida data/benchmarks/externo/pares_externos.csv

# 4. Evaluar
uv run python scripts/eval_match.py \
  --archivo data/benchmarks/externo/pares_externos.csv \
  --split test \
  --json models/match_report_externo.json

# 5. Leer el reporte
uv run python -m json.tool models/match_report_externo.json | less
```

---

## 13. Qué archivo pasarle a tu compañero

El handoff para la parte de scoring/evaluación es:

```text
data/benchmarks/pares_calificados.csv
```

Ese es el CSV del contrato de datos: 50 pares con `split`, `tipo`,
`puntaje_humano`, `calificador` y los textos. **No lo subas a Git**: contiene
textos de CVs reales. Pasalo por un canal privado.

Si va a correr la verificación de pares buenos, pasale también:

```text
data/benchmarks/pares_buenos.csv
```

Si solo necesita programar o probar sin datos reales, el archivo seguro y
versionado es:

```text
data/benchmarks_sample/pares_calificados.csv
```

La planilla ciega completada (`planilla_ciega_completada.csv`) **no se le pasa al
compañero** salvo que tenga que auditar la validación. Para revisar el resultado,
alcanza con `data/benchmarks/externo/pares_externos.csv` y
`models/match_report_externo.json`. La planilla cruda queda como fuente local.
