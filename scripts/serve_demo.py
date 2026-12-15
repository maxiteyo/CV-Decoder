#!/usr/bin/env python3
"""
Sirve la demo completa (landing + frontend Vue + API) en un solo proceso.

Uso:
    uv run python scripts/serve_demo.py
    uv run python scripts/serve_demo.py --port 8080 --no-reload
    uv run python scripts/serve_demo.py --reload   # desarrollo

Luego abrí http://localhost:8000 en el navegador.
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

import uvicorn

# Asegurar que el repo esté en el path
REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT))

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from src.api.main import app as api_app
from src import config

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("serve_demo")

# Rutas de los archivos estáticos
DOCS_DIR = REPO_ROOT / "docs"
DEMO_DIR = DOCS_DIR / "demo"
LANDING = DOCS_DIR / "index.html"
LANDING_ASSETS = DOCS_DIR / "assets"
LANDING_IMGS = DOCS_DIR / "img"


def crear_app() -> FastAPI:
    """Crea la app combinada usando la API como base y añadiendo landing + demo."""
    # Usamos la API app como base: ya trae lifespan, middleware, /api/v1/*,
    # /health, /docs y /openapi.json.
    app = api_app

    # La API define su propio "/" que devuelve JSON. Lo quitamos para que la
    # landing pueda ocupar la raíz (FastAPI resuelve por orden de registro).
    app.router.routes = [
        route
        for route in app.router.routes
        if not (
            getattr(route, "path", None) == "/"
            and "GET" in getattr(route, "methods", set())
        )
    ]

    # Servir la demo Vue bajo /demo
    if DEMO_DIR.exists():
        app.mount("/demo", StaticFiles(directory=DEMO_DIR, html=True), name="demo")
        log.info("Demo Vue montada en /demo")
    else:
        log.warning("No existe %s; corré `npm run build` en frontend/", DEMO_DIR)

    # Estáticos de la landing (CSS e imágenes), para que "/" se vea igual que en
    # GitHub Pages y no como HTML sin estilos.
    if LANDING_ASSETS.exists():
        app.mount("/assets", StaticFiles(directory=LANDING_ASSETS), name="landing-assets")
    if LANDING_IMGS.exists():
        app.mount("/img", StaticFiles(directory=LANDING_IMGS), name="landing-img")

    # Landing en /
    @app.get("/", include_in_schema=False)
    async def landing():
        if LANDING.exists():
            return FileResponse(LANDING)
        return {"error": "Landing no encontrada", "docs": str(DOCS_DIR)}

    return app


# Instancia a nivel de módulo para que `uvicorn ... --reload` pueda importarla.
app = crear_app()


def main() -> int:
    parser = argparse.ArgumentParser(description="Servidor demo CV-Decoder (API + Frontend)")
    parser.add_argument("--host", default="0.0.0.0", help="Host a escuchar")
    parser.add_argument("--port", type=int, default=8000, help="Puerto")
    parser.add_argument("--reload", action="store_true", help="Recarga automática (desarrollo)")
    parser.add_argument("--no-reload", dest="reload", action="store_false", help="Sin recarga (defecto)")
    parser.set_defaults(reload=False)
    args = parser.parse_args()

    # Verificar que el modelo existe
    modelo = config.MODELS_DIR / "ner_dataturks_sm"
    if not modelo.exists():
        log.error("Modelo no encontrado en %s", modelo)
        log.info("Ejecutá: uv run python scripts/download_model.py")
        return 1

    # Verificar build de la demo
    if not DEMO_DIR.exists():
        log.warning("Build de la demo no encontrado en %s", DEMO_DIR)
        log.info("Para generarlo:")
        log.info("  cd frontend && npm install && npm run build")
        log.info("La landing seguirá disponible, pero /demo dará 404")

    log.info("Iniciando servidor en http://%s:%d", args.host, args.port)
    log.info("  Landing:     http://localhost:%d/", args.port)
    log.info("  Demo:        http://localhost:%d/demo/", args.port)
    log.info("  API:         http://localhost:%d/api/v1/analyze-cv", args.port)
    log.info("  Swagger:     http://localhost:%d/docs", args.port)
    log.info("  Health:      http://localhost:%d/health", args.port)

    if args.reload:
        # uvicorn exige un import string cuando se usa --reload.
        uvicorn.run(
            "scripts.serve_demo:app",
            host=args.host,
            port=args.port,
            reload=True,
            log_level="info",
        )
    else:
        uvicorn.run(app, host=args.host, port=args.port, log_level="info")
    return 0


if __name__ == "__main__":
    sys.exit(main())
