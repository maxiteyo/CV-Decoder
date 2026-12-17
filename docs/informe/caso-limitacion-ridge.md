# Caso ilustrativo: límite de Ridge con un CV Android

**Tipo:** caso anonimizado de uso real (sin nombre, email ni archivo PDF).  
**Motivo:** documentar por qué Ridge quedó como opción experimental y por qué el
default de la API/frontend pasó a `heuristico`.  
**Relación:** complementa la evaluación única de A4 en
[`entregable-a-meta-modelo.md`](entregable-a-meta-modelo.md).

---

## 1. Qué pasó

Se analizó un CV de perfil Android con más de 5 años de experiencia contra una
oferta técnica. El diagnóstico heurístico detectó correctamente los requisitos y
las habilidades con evidencia, pero al usar `scorer=ridge` la respuesta quedó
internamente contradictoria:

| Señal | Respuesta con `scorer=ridge` | Respuesta con `scorer=heuristico` |
|---|---:|---:|
| `puntaje_ats` | 100.0 | 100.0 |
| `puntaje_match` | **100.0** | **75.0** |
| `requisitos.cap_match` | 75.0 | 75.0 |
| `cobertura_obligatorios` | 36.4% (4/11) | 36.4% (4/11) |
| Requisitos obligatorios faltantes | 7 | 7 |
| `alertas` | `["POSIBLE_KEYWORD_STUFFING"]` | `["POSIBLE_KEYWORD_STUFFING"]` |
| `metadatos.scorer` | `ridge` | `heuristico` |

Con Ridge, el dashboard mostraba match 100 aunque el propio diagnóstico informaba
un tope de 75 por requisitos faltantes y 7 obligatorios ausentes. El frontend no
mostraba las alertas ni el scorer usado, así que la contradicción no era visible
para quien probaba la demo.

---

## 2. Por qué ocurre: dos caminos que no se comunican

El pipeline tiene dos partes:

1. **Diagnóstico heurístico:** calcula dimensiones, requisitos, evidencia de
   skills y alertas. A partir de eso calcula un `puntaje_match` con reglas,
   calibración y `cap_match`.
2. **Scorer de match:** cuando se elige `ridge`, la API reemplaza únicamente
   `puntaje_match` (y `puntaje_global`) por la predicción del meta-modelo y
   recalcula `nivel_match`. Las dimensiones, requisitos, evidencia y alertas
   siguen viniendo del diagnóstico heurístico.

El problema es que el meta-modelo **no aplica `cap_match`**. Tampoco modifica
`requisitos` ni las alertas. Por eso puede devolver un match mayor que el tope
que el propio sistema considera válido para ese CV. En el caso Android, Ridge
predijo 100.204463 (recortado a 100) y el cap era 75.0.

No es un error de cálculo de la fórmula de Ridge: es una decisión de integración
y de producto que deja dos señales incoherentes en la misma respuesta. Además,
el modelo se estaba usando fuera del rango de valores con el que fue entrenado.

---

## 3. Qué features vio Ridge

El perfil Android tenía las 8 features tabulares de `src/models/learned_scorer.py`
con estos valores crudos:

| Feature | Valor crudo |
|---|---:|
| `similitud_tfidf_global` | 0.181313 |
| `similitud_seccion_experiencia` | 0.133968 |
| `similitud_seccion_habilidades` | 0.058663 |
| `cobertura_obligatorios` | 0.364000 |
| `cobertura_deseables` | 1.000000 |
| `ratio_skills_con_evidencia` | 0.555556 |
| `skills_solo_lista` | 7.000000 |
| `deficit_seniority` | 0.000000 |

Ridge estandariza cada feature con la media y el desvío aprendidos en
entrenamiento, y luego aplica los coeficientes:

