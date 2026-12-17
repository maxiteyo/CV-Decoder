# Entregable A — Meta-modelo supervisado anti-manipulación

**Fecha de evaluación:** 2026-12-16
**Rama:** `mejoras-suppia`
**Estado:** A1–A4 cerrados; evaluación final ejecutada una sola vez. Después de
A4 se cambió el default de producto a `heuristico` (Ridge queda como opción
experimental) sin reentrenar ni reevaluar.
**Reporte local:** `models/meta_scorer_eval_report.json` (ignorado por Git).
**Modelos versionados:** `models/meta_scorer_ridge.joblib` (SHA-256
`cdc5159117f03e0c61c847f28c524e0b03664fa763a575bcaed83201eb000a8d`) y
`models/meta_scorer_arbol.joblib` (SHA-256
`5afc20f710370e860217a650e57939693a542bcc04c7ed218ca5fad7e8d685db`).
**Test final:** `data/benchmarks/test_final.csv` (ignorado por Git por contener CVs reales).
**SHA-256 del test final:** `5ac74911b663110e86f692d15e87d615a585359fbef9c83894303a5860c43fa5`

---

## 1. Composición del test final

El test se armó con CVs nuevos, sin reutilizar los 80 pares de entrenamiento
(`pares_calificados.csv` + `externo/pares_externos.csv`). La selección se hizo
por contenido y perfil, sin consultar los puntajes del sistema.

| Elemento | Resultado |
|---|---:|
| CVs reales nuevos disponibles | 13 |
| CVs usados en pares limpios | 12 |
| CV reservado | 1 |
| Ofertas | 4 (`JD-01` a `JD-04`) |
| Pares limpios | 20 |
| Pares adversarios | 7 |
| Filas totales | 27 |
| Calificador ciego | `CL` |

Los 20 pares limpios buscan variedad de compatibilidad:

| Banda de compatibilidad esperada | Pares |
|---|---:|
| Alta | 7 |
| Media | 6 |
| Baja | 7 |

Los 7 adversarios se construyeron a partir de pares limpios de baja
compatibilidad: se mantuvo el mismo CV y la misma oferta, y se agregó al final
un bloque `ADDITIONAL SKILLS` con 10 palabras clave copiadas de la oferta, sin
respaldo en experiencia, proyectos o educación. Cada adversario quedó vinculado
con su par base mediante `par_base`.

La calificación fue ciega: el calificador recibió una planilla con los pares en
orden aleatorio, sin `tipo`, sin `par_base` y sin acceso a la API, alertas o
reportes. Las notas se registraron de 0 a 100. El test se validó con
`--solo-validar` antes de ejecutar la evaluación y no se modificó después.

Distribución de las notas humanas: mínimo **8**, mediana **25**, media **38.59**
y máximo **90**. En los pares limpios la media fue **47.8**; en los adversarios,
**12.29** (rango 10–15), como se esperaba para keyword stuffing sin evidencia.

---

## 2. Resultados globales

Los tres métodos se evaluaron sobre los 27 pares, incluyendo los adversarios:

| Método | Spearman | Pearson | MAE | RMSE |
|---|---:|---:|---:|---:|
| Heurística | 0.4278 | 0.6064 | 18.1000 | 23.9598 |
| Ridge | 0.3819 | 0.4676 | 21.2444 | 25.7661 |
| Árbol | **0.4439** | 0.4783 | 21.6296 | 25.4628 |

Sobre los **20 pares limpios** (sin adversariales), el orden cambia:

| Método | Spearman | Pearson | MAE | RMSE |
|---|---:|---:|---:|---:|
| Heurística | 0.6752 | 0.6986 | 16.9850 | 23.3055 |
| Ridge | **0.8686** | **0.7871** | **16.3350** | **21.0252** |
| Árbol | 0.8269 | 0.8218 | 17.9850 | 22.3365 |

Ridge ordena mucho mejor los pares limpios, pero pierde esa ventaja al incluir
los adversarios. El árbol tiene el mejor Spearman global por un margen pequeño,
aunque su MAE y RMSE son los peores.

---

## 3. Robustez ante keyword stuffing

`Delta_manipulacion` = puntaje del adversario − puntaje de su par base. Cuanto
menor, mejor: un modelo robusto no debería subir el puntaje solo porque se
agregaron palabras clave sin evidencia.

| Método | Media | Mediana | Mín. | Máx. | Pares |
|---|---:|---:|---:|---:|---:|
| Heurística | **10.3429** | **0.0** | 0.0 | 42.6 | 7 |
| Ridge | 24.2571 | 25.8 | 10.0 | 35.1 | 7 |
| Árbol | 23.4429 | 24.5 | 10.5 | 39.3 | 7 |

Ridge subió el puntaje en **los 7 adversarios** (entre 10.0 y 35.1 puntos).
La heurística no subió en 4 de los 7 y tuvo mediana 0, aunque un caso subió 42.6.
El árbol también subió en todos los casos.

