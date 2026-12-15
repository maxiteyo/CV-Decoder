# Set de evaluación del informe con LLM

15 pares CV–oferta **congelados antes de escribir el prompt**. Sirven para medir
cuánto suma el informe explicativo, comparado contra el informe plantilla
(sin LLM).

## Por qué existe

El benchmark de 50 pares se usó para calibrar las anclas de similitud y elegir el
cap. Medir el informe sobre esos mismos pares sería medir con las respuestas
anotadas. Este set es independiente: ningún CV participó de la calibración ni de
la elección de parámetros, y las ofertas no se usaron para nada.

## Composición

| Etiqueta | Pares | Qué significa |
|---|---|---|
| `bueno` | 5 | la oferta corresponde al perfil del CV |
| `parcial` | 5 | perfil adyacente: hay solapamiento real, pero no es el mismo rol |
| `malo` | 5 | la oferta es de otra área; el informe no debería inventar encaje |

La etiqueta describe **la afinidad de rol**, no el puntaje que da el motor. Un
par `bueno` puede puntuar bajo si el CV lista habilidades sin evidencia en la
experiencia; eso es información útil, no un error del set.

## Cómo se eligió

1. **CVs**: pool de 221 PDFs reales del equipo (`data/benchmarks/pdfs_reales`),
   de los cuales solo 25 se usaron en el benchmark de 50 pares. Se filtraron los
   legibles, con 250+ palabras y sin duplicados marcados, y se eligieron 15
   perfiles distintos (software, sistemas, contabilidad, RRHH, ingeniería
   eléctrica y mecánica, QA, marketing, compras, diseño, enfermería, finanzas).
   Ninguno de los 25 CVs del benchmark entra al set.
2. **Ofertas**: vacantes reales del dataset de postings del proyecto. Se
   probaron 3+ candidatas por rol y se eligió, con una regla fija, la primera que
   producía **5 o más requisitos obligatorios sin requisitos basura**
   (`full time`, `de&i`, `hiring`, etc.). Se prefirió `confianza: alta`, es decir,
   ofertas con sección de requisitos detectable.
3. **Pares**: cada CV se cruzó con una oferta de su rol (`bueno`), de un rol
   adyacente (`parcial`) o de otra área (`malo`).

La regla de selección no miró ninguna salida de LLM: solo la extracción de
requisitos del motor actual.

## Congelado

- `manifest.csv` guarda, por par: CV de origen, hash SHA-256 del texto del CV,
  archivo de oferta, hash de la oferta, etiqueta y roles.
- `congelado.sha256` cubre el manifest y las 15 ofertas:
  ```bash
  cd data/eval && sha256sum -c congelado.sha256
  ```
- Los textos de CV se regeneran y verifican con:
  ```bash
  uv run python scripts/preparar_eval.py --verificar
  ```
- Si hay que cambiar algo, **no se edita**: se sube la versión del set, se
  regeneran los hashes y se vuelve a correr toda la evaluación.

## Privacidad

- Los textos de los CV **no se versionan** (`data/eval/cvs/` está en
  `.gitignore`): son CVs reales con datos personales. El repo guarda solo los
  hashes, que permiten verificar que el set no cambió sin publicar el contenido.
- Las ofertas sí se versionan: son avisos laborales públicos, sin datos
  personales.
- Los informes generados pueden citar fragmentos del CV. Las salidas crudas van a
  `data/eval/salidas/` (ignorado); al repo solo se suben métricas agregadas y
  ejemplos revisados sin datos personales.

## Estructura

```
data/eval/
├── manifest.csv        # 15 pares + hashes (versionado)
├── congelado.sha256    # huella del set (versionado)
├── ofertas/*.txt       # ofertas públicas (versionado)
├── diagnosticos.json   # salida del motor actual, sin LLM (versionado)
├── cvs/*.txt           # textos de CV (IGNORADO: datos personales)
└── salidas/            # informes crudos y logs (IGNORADO)
```

## Reproducir la línea base

```bash
uv run python scripts/preparar_eval.py     # reconstruye los textos de CV
uv run python scripts/eval_informe.py --sin-llm   # (día 2) informe plantilla
```

## Limitaciones declaradas

- Los 15 CVs están en inglés (el pool disponible es de CVs en inglés). El informe
  se escribe en español, así que el modelo tiene que citar fragmentos en inglés
  dentro de un texto en español: es una prueba más dura, y se reporta así.
- Son 15 pares: alcanzan para detectar errores grandes (afirmaciones inventadas,
  citas falsas), no para afirmar precisión con decimales. Los resultados se
  reportan como conteos, no como porcentajes con dos decimales.
- La etiqueta de afinidad es gruesa y por construcción; no reemplaza la
  calificación humana del benchmark de 50 pares.
