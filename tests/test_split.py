"""Pruebas del split calibración/test (mejora #1)."""

from __future__ import annotations

import pytest

from src.evaluation.split import UMBRAL_BUENO, asignar_split


def _filas(n_cvs: int = 15, pares_por_cv: int = 2, buenos: int = 5) -> list[dict]:
    filas = []
    numero = 0
    for cv in range(n_cvs):
        for _ in range(pares_por_cv):
            numero += 1
            nota = 30.0 if cv < buenos else 5.0
            filas.append(
                {
                    "par_id": f"par_{numero:03d}",
                    "cv_id": f"cv_{cv:02d}",
                    "cv_texto": f"Curriculum {cv}",
                    "oferta_texto": f"Oferta {numero}",
                    "puntaje_humano": nota,
                }
            )
    return filas


def test_split_no_mezcla_cvs_y_conserva_todas_las_filas():
    filas = _filas()

    resultado = asignar_split(filas, calibracion=20, test=10, semilla=42)

    assert not resultado.cv_calibracion & resultado.cv_test
    assert len(resultado.calibracion) + len(resultado.test) == len(filas)
    assert {f["par_id"] for f in resultado.filas} == {f["par_id"] for f in filas}
    assert {f["split"] for f in resultado.filas} == {"calibracion", "test"}


def test_split_reproducible_con_la_misma_semilla():
    filas = _filas()

    uno = asignar_split(filas, calibracion=20, test=10, semilla=42)
    otro = asignar_split(filas, calibracion=20, test=10, semilla=42)

    assert [f["split"] for f in uno.filas] == [f["split"] for f in otro.filas]


def test_split_conserva_pares_buenos_en_test():
    filas = _filas(buenos=6)

    resultado = asignar_split(filas, calibracion=16, test=14, semilla=7)

    test_buenos = [
        f for f in resultado.test if float(f["puntaje_humano"]) >= UMBRAL_BUENO
    ]
    calibracion_buenos = [
        f for f in resultado.calibracion if float(f["puntaje_humano"]) >= UMBRAL_BUENO
    ]
    assert test_buenos
    assert calibracion_buenos


def test_split_no_modifica_la_lista_original():
    filas = _filas()
    original = [dict(fila) for fila in filas]

    asignar_split(filas, calibracion=10, test=20, semilla=42)

    assert filas == original
    assert all("split" not in fila for fila in filas)


def test_split_falla_si_no_alcanzan_las_filas():
    with pytest.raises(ValueError, match="pares disponibles"):
        asignar_split(_filas(n_cvs=2, pares_por_cv=1), calibracion=5, test=5)


def test_split_rechaza_nota_humana_invalida():
    filas = _filas(n_cvs=2, pares_por_cv=2)
    filas[0]["puntaje_humano"] = "sin nota"

    with pytest.raises(ValueError, match="puntaje_humano"):
        asignar_split(filas, calibracion=2, test=2)


def test_split_rechaza_tamano_cero():
    with pytest.raises(ValueError, match="al menos una fila"):
        asignar_split(_filas(), calibracion=0, test=10)
