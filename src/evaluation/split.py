"""Split estratificado de pares CV-oferta en calibración y test.

Reglas que protege este módulo:

- **Un CV no puede estar en los dos splits.** Se agrupa por ``cv_id`` (o por el
  hash del texto si falta) y se asignan grupos completos. Así el test no se
  contamina con pares del mismo CV usados para calibrar.
- **La distribución de notas se conserva.** Se estratifica por si el CV tiene
  algún par "bueno" (nota >= 20) y por la banda de su mejor nota. Sin esto, un
  sorteo simple podía dejar el test sin pares buenos.
- **El split es reproducible.** La semilla por defecto es 42.

El objetivo se expresa en filas (por defecto 30 calibración / 20 test), no en
cantidad de CVs. Si los grupos tienen tamaños distintos, el resultado puede
quedar a pocas filas del objetivo; el script informa la diferencia.
"""

from __future__ import annotations

import hashlib
import random
from collections import defaultdict
from dataclasses import dataclass, field

UMBRAL_BUENO = 20.0
SPLITS = ("calibracion", "test")


@dataclass
class ResultadoSplit:
    """Split calculado, con trazabilidad para poder revisarlo antes de escribir."""

    filas: list[dict]
    calibracion: list[dict] = field(default_factory=list)
    test: list[dict] = field(default_factory=list)
    cv_calibracion: set[str] = field(default_factory=set)
    cv_test: set[str] = field(default_factory=set)

    def resumen(self) -> dict:
        def _resumen(filas: list[dict]) -> dict:
            notas = [float(f["puntaje_humano"]) for f in filas]
            return {
                "pares": len(filas),
                "cvs": len({_grupo(f) for f in filas}),
                "buenos": sum(1 for n in notas if n >= UMBRAL_BUENO),
                "aleatorios": sum(1 for n in notas if n < UMBRAL_BUENO),
                "nota_min": min(notas) if notas else None,
                "nota_max": max(notas) if notas else None,
                "nota_mediana": sorted(notas)[len(notas) // 2] if notas else None,
            }

        return {
            "calibracion": _resumen(self.calibracion),
            "test": _resumen(self.test),
            "solapamiento_cvs": sorted(self.cv_calibracion & self.cv_test),
        }


def _grupo(fila: dict) -> str:
    cv_id = (fila.get("cv_id") or "").strip()
    if cv_id:
        return cv_id
    texto = (fila.get("cv_texto") or "").encode("utf-8")
    return "cv_" + hashlib.sha1(texto).hexdigest()[:12]


def _banda(nota: float) -> str:
    if nota < 20:
        return "0-19"
    if nota < 40:
        return "20-39"
    if nota < 60:
        return "40-59"
    if nota < 80:
        return "60-79"
    return "80-100"


def _estrato(grupo: list[dict]) -> tuple[str, str]:
    notas = [float(f["puntaje_humano"]) for f in grupo]
    tiene_bueno = any(nota >= UMBRAL_BUENO for nota in notas)
    return (
        "con_bueno" if tiene_bueno else "solo_aleatorio",
        _banda(max(notas)),
    )


def _repartir_objetivo(
    estratos: dict[tuple[str, str], list[list[dict]]],
    objetivo: int,
    total_filas: int,
) -> dict[tuple[str, str], int]:
    """Reparte las filas objetivo entre estratos con el método del resto mayor."""
    if total_filas == 0:
        return {clave: 0 for clave in estratos}

    cuotas: dict[tuple[str, str], int] = {}
    restos: list[tuple[float, tuple[str, str]]] = []
    for clave, grupos in estratos.items():
        filas = sum(len(g) for g in grupos)
        exacto = objetivo * filas / total_filas
        cuotas[clave] = int(exacto)
        restos.append((exacto - int(exacto), clave))

    faltan = objetivo - sum(cuotas.values())
    for _, clave in sorted(restos, reverse=True)[:faltan]:
        cuotas[clave] += 1
    return cuotas


def asignar_split(
    filas: list[dict],
    *,
    calibracion: int = 30,
    test: int = 20,
    semilla: int = 42,
) -> ResultadoSplit:
    """Devuelve las mismas filas con la columna ``split`` asignada.

    ``filas`` tiene que traer ``puntaje_humano`` numérico. No se modifica la
    lista de entrada: se copian los diccionarios.
    """
    if calibracion < 0 or test < 0:
        raise ValueError("Los tamaños de calibración y test no pueden ser negativos.")
    if calibracion == 0 or test == 0:
        raise ValueError("Calibración y test necesitan al menos una fila.")

    copias = [dict(fila) for fila in filas]
    for fila in copias:
        nota = fila.get("puntaje_humano")
        if nota is None or not str(nota).strip():
            raise ValueError(
                f"El par {fila.get('par_id', '?')} no tiene puntaje_humano válido."
            )
        try:
            fila["puntaje_humano"] = float(nota)
        except (TypeError, ValueError) as error:
            raise ValueError(
                f"El par {fila.get('par_id', '?')} no tiene puntaje_humano válido."
            ) from error

    total = len(copias)
    if calibracion + test > total:
        raise ValueError(
            f"Se piden {calibracion + test} filas pero hay {total} pares disponibles."
        )

    grupos: dict[str, list[dict]] = defaultdict(list)
    for fila in copias:
        grupos[_grupo(fila)].append(fila)

    por_estrato: dict[tuple[str, str], list[list[dict]]] = defaultdict(list)
    for grupo in grupos.values():
        por_estrato[_estrato(grupo)].append(grupo)

    generador = random.Random(semilla)
    for estratos in por_estrato.values():
        generador.shuffle(estratos)

    cuotas = _repartir_objetivo(por_estrato, calibracion, total)
    elegidos: list[list[dict]] = []
    elegidos_ids: set[int] = set()

    # Primera pasada: respetar la cuota de cada estrato sin pasarse demasiado.
    for clave in sorted(por_estrato):
        objetivo = cuotas.get(clave, 0)
        if objetivo <= 0:
            continue
        acumulado = 0
        for grupo in por_estrato[clave]:
            if acumulado == 0 or acumulado + len(grupo) <= objetivo:
                elegidos.append(grupo)
                elegidos_ids.add(id(grupo))
                acumulado += len(grupo)

    # Segunda pasada: completar el objetivo con los grupos que quedaron. Se usa
    # una mochila 0/1 por tamaño para acercarse lo máximo posible sin pasarse.
    restantes = [
        grupo
        for clave in sorted(por_estrato)
        for grupo in por_estrato[clave]
        if id(grupo) not in elegidos_ids
    ]
    generador.shuffle(restantes)
    filas_elegidas = sum(len(g) for g in elegidos)
    capacidad = max(0, calibracion - filas_elegidas)
    if capacidad and restantes:
        alcanzable: dict[int, list[int]] = {0: []}
        for indice, grupo in enumerate(restantes):
            tam = len(grupo)
            for subtotal, indices in list(alcanzable.items()):
                nuevo = subtotal + tam
                if nuevo <= capacidad and nuevo not in alcanzable:
                    alcanzable[nuevo] = indices + [indice]
        mejor = max(alcanzable)
        for indice in alcanzable[mejor]:
            grupo = restantes[indice]
            elegidos.append(grupo)
            elegidos_ids.add(id(grupo))

    calibracion_filas = [fila for grupo in elegidos for fila in grupo]
    test_filas = [fila for grupo in grupos.values() if id(grupo) not in elegidos_ids for fila in grupo]

    for fila in calibracion_filas:
        fila["split"] = "calibracion"
    for fila in test_filas:
        fila["split"] = "test"

    return ResultadoSplit(
        filas=copias,
        calibracion=calibracion_filas,
        test=test_filas,
        cv_calibracion={_grupo(f) for f in calibracion_filas},
        cv_test={_grupo(f) for f in test_filas},
    )
