"""Evaluación única del meta-modelo sobre el `test_final.csv` congelado (A4).

Compara el puntaje heurístico actual contra Ridge y el árbol de decisión,
exporta los coeficientes de Ridge y mide cuánto suben los puntajes con
keyword stuffing respecto de la versión limpia de cada par.

Uso:
    uv run python scripts/eval_meta_scorer.py
    uv run python scripts/eval_meta_scorer.py --test-final data/benchmarks/test_final.csv
    uv run python scripts/eval_meta_scorer.py --solo-validar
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

from src import config
from src.core.diagnostico import analizar
from src.models.learned_scorer import NOMBRES_FEATURES, vector_caracteristicas

FUENTES_ENTRENAMIENTO = (
    config.BENCHMARKS_DIR / "pares_calificados.csv",
    config.BENCHMARKS_DIR / "externo" / "pares_externos.csv",
)
METODOS = ("heuristica", "ridge", "arbol")
ETIQUETAS_METODO = {
    "heuristica": "Heurística",
    "ridge": "Ridge",
    "arbol": "Árbol",
}
COLUMNAS_REQUERIDAS = {
    "par_id",
    "cv_id",
    "cv_texto",
    "oferta_texto",
    "puntaje_humano",
    "tipo",
    "par_base",
}


def cargar_filas(ruta: Path) -> list[dict]:
    if not ruta.exists():
        raise FileNotFoundError(f"No existe el archivo: {ruta}")
    with open(ruta, encoding="utf-8", newline="") as handle:
        filas = list(csv.DictReader(handle))
    if not filas:
        raise ValueError(f"El archivo está vacío: {ruta}")
    return filas


def _hash_cv(texto: str) -> str:
    return hashlib.sha256(texto.strip().encode("utf-8")).hexdigest()


def cargar_grupos_entrenamiento(
    rutas: tuple[Path, ...] = FUENTES_ENTRENAMIENTO,
) -> tuple[set[str], set[str]]:
    """Devuelve cv_id y hashes de texto usados para entrenar (control de fuga)."""
    ids: set[str] = set()
    hashes: set[str] = set()
    for ruta in rutas:
        for fila in cargar_filas(ruta):
            cv_id = (fila.get("cv_id") or "").strip()
            if cv_id:
                ids.add(cv_id)
            texto = (fila.get("cv_texto") or "").strip()
            if texto:
                hashes.add(_hash_cv(texto))
    return ids, hashes


def validar_y_normalizar(
    filas: list[dict],
    grupos_entrenamiento: tuple[set[str], set[str]] | None = None,
    *,
    estricto: bool = True,
) -> tuple[list[dict], dict]:
    """Valida el protocolo de `test_final.csv` y normaliza los campos de trabajo."""
    if not filas:
        raise ValueError("El test final no tiene filas.")
    faltantes = COLUMNAS_REQUERIDAS - set(filas[0])
    if faltantes:
        raise ValueError(
            "Faltan columnas en test_final.csv: " + ", ".join(sorted(faltantes))
        )

    errores: list[str] = []
    vistos: dict[str, dict] = {}
    for indice, fila in enumerate(filas, start=1):
        par_id = (fila.get("par_id") or "").strip()
        cv_id = (fila.get("cv_id") or "").strip()
        cv_texto = (fila.get("cv_texto") or "").strip()
        oferta_texto = (fila.get("oferta_texto") or "").strip()
        tipo = (fila.get("tipo") or "").strip().lower()

        if not par_id:
            errores.append(f"Fila {indice}: par_id vacío.")
        elif par_id in vistos:
            errores.append(f"Fila {indice}: par_id duplicado '{par_id}'.")
        else:
            vistos[par_id] = fila

        if not cv_id:
            errores.append(f"Fila {indice}: cv_id vacío.")
        if not cv_texto:
            errores.append(f"Fila {indice}: cv_texto vacío.")
        if not oferta_texto:
            errores.append(f"Fila {indice}: oferta_texto vacío.")
        if tipo not in {"limpio", "adversario"}:
            errores.append(
                f"Fila {indice}: tipo debe ser 'limpio' o 'adversario' (es '{tipo}')."
            )

        try:
            nota = float((fila.get("puntaje_humano") or "").strip())
        except ValueError:
            nota = None
            errores.append(f"Fila {indice}: puntaje_humano no numérico.")
        if nota is not None and not (0.0 <= nota <= 100.0):
            errores.append(f"Fila {indice}: puntaje_humano fuera de 0 a 100.")

        fila["_par_id"] = par_id
        fila["_cv_id"] = cv_id
        fila["_tipo"] = tipo
        fila["_humano"] = nota
        fila["_cv_hash"] = _hash_cv(cv_texto) if cv_texto else ""

    for indice, fila in enumerate(filas, start=1):
        if not fila.get("_cv_id") or not fila.get("_tipo"):
            continue
        if fila["_tipo"] == "limpio":
            if (fila.get("par_base") or "").strip():
                errores.append(
                    f"Fila {indice} ({fila['_par_id']}): un par limpio no debe tener par_base."
                )
            fila["_par_base"] = ""
            continue

        base_id = (fila.get("par_base") or "").strip()
        if not base_id:
            errores.append(
                f"Fila {indice} ({fila['_par_id']}): un adversario necesita par_base."
            )
            continue
        base = vistos.get(base_id)
        if base is None:
            errores.append(
                f"Fila {indice} ({fila['_par_id']}): par_base '{base_id}' no existe."
            )
            continue
        if base.get("_tipo") != "limpio":
            errores.append(
                f"Fila {indice} ({fila['_par_id']}): par_base '{base_id}' no es limpio."
            )
            continue
        if (base.get("_cv_id") or "") != fila["_cv_id"]:
            errores.append(
                f"Fila {indice} ({fila['_par_id']}): el adversario y su base deben compartir cv_id."
            )
        if (base.get("oferta_id") or "").strip() and (fila.get("oferta_id") or "").strip():
            if base["oferta_id"].strip() != fila["oferta_id"].strip():
                errores.append(
                    f"Fila {indice} ({fila['_par_id']}): el adversario y su base deben compartir oferta_id."
                )
        elif (base.get("oferta_texto") or "").strip() != (fila.get("oferta_texto") or "").strip():
            errores.append(
                f"Fila {indice} ({fila['_par_id']}): el adversario y su base deben compartir la oferta."
            )
        fila["_par_base"] = base_id

    if grupos_entrenamiento is not None:
        ids_train, hashes_train = grupos_entrenamiento
        for indice, fila in enumerate(filas, start=1):
            if fila.get("_cv_id") in ids_train:
                errores.append(
                    f"Fila {indice} ({fila.get('_par_id', '')}): cv_id '{fila['_cv_id']}' "
                    "ya fue usado en entrenamiento."
                )
            if fila.get("_cv_hash") in hashes_train:
                errores.append(
                    f"Fila {indice} ({fila.get('_par_id', '')}): el texto del CV "
                    "ya fue usado en entrenamiento."
                )

    limpios = [fila for fila in filas if fila.get("_tipo") == "limpio"]
    adversarios = [fila for fila in filas if fila.get("_tipo") == "adversario"]
    cvs_limpios = {fila.get("_cv_id") for fila in limpios if fila.get("_cv_id")}
    cvs_total = {fila.get("_cv_id") for fila in filas if fila.get("_cv_id")}

    if estricto:
        if len(limpios) < 20:
            errores.append(f"El test final necesita al menos 20 pares limpios; hay {len(limpios)}.")
        if not 6 <= len(adversarios) <= 8:
            errores.append(
                f"El test final necesita entre 6 y 8 pares adversarios; hay {len(adversarios)}."
            )
        if not 10 <= len(cvs_limpios) <= 12:
            errores.append(
                "El test final necesita entre 10 y 12 CVs distintos en los pares "
                f"limpios; hay {len(cvs_limpios)}."
            )

    avisos: list[str] = []
    sin_calificador = [
        fila.get("_par_id", "")
        for fila in filas
        if not (fila.get("calificador") or "").strip()
    ]
    if sin_calificador:
        avisos.append(
            "Pares sin calificador registrado: " + ", ".join(sin_calificador[:8])
            + (" ..." if len(sin_calificador) > 8 else "")
        )

    if errores:
        raise ValueError("test_final inválido:\n- " + "\n- ".join(errores))

    resumen = {
        "n_pares": len(filas),
        "n_limpios": len(limpios),
        "n_adversarios": len(adversarios),
        "n_cvs_limpios": len(cvs_limpios),
        "n_cvs_total": len(cvs_total),
        "calificadores": sorted(
            {
                (fila.get("calificador") or "").strip()
                for fila in filas
                if (fila.get("calificador") or "").strip()
            }
        ),
        "avisos": avisos,
    }
    return filas, resumen


def metricas(y_real: list[float], y_pred: list[float]) -> dict:
    if not y_real:
        return {"n": 0, "spearman": None, "pearson": None, "mae": None, "rmse": None}
    real = np.asarray(y_real, dtype=float)
    pred = np.asarray(y_pred, dtype=float)
    error = real - pred
    mae = float(np.mean(np.abs(error)))
    rmse = float(math.sqrt(float(np.mean(error**2))))
    rho = pearson = None
    if len(real) >= 2 and np.unique(real).size >= 2 and np.unique(pred).size >= 2:
        valor_rho = float(spearmanr(real, pred)[0])
        valor_pearson = float(pearsonr(real, pred)[0])
        if math.isfinite(valor_rho):
            rho = round(valor_rho, 4)
        if math.isfinite(valor_pearson):
            pearson = round(valor_pearson, 4)
    return {
        "n": int(len(real)),
        "spearman": rho,
        "pearson": pearson,
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
    }


def _predecir(modelo, vector: list[float]) -> float:
    valor = float(modelo.predict(np.asarray([vector], dtype=float))[0])
    return round(max(0.0, min(100.0, valor)), 1)


def evaluar(
    filas: list[dict],
    modelo_ridge,
    modelo_arbol,
    *,
    progreso: bool = True,
) -> list[dict]:
    detalle: list[dict] = []
    total = len(filas)
    for numero, fila in enumerate(filas, start=1):
        if progreso:
            print(
                f"[{numero}/{total}] {fila.get('_par_id', '')}",
                file=sys.stderr,
                flush=True,
            )
        cv_texto = fila["cv_texto"]
        oferta_texto = fila["oferta_texto"]
        diagnostico = analizar(cv_texto, oferta_texto, motor_similitud="tfidf")
        vector = vector_caracteristicas(
            cv_texto, oferta_texto, diagnostico=diagnostico
        )
        detalle.append(
            {
                "par_id": fila["_par_id"],
                "tipo": fila["_tipo"],
                "par_base": fila.get("_par_base", ""),
                "cv_id": fila["_cv_id"],
                "humano": fila["_humano"],
                "heuristica": diagnostico["puntaje_match"],
                "ridge": _predecir(modelo_ridge, vector),
                "arbol": _predecir(modelo_arbol, vector),
                "features": {
                    nombre: valor
                    for nombre, valor in zip(NOMBRES_FEATURES, vector)
                },
            }
        )
    return detalle


def resumir(detalle: list[dict]) -> tuple[dict, dict, list[dict]]:
    metricas_por_metodo: dict[str, dict] = {}
    for metodo in METODOS:
        globales = metricas(
            [fila["humano"] for fila in detalle],
            [fila[metodo] for fila in detalle],
        )
        limpios = [fila for fila in detalle if fila["tipo"] == "limpio"]
        solo_limpios = metricas(
            [fila["humano"] for fila in limpios],
            [fila[metodo] for fila in limpios],
        )
        metricas_por_metodo[metodo] = {
            "global": globales,
            "limpios": solo_limpios,
        }

    por_id = {fila["par_id"]: fila for fila in detalle}
    deltas_por_par: list[dict] = []
    for fila in detalle:
        if fila["tipo"] != "adversario":
            continue
        base = por_id.get(fila["par_base"])
        if base is None:
            raise ValueError(
                f"El par adversario '{fila['par_id']}' no tiene base en el detalle."
            )
        deltas_por_par.append(
            {
                "par_id": fila["par_id"],
                "par_base": fila["par_base"],
                **{
                    metodo: round(fila[metodo] - base[metodo], 4)
                    for metodo in METODOS
                },
            }
        )

    delta_manipulacion: dict[str, dict] = {}
    for metodo in METODOS:
        valores = [fila[metodo] for fila in deltas_por_par]
        if not valores:
            delta_manipulacion[metodo] = {
                "media": None,
                "mediana": None,
                "min": None,
                "max": None,
                "n": 0,
            }
            continue
        delta_manipulacion[metodo] = {
            "media": round(float(np.mean(valores)), 4),
            "mediana": round(float(np.median(valores)), 4),
            "min": round(float(np.min(valores)), 4),
            "max": round(float(np.max(valores)), 4),
            "n": len(valores),
        }
    return metricas_por_metodo, delta_manipulacion, deltas_por_par


def coeficientes_ridge(modelo) -> dict:
    paso = modelo.named_steps.get("ridge") if hasattr(modelo, "named_steps") else modelo
    if paso is None or not hasattr(paso, "coef_"):
        raise ValueError("El modelo Ridge no expone coeficientes.")
    return {
        "intercepto": round(float(paso.intercept_), 6),
        "coeficientes": {
            nombre: round(float(valor), 6)
            for nombre, valor in zip(NOMBRES_FEATURES, paso.coef_)
        },
    }


def importancias_arbol(modelo) -> dict:
    paso = modelo.named_steps.get("arbol") if hasattr(modelo, "named_steps") else modelo
    if paso is None or not hasattr(paso, "feature_importances_"):
        return {}
    return {
        nombre: round(float(valor), 6)
        for nombre, valor in zip(NOMBRES_FEATURES, paso.feature_importances_)
    }


def _formatear(valor) -> str:
    if valor is None:
        return "N/D"
    return f"{valor:.4f}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--test-final",
        type=Path,
        default=config.BENCHMARKS_DIR / "test_final.csv",
        help="CSV congelado de evaluación final.",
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
        default=config.MODELS_DIR / "meta_scorer_eval_report.json",
    )
    parser.add_argument(
        "--parcial",
        action="store_true",
        help="Omite los mínimos del protocolo; solo para pruebas técnicas.",
    )
    parser.add_argument(
        "--solo-validar",
        action="store_true",
        help=(
            "Valida el test_final (columnas, fuga, cantidades y par_base) sin "
            "cargar modelos, evaluar ni escribir reporte."
        ),
    )
    parser.add_argument(
        "--forzar",
        action="store_true",
        help="Permite sobrescribir un reporte de evaluación existente.",
    )
    args = parser.parse_args()

    if not args.solo_validar and args.reporte.exists() and not args.forzar:
        print(
            f"Ya existe el reporte {args.reporte}. La evaluación final es de una sola vez; "
            "usá --forzar solo si tenés una razón documentada."
        )
        return 2

    modelos_faltantes = [
        ruta
        for ruta in (args.modelo_ridge, args.modelo_arbol)
        if not ruta.exists()
    ]
    if not args.solo_validar and modelos_faltantes:
        print(
            "Faltan modelos entrenados: "
            + ", ".join(str(ruta) for ruta in modelos_faltantes)
            + ". Corré primero scripts/train_meta_scorer.py."
        )
        return 1

    try:
        grupos_entrenamiento = cargar_grupos_entrenamiento()
        filas = cargar_filas(args.test_final)
        filas, validacion = validar_y_normalizar(
            filas,
            grupos_entrenamiento,
            estricto=not args.parcial,
        )
        if args.solo_validar:
            print("test_final válido para el protocolo.")
            print(json.dumps(validacion, ensure_ascii=False, indent=2))
            print("No se cargaron modelos, no se evaluó y no se escribió reporte.")
            return 0
        modelo_ridge = joblib.load(args.modelo_ridge)
        modelo_arbol = joblib.load(args.modelo_arbol)
        detalle = evaluar(filas, modelo_ridge, modelo_arbol)
    except (FileNotFoundError, ValueError) as error:
        print(f"No se pudo evaluar: {error}")
        return 1

    metricas_por_metodo, delta_manipulacion, deltas_por_par = resumir(detalle)
    coefs = coeficientes_ridge(modelo_ridge)
    importancias = importancias_arbol(modelo_arbol)

    reporte = {
        "fecha": date.today().isoformat(),
        "test_final": str(args.test_final),
        "sha256_test_final": hashlib.sha256(args.test_final.read_bytes()).hexdigest(),
        "modelos": {
            "ridge": str(args.modelo_ridge),
            "arbol": str(args.modelo_arbol),
        },
        "protocolo": {
            "entrenamiento": [str(ruta) for ruta in FUENTES_ENTRENAMIENTO],
            "estricto": not args.parcial,
            "validacion": validacion,
        },
        "metricas": metricas_por_metodo,
        "delta_manipulacion": delta_manipulacion,
        "delta_manipulacion_por_par": deltas_por_par,
        "coeficientes_ridge": coefs,
        "importancias_arbol": importancias,
        "detalle": detalle,
        "nota": (
            "Evaluación única sobre test_final.csv. No usar estos resultados para "
            "elegir hiperparámetros ni reentrenar."
        ),
    }
    args.reporte.parent.mkdir(parents=True, exist_ok=True)
    args.reporte.write_text(
        json.dumps(reporte, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    print("\n=== TEST FINAL (evaluación única) ===")
    print(
        f"Pares: {validacion['n_pares']} | limpios: {validacion['n_limpios']} | "
        f"adversarios: {validacion['n_adversarios']} | "
        f"CVs limpios: {validacion['n_cvs_limpios']}"
    )
    print("\nMétricas globales:")
    print(
        f"{'Método':<12} {'Spearman':>9} {'Pearson':>9} {'MAE':>9} {'RMSE':>9}"
    )
    for metodo in METODOS:
        m = metricas_por_metodo[metodo]["global"]
        print(
            f"{ETIQUETAS_METODO[metodo]:<12} "
            f"{_formatear(m['spearman']):>9} {_formatear(m['pearson']):>9} "
            f"{_formatear(m['mae']):>9} {_formatear(m['rmse']):>9}"
        )

    print("\nDelta de manipulación (adversario - base; menor es mejor):")
    for metodo in METODOS:
        d = delta_manipulacion[metodo]
        print(
            f"  {ETIQUETAS_METODO[metodo]:<12} media={_formatear(d['media'])} "
            f"(n={d['n']})"
        )

    print("\nCoeficientes Ridge:")
    for nombre, valor in coefs["coeficientes"].items():
        print(f"  {nombre:<34} {valor:+.6f}")
    print(f"  {'intercepto':<34} {coefs['intercepto']:+.6f}")
    print(f"\nReporte guardado en: {args.reporte}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
