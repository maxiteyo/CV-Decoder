"""Descarga el modelo NER desde el release de GitHub y verifica su hash.

El modelo pesa ~12 MB y no se versiona en Git. El release es la fuente única:

    uv run python scripts/download_model.py

Si ``models/ner_dataturks_sm/`` ya existe, no hace nada (salvo ``--forzar``).
El hash SHA-256 se verifica antes de descomprimir: si el archivo llegó
corrupto, el script falla y no deja un modelo a medio instalar.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config

REPO = "maxiteyo/CV-Decoder"
TAG = "v1.0.0-modelo"
ASSET = "ner_dataturks_sm-v1.zip"
URL = f"https://github.com/{REPO}/releases/download/{TAG}/{ASSET}"
SHA256 = "81d3a908bda8ab81c817cc7842ffe3b5067c803f56417213bbfd8f98999a819e"
DESTINO_POR_DEFECTO = config.MODELS_DIR / "ner_dataturks_sm"


def sha256_de(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for bloque in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(bloque)
    return digest.hexdigest()


def descargar(url: str, destino: Path) -> None:
    """Descarga con un progreso simple, sin dependencias externas."""
    with urllib.request.urlopen(url) as respuesta:
        total = int(respuesta.headers.get("Content-Length", 0))
        leido = 0
        with open(destino, "wb") as archivo:
            while True:
                bloque = respuesta.read(256 * 1024)
                if not bloque:
                    break
                archivo.write(bloque)
                leido += len(bloque)
                if total:
                    print(f"\rDescargando: {100 * leido / total:5.1f}%", end="")
    print()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--destino",
        type=Path,
        default=DESTINO_POR_DEFECTO,
        help="Carpeta donde instalar el modelo.",
    )
    parser.add_argument(
        "--forzar",
        action="store_true",
        help="Vuelve a descargar aunque el modelo ya exista.",
    )
    args = parser.parse_args()

    if args.destino.exists() and any(args.destino.iterdir()) and not args.forzar:
        print(f"El modelo ya está en {args.destino}. Usá --forzar para reinstalarlo.")
        return 0

    args.destino.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.destino.parent) as temporal:
        zip_path = Path(temporal) / ASSET
        print(f"Descargando {URL}")
        try:
            descargar(URL, zip_path)
        except Exception as error:  # noqa: BLE001 - mensaje claro para el usuario
            print(f"No se pudo descargar el modelo: {error}")
            return 1

        hash_real = sha256_de(zip_path)
        if hash_real != SHA256:
            print("El hash no coincide: el archivo llegó corrupto o cambió.")
            print(f"  esperado: {SHA256}")
            print(f"  obtenido: {hash_real}")
            return 1

        with zipfile.ZipFile(zip_path) as archivo:
            archivo.extractall(temporal)

        origen = Path(temporal) / "ner_dataturks_sm"
        if not origen.exists():
            print("El ZIP no contiene la carpeta ner_dataturks_sm/.")
            return 1

        if args.destino.exists():
            shutil.rmtree(args.destino)
        shutil.move(str(origen), str(args.destino))

    print(f"Modelo instalado en {args.destino} (sha256 verificado).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
