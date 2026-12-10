"""Pruebas del filtro por split del evaluador (mejora #1b)."""

from __future__ import annotations

import sys

import pytest

from src import config

sys.path.insert(0, str(config.ROOT / "scripts"))

import eval_match  # noqa: E402


def _filas() -> list[dict]:
    return [
        {"par_id": "a", "split": "calibracion", "puntaje_humano": "10"},
        {"par_id": "b", "split": "calibracion", "puntaje_humano": "20"},
        {"par_id": "c", "split": "test", "puntaje_humano": "30"},
    ]


def test_filtra_calibracion_y_test():
    filas = _filas()

    assert [f["par_id"] for f in eval_match.filtrar_por_split(filas, "calibracion")] == [
        "a",
        "b",
    ]
    assert [f["par_id"] for f in eval_match.filtrar_por_split(filas, "test")] == ["c"]


def test_split_all_devuelve_todo():
    filas = _filas()
    assert eval_match.filtrar_por_split(filas, "all") == filas


def test_pedir_split_sin_columna_falla():
    filas = [{"par_id": "a", "puntaje_humano": "10"}]

    with pytest.raises(ValueError, match="no tiene columna split"):
        eval_match.filtrar_por_split(filas, "test")


def test_pedir_split_inexistente_falla():
    with pytest.raises(ValueError, match="no tiene filas"):
        eval_match.filtrar_por_split(
            [{"par_id": "a", "split": "calibracion"}], "test"
        )


def test_test_con_menos_de_diez_pares_falla():
    with pytest.raises(ValueError, match="al menos 10"):
        eval_match.validar_test([{"par_id": "a"}] * 9)


def test_test_con_diez_pares_pasa():
    eval_match.validar_test([{"par_id": str(i)} for i in range(10)])
