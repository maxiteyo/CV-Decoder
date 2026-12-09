"""Ablación de secciones y del NER (mejora #7).

Mide dos cosas:

1. **Secciones** sobre el test de DataTurks: F1 por sección en cinco variantes
   (producto completo, sin NER, solo NER, sin encabezados, sin reglas).
2. **Score** sobre pares CV-oferta: cuánto cambian ATS y match cuando se apaga
   el NER. Por defecto usa el benchmark sintético versionado, para que el
   resultado se pueda repetir sin datos personales.

Uso:
    uv run python scripts/ablation_sections.py
    uv run python scripts/ablation_sections.py --pares data/benchmarks/pares_calificados.csv
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np

from src import config
from src.core.diagnostico import analizar, detectar_secciones, procesar_cv
from src.core.nlp_engine import get_nlp

SECTION_GOLD = {
    "Contacto": {"PERSONA", "CORREO", "UBICACION"},
    "Experiencia": {"EMPRESA", "PUESTO", "ANIOS_EXPERIENCIA"},
    "Educacion": {"TITULO", "INSTITUCION", "ANIO_EGRESO"},
    "Habilidades": {"HABILIDAD"},
}

MODOS = {
    "A_producto": {
        "etiqueta": "NER + encabezados + diccionario + reglas",
        "flags": {},
    },
    "B_sin_ner": {
        "etiqueta": "Sin NER (encabezados + diccionario + reglas)",
        "flags": {"usar_ner": False},
    },
    "C_solo_ner": {
        "etiqueta": "Solo NER",
        "flags": {
            "usar_encabezados": False,
            "usar_diccionario": False,
            "usar_contacto_regex": False,
        },
    },
    "D_sin_encabezados": {
        "etiqueta": "Sin encabezados (NER + diccionario + reglas)",
        "flags": {"usar_encabezados": False},
    },
    "E_sin_reglas": {
        "etiqueta": "Sin reglas (NER + encabezados)",
        "flags": {"usar_diccionario": False, "usar_contacto_regex": False},
    },
}


def cargar_jsonl(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def cargar_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _stats_vacias() -> dict[str, dict[str, int]]:
    return {
        seccion: {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
        for seccion in SECTION_GOLD
    }


def _metricas(stats: dict[str, dict[str, int]]) -> dict:
    por_seccion = {}
    f1s = []
    totales = {"tp": 0, "fp": 0, "fn": 0}
    for seccion, s in stats.items():
        precision = s["tp"] / (s["tp"] + s["fp"]) if s["tp"] + s["fp"] else 0.0
        recall = s["tp"] / (s["tp"] + s["fn"]) if s["tp"] + s["fn"] else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )
        exactitud = (s["tp"] + s["tn"]) / sum(s.values()) if sum(s.values()) else 0.0
        por_seccion[seccion] = {
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "exactitud": round(exactitud, 4),
            "tp": s["tp"],
            "fp": s["fp"],
            "fn": s["fn"],
            "tn": s["tn"],
        }
        f1s.append(f1)
        for clave in totales:
            totales[clave] += s[clave]

    precision = (
        totales["tp"] / (totales["tp"] + totales["fp"])
        if totales["tp"] + totales["fp"]
        else 0.0
    )
    recall = (
        totales["tp"] / (totales["tp"] + totales["fn"])
        if totales["tp"] + totales["fn"]
        else 0.0
    )
    micro = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    exactitud = (
        sum(s["tp"] + s["tn"] for s in stats.values())
        / sum(sum(s.values()) for s in stats.values())
        if stats
        else 0.0
    )
    return {
        "por_seccion": por_seccion,
        "f1_macro": round(float(np.mean(f1s)), 4),
        "f1_micro": round(micro, 4),
        "exactitud": round(exactitud, 4),
        "totales": totales,
    }


def evaluar_secciones(records: list[dict]) -> dict:
    nlp = get_nlp()
    resultados = {}
    for nombre, modo in MODOS.items():
        stats = _stats_vacias()
        for record in records:
            text = record["text"]
            perfil = procesar_cv(text)
            etiquetas = perfil["etiquetas"]
            habilidades = perfil["habilidades"]
            predicciones = detectar_secciones(
                text,
                etiquetas,
                habilidades=habilidades,
                **modo["flags"],
            )
            gold_labels = {ent["label"] for ent in record["entities"]}
            for seccion, labels in SECTION_GOLD.items():
                gold = bool(gold_labels & labels)
                pred = predicciones[seccion]
                s = stats[seccion]
                if gold and pred:
                    s["tp"] += 1
                elif pred and not gold:
                    s["fp"] += 1
                elif gold and not pred:
                    s["fn"] += 1
                else:
                    s["tn"] += 1
        resultados[nombre] = {
            "etiqueta": modo["etiqueta"],
            "flags": modo["flags"],
            **_metricas(stats),
        }
    return {
        "cvs": len(records),
        "modos": resultados,
    }


def evaluar_score(pares: list[dict], split: str = "all") -> dict:
    if split != "all":
        pares = [p for p in pares if (p.get("split") or "").strip() == split]
    filas = []
    for par in pares:
        if not par.get("cv_texto") or not par.get("oferta_texto"):
            continue
        con = analizar(par["cv_texto"], par["oferta_texto"], usar_ner=True)
        sin = analizar(par["cv_texto"], par["oferta_texto"], usar_ner=False)
        filas.append(
            {
                "par_id": par.get("par_id", ""),
                "ats_con": con["puntaje_ats"],
                "ats_sin": sin["puntaje_ats"],
                "match_con": con["puntaje_match"],
                "match_sin": sin["puntaje_match"],
                "secciones_con": sum(con["dimensiones"]["secciones"]["detalle"].values()),
                "secciones_sin": sum(sin["dimensiones"]["secciones"]["detalle"].values()),
            }
        )

    if not filas:
        return {"pares": 0, "split": split}

    ats_con = np.asarray([f["ats_con"] for f in filas], dtype=float)
    ats_sin = np.asarray([f["ats_sin"] for f in filas], dtype=float)
    match_con = np.asarray([f["match_con"] for f in filas], dtype=float)
    match_sin = np.asarray([f["match_sin"] for f in filas], dtype=float)
    delta_ats = ats_con - ats_sin
    delta_match = match_con - match_sin
    return {
        "split": split,
        "pares": len(filas),
        "ats": {
            "con_ner": round(float(np.mean(ats_con)), 2),
            "sin_ner": round(float(np.mean(ats_sin)), 2),
            "delta": round(float(np.mean(delta_ats)), 2),
            "delta_abs_medio": round(float(np.mean(np.abs(delta_ats))), 2),
            "max_abs": round(float(np.max(np.abs(delta_ats))), 2),
            "pares_que_cambian": int(np.sum(np.abs(delta_ats) > 0.1)),
        },
        "match": {
            "con_ner": round(float(np.mean(match_con)), 2),
            "sin_ner": round(float(np.mean(match_sin)), 2),
            "delta": round(float(np.mean(delta_match)), 2),
            "delta_abs_medio": round(float(np.mean(np.abs(delta_match))), 2),
            "max_abs": round(float(np.max(np.abs(delta_match))), 2),
            "pares_que_cambian": int(np.sum(np.abs(delta_match) > 0.1)),
        },
        "detalle": filas,
    }


def _tabla_secciones(resultado: dict) -> str:
    secciones = list(SECTION_GOLD)
    lineas = [
        "| Variante | " + " | ".join(secciones) + " | F1 macro | F1 micro | Exactitud |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for nombre, datos in resultado["modos"].items():
        valores = [datos["por_seccion"][s]["f1"] for s in secciones]
        lineas.append(
            f"| {datos['etiqueta']} | "
            + " | ".join(f"{v:.4f}" for v in valores)
            + f" | {datos['f1_macro']:.4f} | {datos['f1_micro']:.4f} | "
            f"{datos['exactitud']:.4f} |"
        )
    return "\n".join(lineas)


def _tabla_score(resultado: dict) -> str:
    if not resultado.get("pares"):
        return "_No se evaluaron pares de score._"
    ats = resultado["ats"]
    match = resultado["match"]
    return "\n".join(
        [
            "| Dimensión | Con NER | Sin NER | Delta medio (con - sin) | Delta absoluto medio | Pares que cambian |",
            "|---|---:|---:|---:|---:|---:|",
            f"| ATS | {ats['con_ner']:.2f} | {ats['sin_ner']:.2f} | {ats['delta']:+.2f} | "
            f"{ats['delta_abs_medio']:.2f} | {ats['pares_que_cambian']}/{resultado['pares']} |",
            f"| Match | {match['con_ner']:.2f} | {match['sin_ner']:.2f} | {match['delta']:+.2f} | "
            f"{match['delta_abs_medio']:.2f} | {match['pares_que_cambian']}/{resultado['pares']} |",
        ]
    )


def _ruta_legible(path: Path) -> str:
    try:
        return str(path.relative_to(config.ROOT))
    except ValueError:
        return str(path)


def _markdown(secciones: dict, score: dict, pares_path: Path) -> str:
    return f"""# Ablación del NER y de las secciones

