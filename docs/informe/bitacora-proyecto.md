# Bitácora del proyecto CV-Decoder

**Qué es este documento.** El recorrido completo del trabajo: qué hicimos, en qué
orden, qué problemas aparecieron, qué decidimos y por qué, con los números finales.
Sirve para tres cosas: que la otra persona del equipo entienda el estado sin leer
todo el código, que podamos estudiar para la exposición, y que quede registro de
las decisiones (no solo del resultado).

Última actualización: 2026-10-25 · Semilla de todo el proyecto: **42**.

> **Nota sobre las mejoras internas.** Los números de este documento son los del
> cierre de la etapa B y quedan como registro histórico. Después se cambiaron el
> orden del bono/seniority, la evidencia de skills y la calibración de la
> similitud. Esos cambios son mejoras internas del MVP, **no la entrega final**;
> los valores vigentes están en [`mejoras-mvp.md`](mejoras-mvp.md).

---

## 1. El problema en una página

Cuando alguien se postula a un trabajo, antes que una persona lo lee un programa
llamado **ATS** (*Applicant Tracking System*). Ese programa abre el PDF, intenta
sacar el texto y lo filtra por palabras clave. Si el PDF es una imagen escaneada,
o si el texto sale desordenado, el CV se descarta aunque la persona sea idónea.

**CV-Decoder** recibe un CV en PDF y el texto de una oferta, y devuelve un JSON
con un diagnóstico en 4 dimensiones:

| # | Dimensión | Pregunta que responde | Aporta a |
|---|---|---|---|
| 1 | Parseabilidad | ¿Se puede leer el texto del PDF? | ATS (50%) |
| 2 | Secciones | ¿Tiene Contacto, Experiencia, Educación y Habilidades? | ATS (50%) |
| 3 | Brecha de habilidades | ¿Qué pide la oferta y no está en el CV? | Match (cap) |
| 4 | Similitud | ¿Qué tan parecido es el CV a la oferta? | Match (calibrado) |

El resultado expone **`puntaje_ats`** (calidad del CV como documento) y
**`puntaje_match`** (compatibilidad con la oferta), ambos de 0 a 100.
`puntaje_global` se conserva como alias de `puntaje_match`. No es una
probabilidad ni una nota de "apto/no apto": es un diagnóstico relativo.

**Alcance del MVP (lo que sí y lo que no):**

- Sí: API `POST /api/v1/analyze-cv` con FastAPI, motor de NLP, JSON de salida.
- No: frontend, login, base de datos, reescritura del PDF, scraping en vivo, OCR.

---

## 2. Línea de tiempo del proyecto

### Hito 0 — Definición (Project Charter)

- Se eligió el problema y se describió el agente con el modelo **PEAS**
  (Performance, Environment, Actuators, Sensors).
- Se fijaron las métricas de éxito antes de programar: F1 de secciones ≥ 0,80,
  Spearman ≥ 0,75, menos de 3 segundos por PDF y parseabilidad ≥ 90%.
- Se decidió usar **NLP + Machine Learning**, en CPU, sin entrenar transformers
  (no hay hardware para eso en el contexto de la materia).
- Se definió la modalidad **grupal (MVP funcional)** y el techo académico
  "promoción con coloquio".

**Decisión importante:** la métrica oficial no es "F1 de todas las etiquetas"
sino **F1 de detección de secciones**. Motivo: es lo que el producto realmente
usa y es medible con los datos disponibles.

### Etapa A — Datos y modelo de entidades (commits `9887dfa` → `0b3d9d3`)

**Qué se hizo**

1. Se aplanaron y limpiaron los datasets (JSON jerárquico → tablas con `pandas`).
2. Se tradujeron las 10 etiquetas de DataTurks al esquema propio
   (`PERSONA`, `CORREO`, `UBICACION`, `EMPRESA`, `PUESTO`, `TITULO`,
   `INSTITUCION`, `ANIO_EGRESO`, `ANIOS_EXPERIENCIA`, `HABILIDAD`).
3. Se separó DataTurks (220 CVs) en **153 / 32 / 34** (entrenamiento,
   validación, prueba) con semilla 42, sin filtración.
