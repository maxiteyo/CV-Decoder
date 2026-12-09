# Ablación del NER y de las secciones

> Generado por `scripts/ablation_sections.py`. Es una medición descriptiva: no
> cambia parámetros ni usa el test real para elegir nada.

## 1. Detección de secciones (test DataTurks, 34 CVs)

| Variante | Contacto | Experiencia | Educacion | Habilidades | F1 macro | F1 micro | Exactitud |
|---|---:|---:|---:|---:|---:|---:|---:|
| NER + encabezados + diccionario + reglas | 0.9851 | 0.9697 | 0.9206 | 0.9355 | 0.9527 | 0.9535 | 0.9118 |
| Sin NER (encabezados + diccionario + reglas) | 0.4545 | 0.9697 | 0.9355 | 0.9355 | 0.8238 | 0.8547 | 0.7500 |
| Solo NER | 0.9851 | 0.9375 | 0.9206 | 0.0000 | 0.7108 | 0.8214 | 0.7059 |
| Sin encabezados (NER + diccionario + reglas) | 0.9851 | 0.9375 | 0.9206 | 0.8621 | 0.9263 | 0.9286 | 0.8676 |
| Sin reglas (NER + encabezados) | 0.9851 | 0.9697 | 0.9206 | 0.9492 | 0.9561 | 0.9569 | 0.9191 |

Lectura:

- **A_producto** es el detector que usa la app: NER + encabezados + diccionario + reglas.
- **B_sin_ner** muestra cuánto se pierde al apagar solo las entidades.
- **C_solo_ner** muestra que el NER por sí solo no alcanza para secciones.
- **D_sin_encabezados** mide el aporte de los títulos de sección.
- **E_sin_reglas** mide el aporte del diccionario y de las reglas de contacto.

## 2. Score con NER y sin NER

Benchmark: `data/benchmarks/pares_calificados.csv` (split `test`).

| Dimensión | Con NER | Sin NER | Delta medio (con - sin) | Delta absoluto medio | Pares que cambian |
|---|---:|---:|---:|---:|---:|
| ATS | 98.75 | 90.62 | +8.12 | 8.12 | 13/20 |
| Match | 15.66 | 15.66 | +0.00 | 0.00 | 0/20 |

Lectura: el ATS depende de las secciones, así que el NER puede moverlo. El
match se sostiene sobre TF-IDF, diccionario y reglas; apagar el NER no debería
cambiarlo salvo por la detección de secciones que alimenta la similitud por
secciones.

> El set sintético versionado (`data/benchmarks_sample/`) **no estresa el NER**:
> todos sus CVs tienen encabezados de sección, así que el ATS no cambia al
> apagarlo. Sirve para reproducibilidad y CI, no para medir el aporte del NER.
> Para esta tabla se usa el benchmark real local cuando está disponible.

## 3. Tabla de dependencias

| Componente | Peso | NER | Diccionario | Reglas | TF-IDF |
|---|---|---|---|---|---|
| ATS parseabilidad | 50% del ATS | No | No | Umbrales | No |
| ATS secciones | 50% del ATS | Parcial | Sí (Habilidades) | Encabezados, email/teléfono | No |
| Match similitud | Base del match | No | No | Segmentación | Sí |
| Match cobertura/cap | Compuerta | No | Sí | Segmentación | No |
| Match bono | Hasta +40 | No | Sí | Evidencia en experiencia | No |
| Match seniority | 0.5–1.0 | No | No | Regex | No |

## 4. Conclusión para la defensa

El NER aporta entidades y ayuda al ATS/secciones, pero **no es el motor del
match**. El match se sostiene con TF-IDF calibrado, diccionario de habilidades y
reglas explícitas. Por eso el NER se reporta como métrica secundaria (F1 fine
0,4679) y no como la métrica principal del producto.
