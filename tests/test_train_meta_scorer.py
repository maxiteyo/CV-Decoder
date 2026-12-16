"""Pruebas del entrenamiento del meta-modelo supervisado (Entregable A3)."""

from __future__ import annotations

import math

import numpy as np

from scripts.train_meta_scorer import (
    ALPHAS_RIDGE,
    entrenar,
    metricas,
    pipeline_arbol,
    pipeline_ridge,
)
from src.models.learned_scorer import NOMBRES_FEATURES


def _datos_sinteticos(n_grupos: int = 6, por_grupo: int = 4):
    generador = np.random.default_rng(42)
    X: list[list[float]] = []
    y: list[float] = []
    grupos: list[str] = []
    for grupo in range(n_grupos):
        for _ in range(por_grupo):
            vector = generador.uniform(0.0, 1.0, size=len(NOMBRES_FEATURES))
            X.append(vector.tolist())
            y.append(
                15.0
                + 55.0 * vector[0]
                + 20.0 * vector[3]
                + 8.0 * vector[5]
                + generador.normal(0.0, 2.0)
            )
            grupos.append(f"cv_{grupo}")
    return np.asarray(X, dtype=float), np.asarray(y, dtype=float), grupos


def test_metricas_perfectas():
    resultado = metricas(np.asarray([10.0, 50.0, 90.0]), np.asarray([10.0, 50.0, 90.0]))

    assert resultado["spearman"] == 1.0
    assert resultado["pearson"] == 1.0
    assert resultado["mae"] == 0.0
    assert resultado["rmse"] == 0.0


def test_pipelines_ajustan_sin_errores():
    X, y, _ = _datos_sinteticos()

    ridge = pipeline_ridge(1.0).fit(X, y)
    arbol = pipeline_arbol().fit(X, y)

    assert ridge.predict(X).shape == y.shape
    assert arbol.predict(X).shape == y.shape
    assert np.all(np.isfinite(ridge.predict(X)))
    assert np.all(np.isfinite(arbol.predict(X)))


def test_entrenar_devuelve_modelos_reporte_y_coeficientes():
    X, y, grupos = _datos_sinteticos(n_grupos=6, por_grupo=4)

    resultado = entrenar(X, y, grupos, n_splits=3)

    assert set(resultado) == {"ridge", "arbol", "alpha", "reporte"}
    assert resultado["alpha"] in ALPHAS_RIDGE
    reporte = resultado["reporte"]
    assert set(reporte) == {"ridge", "arbol"}
    assert set(reporte["ridge"]) == {"alpha", "cv", "coeficientes", "intercepto"}
    assert set(reporte["arbol"]) == {
        "tipo",
        "max_depth",
        "n_estimators",
        "cv",
        "importancias",
    }
    assert set(reporte["ridge"]["coeficientes"]) == set(NOMBRES_FEATURES)
    assert set(reporte["arbol"]["importancias"]) == set(NOMBRES_FEATURES)
    for clave in ("spearman", "pearson", "mae", "rmse"):
        assert math.isfinite(reporte["ridge"]["cv"][clave])
        assert math.isfinite(reporte["arbol"]["cv"][clave])
    assert hasattr(resultado["ridge"], "predict")
    assert hasattr(resultado["arbol"], "predict")