4. Se entrenó un modelo de NER sobre `en_core_web_sm` de spaCy.
5. Se construyó un **diccionario curado de habilidades** (gazetteer) y un
   detector de secciones que combina modelo + reglas + diccionario.

**Problemas encontrados y qué hicimos**

| Problema | Evidencia | Solución |
|---|---|---|
| Las habilidades están anotadas como **bloques**, no una por una | F1 de HABILIDAD = 0,205 (mide mal la realidad) | Usar diccionario curado para habilidades |
| Pocos datos para 10 etiquetas finas | F1 micro del NER = **0,47** | Aceptar 0,4–0,6 como métrica secundaria realista |
| El dataset de refuerzo (5.029 CVs) es muy ruidoso | Entrenar con refuerzo tardaba > 40 min en CPU | Se limpió a 4.788 CVs / 37.807 marcas, pero el modelo final se entrenó solo con DataTurks (~10 min) |
| `ANIOS_EXPERIENCIA` casi no aparece | F1 = 0,000 | Se reemplaza por reglas/diccionario; el NER no se usa para eso |

**Resultado de la Etapa A (actualizado al cerrar la Etapa B)**

| Métrica | Valor |
|---|---|
| F1 macro detección de secciones | **0,9532** |
| F1 micro detección de secciones | **0,9538** |
| Exactitud por sección | 0,9118 |
| Habilidades en 34 CVs de prueba | 830 (24,4 por CV, 149 distintas) |
| Diccionario | 790 términos |

Detalle por etiqueta del NER (F1): PERSONA 0,853 · CORREO 0,737 · TITULO 0,549 ·
UBICACION 0,489 · PUESTO 0,436 · ANIO_EGRESO 0,429 · EMPRESA 0,392 ·
INSTITUCION 0,374 · HABILIDAD 0,205 · ANIOS_EXPERIENCIA 0,000.

### Etapa B, parte 1 — Leer PDFs (commit `ac74f47`)

Se construyó `src/parsing/`:

- `pdf_reader.py`: abre el PDF y extrae el texto (primero con `pdfminer.six`,
  con `pdfplumber` como respaldo).
- `quality.py`: decide si el texto es usable (≥ 30 palabras y ≥ 50% de
  caracteres visibles alfanuméricos) y mide palabras pegadas.

**Prueba de control:** 20 CVs reales maquetados de 3 formas (una columna, dos
columnas, escaneado) → 60 PDFs. Resultado: **60/60 decisiones correctas**;
cobertura de palabras 1,000 en una columna, 0,999 en dos columnas y 0,000 en
escaneados.

Esto valida el lector, pero **no alcanza**: son PDFs generados por nosotros. Por
eso la Etapa B se cerró con PDFs reales.

### Etapa B, parte 2 — Motor de diagnóstico y similitud (commit `9ed6a5c`)

- `src/models/similarity.py`: dos familias de motores, TF-IDF y embeddings.
- `src/core/diagnostico.py`: combina las 4 dimensiones en un JSON.
- `scripts/demo_diagnostico.py`: demo por consola.
- `scripts/eval_similarity.py`: mide correlación contra notas humanas.

Se calificaron **50 pares (CV, oferta) a mano** de 1 a 100. Fue la parte más
lenta del proyecto: leer dos documentos y decidir cuánto se parecen.

**Primer resultado:** TF-IDF daba Spearman **0,803**. Cumplía el objetivo (≥ 0,75)
pero quedaba margen de mejora. Además la escala estaba rota: el coseno máximo era
0,072, así que el mejor par sacaba **7,2/100** y hundía el match.

### Etapa B, parte 3 — Cierre con PDFs reales

El equipo juntó **221 PDFs reales** de CVs (37 MB, profesiones variadas, casi
todos en inglés, algunos escaneados). Con eso se hizo:

1. **Etiquetado objetivo de los PDFs** (`scripts/build_pdf_labels.py`):
   página por página, cuántos caracteres, cuántas imágenes y cuántas palabras.
2. **Parseabilidad real** (`scripts/eval_parseability.py --reales`):
   210 archivos únicos → **100% de decisiones correctas**.
3. **Comparación de extractores**: `pdfminer.six` vs `pdfplumber` en 40 PDFs.
4. **Mejora de la similitud**: stopwords en inglés y español, acentos
   normalizados y calibración de la escala.
