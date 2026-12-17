# Mejoras Suppia — plan de trabajo

Rama de trabajo: `mejoras-suppia`, creada desde `main` en `81b9e51`.
Base: MVP + Etapa C integrada (`etapa-c-integrada`, merge `6f4a58f`).

Esta rama concentra las mejoras de la entrega final. Los dos entregables de la
entrega final son:

1. **Entregable A (prioridad 1):** meta-modelo supervisado anti-manipulación.
2. **Entregable B (prioridad 2):** pipeline de OCR como fallback + Docker.

Documentos de apoyo:

- [`README-EJECUCION.md`](README-EJECUCION.md): comandos para entrenar, levantar
  la API, correr tests, ejecutar OCR y evaluar.
- [`INSTRUCCIONES-BLOQUEO-DATOS.md`](INSTRUCCIONES-BLOQUEO-DATOS.md): paso a
  paso para armar, etiquetar a ciegas y congelar `test_final.csv`.
- [`docs/informe/entregable-b-ocr.md`](docs/informe/entregable-b-ocr.md):
  implementación, evaluación y limitaciones del fallback OCR.
- [`docs/informe/entregable-a-meta-modelo.md`](docs/informe/entregable-a-meta-modelo.md):
  protocolo, test final y resultados del meta-modelo.

Quedan descartados, por indicación del docente:

- **Modo ciego:** el NER solo está entrenado en inglés con DataTurks y dejaría
  sin detectar demasiadas entidades y marcas de género en español.
- **Línea de tiempo / simulador:** tiene más de ingeniería que de IA y un
  simulador de skills puede invitar a inflar el CV.

---

## Mensaje del docente (textual)

> Hola Sofía, ¿cómo estás? La propuesta está muy bien planteada y parte de las limitaciones del MVP. El problema es el alcance, son cuatro trabajos, y prefiero dos bien evaluados antes que cuatro a medias. Además tienes que recordar que deben mandarme con antelación el proyecto para poder corregirlo (48h antes al menos).
>
> Esto es lo que te sugiero:
>
> 1. Meta-modelo supervisado (prioridad). Es el aporte de IA más fuerte, y depende de las etiquetas. Definí antes de entrenar de dónde salen, cuántos pares vas a tener y quién los puntúa. Los 50 pares que ya se usaron para calibrar no sirven como prueba final, separá un conjunto nuevo que no toques hasta el final. Con pocos datos, Ridge es una buena base y Gradient Boosting puede sobreajustar. Si no le gana a la heurística, también es un resultado válido, siempre que esté bien medido. Sumá casos con palabras clave agregadas, porque el puntaje actual se puede manipular así.
>
> 2. Auditoría de sesgos o OCR (elegí una).
>    - Modo ciego: medí primero cuánto acierta el NER, porque una entidad que no detecta queda sin anonimizar. En la prueba contrafactual incluí marcas que el NER no cubre, como el género gramatical ("ingeniera" o "ingeniero").
>    - OCR: es más acotado. Medí el error de lectura y cuánto cambia el puntaje frente al PDF con texto, y dejá Tesseract resuelto en la instalación (por ejemplo, con Docker).
>
> 3. Línea de tiempo y simulador (opcional). Tiene más de ingeniería que de IA, así que lo dejaría para el final. Además, un simulador que muestra qué habilidad agregar para subir el puntaje puede invitar a inflar el CV, no lo sumaría sin resolver antes la manipulación.

---

## Hoja de ruta detallada

### Entregable A: Meta-modelo supervisado anti-manipulación (Prioridad 1)

#### Paso A1. Protocolo de datos y etiquetado

Documentar antes de entrenar: quién puntúa, con qué rúbrica y cómo se dividen
los conjuntos para evitar fuga de datos (data leakage).

- **Entrenamiento (train):** 50 pares originales + 30 pares de validación
  complementaria que ya existen en el repositorio (80 pares para entrenar y
  hacer validación cruzada).