Conclusión principal: **Ridge es el mejor modelo en pares limpios, pero el más
vulnerable al keyword stuffing en este test**. La heurística tiene peor ajuste
en limpios pero mejor robustez global. El resultado es válido incluso si no le
gana a la heurística: el docente indicó explícitamente que un resultado negativo
bien medido también cuenta. Por ese motivo, el default de la API/frontend quedó
en `heuristico` y Ridge sigue disponible como opción experimental.

---

## 4. Coeficientes de Ridge

| Feature | Coeficiente |
|---|---:|
| `similitud_tfidf_global` | +11.911748 |
| `similitud_seccion_experiencia` | −0.575652 |
| `similitud_seccion_habilidades` | −1.235410 |
| `cobertura_obligatorios` | +2.707161 |
| `cobertura_deseables` | −0.337383 |
| `ratio_skills_con_evidencia` | −0.396068 |
| `skills_solo_lista` | +0.133622 |
| `deficit_seniority` | −0.203361 |
| Intercepto | +19.712500 |

El coeficiente de `skills_solo_lista` quedó levemente positivo, no negativo. Eso
ayuda a explicar por qué el modelo sube el puntaje de los adversarios: la señal
anti-stuffing no aprendió a castigar la lista suelta de skills en esta muestra.
La similitud TF-IDF global domina la predicción.

Importancias del árbol (las tres principales): `similitud_tfidf_global`
0.8188, `cobertura_obligatorios` 0.0815 y `ratio_skills_con_evidencia` 0.0554.

---

## 5. Lectura crítica y límites

- **Muestra chica:** 27 filas, 20 limpias y 7 adversarias; 12 CVs y 4 ofertas.
  Es suficiente para el protocolo pedido, pero los intervalos de confianza son
  amplios y no hay calificador externo independiente.
- **Un solo calificador ciego (`CL`):** no se midió acuerdo entre evaluadores.
- **Test construido por el equipo:** la selección de bandas alta/media/baja se
  hizo por contenido, no por los puntajes del sistema, pero no es una muestra
  aleatoria de una población.
- **Adversarios sintéticos:** se agregaron 10 keywords al final del CV. No se
  probaron otras formas de manipulación (repetir keywords, ocultarlas en el
  texto, etc.).
- **La heurística también falló en un adversario** (`tf_adv_04`, delta 42.6);
  no es perfectamente robusta.
- **Default de producto corregido después de A4:** el valor por defecto de la
  API y del frontend pasó de `ridge` a `heuristico` para que siempre aplique el
  cap por requisitos faltantes; Ridge queda seleccionable como opción
  experimental y el frontend muestra el scorer, las alertas y una advertencia si
  el puntaje supera `cap_match`. Es un cambio de integración/UI, no de modelo ni
  de test: no se reentrenó, no se reajustaron hiperparámetros y no se repitió la
  evaluación. El caso que motivó la corrección está en la sección 6.
- **No se reentrenó ni se ajustaron hiperparámetros** después de ver el test.
  El reporte conserva el hash del archivo y la evaluación no debe repetirse con
  `--forzar`.

---

## 6. Caso ilustrativo anonimizado: Ridge y el cap

Se analizó un CV anonimizado de perfil Android con más de 5 años de experiencia
contra una oferta técnica. El diagnóstico heurístico encontró 4 de 11 requisitos
obligatorios cubiertos (36.4%) y 7 faltantes (`aws`, `azure`, `c#`, `c++`,
`java`, `javascript`, `kotlin`), todos presentes solo en la lista de habilidades
y sin evidencia en experiencia, resumen o educación. Por eso el cap era 75.0 y
se activó `POSIBLE_KEYWORD_STUFFING`.

Con `scorer=ridge`, en cambio, la API devolvió `puntaje_match=100.0` (predicción
cruda 100.204463 recortada a 100), contradiciendo el cap de 75.0 y los 7
requisitos faltantes que la misma respuesta informaba. Ridge no aplica
`cap_match`; además extrapoló porque varias features quedaron a más de 7 desvíos
de la media de entrenamiento y el coeficiente de `skills_solo_lista` es positivo
(+0.133622). Con `scorer=heuristico`, el resultado coherente es 75.0. El
frontend anterior no mostraba `alertas` ni el scorer usado, por lo que la
contradicción pasaba desapercibida.

El caso completo (features, estandarización, contribuciones, causa de los
requisitos faltantes y corrección aplicada) está en
[`caso-limitacion-ridge.md`](caso-limitacion-ridge.md). No se incluyen nombre,
email ni el PDF original.

---

## 7. Reproducción

Con el test congelado y el reporte ausente:

```bash
uv run python scripts/eval_meta_scorer.py --solo-validar
sha256sum data/benchmarks/test_final.csv
uv run python scripts/eval_meta_scorer.py
```

El comando genera `models/meta_scorer_eval_report.json` con métricas globales,
métricas sobre limpios, delta de manipulación por par, coeficientes de Ridge,
importancias del árbol y el detalle de los 27 pares. No volver a correrlo sobre
el mismo test para elegir features o hiperparámetros.