5. **Medición de calidad sobre CVs reales** (`scripts/eval_cv_reales.py`):
   secciones, habilidades, entidades y tiempos.
6. **Mejoras que aparecieron de rebote** (ver §4): secciones por encabezados,
   limpieza del diccionario y corrección de doble conteo.

### Etapa C — API REST (commit `2bcdb5c`)

Se cerró el MVP con la API que faltaba: hasta acá todo se probaba con scripts.

**Qué se hizo**

1. `src/api/main.py`: endpoint `POST /api/v1/analyze-cv` en
   `multipart/form-data` (PDF + texto de la oferta + motor opcional).
2. `src/api/schemas.py`: contrato Pydantic de salida y de error, con ejemplos
   visibles en Swagger.
3. Validaciones explícitas: extensión y firma `%PDF`, máximo 5 MB, oferta de 20
   a 20.000 caracteres. Un PDF escaneado se **rechaza** con 422 y explicación;
   no se le asigna un puntaje 0.
4. Errores con forma estable (`codigo`, `mensaje`, `sugerencia`) para todos los
   4xx/5xx, incluidas las validaciones automáticas de FastAPI.
5. `tests/test_api.py`: **16 pruebas** que generan PDFs legibles, escaneados y
   rotos al vuelo (no dependen de `data/`), incluida una que verifica que no
   queden archivos temporales.
6. `scripts/cliente_api.py`: cliente de consola sin dependencias extra.
7. Calentamiento al arrancar: el primer pedido pasó de **7,2 s a ~1,1 s**.

**Decisiones**

- El PDF se escribe en un temporal y se borra en un `finally`: la API no guarda
  nada, ni siquiera el nombre como ruta.
- El trabajo de CPU corre en un hilo aparte para no bloquear el bucle de la API.
- TF-IDF sigue siendo el motor por defecto; `embeddings` queda disponible para
  comparar, con la advertencia de que la primera consulta tarda ~35 s.
- Sin CORS, auth ni base de datos: están fuera del alcance declarado.

---

## 3. Los números finales (tabla para memorizar)

| Qué | Resultado | Objetivo | Estado |
|---|---|---|---|
| Secciones (F1 macro, 34 CVs de prueba) | **0,9532** | ≥ 0,80 | ✅ |
| Secciones (F1 micro) | **0,9538** | — | — |
| Similitud (Spearman, 50 pares sobre 25 CVs) | **0,9521** [IC 95%: 0,899–0,974] | ≥ 0,75 | ✅ |
| Parseabilidad PDFs reales (210 únicos) | **100%** (187/187 legibles, 23/23 escaneados) | ≥ 90% | ✅ |
| Parseabilidad PDFs sintéticos (60) | **100%** (60/60) | ≥ 90% | ✅ |
| Tiempo por PDF (lectura + NLP) | **0,5 s** en reposo · **1,8 s** con el equipo cargado | < 3 s | ✅ |
| Tiempo del motor con texto ya extraído | **0,05–0,20 s** | — | — |
| NER entidades (métrica secundaria) | F1 micro **0,47** | realista 0,4–0,6 | ✅ |
| CVs reales con las 4 secciones detectadas | **59,9%** (112/187) | — | informativo |
| Techo TF-IDF con 10 pares buenos (opcional) | **0,16** (máximo coseno 0,1174) | — | ✅ |
| API: pedido con TF-IDF (caliente) | **1,0–1,1 s** | < 3 s | ✅ |
| API: arranque (carga + calentamiento) | **8,3 s** (una sola vez) | — | informativo |
| API: primera consulta con embeddings | ~34,8 s (carga el modelo) | — | solo comparación |

**Composición del banco de PDFs reales**

| Categoría | Archivos |
|---|---|
| Legibles (capa de texto) | 195 |
| Escaneados (sin texto) | 26 |
| Duplicados exactos | 11 |
| **Únicos evaluados** | **210** (187 legibles + 23 escaneados) |

---

## 4. Decisiones importantes y por qué

### 4.1 La métrica oficial es F1 de secciones

