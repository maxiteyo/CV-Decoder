"""Corre el informe sobre el set de evaluación y mide qué tan respaldado está.

Mide dos cosas distintas:

- **Respaldado**: cada afirmación tiene citas literales que existen en el CV o
  en la oferta. Esto lo verifica `validador.py` sin intervención humana.
- **Cobertura**: de los requisitos que la oferta pide y el CV no cubre, cuántos
  explica el informe.

Uso:
    uv run python scripts/eval_informe.py --modo plantilla
    uv run python scripts/eval_informe.py --modo llm

Las salidas crudas (que citan CVs) van a `data/eval/salidas/` (ignorado). Al
repo solo se suben las métricas agregadas.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.informe.generador import InformeGenerado  # noqa: E402
from src.informe.plantilla import generar_plantilla  # noqa: E402
from src.informe.validador import evaluar_informe  # noqa: E402

EVAL = ROOT / "data" / "eval"


def _leer_texto(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8")


def _generar(modo: str, diagnostico: dict, cv: str, oferta: str) -> InformeGenerado:
    if modo == "plantilla":
        informe = generar_plantilla(diagnostico, cv, oferta)
        return InformeGenerado(
            informe=informe,
            validacion=evaluar_informe(informe, cv, oferta, diagnostico),
        )
    from src.informe.generador import generar_informe

    return generar_informe(diagnostico, cv, oferta)


def _metricas(informe, validacion) -> dict:
    caracteres = len(informe.resumen.texto)
    caracteres += sum(len(r.texto) for r in informe.requisitos_cubiertos)
    caracteres += sum(len(r.texto) for r in informe.requisitos_faltantes)
    caracteres += sum(len(a.texto) for a in informe.alertas)
    caracteres += sum(len(r.texto) for r in informe.recomendaciones)
    return {
        "afirmaciones": validacion.afirmaciones,
        "afirmaciones_respaldadas": validacion.afirmaciones_respaldadas,
        "afirmaciones_respaldadas_pct": validacion.afirmaciones_respaldadas_pct,
        "citas": validacion.citas,
        "citas_validas": validacion.citas_validas,
        "citas_validas_pct": validacion.citas_validas_pct,
        "faltantes_totales": validacion.faltantes_totales,
        "faltantes_mencionados": validacion.faltantes_mencionados,
        "cobertura_faltantes_pct": validacion.cobertura_faltantes_pct,
        "skills_inventadas": len(validacion.skills_inventadas),
        "recomendaciones_invalidas": len(validacion.recomendaciones_invalidas),
        "contradicciones_puntaje": len(validacion.contradicciones_puntaje),
        "caracteres_texto": caracteres,
        "degradado": informe.meta.degradado,
        "latencia_ms": informe.meta.latencia_ms,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evalúa el informe sobre el set congelado")
    parser.add_argument(
        "--modo",
        choices=["plantilla", "llm"],
        default="plantilla",
        help="plantilla = sin LLM (línea base); llm = proveedor configurado",
    )
    parser.add_argument(
        "--pausa",
        type=float,
        default=0.0,
        help="Segundos de pausa entre pares (útil para no exceder rate limits de APIs free tier)",
    )
    args = parser.parse_args()

    manifest = list(csv.DictReader((EVAL / "manifest.csv").open(encoding="utf-8")))
    diagnosticos = json.loads((EVAL / "diagnosticos.json").read_text(encoding="utf-8"))
    salidas = EVAL / "salidas" / args.modo
    salidas.mkdir(parents=True, exist_ok=True)

    filas: list[dict] = []
    for idx, par in enumerate(manifest):
        if idx > 0 and args.pausa > 0:
            time.sleep(args.pausa)
        par_id = par["par_id"]
        cv = _leer_texto(EVAL / "cvs" / f"{par_id}.txt")
        oferta = _leer_texto(EVAL / "ofertas" / par["oferta_archivo"])
        diagnostico = diagnosticos[par_id]["diagnostico"]

        inicio = time.perf_counter()
        generado = _generar(args.modo, diagnostico, cv, oferta)
        transcurrido = int((time.perf_counter() - inicio) * 1000)
        informe = generado.informe
        if informe.meta.latencia_ms == 0:
            informe = informe.model_copy(
                update={"meta": informe.meta.model_copy(update={"latencia_ms": transcurrido})}
            )
        validacion = generado.validacion
        fila = {"par_id": par_id, "etiqueta": par["etiqueta"]}
        fila.update(_metricas(informe, validacion))
        filas.append(fila)

        (salidas / f"{par_id}.json").write_text(
            json.dumps(
                {
                    "informe": informe.model_dump(),
                    "validacion": validacion.to_dict(),
                },
                ensure_ascii=False,
                indent=1,
            ),
            encoding="utf-8",
        )
        print(
            f"{par_id:34} citas={validacion.citas_validas}/{validacion.citas} "
            f"faltantes={validacion.faltantes_mencionados}/{validacion.faltantes_totales} "
            f"inventadas={len(validacion.skills_inventadas)} "
            f"contradicciones={len(validacion.contradicciones_puntaje)}"
        )

    csv_destino = EVAL / f"resultados_{args.modo}.csv"
    with csv_destino.open("w", newline="", encoding="utf-8") as f:
        escritor = csv.DictWriter(f, fieldnames=list(filas[0]))
        escritor.writeheader()
        escritor.writerows(filas)

    def _promedio(clave: str, grupo: list[dict]) -> float:
        return round(sum(f[clave] for f in grupo) / len(grupo), 1) if grupo else 0.0

    resumen = {
        "modo": args.modo,
        "pares": len(filas),
        "citas": sum(f["citas"] for f in filas),
        "citas_validas": sum(f["citas_validas"] for f in filas),
        "afirmaciones": sum(f["afirmaciones"] for f in filas),
        "afirmaciones_respaldadas": sum(f["afirmaciones_respaldadas"] for f in filas),
        "faltantes_totales": sum(f["faltantes_totales"] for f in filas),
        "faltantes_mencionados": sum(f["faltantes_mencionados"] for f in filas),
        "skills_inventadas": sum(f["skills_inventadas"] for f in filas),
        "recomendaciones_invalidas": sum(f["recomendaciones_invalidas"] for f in filas),
        "contradicciones_puntaje": sum(f["contradicciones_puntaje"] for f in filas),
        "caracteres_texto_promedio": _promedio("caracteres_texto", filas),
        "degradados": sum(1 for f in filas if f["degradado"]),
        "por_etiqueta": {
            etiqueta: {
                "pares": len(grupo),
                "citas_validas_pct": _promedio("citas_validas_pct", grupo),
                "respaldadas_pct": _promedio("afirmaciones_respaldadas_pct", grupo),
                "cobertura_faltantes_pct": _promedio("cobertura_faltantes_pct", grupo),
                "skills_inventadas": sum(f["skills_inventadas"] for f in grupo),
            }
            for etiqueta in ("bueno", "parcial", "malo")
            if (grupo := [f for f in filas if f["etiqueta"] == etiqueta])
        },
    }
    citas_pct = round(100.0 * resumen["citas_validas"] / resumen["citas"], 1)
    resumen["citas_validas_pct"] = citas_pct
    resp_pct = round(
        100.0 * resumen["afirmaciones_respaldadas"] / resumen["afirmaciones"], 1
    )
    resumen["afirmaciones_respaldadas_pct"] = resp_pct
    cobertura_pct = round(
        100.0 * resumen["faltantes_mencionados"] / resumen["faltantes_totales"], 1
    )
    resumen["cobertura_faltantes_pct"] = cobertura_pct

    (EVAL / f"resumen_{args.modo}.json").write_text(
        json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print(
        f"\n{args.modo}: citas válidas {resumen['citas_validas']}/{resumen['citas']} "
        f"({citas_pct} %), respaldadas {resp_pct} %, faltantes explicados "
        f"{cobertura_pct} %, inventadas {resumen['skills_inventadas']}, "
        f"contradicciones {resumen['contradicciones_puntaje']}"
    )
    print(f"escrito: {csv_destino.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
