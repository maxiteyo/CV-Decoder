"""Pruebas de las anclas de calibración de similitud."""

from __future__ import annotations

import json

import pytest

from src import config
from src.models.calibration import (
    PISO_ESCALA,
    Anclas,
    calcular_anclas,
    calibrar,
    cargar_anclas,
)


def test_coseno_0226_no_da_100():
    """El caso que marcó el profesor: 0.226 ya no se aplasta en 100."""
    anclas = Anclas(a0=0.0, a1=0.0371, a2=0.0459, a3=PISO_ESCALA)

    puntaje = calibrar(0.226, anclas)

    assert 90.0 < puntaje < 100.0
    assert puntaje < calibrar(0.4, anclas)
    assert calibrar(0.4, anclas) <= 100.0


def test_mapeo_es_monotono():
    anclas = Anclas(a0=0.0, a1=0.03, a2=0.05, a3=0.16)
    valores = [0.0, 0.01, 0.03, 0.04, 0.05, 0.08, 0.16, 0.2, 0.3, 0.6]

    puntajes = [calibrar(v, anclas) for v in valores]

    assert puntajes == sorted(puntajes)
    assert all(0.0 <= p <= 100.0 for p in puntajes)


def test_anclas_usan_maximo_aleatorio_y_mediana_de_buenos():
    anclas = calcular_anclas(
        cosenos_aleatorios=[0.001, 0.01, 0.03],
        cosenos_buenos=[0.04, 0.05, 0.07],
        split="calibracion",
    )

    assert anclas.a1 == pytest.approx(0.03)
    assert anclas.a2 == pytest.approx(0.05)
    assert anclas.a3 == pytest.approx(PISO_ESCALA)
    assert anclas.split == "calibracion"


def test_anclas_mantienen_el_orden_aunque_haya_pocos_datos():
    anclas = calcular_anclas(
        cosenos_aleatorios=[0.02],
        cosenos_buenos=[0.021],
        coseno_max=0.021,
    )

    assert anclas.a2 > anclas.a1
    assert anclas.a3 >= anclas.a2
    assert anclas.a3 >= PISO_ESCALA


def test_anclas_versionadas_tienen_trazabilidad():
    anclas = cargar_anclas(config.CALIBRATION_PATH)

    assert anclas is not None
    assert anclas.split
    assert anclas.fuente
    assert anclas.fecha
    assert anclas.n_aleatorios > 0
    assert anclas.n_buenos > 0
    assert 0 < anclas.a1 < anclas.a2 < anclas.a3


def test_cargar_anclas_inexistente_devuelve_none(tmp_path):
    assert cargar_anclas(tmp_path / "no-existe.json") is None


def test_cargar_anclas_ignora_json_roto(tmp_path):
    ruta = tmp_path / "calibracion.json"
    ruta.write_text("{ no es json", encoding="utf-8")
    assert cargar_anclas(ruta) is None


def test_json_versionado_es_valido():
    datos = json.loads(config.CALIBRATION_PATH.read_text(encoding="utf-8"))
    assert {"a1", "a2", "a3", "split", "fuente", "fecha"} <= set(datos)