Con 220 CVs y 10 etiquetas finas, un F1 de 0,80 en entidades no es alcanzable
(0,47 es lo realista). En cambio, saber si están las 4 secciones se mide bien,
es lo que el producto usa y supera el objetivo con margen. El F1 de entidades se
reporta como métrica secundaria, sin maquillarlo.

### 4.2 TF-IDF es el motor oficial, no los embeddings

Se midieron tres motores contra las 50 notas humanas:

| Motor | Spearman | Veredicto |
|---|---|---|
| TF-IDF con stopwords ES+EN | **0,9521** | Oficial |
| Embeddings (documento entero) | 0,2779 | Descartado |
| Embeddings por fragmentos | 0,5003 | Descartado |

El modelo multilingüe entiende sinónimos e idiomas, pero **ordena mal** estos
pares: un CV de recursos humanos contra una oferta de programador quedaba mejor
puntuado que pares realmente buenos. TF-IDF, que solo mira palabras, ordena mucho
mejor porque las ofertas y los CVs comparten términos concretos.

### 4.3 La escala 0–100 se calibra con un "techo"

Se define qué coseno equivale a 100 puntos (TF-IDF: 0,16; embeddings: 0,60). El
mapeo es lineal y monótono: **no cambia el orden** (el Spearman queda igual, salvo
el redondeo a 1 decimal), solo hace que la escala sea interpretable. Sin esto, el
mejor par real sacaba 7,2/100.

El techo original de 0,10 estaba 38% arriba del máximo de los 1.225 pares
aleatorios (0,0722). En el opcional se armaron **10 pares nuevos del mismo
oficio** (título equivalente + habilidades compartidas): el máximo subió a
**0,1174**, así que 0,10 saturaba. Se recalibró a **0,16** (36% de margen, el
mismo criterio): el máximo aleatorio queda en 45/100 y el mejor par bueno en
73/100. Los pares están en `data/benchmarks/pares_buenos.csv` para validación
humana.

### 4.4 Dos lectores de PDF, no uno

`pdfminer.six` respeta mejor los espacios (recuperó 1.119 palabras donde
`pdfplumber` devolvía 442) y es más rápido (158 ms vs 242 ms). Pero `pdfplumber`
expone páginas e imágenes, que hacen falta para detectar escaneos. Se usan los dos
con roles distintos; no agrega dependencias porque `pdfminer` ya venía con
`pdfplumber`.

### 4.5 Los escaneos son 26, no 8

El dato inicial del equipo decía 8. La medición página por página encontró **26**
archivos sin capa de texto (0 caracteres, con imágenes o sin páginas legibles).
Dos de ellos dicen literalmente "Scanned by CamScanner". No es una suposición: es
evidencia estructural. Los otros 18 estaban mezclados entre los "legibles".

### 4.6 Se excluyen los duplicados de la métrica

Hay 11 archivos repetidos (mismo archivo o mismo texto). Contarlos inflaría el
resultado y haría creer que hay más variedad de la que hay. Se identifican por
hash y se excluyen del cálculo (quedan listados en `labels.csv` con la columna
`duplicado_de`).

### 4.7 Las secciones usan tres señales, no una

Antes: solo entidades del NER. En CVs reales el modelo no siempre reconoce la
empresa o el puesto (se entrenó con 153 CVs de un dataset de la India), pero el
encabezado `WORK EXPERIENCE` está a la vista. Se agregó la señal de encabezados
(líneas cortas) y el F1 **subió** de 0,945 a 0,9532, con recall 1,000.
En CVs reales, los que tienen las 4 secciones pasaron de 31,6% a 59,9%.

### 4.8 El diccionario se limpia con evidencia

Al medir sobre CVs reales aparecieron falsos positivos: "qualification" en 96
CVs, "ms" en 80, "word" en 54. Se agregó una lista de exclusión documentada
(`RUIDO_CVS_REALES`) con términos del inglés general y abreviaturas ambiguas.
También se corrigió un doble conteo: si "communication" estaba dentro de
"communication skills", se contaba dos veces.

### 4.9 Qué queda afuera a propósito

- **OCR** para escaneos: se detectan, no se leen. Fuera del MVP.
- **Español real**: el lote es 100% inglés. TF-IDF no cruza idiomas.
- **4.000 PDFs adicionales**: sin etiquetas no mejoran métricas; sirven para
  medir la tasa real de escaneos y para análisis de errores futuros.
