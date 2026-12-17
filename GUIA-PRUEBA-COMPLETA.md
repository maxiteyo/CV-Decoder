# Guía paso a paso: ejecutar todo y ver el frontend

Esta guía deja el proyecto corriendo de punta a punta: frontend Vue, API,
modelos, tests y OCR. Probada el 2026-12-16 en la rama `mejoras-suppia`.

Hay dos caminos:

- **Opción A — Docker (recomendada):** no requiere instalar Node ni Tesseract en
  el host; el contenedor ya trae el frontend compilado y OCR en inglés/español.
- **Opción B — local con `uv` y Node:** sirve para desarrollo y para ver el
  frontend rápido. Para OCR local real hace falta instalar Tesseract.

---

## 0. Comprobar el repositorio

Pararse en la raíz del proyecto:

```bash
cd /home/sofia/CV-Decoder
git status -sb
```

Debe estar en `mejoras-suppia` y sin cambios pendientes. Si falta el modelo NER
(la carpeta `models/ner_dataturks_sm/`), descargarlo una vez:

```bash
uv run python scripts/download_model.py
```

Es idempotente: si el modelo ya existe, no vuelve a descargar nada. Los modelos
del meta-modelo (`models/meta_scorer_ridge.joblib` y
`models/meta_scorer_arbol.joblib`) ya vienen versionados en la rama.

---

## Opción A — Todo con Docker (recomendada)

### A1. Construir y levantar

```bash
docker compose up --build -d
```

La primera vez construye el frontend y la imagen con Tesseract; puede tardar
unos minutos. Las veces siguientes se puede usar `docker compose up -d`.

Ver logs si hace falta:

```bash
docker compose logs -f api
```

### A2. Verificar que la API está lista

```bash
curl -fsS http://127.0.0.1:8000/health
```

Respuesta esperada (resumida):

```json
{"estado":"ok","version":"0.1.0","modelo_entidades":"ner_dataturks_sm","motor_oficial":"tfidf"}
```

### A3. Abrir el frontend

En el navegador:

- Frontend: <http://127.0.0.1:8000/demo/>
- Landing: <http://127.0.0.1:8000/>
- Swagger: <http://127.0.0.1:8000/docs>
- Salud: <http://127.0.0.1:8000/health>

Si `/demo/` devuelve 404, la imagen se construyó sin el frontend; forzar la
recarga de la build:

```bash
docker compose build --no-cache api
docker compose up -d
```

### A4. Probar el flujo completo en el frontend

1. En `/demo/`, subir `data/ejemplos/cv_ejemplo.pdf` (CV sintético, sin datos
   personales).
2. Abrir `data/ejemplos/oferta_ejemplo.txt` y copiar todo su contenido en el
   campo de la oferta (tiene 134 palabras; la interfaz exige al menos 50).
3. Presionar **Analizar**.

Resultado esperado con el scorer por defecto (`heuristico`):

- `puntaje_ats`: **100**
- `puntaje_match`: **100** — nivel **muy bueno**
- Requisitos obligatorios: **5/7**
- Requisitos deseables: **0/3**

La interfaz no tiene selector de `scorer`: usa `heuristico` por defecto. El
dashboard muestra el puntaje de match, el scorer usado, advertencias si hay
posible keyword stuffing o si el puntaje supera el cap, el radar/barras de
dimensiones, requisitos faltantes, evidencia de habilidades, detalles técnicos y
las acciones para descargar el JSON o abrir Swagger.

### A5. Probar la API por consola

Con el contenedor corriendo:

```bash
curl -sS -X POST http://127.0.0.1:8000/api/v1/analyze-cv \
  -F "cv=@data/ejemplos/cv_ejemplo.pdf;type=application/pdf" \
  -F "oferta=<data/ejemplos/oferta_ejemplo.txt" \
  -F "scorer=heuristico" | python3 -m json.tool
```

Debe devolver HTTP 200, `puntaje_ats=100`, `puntaje_match=100` y
`metadatos.scorer="heuristico"`.

Para comparar con Ridge (opción experimental):

```bash
curl -sS -X POST http://127.0.0.1:8000/api/v1/analyze-cv \
  -F "cv=@data/ejemplos/cv_ejemplo.pdf;type=application/pdf" \
  -F "oferta=<data/ejemplos/oferta_ejemplo.txt" \
  -F "scorer=ridge" | python3 -m json.tool
```

Con `ridge` el `puntaje_match` esperado es **59.9** y
`metadatos.scorer="ridge"`; ese scorer no aplica `cap_match`.

### A6. Probar OCR con un PDF escaneado (si los PDFs locales están presentes)

```bash
curl -sS -X POST http://127.0.0.1:8000/api/v1/analyze-cv \
  -F "cv=@data/benchmarks/pdfs_reales/cv (1038).pdf;type=application/pdf" \
  -F "oferta=<data/ejemplos/oferta_ejemplo.txt" \
  -F "scorer=heuristico" | python3 -m json.tool
```

Debe devolver HTTP 200 con:

- `dimensiones.parseabilidad.fuente_texto`: `"ocr_fallback"`
- `dimensiones.parseabilidad.requirio_ocr`: `true`
- `dimensiones.parseabilidad.advertencia_ats`: mensaje de advertencia ATS

Tarda más que un PDF con texto normal. Si el OCR no alcanza el umbral de texto
útil, la API responde `422` con `PDF_SIN_TEXTO`.

### A7. Verificar tests y evaluación A4

Los tests no necesitan el contenedor levantado; se pueden correr en una segunda
terminal:

```bash
cd /home/sofia/CV-Decoder
uv run pytest -q
```

Resultado esperado: **137 passed**.

