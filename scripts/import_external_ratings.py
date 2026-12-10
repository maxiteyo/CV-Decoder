"""Importa una o más planillas ciegas y arma el CSV de validación externa.

Uso:
    uv run python scripts/import_external_ratings.py \\
      --candidatos data/benchmarks/externo/candidatos.csv \\
      --entrada data/benchmarks/externo/planilla_ciega_completada.csv

Con dos calificadores:

    uv run python scripts/import_external_ratings.py \\
      --candidatos data/benchmarks/externo/candidatos.csv \\
      --entrada externo_1.csv --entrada externo_2.csv \\
      --salida data/benchmarks/externo/pares_externos.csv

Si el calificador usó una escala 1–10, pasá ``--escala-max 10`` y el script
normaliza a 0–100. Si hay dos planillas, promedia las notas y reporta Spearman y
diferencia absoluta media entre calificadores. El resultado no se usa para
recalibrar.
"""

from __future__ import annotations

import argparse
import csv
import statistics
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config  # noqa: E402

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


def _leer_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _nota(valor: str, par_id: str, escala_max: float = 100.0) -> float:
    if escala_max <= 0:
        raise ValueError("La escala máxima debe ser mayor que cero.")
    texto = (valor or "").strip().replace(",", ".")
    if not texto:
        raise ValueError(f"Falta puntaje_humano en {par_id}.")
    try:
        nota = float(texto)
    except ValueError as error:
        raise ValueError(f"puntaje_humano inválido en {par_id}: {valor!r}.") from error
    if not 0 <= nota <= escala_max:
        raise ValueError(
            f"puntaje_humano fuera de 0–{escala_max:g} en {par_id}: {nota}."
        )
    return nota * 100.0 / escala_max


def cargar_planilla(path: Path, escala_max: float = 100.0) -> dict[str, float]:
    notas = {}
    for fila in _leer_csv(path):
        par_id = (fila.get("par_id") or "").strip()
        if not par_id:
            raise ValueError(f"Hay una fila sin par_id en {path}.")
        if par_id in notas:
            raise ValueError(f"par_id repetido en {path}: {par_id}.")
        notas[par_id] = _nota(
            fila.get("puntaje_humano", ""), par_id, escala_max=escala_max
        )
    if not notas:
        raise ValueError(f"La planilla {path} está vacía.")
    return notas


def acuerdo(planillas: list[dict[str, float]]) -> dict:
    if len(planillas) < 2:
        return {}
    comunes = set(planillas[0])
    for planilla in planillas[1:]:
        comunes &= set(planilla)
    if len(comunes) < 3:
        return {}
    from scipy.stats import spearmanr

    pares = sorted(comunes)
    valores = [[planilla[par] for par in pares] for planilla in planillas]
    rho = float(spearmanr(valores[0], valores[1])[0])
    diferencias = [abs(a - b) for a, b in zip(valores[0], valores[1])]
    return {
        "pares": len(pares),
        "spearman": rho,
        "diferencia_abs_media": float(statistics.mean(diferencias)),
    }


def combinar(
    candidatos: list[dict],
    planillas: list[dict[str, float]],
    calificador: str,
) -> list[dict]:
    ids = {fila["par_id"] for fila in candidatos}
    for planilla in planillas:
        faltan = ids - set(planilla)
        sobran = set(planilla) - ids
        if faltan:
            raise ValueError(f"Faltan {len(faltan)} pares en la planilla: {sorted(faltan)[:5]}")
        if sobran:
            raise ValueError(f"Hay {len(sobran)} pares que no están en candidatos: {sorted(sobran)[:5]}")

    filas = []
    for fila in candidatos:
        notas = [planilla[fila["par_id"]] for planilla in planillas]
        salida = dict(fila)
        salida["puntaje_humano"] = f"{statistics.mean(notas):g}"
        salida["calificador"] = calificador
        salida["fecha"] = date.today().isoformat()
        filas.append(salida)
    return filas


def _escribir(path: Path, filas: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COLUMNAS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(filas)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--candidatos",
        type=Path,
        default=config.BENCHMARKS_DIR / "externo" / "candidatos.csv",
    )
    parser.add_argument(
        "--entrada",
        type=Path,
        action="append",
        required=True,
        help="Planilla ciega completada. Repetir para dos calificadores.",
    )
    parser.add_argument(
        "--salida",
        type=Path,
        default=config.BENCHMARKS_DIR / "externo" / "pares_externos.csv",
    )
    parser.add_argument("--calificador", default="")
    parser.add_argument(
        "--escala-max",
        type=float,
        default=100.0,
        help="Máximo de la escala usada por el calificador (100 por defecto, 10 si usó 1–10).",
    )
    args = parser.parse_args()

    if not args.candidatos.exists():
        print(f"No existe {args.candidatos}.")
        return 1
    candidatos = _leer_csv(args.candidatos)
    if not candidatos:
        print("El archivo de candidatos está vacío.")
        return 1

    try:
        planillas = [
            cargar_planilla(path, escala_max=args.escala_max) for path in args.entrada
        ]
        calificador = args.calificador or "+".join(
            f"externo_{indice}" for indice in range(1, len(planillas) + 1)
        )
        filas = combinar(candidatos, planillas, calificador)
    except ValueError as error:
        print(f"No se pudo importar: {error}")
        return 1

    _escribir(args.salida, filas)
    resumen = acuerdo(planillas)
    print(f"Escrito: {args.salida} ({len(filas)} pares)")
    print(f"Calificador: {calificador}")
    if resumen:
        print(
            f"Acuerdo entre calificadores: Spearman {resumen['spearman']:.4f} | "
            f"diferencia absoluta media {resumen['diferencia_abs_media']:.2f} "
            f"({resumen['pares']} pares)"
        )
    print("Siguiente paso: evaluar con scripts/eval_match.py --split test.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