- **Prueba final (`test_final.csv`, intocable hasta el último paso):**
  - Seleccionar 10 a 12 CVs reales de la carpeta de PDFs legibles que nunca
    hayan aparecido en los conjuntos anteriores.
  - Armar 20 pares limpios cruzando esos CVs con 3 o 4 ofertas laborales,
    buscando variedad de compatibilidad alta, media y baja.
  - Agregar 6 a 8 pares adversarios (Keyword Stuffing): tomar CVs de áreas
    distintas con baja compatibilidad real (puntaje humano esperado ~10–20) e
    inyectarles al final del documento un bloque con 8–12 palabras clave
    copiadas textualmente de la oferta, sin respaldarlas en experiencia ni
    proyectos.
  - Calificación a ciegas de los 26–28 pares nuevos, idealmente intercambiando
    con el compañero para que quien puntúa no haya visto los resultados del
    sistema. Usar una escala definida (por ejemplo, 1–10 normalizada a 0–100) y
    asignar notas bajas a los pares manipulados con palabras clave sueltas.
  - Guardar el archivo y no modificarlo más.

#### Paso A2. Ingeniería de características (`X`)

Crear `src/models/learned_scorer.py` para extraer de cada par CV–oferta un
vector tabular con las señales del pipeline, sumando variables explícitas
contra la manipulación:

- `similitud_tfidf_global`: similitud coseno TF-IDF del documento completo.
- `similitud_seccion_experiencia`: similitud entre la sección Experiencia y las
  responsabilidades de la oferta.
- `similitud_seccion_habilidades`: similitud entre la sección Habilidades y los
  requisitos de la oferta.
- `cobertura_obligatorios`: proporción de requisitos obligatorios cumplidos con
  evidencia (0 a 1).
- `cobertura_deseables`: proporción de requisitos deseables cumplidos (0 a 1).
- `ratio_skills_con_evidencia`: proporción de habilidades detectadas que tienen
  respaldo real en Experiencia o Proyectos frente al total de habilidades
  mencionadas.
- `skills_solo_lista` (variable clave anti-stuffing): cantidad de habilidades
  de la oferta que aparecen únicamente en una lista suelta de Skills sin
  contexto en experiencia.
- `deficit_seniority`: diferencia normalizada entre los años/nivel requeridos y
  los detectados en el CV.

#### Paso A3. Entrenamiento y validación cruzada

En `scripts/train_meta_scorer.py`:

- Estandarizar las features con `StandardScaler` dentro de un `Pipeline` de
  scikit-learn.
- Entrenar `Ridge` buscando el mejor `alpha` mediante validación cruzada
  agrupada por CV (`GroupKFold(n_splits=5)`), asegurando que pares del mismo CV
  nunca caigan a la vez en train y validación.
- Entrenar como contraste un modelo de árboles con profundidad muy acotada
  (`RandomForestRegressor(max_depth=3, n_estimators=50)` o
  `DecisionTreeRegressor(max_depth=3)`) para comprobar el riesgo de sobreajuste
  en muestras chicas.

#### Paso A4. Evaluación única sobre el test final

Ejecutar `scripts/eval_meta_scorer.py` una sola vez sobre `test_final.csv`,
comparando Heurística actual vs. Ridge vs. Árbol/Random Forest:

- Métricas globales: Spearman, Pearson, MAE y RMSE.
- Robustez ante manipulación (`Delta_manipulacion`): cuánto sube el puntaje
  promedio en los pares adversarios con keyword stuffing respecto de su versión
  original sin palabras inyectadas.
- Explicabilidad: exportar la tabla de coeficientes aprendidos por Ridge.
- Integración en API: parámetro opcional
  `scorer: Literal["heuristico", "ridge"] = "heuristico"` en
  `POST /api/v1/analyze-cv` (el default se ajustó tras A4 para que el cap por
  requisitos faltantes aplique siempre).

### Entregable B: Pipeline de OCR como fallback + Docker (Prioridad 2)

#### Paso B1. Módulo OCR

Crear `src/parsing/ocr.py` e integrarlo en `src/parsing/quality.py`:

- Activación condicional: el flujo normal sigue usando `pdfminer.six` y
  `pdfplumber`. Solo si el texto extraído tiene <30 palabras o un ratio
  alfanumérico <0.5, en lugar de lanzar directamente el error 422
  `PDF_SIN_TEXTO`, se invoca el motor OCR.
- Renderizado: convertir las páginas (con tope de seguridad, por ejemplo las
  primeras 3) a imágenes a 200 DPI usando `pypdfium2`.
