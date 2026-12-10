"""Separa pares CV-oferta en calibración y test (mejora #1).

Uso:
    uv run python scripts/split_pairs.py
    uv run python scripts/split_pairs.py --calibracion 28 --test 22
    uv run python scripts/split_pairs.py --forzar

Por defecto toma ``data/benchmarks/pares_para_calificar.csv``, agrega las
columnas del contrato (``calificador``, ``tipo``, ``split``, ``fecha``) y escribe
``data/benchmarks/pares_calificados.csv``. El archivo de salida queda fuera de
Git porque contiene texto de CVs reales.

El split agrupa por ``cv_id``: todos los pares de un mismo CV caen del mismo
lado. Así el test no comparte CVs con la calibración. También estratifica por
nota para que el test conserve pares buenos y aleatorios.

Si la salida ya trae un ``split``, el script **no la pisa** salvo ``--forzar``.
Eso protege el test una vez congelado.
"""

from __future__ import annotations

import argparse
import csv
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config
from src.evaluation.split import UMBRAL_BUENO, asignar_split

COLUMNAS = [
    "par_id",
    "cv_id",
    "oferta_id",
    "oferta_titulo",
    "cv_texto",
    "oferta_texto",
    "puntaje_humano",
    "calificador",
    "split",
    "tipo",
    "fecha",
    "comentario",
]


def cargar_filas(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def tiene_split(path: Path) -> bool:
    if not path.exists():
        return False
    filas = cargar_filas(path)
    return any((fila.get("split") or "").strip() for fila in filas)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--archivo",
        type=Path,
        default=config.BENCHMARKS_DIR / "pares_para_calificar.csv",
        help="CSV de entrada con puntaje_humano.",
    )
    parser.add_argument(
        "--salida",
        type=Path,
        default=config.BENCHMARKS_DIR / "pares_calificados.csv",
        help="CSV de salida con la columna split.",
    )
    parser.add_argument("--calibracion", type=int, default=30, help="Filas para calibración.")
    parser.add_argument("--test", type=int, default=20, help="Filas para test.")
    parser.add_argument("--semilla", type=int, default=config.SEED)
    parser.add_argument(
        "--forzar",
        action="store_true",
        help="Sobrescribe la salida aunque ya tenga un split congelado.",
    )
    args = parser.parse_args()

    if not args.archivo.exists():
        print(f"No existe {args.archivo}.")
        return 1
    if args.salida.exists() and not args.forzar:
        print(
            f"Ya existe {args.salida}. Si el test está congelado, no lo pises. "
            "Usá --forzar solo para regenerar el split desde cero."
        )
        return 1

    filas = cargar_filas(args.archivo)
    if not filas:
        print("El CSV de entrada está vacío.")
        return 1

    try:
        resultado = asignar_split(
            filas,
            calibracion=args.calibracion,
            test=args.test,
            semilla=args.semilla,
        )
    except ValueError as error:
        print(f"No se pudo armar el split: {error}")
        return 1

    if resultado.cv_calibracion & resultado.cv_test:
        print("Error interno: hay CVs compartidos entre calibración y test.")
        return 1
    if len(resultado.test) < 10:
        print(f"El test tiene {len(resultado.test)} pares; se necesitan al menos 10.")
        return 1

    hoy = date.today().isoformat()
    for fila in resultado.filas:
        fila["calificador"] = (fila.get("calificador") or "").strip() or "equipo"
        nota = float(fila["puntaje_humano"])
        fila["tipo"] = (fila.get("tipo") or "").strip() or (
            "bueno" if nota >= UMBRAL_BUENO else "aleatorio"
        )
        fila["fecha"] = (fila.get("fecha") or "").strip() or hoy
        fila["puntaje_humano"] = f"{nota:g}"

    args.salida.parent.mkdir(parents=True, exist_ok=True)
    with open(args.salida, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNAS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(resultado.filas)

    resumen = resultado.resumen()
    print(f"Escrito: {args.salida}")
    for nombre in ("calibracion", "test"):
        datos = resumen[nombre]
        print(
            f"  {nombre:12s}: {datos['pares']:3d} pares, {datos['cvs']:2d} CVs, "
            f"{datos['buenos']} buenos, {datos['aleatorios']} aleatorios"
        )
    if len(resultado.calibracion) != args.calibracion:
        print(
            f"Aviso: se pidieron {args.calibracion} filas de calibración y quedaron "
            f"{len(resultado.calibracion)} (los CVs son grupos indivisibles)."
        )
    print("Test congelado: no volver a correr este script sin --forzar.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
