"""Instala y verifica el proyecto desde un clon limpio (mejora #5c).

Uso:
    uv run python scripts/bootstrap.py
    uv run python scripts/bootstrap.py --sin-tests
    uv run python scripts/bootstrap.py --check

Hace, en orden:

1. verifica Python 3.12 y que ``uv`` esté instalado;
2. sincroniza dependencias con ``uv sync --extra dev --frozen``;
3. descarga el modelo NER del release (con verificación SHA-256);
4. comprueba que el snapshot del diccionario exista;
5. corre ``pytest``.

No necesita activar el entorno virtual: ``uv run`` funciona igual en Linux,
macOS y Windows.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config

MIN_PYTHON = (3, 12)
MIN_HABILIDADES = 500


def verificar_python(version: tuple[int, int] = MIN_PYTHON) -> tuple[bool, str]:
    actual = sys.version_info[:2]
    if actual < version:
        return False, f"Se necesita Python {version[0]}.{version[1]}; tenés {actual[0]}.{actual[1]}."
    return True, f"Python {actual[0]}.{actual[1]} OK."


def verificar_uv() -> tuple[bool, str]:
    ruta = shutil.which("uv")
    if not ruta:
        return False, "No se encontró 'uv'. Instalalo desde https://docs.astral.sh/uv/."
    return True, f"uv OK ({ruta})."


def verificar_lexico(ruta: Path | None = None) -> tuple[bool, str]:
    ruta = ruta or config.ROOT / "src" / "data_loader" / "lexicon_skills.json"
    if not ruta.exists():
        return False, f"No existe el snapshot del diccionario: {ruta}."
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        return False, f"No se pudo leer el diccionario: {error}."
    if not isinstance(datos, list) or len(datos) < MIN_HABILIDADES:
        return False, (
            f"El diccionario tiene {len(datos) if isinstance(datos, list) else '?'} "
            f"habilidades; se esperaban al menos {MIN_HABILIDADES}."
        )
    return True, f"Diccionario OK ({len(datos)} habilidades)."


def _ejecutar(comando: list[str]) -> int:
    print(f"\n$ {' '.join(comando)}")
    try:
        return subprocess.run(comando, cwd=config.ROOT, check=False).returncode
    except OSError as error:
        print(f"No se pudo ejecutar: {error}")
        return 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sin-tests",
        action="store_true",
        help="No corre pytest al final.",
    )
    parser.add_argument(
        "--sin-modelo",
        action="store_true",
        help="No descarga el modelo NER (útil si ya está instalado).",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Solo verifica Python, uv y diccionario; no instala ni descarga nada.",
    )
    args = parser.parse_args()

    print("=== Bootstrap de CV-Decoder ===")
    ok_python, mensaje_python = verificar_python()
    print(mensaje_python)
    ok_uv, mensaje_uv = verificar_uv()
    print(mensaje_uv)
    ok_lexico, mensaje_lexico = verificar_lexico()
    print(mensaje_lexico)

    if not ok_python:
        return 1
    if args.check:
        return 0 if (ok_uv and ok_lexico) else 1
    if not ok_uv or not ok_lexico:
        return 1

    if _ejecutar(["uv", "sync", "--extra", "dev", "--frozen"]) != 0:
        print("Falló 'uv sync'. Revisá el mensaje de arriba.")
        return 1

    if not args.sin_modelo:
        if _ejecutar(["uv", "run", "python", "scripts/download_model.py"]) != 0:
            print("Falló la descarga/verificación del modelo NER.")
            return 1

    if not args.sin_tests:
        if _ejecutar(["uv", "run", "pytest", "-q"]) != 0:
            print("Hay tests en rojo.")
            return 1

    print("\nBootstrap completo. Para levantar la API:")
    print("  uv run uvicorn src.api.main:app --reload")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
