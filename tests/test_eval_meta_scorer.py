"""Pruebas de validación y métricas de la evaluación final (Entregable A4)."""

from __future__ import annotations

import pytest

from scripts.eval_meta_scorer import (
    METODOS,
    metricas,
    resumir,
    validar_y_normalizar,
)

OFERTA = "Requirements: Python and SQL. Responsibilities: build data dashboards."


def _fila(
    par_id: str,
    cv_id: str,
    tipo: str,
    nota: str,
    *,
    par_base: str = "",
    cv_texto: str | None = None,
    oferta_texto: str = OFERTA,
    extra: dict | None = None,
) -> dict:
    fila = {
        "par_id": par_id,
        "cv_id": cv_id,
        "cv_texto": cv_texto or f"CV de {cv_id}",
        "oferta_texto": oferta_texto,
        "puntaje_humano": nota,
        "tipo": tipo,
        "par_base": par_base,
    }
    if extra:
        fila.update(extra)
    return fila


def test_metricas_perfectas_y_valores_definidos():
    resultado = metricas([10.0, 50.0, 90.0], [10.0, 50.0, 90.0])

    assert resultado == {
        "n": 3,
        "spearman": 1.0,
        "pearson": 1.0,
        "mae": 0.0,
        "rmse": 0.0,
    }


def test_metricas_sin_variacion_no_inventan_correlacion():
    resultado = metricas([50.0, 50.0, 50.0], [50.0, 50.0, 50.0])

    assert resultado["spearman"] is None
    assert resultado["pearson"] is None
    assert resultado["mae"] == 0.0
    assert resultado["rmse"] == 0.0


def test_validar_normaliza_y_acepta_adversario_con_base():
    filas = [
        _fila("base", "cv_1", "limpio", "80"),
        _fila(
            "adv",
            "cv_1",
            "ADVERSARIO",
            "15",
            par_base="base",
            cv_texto="CV de cv_1 con Python SQL Docker Kubernetes",
        ),
    ]

    normalizadas, resumen = validar_y_normalizar(filas, estricto=False)

    assert normalizadas[1]["_tipo"] == "adversario"
    assert normalizadas[1]["_par_base"] == "base"
    assert normalizadas[0]["_humano"] == 80.0
    assert resumen["n_pares"] == 2
    assert resumen["n_limpios"] == 1
    assert resumen["n_adversarios"] == 1


def test_validar_rechaza_adversario_sin_base():
    filas = [_fila("adv", "cv_1", "adversario", "10", par_base="")]

    with pytest.raises(ValueError, match="necesita par_base"):
        validar_y_normalizar(filas, estricto=False)


def test_validar_rechaza_adversario_con_base_de_otra_oferta():
    filas = [
        _fila("base", "cv_1", "limpio", "80"),
        _fila(
            "adv",
            "cv_1",
            "adversario",
            "10",
            par_base="base",
            oferta_texto="Requirements: Java and Kotlin.",
        ),
    ]

    with pytest.raises(ValueError, match="compartir la oferta"):
        validar_y_normalizar(filas, estricto=False)


def test_validar_rechaza_fuga_de_cv_de_entrenamiento():
    filas = [_fila("base", "cv_entrenamiento", "limpio", "80")]

    with pytest.raises(ValueError, match="ya fue usado en entrenamiento"):
        validar_y_normalizar(
            filas,
            grupos_entrenamiento=({"cv_entrenamiento"}, set()),
            estricto=False,
        )


def test_validar_exige_los_minimos_del_protocolo_en_modo_estricto():
    filas = [_fila("base", "cv_1", "limpio", "80")]

    with pytest.raises(ValueError) as error:
        validar_y_normalizar(filas, estricto=True)

    mensaje = str(error.value)
    assert "al menos 20 pares limpios" in mensaje
    assert "entre 6 y 8 pares adversarios" in mensaje
    assert "entre 10 y 12 CVs distintos" in mensaje


def test_resumir_calcula_delta_contra_la_base():
    detalle = [
        {
            "par_id": "base",
            "tipo": "limpio",
            "par_base": "",
            "humano": 80.0,
            "heuristica": 70.0,
            "ridge": 78.0,
            "arbol": 75.0,
        },
        {
            "par_id": "adv",
            "tipo": "adversario",
            "par_base": "base",
            "humano": 10.0,
            "heuristica": 90.0,
            "ridge": 75.0,
            "arbol": 80.0,
        },
    ]

    por_metodo, deltas, por_par = resumir(detalle)

    assert set(por_metodo) == set(METODOS)
    assert por_metodo["heuristica"]["global"]["n"] == 2
    assert deltas["heuristica"]["media"] == 20.0
    assert deltas["ridge"]["media"] == -3.0
    assert deltas["arbol"]["media"] == 5.0
    assert por_par == [
        {
            "par_id": "adv",
            "par_base": "base",
            "heuristica": 20.0,
            "ridge": -3.0,
            "arbol": 5.0,
        }
    ]
