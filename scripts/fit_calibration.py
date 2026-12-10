"""Fase 5 — Ajusta las anclas de calibración con un split de calibración.

Uso:
    uv run python scripts/fit_calibration.py
    uv run python scripts/fit_calibration.py --archivo data/benchmarks/pares_calificados.csv

El CSV tiene que traer ``cv_texto``, ``oferta_texto`` y ``puntaje_humano``. Si
además trae una columna ``split``, se usan solo las filas ``calibracion`` y el
test queda intacto. Sin columna ``split``, usa todas las filas y lo deja
marcado como provisional en el JSON.

Reglas de las anclas:
  - aleatorios: nota humana < 20;
  - buenos:     nota humana >= 20;
  - a1 = máximo de los aleatorios, a2 = mediana de los buenos,
    a3 = máximo observado con piso en 0.16 (ver src/models/calibration.py).

Este script NO mide el resultado: para eso está ``scripts/eval_match.py``.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config
from src.core.diagnostico import analizar
from src.models.calibration import UMBRAL_BUENO, calcular_anclas


def cargar_filas(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--archivo",
        type=Path,
        default=config.pares_path(),
        help="CSV con los pares y la nota humana (por defecto, el que tenga split).",
    )
    parser.add_argument(
        "--salida",
        type=Path,
        default=config.CALIBRATION_PATH,
        help="JSON de anclas a escribir.",
    )
    parser.add_argument(
        "--umbral",
        type=float,
        default=UMBRAL_BUENO,
        help="Nota humana desde la que un par cuenta como bueno.",
    )
    parser.add_argument(
        "--split",
        default="calibracion",
        help="Valor de la columna split que se usa para ajustar.",
    )
    args = parser.parse_args()

    if not args.archivo.exists():
        print(f"No existe {args.archivo}.")
        return

    filas = cargar_filas(args.archivo)
    tiene_split = any((f.get("split") or "").strip() for f in filas)
    if tiene_split:
        filas = [f for f in filas if (f.get("split") or "").strip() == args.split]
        split = args.split
        print(f"Usando split '{args.split}': {len(filas)} pares.")
    else:
        split = "todos (provisional, sin split externo)"
        print(f"El CSV no trae columna split: se usan los {len(filas)} pares.")

    aleatorios: list[float] = []
    buenos: list[float] = []
    for fila in filas:
        humano = (fila.get("puntaje_humano") or "").strip()
        if not humano or not fila.get("cv_texto") or not fila.get("oferta_texto"):
            continue
        try:
            nota = float(humano)
        except ValueError:
            continue
        diagnostico = analizar(fila["cv_texto"], fila["oferta_texto"])
        crudo = float(diagnostico["dimensiones"]["similitud"]["crudo"])
        (buenos if nota >= args.umbral else aleatorios).append(crudo)

    if not aleatorios or not buenos:
        print("Hacen falta pares aleatorios y buenos para calcular las anclas.")
        return

    anclas = calcular_anclas(
        aleatorios,
        buenos,
        split=split,
        fuente=args.archivo.name,
        fecha=date.today().isoformat(),
    )
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(
        json.dumps(anclas.to_dict(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(f"\nAleatorios (nota < {args.umbral:g}): {len(aleatorios)}")
    print(f"Buenos     (nota >= {args.umbral:g}): {len(buenos)}")
    print(
        "Anclas: "
        f"a1={anclas.a1:.4f} (20 pts), "
        f"a2={anclas.a2:.4f} (80 pts), "
        f"a3={anclas.a3:.4f} (95 pts)"
    )
    print(f"Escrito: {args.salida}")


if __name__ == "__main__":
    main()