- **Reescribir el PDF**: el producto diagnostica, no corrige.

### 4.10 La API no guarda nada y rechaza lo que no puede leer

El PDF se procesa en un archivo temporal que se borra siempre, incluso si el
diagnóstico falla. No hay base de datos ni historial. Un escaneo no recibe un
puntaje 0: se rechaza con **422 `PDF_SIN_TEXTO`**, porque sin texto no hay nada
que diagnosticar y un 0 se confundiría con "CV malo". El mensaje dice qué pasó y
qué hacer (subir un PDF con capa de texto o pasar por OCR).

### 4.11 El contrato JSON es estable, aunque cambie el motor

La respuesta siempre tiene las mismas cuatro dimensiones y el mismo formato de
error. Cambiar TF-IDF por embeddings (o agregar un motor nuevo) no cambia el
contrato: solo cambia el número. Eso permite que un cliente programe contra la
API sin depender de los detalles internos.

### 4.12 La calibración del match se midió, no se eligió a ojo

La Fase 3 dejó un Spearman de 0,735 contra las 50 notas humanas: el orden de la
similitud por secciones era peor que el de texto completo (0,815 vs 0,952). La
Fase 4 mezcla 80% texto completo + 20% secciones, usa la brecha como compuerta
(cap gradual 25/55/75) y agrega un bono acotado cuando hay 4+ skills compartidas.
Resultado medido con `scripts/eval_match.py`:

| Métrica | Resultado |
|---|---:|
| Spearman del match | **0,9511** [IC 95%: 0,899–0,969] |
| MAE / RMSE | 4,10 / 4,90 |
| 10 pares buenos | **51,2–93,5** (mediana 72,4) |
| 50 pares calificados | 2,4–45,1 (mediana 15,3) |
| Falsos positivos (humano < 20, match > 30) | **0**; máximo 23,2 |

El `par_012` (nota humana 47) queda en 45,1: no es un falso positivo, es el
mejor par del banco. Los 10 pares buenos no tienen nota humana, así que el
criterio es que superen 50, no que igualen una calificación inexistente.

---

## 5. Errores y sorpresas (sirven para mostrar rigor en la defensa)

1. **8 vs 26 escaneos.** El dato inicial era impreciso. Se resolvió midiendo,
   no preguntando.
2. **Falsos duplicados.** Los escaneos comparten el texto "Scanned by CamScanner"
   y el primer detector los marcaba como duplicados entre sí. Se corrigió: el
   hash de texto solo se aplica a CVs con texto real.
3. **El ratio alfanumérico castigaba PDFs a dos columnas.** `pdfminer` devuelve
   muchos espacios de relleno; medir sobre todos los caracteres hacía parecer
   "roto" un CV legible. Se mide sobre caracteres no-espacios.
4. **Bug en embeddings por fragmentos.** Se fragmentaba el texto ya limpiado, y
   la limpieza borraba los saltos de línea: todo quedaba en un solo bloque (daba
   idéntico al documento entero). Se corrigió y el resultado real fue 0,50.
5. **El diccionario contaba "qualification" como habilidad.** Se detectó recién
   al mirar los términos más frecuentes en CVs reales. Sin esa medición, el
   keyword gap habría sido ruido.
6. **"Excel" como verbo.** "To excel in..." se cuenta como la herramienta Excel.
   Limitación conocida: el detector no distingue mayúsculas/contexto.
7. **La primera consulta de la API tardaba 7,2 s.** El import de scikit-learn y
   la compilación de spaCy se pagaban en el primer pedido. Se movieron al
   arranque (`lifespan`): la primera consulta real bajó a ~1,1 s.
8. **Un PDF escaneado no es un PDF con puntaje bajo.** Al principio se pensó en
   devolver el diagnóstico con parseabilidad 0; se descartó porque confunde
   "no se pudo leer" con "CV malo". Ahora se rechaza con 422 y una sugerencia.

---

## 6. Preguntas probables del jurado (y respuesta corta)