- Extracción: `pytesseract.image_to_string(imagen, lang="eng+spa")`.
- Control de calidad: si tras el OCR sigue habiendo <30 palabras, devolver el
  error 422. Si se recupera texto usable, continuar el pipeline normal y
  agregar metadatos explícitos en `dimensiones.parseabilidad`:
  - `"fuente_texto": "ocr_fallback"`
  - `"requirio_ocr": true`
  - `"advertencia_ats": "El PDF no contenía capa de texto. Fue recuperado mediante OCR, pero un sistema ATS tradicional sin OCR podría rechazarlo."`

#### Paso B2. Evaluación experimental del OCR (`scripts/eval_ocr.py`)

- Sobre los 20 CVs sintéticos (versión con texto nativo y versión imagen sin
  texto):
  - Error de lectura: CER y WER comparando el texto OCR contra el texto exacto
    del PDF nativo (usando `jiwer`).
  - Variación del puntaje: MAE entre `puntaje_match` del PDF nativo y del PDF
    pasado por OCR, verificando si se siguen detectando las 4 secciones.
- Sobre los 23 PDFs escaneados reales:
  - Cuántos pasan de parseabilidad 0 a texto diagnóstico usable.
  - Tiempo mediano por CV (extracción nativa vs. extracción con OCR).

#### Paso B3. Empaquetado con Docker

- `Dockerfile` basado en `python:3.12-slim` con `tesseract-ocr`,
  `tesseract-ocr-eng` y `tesseract-ocr-spa`.
- `docker-compose.yml` para `docker compose up --build`.
- Documentar en `README.md` la ejecución con Docker (recomendada) y la
  instalación local de Tesseract.
- Verificar que toda la suite de `pytest` pase en verde, incluyendo tests nuevos
  para el meta-modelo y el OCR.

---

## Checklist previo a la entrega (48 horas antes)

- [x] `test_final.csv` congelado, documentado (origen, cantidad de pares
      limpios/adversarios, criterio de puntuación) y evaluado una única vez.
- [x] Tabla comparativa en el informe/README: Heurística vs. Ridge vs. Árbol
      (Spearman, MAE y resistencia a keyword stuffing).
- [x] Reporte de evaluación de OCR: CER/WER, variación de `puntaje_match`
      (nativo vs. escaneado), tasa de rescate y latencia en los 23 PDFs reales.
- [x] `Dockerfile` probado desde cero en un contenedor limpio levantando
      `/docs` y `/demo/` (además `/health` y POST OCR real).
- [ ] Envío del repositorio actualizado y documentación al docente con al menos
      48 horas de anticipación respecto de la fecha de defensa.

---

## Plan de ejecución en esta rama

### Entregable A

- [x] A1: documentar el protocolo de datos, el esquema de `test_final.csv` y
      congelar el archivo cuando esté etiquetado. Test final congelado con 27
      pares (20 limpios + 7 adversarios), 12 CVs y 4 ofertas; SHA-256
      `5ac74911b663110e86f692d15e87d615a585359fbef9c83894303a5860c43fa5`.
- [x] A2: implementar `src/models/learned_scorer.py` y sus tests.
- [x] A3: implementar la carga de los 80 pares de entrenamiento y
      `scripts/train_meta_scorer.py` (Ridge + árbol, `GroupKFold`).
- [x] A4: implementar `scripts/eval_meta_scorer.py` y exportar coeficientes.
- [x] Integrar `scorer="heuristico" | "ridge"` en la API y documentar en Swagger.
- [x] Evaluar una única vez sobre `test_final.csv` y registrar resultados
      (ver tabla abajo y `docs/informe/entregable-a-meta-modelo.md`).

### Integración en la API

`POST /api/v1/analyze-cv` acepta el campo de formulario opcional
`scorer: "heuristico" | "ridge"`. El valor por defecto es `heuristico`, que
aplica reglas, calibración y el cap por requisitos faltantes. Con `ridge`
(experimental), `puntaje_match` y `puntaje_global` toman la predicción del
meta-modelo y se recalcula `nivel_match`, sin aplicar `cap_match`. La respuesta
conserva las dimensiones, requisitos, evidencia y alertas del diagnóstico
heurístico, e informa el scorer usado en `metadatos.scorer`. El frontend usa
`heuristico` por defecto y muestra el scorer y las advertencias por keyword
stuffing o por superar el cap.