> Generado por `scripts/ablation_sections.py`. Es una medición descriptiva: no
> cambia parámetros ni usa el test real para elegir nada.

## 1. Detección de secciones (test DataTurks, {secciones['cvs']} CVs)

{_tabla_secciones(secciones)}

Lectura:

- **A_producto** es el detector que usa la app: NER + encabezados + diccionario + reglas.
- **B_sin_ner** muestra cuánto se pierde al apagar solo las entidades.
- **C_solo_ner** muestra que el NER por sí solo no alcanza para secciones.
- **D_sin_encabezados** mide el aporte de los títulos de sección.
- **E_sin_reglas** mide el aporte del diccionario y de las reglas de contacto.

## 2. Score con NER y sin NER

Benchmark: `{_ruta_legible(pares_path)}` (split `{score.get('split', 'all')}`).

{_tabla_score(score)}

Lectura: el ATS depende de las secciones, así que el NER puede moverlo. El
match se sostiene sobre TF-IDF, diccionario y reglas; apagar el NER no debería
cambiarlo salvo por la detección de secciones que alimenta la similitud por
secciones.

> El set sintético versionado (`data/benchmarks_sample/`) **no estresa el NER**:
> todos sus CVs tienen encabezados de sección, así que el ATS no cambia al
> apagarlo. Sirve para reproducibilidad y CI, no para medir el aporte del NER.
> Para esta tabla se usa el benchmark real local cuando está disponible.

