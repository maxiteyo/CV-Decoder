"""Calibración monótona de la similitud cruda a un puntaje de 0 a 100.

El coseno TF-IDF en documentos largos no llega a 1 y, además, el techo fijo de
0.16 hacía que cualquier par por encima de ese valor empatara en 100. Eso rompe
el orden justo en la zona que más importa: los pares buenos.

Acá usamos anclas empíricas calculadas **solo con el split de calibración**:

    0    -> 0
    a1   -> 20   (borde superior de los pares aleatorios)
    a2   -> 80   (mediana de los pares buenos)
    a3   -> 95   (máximo observado; el 100 queda como asíntota)

La curva es lineal por tramos hasta ``a3`` y después una asíntota suave. Es
estrictamente creciente: no cambia el orden de los pares (el Spearman queda
igual), pero hace que la escala sea interpretable y que dos cosenos distintos
no se aplasten en 100.

``a3`` nunca baja de ``PISO_ESCALA`` (0.16, el techo histórico). Con pocos pares
el máximo observado puede ser chico (por ejemplo 0.07) y usarlo como ancla
comprimiría toda la escala. El piso conserva la referencia anterior, pero ya no
como corte duro: por encima de él el puntaje sigue subiendo.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from src import config

# Techo histórico del TF-IDF: se usa como piso de la escala, no como corte.
PISO_ESCALA = 0.16

# Umbral de nota humana que separa "aleatorio" de "bueno" en el benchmark.
UMBRAL_BUENO = 20.0


@dataclass(frozen=True)
class Anclas:
    """Puntos de corte de la curva de calibración."""

    a0: float = 0.0
    a1: float = 0.0371
    a2: float = 0.0467
    a3: float = PISO_ESCALA
    split: str = "provisional"
    n_aleatorios: int = 0
    n_buenos: int = 0
    fuente: str = "fallback"
    fecha: str = ""
    umbral_bueno: float = UMBRAL_BUENO

    def to_dict(self) -> dict:
        return asdict(self)


def calcular_anclas(
    cosenos_aleatorios: list[float] | np.ndarray,
    cosenos_buenos: list[float] | np.ndarray,
    coseno_max: float | None = None,
    *,
    split: str = "calibracion",
    fuente: str = "calculadas",
    fecha: str = "",
) -> Anclas:
    """Calcula las anclas con un split de calibración.

    - ``a1``: máximo de los pares aleatorios. Con 41 pares, el P95 dejaba pasar
      dos falsos positivos por encima de 30; el máximo los deja a todos en 20.
    - ``a2``: mediana de los pares buenos (nota humana >= 20).
    - ``a3``: máximo coseno observado, con piso en ``PISO_ESCALA``.
    """
    aleatorios = np.asarray(list(cosenos_aleatorios), dtype=float)
    buenos = np.asarray(list(cosenos_buenos), dtype=float)
    todos = np.concatenate([aleatorios, buenos]) if aleatorios.size or buenos.size else None

    if aleatorios.size:
        a1 = float(np.max(aleatorios))
    else:
        a1 = 0.05

    if buenos.size:
        a2 = float(np.median(buenos))
    else:
        a2 = max(a1 * 1.2, 0.10)

    maximo = float(coseno_max) if coseno_max is not None else float(np.max(todos))
    # Guardas: la curva tiene que ser creciente y no comprimirse con pocos datos.
    a1 = max(0.0, a1)
    a2 = max(a2, a1 * 1.2, 0.01)
    a3 = max(maximo, a2 * 1.5, PISO_ESCALA)

    return Anclas(
        a0=0.0,
        a1=round(a1, 6),
        a2=round(a2, 6),
        a3=round(a3, 6),
        split=split,
        n_aleatorios=int(aleatorios.size),
        n_buenos=int(buenos.size),
        fuente=fuente,
        fecha=fecha,
        umbral_bueno=UMBRAL_BUENO,
    )


def calibrar(valor: float, anclas: Anclas) -> float:
    """Convierte un coseno crudo (0..1) en puntaje 0..100 con las anclas."""
    x = max(0.0, float(valor))
    a0, a1, a2, a3 = anclas.a0, anclas.a1, anclas.a2, anclas.a3
    escala = max(a3 - a2, 1e-9)

    if x <= a0:
        puntaje = 0.0
    elif x <= a1:
        puntaje = 20.0 * (x - a0) / max(a1 - a0, 1e-9)
    elif x <= a2:
        puntaje = 20.0 + 60.0 * (x - a1) / max(a2 - a1, 1e-9)
    elif x <= a3:
        puntaje = 80.0 + 15.0 * (x - a2) / escala
    else:
        # Asíntota: 95 en a3, sin llegar nunca a 100.
        puntaje = 95.0 + 5.0 * (1.0 - math.exp(-(x - a3) / escala))

    return round(min(100.0, max(0.0, puntaje)), 1)


def cargar_anclas(path: Path | None = None) -> Anclas | None:
    """Carga las anclas versionadas. Si no existe el archivo, devuelve None."""
    ruta = path or config.CALIBRATION_PATH
    if not ruta.exists():
        return None
    try:
        datos = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    claves = {
        "a0",
        "a1",
        "a2",
        "a3",
        "split",
        "n_aleatorios",
        "n_buenos",
        "fuente",
        "fecha",
        "umbral_bueno",
    }
    return Anclas(**{k: datos[k] for k in claves if k in datos})


@lru_cache(maxsize=1)
def get_anclas() -> Anclas | None:
    """Anclas cacheadas para no leer el JSON en cada CV."""
    return cargar_anclas()