- **¿Por qué no usaron un transformer para la similitud?**
  Lo probamos: embeddings multilingües dieron Spearman 0,28 y por fragmentos
  0,50, contra 0,95 de TF-IDF. Además el enunciado pedía CPU y sin fine-tuning.
- **¿El 100% de parseabilidad no es sospechoso?**
  La decisión binaria es fácil: un escaneo da 0 palabras. Por eso medimos también
  calidad parcial: 7,5% de CVs con páginas vacías y 3,2% con palabras pegadas.
- **¿Cómo saben que no hay sobreajuste?**
  Split fijo 153/32/34 con semilla 42, sin filtración entre entrenamiento y
  prueba, y las métricas de similitud se midieron en pares que no se usaron para
  construir nada.
- **¿Qué significa el puntaje global?**
  Es un alias de `puntaje_match`, la compatibilidad CV–oferta. El ATS se informa
  aparte. Ninguno es una probabilidad; sirven para comparar y priorizar mejoras.
- **¿Qué pasa con un CV en español?**
  El NER es inglés y TF-IDF no cruza idiomas. Los embeddings sí, pero ordenan
  mal. Es una limitación declarada; el lote real es inglés.
- **¿Qué pasa con un CV escaneado?**
  Se detecta y se rechaza con un mensaje claro. Sin OCR no hay texto que
  diagnosticar, y el OCR está fuera del alcance.
- **¿Por qué el techo de calibración es 0,16?**
  Porque está 36% arriba del coseno máximo de 10 pares nuevos del mismo oficio
  (0,1174); el máximo de los 1.225 pares aleatorios era 0,0722 y el techo previo
  (0,10) saturaba el mejor par bueno. Es una decisión empírica, documentada y
  fácil de recalibrar con más datos.
- **¿Qué harían con más tiempo?**
  OCR, etiquetas de CVs reales para medir F1 real, ampliar el diccionario a
  oficios y validar el techo de la escala con pares "buenos".
- **¿La API guarda el CV que suben?**
  No. Se escribe en un archivo temporal, se procesa y se borra; no hay base de
  datos ni historial. El nombre original solo se devuelve como dato.
- **¿Qué pasa si el PDF es un escaneo?**
  Se detecta y se rechaza con 422 y un mensaje claro; no se le pone 0. Sin OCR no
  hay texto que diagnosticar, y el OCR está fuera del alcance.
- **¿Por qué la API usa TF-IDF y no embeddings?**
  Porque es el motor que mejor ordena (0,95 vs 0,28) y el único que cumple el
  límite de 3 s sin cargar un transformer. Embeddings queda disponible para
  comparar, asumiendo la primera carga (~35 s).
- **¿Cómo se prueba la API?**
  `uvicorn src.api.main:app`, abrir `http://127.0.0.1:8000/docs` y usar "Try it
  out"; o `uv run python scripts/cliente_api.py`; o `uv run pytest -q` (35 pruebas).

---

## 7. Glosario

- **ATS**: sistema automático que filtra CVs antes de que los lea una persona.
- **API REST**: interfaz por HTTP que recibe una petición y devuelve datos (acá,
  un JSON).
- **Endpoint**: cada ruta concreta de la API (ej. `/api/v1/analyze-cv`).
- **Swagger / OpenAPI**: página interactiva y contrato de la API que FastAPI
  genera sola desde el código (`/docs`).
- **`multipart/form-data`**: formato de pedido que manda archivos y campos de
  texto en el mismo cuerpo.
- **Uvicorn**: servidor que ejecuta la aplicación FastAPI.
- **Pydantic**: biblioteca que valida los datos de entrada/salida contra tipos.
- **422**: el pedido está bien formado pero el contenido no se puede procesar
  (PDF escaneado, oferta corta, campo inválido).
- **Threadpool**: hilos de trabajo para no bloquear el bucle principal mientras
  se hace una tarea pesada.
- **Archivo temporal**: archivo que se crea para procesar algo y se borra al
  terminar.
- **JSON**: formato de texto con pares clave–valor; es lo que devuelve el motor.
- **NLP**: procesamiento de lenguaje natural; enseñarle a un programa a trabajar
  con texto.
- **NER**: reconocimiento de entidades nombradas; marcar qué es cada cosa en el
  texto (nombre, empresa, título).