Subconjunto de A y OCR (en una sola línea; si se copia con `\` multilínea,
asegurarse de que no queden espacios después de la barra):

```bash
uv run pytest tests/test_learned_scorer.py tests/test_train_meta_scorer.py tests/test_eval_meta_scorer.py tests/test_ocr.py tests/test_eval_ocr.py tests/test_api.py -q
```

Resultado esperado: **51 passed**.

La evaluación final A4 **ya se ejecutó una única vez**; no repetirla. Solo
verificar la integridad del test congelado:

```bash
sha256sum data/benchmarks/test_final.csv
uv run python scripts/eval_meta_scorer.py \
  --test-final data/benchmarks/test_final.csv --solo-validar
```

El hash debe ser
`5ac74911b663110e86f692d15e87d615a585359fbef9c83894303a5860c43fa5`
y la validación debe terminar con `test_final válido para el protocolo.`.
El reporte local de resultados está en
`models/meta_scorer_eval_report.json`.

### A8. Detener Docker

```bash
docker compose down
```

Para borrar también la imagen local (opcional):

```bash
docker compose down --rmi local
```

---

## Opción B — Local con `uv` y Node (sin Docker)

En esta máquina Node y `uv` ya están instalados; Tesseract local no, así que
para probar OCR real usar la Opción A o instalar los paquetes de Tesseract.

### B1. Dependencias Python

```bash
cd /home/sofia/CV-Decoder
uv sync --extra dev --frozen
```

### B2. Modelo NER

```bash
uv run python scripts/download_model.py
```

### B3. Compilar el frontend

```bash
cd frontend
npm install
npm run build
cd ..
```

Esto genera la build en `docs/demo/` (carpeta ignorada por Git). Si `npm install`
ya se corrió antes, alcanza con `npm run build`.

### B4. Levantar API + landing + frontend en un solo proceso

```bash
uv run python scripts/serve_demo.py --no-reload
```

Dejar esa terminal abierta. Abrir en el navegador:

- Frontend: <http://127.0.0.1:8000/demo/>
- Landing: <http://127.0.0.1:8000/>
- Swagger: <http://127.0.0.1:8000/docs>

Para detener el servidor: `Ctrl+C` en esa terminal.

### B5. Probar el frontend

Repetir el paso A4: subir `data/ejemplos/cv_ejemplo.pdf`, pegar el contenido de
`data/ejemplos/oferta_ejemplo.txt` y presionar **Analizar**.

Resultado esperado: ATS **100**, match **100** (`heuristico` por defecto), 5/7
obligatorios y 0/3 deseables. No hay selector de `scorer` en el frontend; para
probar `ridge` (experimental, match 59.9) usar Swagger o `curl` como en A5.

### B6. Modo desarrollo con recarga en caliente (opcional)

Terminal 1:

```bash
cd /home/sofia/CV-Decoder
uv run python scripts/serve_demo.py
```

Terminal 2:

```bash
cd /home/sofia/CV-Decoder/frontend
npm run dev
```

Abrir <http://127.0.0.1:5173> (Vite redirige `/api`, `/health` y `/docs` al
backend en el puerto 8000). En modo desarrollo no hace falta `npm run build`.

### B7. OCR local (opcional)

Para usar OCR fuera de Docker hay que instalar Tesseract con inglés y español:

```bash
sudo apt-get update
sudo apt-get install -y tesseract-ocr tesseract-ocr-eng tesseract-ocr-spa
```

Después levantar la API normalmente (B4) y probar el PDF escaneado como en A6.
Los tests de OCR usan mocks/binarios según el entorno y ya pasan en la suite.

---

## Problemas frecuentes

| Síntoma | Causa / solución |
|---|---|
| `/demo/` da 404 | Falta `npm run build` en `frontend/` (local) o la imagen Docker quedó vieja; correr `docker compose build --no-cache api && docker compose up -d`. |
| `No se encontró el modelo de entidades` | Ejecutar `uv run python scripts/download_model.py`. |
| `No se encontró el meta-modelo Ridge` | Estar en la rama `mejoras-suppia` con el último commit; los `.joblib` están versionados. Si faltan, `git pull` o reentrenar con `uv run python scripts/train_meta_scorer.py` (requiere datos locales). |
| El botón **Analizar** está deshabilitado | Falta PDF, o la oferta tiene menos de 50 palabras; usar `data/ejemplos/oferta_ejemplo.txt` (134 palabras). |
| Error `422 PDF_SIN_TEXTO` | El PDF escaneado no pudo recuperarse con OCR; verificar Tesseract o usar Docker. |
| `bash: tests/test_...: Permiso denegado` | El comando multilínea se pegó con espacios después de `\`; usar la versión en una sola línea de A7. |
| `puerto 8000 ocupado` | Detener otro servidor o usar `--port 8080` en `serve_demo.py` y abrir ese puerto; en Docker liberar el puerto con `docker compose down`. |
| La página carga pero el análisis falla | Confirmar que la API esté corriendo (`/health`) y que se abrió desde el mismo servidor que sirve `/demo/`. |
| No hay archivos en `docs/demo/` | Es normal antes de compilar: se genera con `npm run build` o dentro de la imagen Docker. |

---

## Resumen mínimo para ver el frontend ahora

Si ya tenés el modelo NER descargado y Docker funcionando:

```bash
cd /home/sofia/CV-Decoder
docker compose up --build -d
curl -fsS http://127.0.0.1:8000/health
```

Abrir <http://127.0.0.1:8000/demo/>, subir
`data/ejemplos/cv_ejemplo.pdf`, pegar el texto de
`data/ejemplos/oferta_ejemplo.txt` y presionar **Analizar**.

Para detenerlo:

```bash
docker compose down
```