| Feature | Media | Desvío | z aprox. | Coeficiente | Contribución aprox. |
|---|---:|---:|---:|---:|---:|
| `similitud_tfidf_global` | 0.0349 | 0.0199 | +7.37 | +11.911748 | +87.81 |
| `similitud_seccion_experiencia` | 0.0076 | 0.0138 | +9.17 | −0.575652 | −5.28 |
| `similitud_seccion_habilidades` | 0.0061 | 0.0136 | +3.86 | −1.235410 | −4.77 |
| `cobertura_obligatorios` | 0.1910 | 0.2828 | +0.61 | +2.707161 | +1.66 |
| `cobertura_deseables` | 0.9713 | 0.1460 | +0.20 | −0.337383 | −0.07 |
| `ratio_skills_con_evidencia` | 0.6079 | 0.2677 | −0.20 | −0.396068 | +0.08 |
| `skills_solo_lista` | 0.4375 | 0.8922 | +7.36 | +0.133622 | +0.98 |
| `deficit_seniority` | 0.1008 | 0.2423 | −0.42 | −0.203361 | +0.09 |

Intercepto: +19.712500. La suma da ≈100.20 (predicción cruda 100.204463,
recortada a 100).

Dos detalles explican el resultado:

- Las features `similitud_tfidf_global`, `similitud_seccion_experiencia` y
  `skills_solo_lista` quedaron a más de 7 desvíos de la media de entrenamiento.
  El modelo está extrapolando fuera de la región donde fue ajustado.
- El coeficiente de `skills_solo_lista` es **positivo** (+0.133622), no
  negativo. La señal anti-stuffing no aprendió a castigar la lista suelta de
  skills en esta muestra; de hecho, suma puntaje.

Esto es coherente con A4: Ridge ordenó mejor los pares limpios, pero fue el más
vulnerable a los 7 adversarios con keyword stuffing.

---

## 4. Por qué faltaban 7 requisitos obligatorios

El CV cumplía 4 de 11 requisitos obligatorios (36.4%): `.net`, `android`,
`firebase` y `analytics` tenían evidencia en experiencia u otra sección. Faltaban
7: `aws`, `azure`, `c#`, `c++`, `java`, `javascript` y `kotlin`.

El CV sí mencionaba esas skills en la sección de habilidades, pero no las
repetía con respaldo en Experiencia, Resumen o Educación. La regla de evidencia
exige una mención fuera de la lista de skills para considerar cubierto un
requisito; por eso quedaron como `solo_en_lista` y se activó
`POSIBLE_KEYWORD_STUFFING`. El diagnóstico es consistente: 4/11 cubiertos y cap
de 75.

El problema no era que la heurística "no viera" las skills, sino que Ridge
premiaba la similitud TF-IDF y la lista suelta hasta llegar a 100 sin respetar
el cap ni mostrar la alerta en el frontend.

---

## 5. Relación con la evaluación final A4

En el test ciego de 27 pares (20 limpios + 7 adversarios), Ridge obtuvo el mejor
Spearman en limpios (0.8686) y el mejor MAE en limpios (16.3350), pero:

- Su Spearman global fue 0.3819 y su MAE global 21.2444.
- Subió el puntaje en los 7 adversarios, con delta medio 24.2571 (entre 10.0 y
  35.1 puntos).
- La heurística tuvo delta medio 10.3429 (mediana 0), aunque falló fuerte en un
  caso (`tf_adv_04`, +42.6).

El resultado negativo de Ridge es válido y estaba bien medido; este caso de uso
muestra una consecuencia práctica de esa debilidad y de no aplicar el cap. No se
reentrenó ni se reajustó nada después de A4.

---

## 6. Corrección aplicada

El cambio es de producto, no de modelo ni de evaluación:

- **Default de la API y del frontend:** `scorer=heuristico`. Así el `cap_match`
  por requisitos faltantes siempre se respeta y el ejemplo Android devuelve 75.
- **Ridge:** sigue disponible con `scorer=ridge`, pero como opción experimental
  documentada junto al resultado negativo de A4.
- **Frontend:** muestra el scorer usado, muestra las alertas (`POSIBLE_KEYWORD_STUFFING`)
  y advierte si `puntaje_match > requisitos.cap_match`.
- **Tests y documentación:** `tests/test_api.py` cubre el default heurístico y
  Ridge explícito; se actualizaron README, guía de prueba, informe A y changelog.
- **No se tocó:** el test final congelado, los modelos `.joblib`, el reporte A4
  ni se volvió a ejecutar `eval_meta_scorer.py`.

El caso completo, con el nombre del CV y el PDF original, no se versiona ni se
comparte por contener datos personales.