- **Parseabilidad**: si se puede extraer texto usable de un PDF.
- **Capa de texto**: el texto invisible seleccionable que el PDF guarda adentro.
- **PDF escaneado**: una foto del CV; no tiene capa de texto, requiere OCR.
- **OCR**: convertir una imagen en texto (fuera del alcance del MVP).
- **Gazetteer / diccionario**: buscar términos conocidos en el texto.
- **Stopwords**: palabras vacías ("and", "de", "para") que no aportan
  significado y se descartan.
- **TF-IDF**: mide qué palabras son importantes en un documento comparándolas con
  el resto del corpus.
- **Embeddings**: representar el significado del texto como vectores numéricos.
- **Coseno**: medida de parecido entre dos vectores (0 = nada, 1 = idéntico).
- **Spearman**: correlación de **orden** entre dos rankings (-1 a 1).
- **Pearson**: correlación de **magnitud** entre dos series (lineal).
- **F1**: media armónica de precisión y recall (0 a 1).
- **Precisión**: de lo que el sistema marcó, cuánto era correcto.
- **Recall**: de lo que realmente estaba, cuánto encontró.
- **F1 macro / micro**: macro promedia por etiqueta; micro mezcla todo en una
  cuenta (pesa más la etiqueta más frecuente).
- **Bootstrap**: remuestrear los datos muchas veces para estimar un rango de
  confianza (IC 95%).
- **Semilla (42)**: número que fija el azar para que los resultados se puedan
  repetir.
- **Calibración**: transformar una medida cruda (coseno) a una escala
  interpretable (0–100) sin cambiar el orden.
- **Baseline**: solución simple de referencia con la que se compara el modelo.
- **`RUIDO_CVS_REALES`**: lista negra de términos genéricos que parecían
  habilidades pero no lo son.

---

## 8. Mapa de archivos importantes

| Archivo | Para qué sirve |
|---|---|
| `src/parsing/pdf_reader.py` | Leer el PDF (texto + estructura), sin lanzar errores |
| `src/parsing/quality.py` | Decidir si el texto es usable y medir su calidad |
| `src/core/diagnostico.py` | Motor que combina las 4 dimensiones |
| `src/core/nlp_engine.py` | Cargar una sola vez el modelo y el diccionario |
| `src/api/main.py` | API FastAPI: endpoint, validaciones, errores y calentamiento |
| `src/api/schemas.py` | Contrato Pydantic de salida/error y ejemplos para Swagger |
| `src/models/similarity.py` | Motores de similitud + calibración 0–100 |
| `src/data_loader/skills_lexicon.py` | Diccionario curado y listas negras |
| `scripts/build_pdf_labels.py` | Generar `labels.csv` de los PDFs reales |
| `scripts/eval_parseability.py` | Medir parseabilidad (sintéticos y reales) |
| `scripts/eval_sections.py` | Medir F1 de detección de secciones |
| `scripts/eval_similarity.py` | Medir Spearman contra notas humanas |
| `scripts/build_ceiling_pairs.py` | Opcional: 10 pares buenos y validación del techo |
| `scripts/eval_cv_reales.py` | Medir extracción sobre CVs reales |
| `scripts/demo_diagnostico.py` | Probar un par o un PDF real de punta a punta |
| `scripts/cliente_api.py` | Probar la API por HTTP desde la consola |
| `tests/test_api.py` | 16 pruebas automáticas de la API |
| `tests/test_quality.py` | 4 pruebas de parseabilidad |
| `tests/test_diagnostico.py` | 2 pruebas del motor de diagnóstico |
| `docs/informe/guia-de-uso.md` | Instalación desde cero, prueba paso a paso y reproducción |
| `docs/informe/etapa-a-resultados.md` | Resultados de datos y modelo de entidades |
| `docs/informe/etapa-b-resultados.md` | Resultados de parseabilidad, secciones y similitud |
| `docs/informe/etapa-c-api.md` | API: endpoints, errores, pruebas y demo |

Los datos (`data/`) y los reportes (`models/*.json`) **no se versionan**: pesan
mucho y se regeneran con los scripts. El `.gitignore` los excluye a propósito.

---

## 9. Reproducibilidad