Para levantar la API hace falta el modelo entrenado
(`models/meta_scorer_ridge.joblib`), generado por
`scripts/train_meta_scorer.py`. Si falta, el arranque falla con un mensaje que
indica el comando a correr.

### Resultados del Entregable A (test final)

Evaluación única sobre 27 pares (20 limpios + 7 adversarios), 12 CVs y 4
ofertas, con calificación ciega de `CL`. Test congelado con SHA-256
`5ac74911b663110e86f692d15e87d615a585359fbef9c83894303a5860c43fa5`.

| Método | Spearman global | MAE global | Spearman limpios | MAE limpios | Delta manipulación |
|---|---:|---:|---:|---:|---:|
| Heurística | 0.4278 | 18.1000 | 0.6752 | 16.9850 | **10.3429** |
| Ridge | 0.3819 | 21.2444 | **0.8686** | **16.3350** | 24.2571 |
| Árbol | **0.4439** | 21.6296 | 0.8269 | 17.9850 | 23.4429 |

Ridge ordena mejor los pares limpios, pero sube el puntaje en los 7 adversarios
(delta medio 24.26) y pierde en el global. La heurística tiene peor ajuste en
limpios pero mejor robustez ante keyword stuffing (delta medio 10.34, mediana
0). El resultado negativo de Ridge es válido y está documentado con sus
coeficientes, importancias y límites en
[`docs/informe/entregable-a-meta-modelo.md`](docs/informe/entregable-a-meta-modelo.md).
Tras A4 se cambió el valor por defecto de la API a `heuristico` para que el cap
por requisitos faltantes aplique siempre; Ridge queda seleccionable como opción
experimental. El caso que motivó el cambio está documentado en
[`docs/informe/caso-limitacion-ridge.md`](docs/informe/caso-limitacion-ridge.md).
No se reentrenó el modelo ni se repitió la evaluación.

### Entregable B

- [x] B1: implementar OCR fallback y metadatos en la API.
- [x] B2: implementar `scripts/eval_ocr.py` y generar reporte.
- [x] B3: agregar `Dockerfile`, `docker-compose.yml` y documentación.
- [x] Correr suite completa de `pytest` y prueba de Docker desde cero.

### Resultados del Entregable B (OCR fallback)

Última corrida: 2026-12-16, dentro de la imagen Docker con `uv.lock` y
Tesseract 5.5.0 (`eng`, `spa`, `osd`). Reporte local:
`models/ocr_eval_report.json` (ignorado por Git; se regenera con
`docker compose run --rm --user "$(id -u):$(id -g)" api python scripts/eval_ocr.py`).

| Evaluación | Resultado |
|---|---|
| Sintéticos evaluados (`simple` nativo vs. `escaneado` imagen) | 20 CVs |
| OCR utilizable | 20/20 (100%) |
| CER media / mediana | 0.1407 / 0.0602 |
| WER media / mediana | 0.3298 / 0.2772 |
| Variación de `puntaje_match` (MAE, n=20) | 1.325 (máx. abs. 6.1) |
| Secciones conservadas en sintéticos | 16/20 con las 4; coincidencia media 3.8/4 |
| Promedio de secciones detectadas (nativo / OCR) | 3.95 / 3.75 |
| PDFs reales escaneados únicos | 23 (26 filas − 3 duplicados) |
| Rescatados | 21/23 (91.3%) |
| Pasaron de parseabilidad 0 | 21/23 |
| Errores de OCR | 0 |
| Parseabilidad media antes → después | 0.87 → 93.33 (mediana 0 → 100) |
| Tiempo mediano nativo / OCR | 10.8 ms / 4003.6 ms |
| Tiempo medio nativo / OCR | 34.1 ms / 5602.1 ms |

Detalle completo, peores casos sintéticos, PDFs no rescatados, límites del
método y comandos de reproducción en
[`docs/informe/entregable-b-ocr.md`](docs/informe/entregable-b-ocr.md). La suite
completa queda en **137 passed** y Docker se probó con `/health`, `/docs`,
`/demo/` y un POST real de OCR (`cv (1038).pdf`: HTTP 200, parseabilidad 100,
`fuente_texto="ocr_fallback"`).

### Resultados de la validación cruzada de entrenamiento

Corrida actual sobre los 80 pares de entrenamiento (50 originales + 30 de
validación complementaria), 55 CVs y `GroupKFold(n_splits=5)`:

| Modelo | Spearman | Pearson | MAE | RMSE |
|---|---:|---:|---:|---:|
| Ridge (alpha=10.0) | 0.7718 | 0.5881 | 9.1602 | 14.2124 |
| Random Forest (max_depth=3, 50 árboles) | 0.7409 | 0.5202 | 9.9288 | 15.5879 |

Estas métricas son de validación cruzada sobre entrenamiento, no del test final.
El reporte completo y los coeficientes están en
`models/meta_scorer_train_report.json` (artefacto local ignorado por Git).

### Protocolo A1: datos y esquema de `test_final.csv`

**Aplicado (2026-12-16):** 13 CVs nuevos disponibles; 12 usados en pares
limpios y 1 reservado; 4 ofertas; 20 pares limpios y 7 adversarios; calificador
ciego `CL`. Hash del archivo congelado:
`5ac74911b663110e86f692d15e87d615a585359fbef9c83894303a5860c43fa5`.

El test final se construye una sola vez y no se modifica después de ver
resultados. `scripts/eval_meta_scorer.py` valida estas reglas antes de evaluar:

- **Origen:** 10 a 12 CVs reales que no aparezcan en
  `data/benchmarks/pares_calificados.csv` ni en
  `data/benchmarks/externo/pares_externos.csv` (se controla por `cv_id` y por
  hash del texto).
- **20 pares limpios:** cruzar esos CVs con 3 o 4 ofertas, buscando
  compatibilidad alta, media y baja. Puede haber varios pares por CV siempre que
  el total de CVs distintos en los limpios quede entre 10 y 12.
- **6 a 8 pares adversarios:** agregar al final del CV un bloque de 8 a 12
  palabras clave copiadas de la oferta, sin respaldo en Experiencia, Proyectos
  ni Educación. Vincular cada adversario con su versión original mediante
  `par_base` (el `par_id` del par limpio con el mismo CV y la misma oferta),
  que también debe estar en el archivo.
- **Calificación a ciegas:** una persona que no haya visto los puntajes del
  sistema asigna `puntaje_humano` de 0 a 100. Los pares con palabras sueltas
  inyectadas deben recibir una nota baja (referencia: 10–20). Registrar quién
  calificó en `calificador`.
- **Congelamiento:** no editar el archivo después de la evaluación. El reporte
  guarda su `sha256` y no se sobrescribe sin `--forzar`.

Columnas mínimas:

| Columna | Obligatoria | Descripción |
|---|---|---|
| `par_id` | sí | Identificador único del par. |
| `cv_id` | sí | Identificador del CV; debe ser nuevo respecto de entrenamiento. |
| `cv_texto` | sí | Texto completo del CV (con el bloque inyectado si es adversario). |
| `oferta_texto` | sí | Texto completo de la oferta. |
| `puntaje_humano` | sí | Nota ciega de 0 a 100. |
| `tipo` | sí | `limpio` o `adversario`. |
| `par_base` | sí | Vacío en limpios; en adversarios, `par_id` del limpio original. |
| `calificador` | recomendada | Iniciales o seudónimo de quien calificó a ciegas. |
| `oferta_id` | opcional | Si está, base y adversario deben compartirla. |

Validar el borrador sin evaluar ni escribir reporte:

```bash
uv run python scripts/eval_meta_scorer.py --solo-validar
```

Evaluación única, cuando el archivo esté congelado:

```bash
uv run python scripts/eval_meta_scorer.py \
  --test-final data/benchmarks/test_final.csv
```

El reporte `models/meta_scorer_eval_report.json` incluye Spearman, Pearson, MAE
y RMSE globales y sobre limpios, `Delta_manipulacion` (adversario menos base;
menor es mejor), coeficientes de Ridge, importancias del árbol y el detalle por
par. `--parcial` existe solo para pruebas técnicas y no debe usarse en la
entrega.

### Reglas de trabajo

- Todos los commits de mejoras van en `mejoras-suppia`.
- `test_final.csv` se crea una vez, se congela y no se modifica hasta la
  evaluación final.
- No se usan los pares de `test_final.csv` para entrenar, calibrar ni elegir
  hiperparámetros.
- Cada bloque debe quedar con tests y documentación antes de avanzar.