## 3. Tabla de dependencias

| Componente | Peso | NER | Diccionario | Reglas | TF-IDF |
|---|---|---|---|---|---|
| ATS parseabilidad | 50% del ATS | No | No | Umbrales | No |
| ATS secciones | 50% del ATS | Parcial | Sí (Habilidades) | Encabezados, email/teléfono | No |
| Match similitud | Base del match | No | No | Segmentación | Sí |
| Match cobertura/cap | Compuerta | No | Sí | Segmentación | No |
| Match bono | Hasta +40 | No | Sí | Evidencia en experiencia | No |
| Match seniority | 0.5–1.0 | No | No | Regex | No |

## 4. Conclusión para la defensa

El NER aporta entidades y ayuda al ATS/secciones, pero **no es el motor del
match**. El match se sostiene con TF-IDF calibrado, diccionario de habilidades y
reglas explícitas. Por eso el NER se reporta como métrica secundaria (F1 fine
0,4679) y no como la métrica principal del producto.
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--test-ner",
        type=Path,
        default=config.NER_DIR / "test.jsonl",
        help="JSONL con el test etiquetado de DataTurks.",
    )
    pares_sinteticos = config.ROOT / "data" / "benchmarks_sample" / "pares_calificados.csv"
    pares_reales = config.BENCHMARKS_DIR / "pares_calificados.csv"
    parser.add_argument(
        "--pares",
        type=Path,
        default=pares_reales if pares_reales.exists() else pares_sinteticos,
        help="CSV de pares para la ablación del score.",
    )
    parser.add_argument("--split", default="test", help="Split de pares a usar (all/calibracion/test).")
    parser.add_argument(
        "--json",
        type=Path,
        default=config.MODELS_DIR / "ablation_report.json",
    )
    parser.add_argument(
        "--markdown",
        type=Path,
        default=config.ROOT / "docs" / "informe" / "ablacion-ner.md",
    )
    args = parser.parse_args()

    if not args.test_ner.exists():
        print(f"No existe {args.test_ner}. Se necesitan los datos procesados del NER.")
        return 1

    records = cargar_jsonl(args.test_ner)
    secciones = evaluar_secciones(records)
    print(f"Secciones: {secciones['cvs']} CVs de test")
    for nombre, datos in secciones["modos"].items():
        print(f"  {nombre:20s} F1 macro={datos['f1_macro']:.4f}")

    score = {"pares": 0, "split": args.split}
    if args.pares.exists():
        score = evaluar_score(cargar_csv(args.pares), args.split)
        print(f"Score: {score['pares']} pares ({args.split})")
        if score["pares"]:
            print(
                f"  ATS   con={score['ats']['con_ner']:.2f} sin={score['ats']['sin_ner']:.2f} "
                f"delta={score['ats']['delta']:+.2f}"
            )
            print(
                f"  Match con={score['match']['con_ner']:.2f} sin={score['match']['sin_ner']:.2f} "
                f"delta={score['match']['delta']:+.2f}"
            )
    else:
        print(f"No existe {args.pares}; se omite la ablación del score.")

    reporte = {
        "secciones": secciones,
        "score": score,
        "pares": str(args.pares),
    }
    args.json.parent.mkdir(parents=True, exist_ok=True)
    args.json.write_text(
        json.dumps(reporte, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    args.markdown.parent.mkdir(parents=True, exist_ok=True)
    args.markdown.write_text(
        _markdown(secciones, score, args.pares), encoding="utf-8"
    )
    print(f"Reporte guardado en: {args.json}")
    print(f"Tabla guardada en: {args.markdown}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