Todos los scripts usan la semilla 42. La guía completa, con la descarga de
datasets y las rutas exactas, está en
[`docs/informe/guia-de-uso.md`](guia-de-uso.md). Resumen:

```bash
python -m venv .venv && source .venv/bin/activate
pip install "torch==2.14.1+cpu" --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
uv run python -m spacy download en_core_web_sm

uv run python scripts/build_ner_dataset.py     # dataset de entidades
uv run python scripts/train_ner.py --sources dataturks --schema fine --output ner_dataturks_sm
uv run python scripts/build_test_pdfs.py       # 60 PDFs sintéticos
uv run python scripts/build_pdf_labels.py      # etiquetas de los PDFs reales
uv run python scripts/eval_parseability.py --reales
uv run python scripts/eval_sections.py
uv run python scripts/eval_similarity.py --motor tfidf
uv run python scripts/eval_similarity.py --matriz
uv run python scripts/eval_match.py             # calibración del match final
uv run python scripts/build_ceiling_pairs.py   # opcional: techo con 10 pares buenos
uv run python scripts/eval_cv_reales.py
```

El nombre `ner_dataturks_sm` es el que busca la API; el valor por defecto de
`--output` es `ner_cv` y no coincide. El esquema **fine** es obligatorio: el
default de `train_ner.py` es `coarse` y no coincide con el que usa el motor.

Para la API (el modelo ya tiene que estar entrenado):

```bash
uvicorn src.api.main:app --reload    # en una terminal; abrir /docs
uv run pytest -q                  # en otra; 35 pruebas
```

Los PDFs reales y la planilla de pares calificados son datos del equipo: no están
en el repositorio, pero `labels.csv` y los reportes quedan generados localmente
para auditoría.

---

## 10. Convención de commits

Cada commit debe decir **qué problema resuelve** y **cuánto tiempo insumió**. Es
parte del acuerdo de la materia y sirve para reconstruir el esfuerzo real:
`Etapa B: <problema resuelto> (~N h)`.

Commits del proyecto (los más importantes):

| Commit | Qué resolvió |
|---|---|
| `9887dfa` | Primer esqueleto del repositorio |
| `b1dec5b` | `.gitignore` y carpetas base |
| `0b3d9d3` | Etapa A: limpieza de datos y primer modelo de entidades |
| `2762117` | README: métrica de F1 a secciones y limpieza de artefactos |
| `ac74f47` | Etapa B: lectura de PDFs (parseabilidad) y similitud |
| `9ed6a5c` | Etapa B: motor de diagnóstico (4 dimensiones) y embeddings |
| `31f37a6` | Etapa B: parseabilidad medida sobre 221 PDFs reales |
| `9dd6aee` | Etapa B: similitud calibrada y motor de una sola pasada |
| `88039f5` | Etapa B: cierre de documentación (resultados, bitácora, README) |
| `2bcdb5c` | Etapa C: API REST, 16 pruebas y cliente de consola |

---

## 11. Estado actual y próximo paso

**Cerrado:** Etapa A (datos + NER + diccionario), Etapa B (parseabilidad real,
secciones, similitud, calibración, mediciones y documentación), Etapa C (API
FastAPI, pruebas y guía de uso) y scoring Fases 1–4 (ATS/match separados,
requisitos obligatorios/deseables, similitud por secciones, seniority y
calibración con Spearman 0,9511).

**Siguiente:** preparar la defensa (presentación, demo y repaso de los números).
La demo puede ser: levantar la API, mostrar `/docs`, diagnosticar un CV real
(25,0 de match y 87,5 de ATS), mostrar el rechazo de un escaneo (422) y correr
las 35 pruebas. Para la calibración, `scripts/eval_match.py` muestra Spearman
0,9511 y pares buenos 51,2–93,5.

**Opcional — techo validado y recalibrado:** se armaron 10 pares nuevos del mismo
oficio; el máximo coseno fue **0,1174**, así que el techo 0,10 saturaba. Se
recalibró TF-IDF a **0,16** con el mismo criterio de margen. Los pares quedan en
`data/benchmarks/pares_buenos.csv` para que el equipo confirme a mano que son
buenos y complete `puntaje_humano`.
