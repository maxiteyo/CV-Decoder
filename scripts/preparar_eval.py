"""Reconstruye y verifica el set de evaluación congelado.

Los textos de los CV no se versionan (tienen datos personales). Este script los
regenera desde el pool de PDFs reales y comprueba que coincidan exactamente con
los hashes del `manifest.csv`. Si algo cambió, falla y avisa: el set está
congelado a propósito.

Uso:
    uv run python scripts/preparar_eval.py
    uv run python scripts/preparar_eval.py --verificar   # solo comprueba
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.parsing.pdf_reader import extract_pdf_text

ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "data" / "eval"
POOL = ROOT / "data" / "benchmarks" / "pdfs_reales"


def sha256(texto: str) -> str:
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description="Prepara y verifica el set de evaluación")
    parser.add_argument("--verificar", action="store_true", help="No escribe, solo verifica")
    args = parser.parse_args()

    manifest = EVAL / "manifest.csv"
    if not manifest.exists():
        print(f"Falta {manifest}", file=sys.stderr)
        return 1
    if not POOL.exists():
        print(f"Falta el pool de CVs: {POOL}", file=sys.stderr)
        print("El set necesita los PDFs originales (no se versionan).", file=sys.stderr)
        return 1

    filas = list(csv.DictReader(manifest.open(encoding="utf-8")))
    salida = EVAL / "cvs"
    if not args.verificar:
        salida.mkdir(parents=True, exist_ok=True)

    errores = 0
    for r in filas:
        pdf = POOL / r["cv_origen"]
        if not pdf.exists():
            print(f"  FALTA  {r['par_id']}: {pdf.name}")
            errores += 1
            continue
        texto = extract_pdf_text(str(pdf))
        if sha256(texto) != r["cv_sha256"]:
            print(f"  CAMBIÓ {r['par_id']}: el texto extraído no coincide con el hash congelado")
            errores += 1
            continue
        oferta = EVAL / "ofertas" / r["oferta_archivo"]
        if not oferta.exists():
            print(f"  FALTA  {r['par_id']}: {r['oferta_archivo']}")
            errores += 1
            continue
        if sha256(oferta.read_text(encoding="utf-8")) != r["oferta_sha256"]:
            print(f"  CAMBIÓ {r['par_id']}: la oferta no coincide con el hash congelado")
            errores += 1
            continue
        if not args.verificar:
            (salida / f"{r['par_id']}.txt").write_text(texto, encoding="utf-8")

    if errores:
        print(f"\n{errores} problema(s). El set congelado no se toca: si hace falta "
              f"cambiarlo, subí la versión y volvé a correr todo.", file=sys.stderr)
        return 1

    print(f"OK: {len(filas)} pares verificados contra el manifest congelado.")
    if not args.verificar:
        print(f"Textos de CV escritos en {salida.relative_to(ROOT)}/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
