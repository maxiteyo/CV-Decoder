"""Entrena el meta-modelo supervisado (Entregable A3).

Fuentes de entrenamiento:
  - data/benchmarks/pares_calificados.csv (50 pares originales)
  - data/benchmarks/externo/pares_externos.csv (30 pares de validación)

La validación cruzada agrupa por CV para evitar fuga de datos. Se comparan
Ridge, con búsqueda de alpha, y un Random Forest de profundidad acotada.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import joblib
import numpy as np
from scipy.stats import pearsonr, spearmanr
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.model_selection import GroupKFold, GridSearchCV, cross_val_predict
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src import config
from src.models.learned_scorer import (
    NOMBRES_FEATURES,
    extraer_caracteristicas,
)

ALPHAS_RIDGE = (0.01, 0.1, 1.0, 10.0, 100.0, 1000.0)
FUENTES_DEFECTO = (
    config.BENCHMARKS_DIR / "pares_calificados.csv",
    config.BENCHMARKS_DIR / "externo" / "pares_externos.csv",
)


def _leer_pares(rutas: list[Path]) -> list[dict]:
    filas: list[dict] = []
    for indice, ruta in enumerate(rutas):
        if not ruta.exists():
            raise FileNotFoundError(f"No existe {ruta}")
        with open(ruta, encoding="utf-8", newline="") as handle:
            for fila in csv.DictReader(handle):
                cv_texto = (fila.get("cv_texto") or "").strip()
                oferta_texto = (fila.get("oferta_texto") or "").strip()
                nota = (fila.get("puntaje_humano") or "").strip()
                if not cv_texto or not oferta_texto or not nota:
                    continue
                fila = dict(fila)
                fila["_fuente"] = indice
                fila["_ruta_fuente"] = str(ruta)
                filas.append(fila)
    if not filas:
        raise ValueError("No hay pares válidos en las fuentes indicadas.")
    return filas


def _grupo_cv(fila: dict) -> str:
    cv_id = (fila.get("cv_id") or "").strip()
    if cv_id:
        return cv_id
    return hashlib.sha1(fila["cv_texto"].encode("utf-8")).hexdigest()[:16]


def construir_dataset(filas: list[dict]) -> tuple[np.ndarray, np.ndarray, list[str], list[dict]]:
    X: list[list[float]] = []
    y: list[float] = []
    grupos: list[str] = []
    metadatos: list[dict] = []
    for fila in filas:
        features = extraer_caracteristicas(
            fila["cv_texto"], fila["oferta_texto"]
        )
        X.append([features[nombre] for nombre in NOMBRES_FEATURES])
        y.append(float(fila["puntaje_humano"]))
        grupo = _grupo_cv(fila)
        grupos.append(grupo)
        metadatos.append(
            {
                "par_id": fila.get("par_id", ""),
                "cv_id": grupo,
                "fuente": fila.get("_ruta_fuente", ""),
                "puntaje_humano": float(fila["puntaje_humano"]),
            }
        )
    return np.asarray(X, dtype=float), np.asarray(y, dtype=float), grupos, metadatos


def metricas(y_real: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    mae = float(mean_absolute_error(y_real, y_pred))
    rmse = float(math.sqrt(mean_squared_error(y_real, y_pred)))
    if len(set(np.asarray(y_real).round(8))) < 2 or len(set(np.asarray(y_pred).round(8))) < 2:
        rho = float("nan")
        pearson = float("nan")
    else:
        rho = float(spearmanr(y_real, y_pred)[0])
        pearson = float(pearsonr(y_real, y_pred)[0])
    return {
        "spearman": round(rho, 4),
        "pearson": round(pearson, 4),
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
    }


def pipeline_ridge(alpha: float) -> Pipeline:
    return Pipeline(
        [
            ("scaler", StandardScaler()),
            ("ridge", Ridge(alpha=alpha)),
        ]
    )


def pipeline_arbol() -> Pipeline:
    return Pipeline(
        [
            ("scaler", StandardScaler()),
            (
                "arbol",
                RandomForestRegressor(
                    max_depth=3,
                    n_estimators=50,
                    random_state=config.SEED,
                    n_jobs=1,
                ),
            ),
        ]
    )


def entrenar(
    X: np.ndarray,
    y: np.ndarray,
    grupos: list[str],
    n_splits: int,
) -> dict:
    cv = GroupKFold(n_splits=n_splits)
    busqueda = GridSearchCV(
        pipeline_ridge(1.0),
        {"ridge__alpha": list(ALPHAS_RIDGE)},
        scoring="neg_mean_absolute_error",
        cv=cv,
        n_jobs=1,
        refit=True,
    )
    busqueda.fit(X, y, groups=grupos)
    alpha = float(busqueda.best_params_["ridge__alpha"])
    ridge_final = pipeline_ridge(alpha).fit(X, y)
    ridge_cv_pred = cross_val_predict(
        pipeline_ridge(alpha), X, y, cv=cv, groups=grupos, n_jobs=1
    )

    arbol = pipeline_arbol()
    arbol_cv_pred = cross_val_predict(
        arbol, X, y, cv=cv, groups=grupos, n_jobs=1
    )
    arbol_final = pipeline_arbol().fit(X, y)

    ridge_paso = ridge_final.named_steps["ridge"]
    arbol_paso = arbol_final.named_steps["arbol"]
    coeficientes = {
        nombre: round(float(valor), 6)
        for nombre, valor in zip(NOMBRES_FEATURES, ridge_paso.coef_)
    }
    importancias = {
        nombre: round(float(valor), 6)
        for nombre, valor in zip(NOMBRES_FEATURES, arbol_paso.feature_importances_)
    }

    return {
        "ridge": ridge_final,
        "arbol": arbol_final,
        "alpha": alpha,
        "reporte": {
            "ridge": {
                "alpha": alpha,
                "cv": metricas(y, ridge_cv_pred),
                "coeficientes": coeficientes,
                "intercepto": round(float(ridge_paso.intercept_), 6),
            },
            "arbol": {
                "tipo": "RandomForestRegressor",
                "max_depth": 3,
                "n_estimators": 50,
                "cv": metricas(y, arbol_cv_pred),
                "importancias": importancias,
            },
        },
    }


def _guardar_features_csv(
    ruta: Path, X: np.ndarray, y: np.ndarray, grupos: list[str], metadatos: list[dict]
) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "w", encoding="utf-8", newline="") as handle:
        campos = ["par_id", "cv_id", "fuente", "puntaje_humano", *NOMBRES_FEATURES]
        writer = csv.DictWriter(handle, fieldnames=campos)
        writer.writeheader()
        for fila, valores, nota, grupo in zip(metadatos, X, y, grupos):
            registro = {
                "par_id": fila["par_id"],
                "cv_id": grupo,
                "fuente": fila["fuente"],
                "puntaje_humano": f"{nota:g}",
            }
            registro.update(
                {nombre: f"{valor:g}" for nombre, valor in zip(NOMBRES_FEATURES, valores)}
            )
            writer.writerow(registro)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pares",
        type=Path,
        action="append",
        default=None,
        help="CSV de pares de entrenamiento; repetir para varias fuentes.",
    )
    parser.add_argument("--limite", type=int, default=0, help="Limitar filas para una prueba rápida.")
    parser.add_argument("--n-splits", type=int, default=5)
    parser.add_argument(
        "--features-out",
        type=Path,
        default=config.PROCESSED_DIR / "meta_scorer_train_features.csv",
    )
    parser.add_argument(
        "--modelo-ridge",
        type=Path,
        default=config.MODELS_DIR / "meta_scorer_ridge.joblib",
    )
    parser.add_argument(
        "--modelo-arbol",
        type=Path,
        default=config.MODELS_DIR / "meta_scorer_arbol.joblib",
    )
    parser.add_argument(
        "--reporte",
        type=Path,
        default=config.MODELS_DIR / "meta_scorer_train_report.json",
    )
    args = parser.parse_args()

    rutas = args.pares or list(FUENTES_DEFECTO)
    try:
        filas = _leer_pares(rutas)
        if args.limite:
            filas = filas[: args.limite]
        if len({_grupo_cv(fila) for fila in filas}) < args.n_splits:
            raise ValueError(
                f"Hay {len({_grupo_cv(fila) for fila in filas})} CVs y se piden "
                f"{args.n_splits} folds."
            )
        X, y, grupos, metadatos = construir_dataset(filas)
        entrenamiento = entrenar(X, y, grupos, args.n_splits)
    except (FileNotFoundError, ValueError) as error:
        print(f"No se pudo entrenar: {error}")
        return 1

    for ruta in (args.modelo_ridge, args.modelo_arbol, args.reporte, args.features_out):
        ruta.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(entrenamiento["ridge"], args.modelo_ridge)
    joblib.dump(entrenamiento["arbol"], args.modelo_arbol)
    _guardar_features_csv(args.features_out, X, y, grupos, metadatos)

    reporte = {
        "fecha": date.today().isoformat(),
        "n_pares": int(len(y)),
        "n_cvs": len(set(grupos)),
        "fuentes": [str(ruta) for ruta in rutas],
        "n_splits": args.n_splits,
        "features": list(NOMBRES_FEATURES),
        **entrenamiento["reporte"],
        "nota": (
            "Métricas de validación cruzada agrupada por CV. La evaluación final "
            "se hace una única vez sobre test_final.csv con scripts/eval_meta_scorer.py."
        ),
    }
    args.reporte.write_text(
        json.dumps(reporte, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )

    print(f"Pares: {len(y)} | CVs: {len(set(grupos))} | folds: {args.n_splits}")
    print(f"Ridge alpha={entrenamiento['alpha']}")
    print(f"  CV Ridge: {reporte['ridge']['cv']}")
    print(f"  CV Árbol: {reporte['arbol']['cv']}")
    print("Coeficientes Ridge:")
    for nombre, valor in reporte["ridge"]["coeficientes"].items():
        print(f"  {nombre:34s} {valor:+.4f}")
    print(f"Modelo Ridge: {args.modelo_ridge}")
    print(f"Modelo árbol: {args.modelo_arbol}")
    print(f"Reporte: {args.reporte}")
    print(f"Features: {args.features_out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
