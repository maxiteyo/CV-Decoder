"""Evaluación experimental del OCR (Entregable B2).

Mide dos cosas:

- En los 20 CVs sintéticos (PDF nativo vs. PDF imagen sin texto): CER/WER con
  ``jiwer`` contra el texto nativo, variación de ``puntaje_match`` y si se
  conservan las 4 secciones detectadas.
- En los PDFs reales etiquetados como ``escaneado`` (sin duplicados): cuántos
  pasan de parseabilidad 0 a texto usable y cuánto tarda el OCR frente a la
  extracción nativa.

Uso:
    uv run python scripts/eval_ocr.py
    uv run python scripts/eval_ocr.py --solo-sinteticos
    uv run python scripts/eval_ocr.py --solo-reales --reporte models/ocr_real.json
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import statistics
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import jiwer

from src import config
from src.core.diagnostico import analizar, puntaje_parseabilidad
from src.parsing.ocr import (
    DPI_OCR,
    IDIOMA_OCR,
    MAX_PAGINAS_OCR,
    ocr_disponible,
    ocr_pdf,
)
from src.parsing.pdf_reader import read_pdf
from src.parsing.quality import is_parseable

SECCIONES = ("Contacto", "Experiencia", "Educacion", "Habilidades")
FUENTES_OFERTAS = (
    config.BENCHMARKS_DIR / "pares_calificados.csv",
    config.BENCHMARKS_DIR / "externo" / "pares_externos.csv",
)


def compactar_texto(texto: str) -> str:
    """Normaliza solo espacios en blanco para comparar extracción y OCR."""
    return re.sub(r"\s+", " ", (texto or "")).strip()


def calcular_cer_wer(referencia: str, hipotesis: str) -> dict:
    """CER y WER con jiwer; define valores límite cuando falta texto."""
    ref = compactar_texto(referencia)
    hip = compactar_texto(hipotesis)
    if not ref:
        return {"cer": 0.0 if not hip else 1.0, "wer": 0.0 if not hip else 1.0}
    if not hip:
        return {"cer": 1.0, "wer": 1.0}
    return {
        "cer": round(float(jiwer.cer(ref, hip)), 4),
        "wer": round(float(jiwer.wer(ref, hip)), 4),
    }


def _estadisticas(valores: list[float], *, decimales: int = 4) -> dict:
    if not valores:
        return {"n": 0, "media": None, "mediana": None, "min": None, "max": None}
    return {
        "n": len(valores),
        "media": round(statistics.fmean(valores), decimales),
        "mediana": round(statistics.median(valores), decimales),
        "min": round(min(valores), decimales),
        "max": round(max(valores), decimales),
    }


def _leer_filas_csv(ruta: Path) -> list[dict]:
    if not ruta.exists():
        raise FileNotFoundError(f"No existe el archivo: {ruta}")
    with open(ruta, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def cargar_ofertas_sinteticas(
    origenes: list[str],
    fuentes: tuple[Path, ...] = FUENTES_OFERTAS,
) -> dict[str, dict]:
    """Asocia una oferta estable a cada CV sintético.

    Si el CV aparece en los pares calificados se usa su oferta real; si no,
    se reutiliza una oferta del benchmark de forma determinística para poder
    comparar el mismo par nativo vs. OCR.
    """
    por_cv: dict[str, dict] = {}
    ofertas: list[dict] = []
    for ruta in fuentes:
        if not ruta.exists():
            continue
        for fila in _leer_filas_csv(ruta):
            oferta = (fila.get("oferta_texto") or "").strip()
            if not oferta:
                continue
            oferta_id = (fila.get("oferta_id") or "").strip()
            ofertas.append({"oferta_texto": oferta, "oferta_id": oferta_id})
            cv_id = (fila.get("cv_id") or "").strip()
            if cv_id and cv_id not in por_cv:
                por_cv[cv_id] = {
                    "oferta_texto": oferta,
                    "oferta_id": oferta_id,
                    "oferta_origen": "benchmark",
                }
    if not ofertas:
        raise FileNotFoundError(
            "No hay ofertas en los pares calificados del benchmark; "
            "no se puede medir la variación del puntaje."
        )

    resultado: dict[str, dict] = {}
    for cv_id in origenes:
        if cv_id in por_cv:
            resultado[cv_id] = dict(por_cv[cv_id])
            continue
        indice = int(hashlib.sha256(cv_id.encode("utf-8")).hexdigest(), 16) % len(ofertas)
        resultado[cv_id] = {
            **ofertas[indice],
            "oferta_origen": "reutilizada",
        }
    return resultado


def resumir_sinteticos(detalle: list[dict]) -> dict:
    cer = [fila["cer"] for fila in detalle if fila.get("cer") is not None]
    wer = [fila["wer"] for fila in detalle if fila.get("wer") is not None]
    utilizables = [fila for fila in detalle if fila.get("ocr_parseable")]
    con_puntajes = [
        fila
        for fila in utilizables
        if fila.get("puntaje_match_nativo") is not None
        and fila.get("puntaje_match_ocr") is not None
    ]
    mae = None
    if con_puntajes:
        mae = round(
            statistics.fmean(
                abs(fila["puntaje_match_nativo"] - fila["puntaje_match_ocr"])
                for fila in con_puntajes
            ),
            4,
        )
    con_secciones = [
        fila for fila in utilizables if fila.get("secciones_ocr") is not None
    ]
    conserva_4 = sum(1 for fila in con_secciones if fila.get("conserva_4_secciones"))
    coincidencias = [fila["coincidencia_secciones"] for fila in con_secciones]
    detectadas_ocr = [fila["secciones_detectadas_ocr"] for fila in con_secciones]
    detectadas_nativas = [fila["secciones_detectadas_nativas"] for fila in detalle]
    total = len(detalle)
    return {
        "n_cvs": total,
        "tasa_ocr_utilizable": round(len(utilizables) / total, 4) if total else None,
        "cer": _estadisticas(cer),
        "wer": _estadisticas(wer),
        "puntaje_match": {
            "mae": mae,
            "n": len(con_puntajes),
            "max_abs": round(
                max(
                    (
                        abs(fila["puntaje_match_nativo"] - fila["puntaje_match_ocr"])
                        for fila in con_puntajes
                    ),
                    default=0.0,
                ),
                4,
            )
            if con_puntajes
            else None,
        },
        "secciones": {
            "n": len(con_secciones),
            "conserva_las_4": conserva_4,
            "promedio_detectadas_nativo": (
                round(statistics.fmean(detectadas_nativas), 4)
                if detectadas_nativas
                else None
            ),
            "promedio_detectadas_ocr": (
                round(statistics.fmean(detectadas_ocr), 4)
                if detectadas_ocr
                else None
            ),
            "coincidencia_media": (
                round(statistics.fmean(coincidencias), 4)
                if coincidencias
                else None
            ),
        },
    }


def evaluar_sinteticos(
    pdf_dir: Path | None = None,
    *,
    max_paginas: int = MAX_PAGINAS_OCR,
    dpi: int = DPI_OCR,
    idioma: str = IDIOMA_OCR,
    ofertas: dict[str, dict] | None = None,
) -> dict:
    pdf_dir = pdf_dir or config.PDFS_DIR
    manifest_path = pdf_dir / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"No existe el manifiesto: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    por_clave = {(item["origen"], item["maqueta"]): item for item in manifest}
    origenes = [
        item["origen"] for item in manifest if item["maqueta"] == "simple"
    ]
    if not origenes:
        raise ValueError("El manifiesto no tiene CVs con maqueta 'simple'.")
    faltantes = [
        origen
        for origen in origenes
        if (origen, "simple") not in por_clave
        or (origen, "escaneado") not in por_clave
    ]
    if faltantes:
        raise ValueError(
            "Faltan pares nativo/escaneado en el manifiesto para: "
            + ", ".join(faltantes)
        )
    ofertas = ofertas or cargar_ofertas_sinteticas(origenes)

    detalle: list[dict] = []
    for origen in origenes:
        nativo = por_clave[(origen, "simple")]
        escaneado = por_clave[(origen, "escaneado")]
        ruta_nativa = pdf_dir / nativo["pdf"]
        ruta_escaneada = pdf_dir / escaneado["pdf"]
        oferta = ofertas[origen]
        oferta_texto = oferta["oferta_texto"]

        inicio = time.perf_counter()
        leido_nativo = read_pdf(ruta_nativa)
        tiempo_nativo_ms = round((time.perf_counter() - inicio) * 1000, 1)
        texto_nativo = leido_nativo["texto"]
        diagnostico_nativo = analizar(texto_nativo, oferta_texto)
        secciones_nativas = diagnostico_nativo["dimensiones"]["secciones"]["detalle"]

        inicio = time.perf_counter()
        resultado_ocr = ocr_pdf(
            ruta_escaneada,
            max_paginas=max_paginas,
            dpi=dpi,
            idioma=idioma,
        )
        tiempo_ocr_ms = round((time.perf_counter() - inicio) * 1000, 1)
        texto_ocr = resultado_ocr["texto"]
        errores = calcular_cer_wer(texto_nativo, texto_ocr)
        ocr_parseable = is_parseable(texto_ocr)

        diagnostico_ocr = None
        secciones_ocr = None
        puntaje_match_ocr = None
        if ocr_parseable:
            diagnostico_ocr = analizar(texto_ocr, oferta_texto)
            secciones_ocr = diagnostico_ocr["dimensiones"]["secciones"]["detalle"]
            puntaje_match_ocr = diagnostico_ocr["puntaje_match"]

        detectadas_ocr = (
            sum(1 for seccion in SECCIONES if secciones_ocr.get(seccion))
            if secciones_ocr is not None
            else None
        )
        detectadas_nativas = sum(
            1 for seccion in SECCIONES if secciones_nativas.get(seccion)
        )
        coincidencia = (
            sum(
                1
                for seccion in SECCIONES
                if bool(secciones_nativas.get(seccion)) == bool(secciones_ocr.get(seccion))
            )
            if secciones_ocr is not None
            else None
        )
        detalle.append(
            {
                "cv_id": origen,
                "pdf_nativo": nativo["pdf"],
                "pdf_escaneado": escaneado["pdf"],
                "oferta_id": oferta.get("oferta_id", ""),
                "oferta_origen": oferta.get("oferta_origen", ""),
                "cer": errores["cer"],
                "wer": errores["wer"],
                "palabras_nativas": len(texto_nativo.split()),
                "palabras_ocr": len(texto_ocr.split()),
                "ocr_parseable": ocr_parseable,
                "error_ocr": resultado_ocr["error"],
                "paginas_ocr": resultado_ocr["paginas_procesadas"],
                "tiempo_nativo_ms": tiempo_nativo_ms,
                "tiempo_ocr_ms": tiempo_ocr_ms,
                "puntaje_match_nativo": diagnostico_nativo["puntaje_match"],
                "puntaje_match_ocr": puntaje_match_ocr,
                "secciones_nativas": secciones_nativas,
                "secciones_ocr": secciones_ocr,
                "secciones_detectadas_nativas": detectadas_nativas,
                "secciones_detectadas_ocr": detectadas_ocr,
                "coincidencia_secciones": coincidencia,
                "conserva_4_secciones": (
                    bool(secciones_ocr is not None and all(secciones_ocr.values()))
                ),
            }
        )

    resumen = resumir_sinteticos(detalle)
    return {**resumen, "detalle": detalle}


def resumir_reales(detalle: list[dict]) -> dict:
    total = len(detalle)
    rescatados = [fila for fila in detalle if fila.get("parseable_despues")]
    pasaron_de_cero = [
        fila
        for fila in detalle
        if fila.get("puntaje_parseabilidad_antes", 0.0) == 0.0
        and fila.get("puntaje_parseabilidad_despues", 0.0) > 0.0
    ]
    tiempos_nativos = [fila["tiempo_nativo_ms"] for fila in detalle]
    tiempos_ocr = [fila["tiempo_ocr_ms"] for fila in detalle]
    rescates_ocr = [fila["tiempo_ocr_ms"] for fila in rescatados]
    return {
        "n_pdfs": total,
        "rescatados": len(rescatados),
        "tasa_rescate": round(len(rescatados) / total, 4) if total else None,
        "pasaron_de_parseabilidad_cero": len(pasaron_de_cero),
        "errores_ocr": sum(1 for fila in detalle if fila.get("error_ocr")),
        "puntaje_parseabilidad_antes": _estadisticas(
            [fila["puntaje_parseabilidad_antes"] for fila in detalle]
        ),
        "puntaje_parseabilidad_despues": _estadisticas(
            [fila["puntaje_parseabilidad_despues"] for fila in detalle]
        ),
        "tiempo_nativo_ms": _estadisticas(tiempos_nativos, decimales=1),
        "tiempo_ocr_ms": _estadisticas(tiempos_ocr, decimales=1),
        "tiempo_ocr_rescatados_ms": _estadisticas(rescates_ocr, decimales=1),
    }


def evaluar_reales(
    labels_path: Path | None = None,
    pdf_dir: Path | None = None,
    *,
    max_paginas: int = MAX_PAGINAS_OCR,
    dpi: int = DPI_OCR,
    idioma: str = IDIOMA_OCR,
) -> dict:
    labels_path = labels_path or config.PDFS_REALES_LABELS
    pdf_dir = pdf_dir or config.PDFS_REALES_DIR
    filas = _leer_filas_csv(labels_path)
    # Solo escaneados únicos: los duplicados comparten el mismo PDF y sesgarían
    # la tasa de rescate y los tiempos.
    escaneados = [
        fila
        for fila in filas
        if (fila.get("categoria") or "").strip() == "escaneado"
        and not (fila.get("duplicado_de") or "").strip()
    ]
    if not escaneados:
        raise ValueError(f"No hay PDFs escaneados únicos en {labels_path}")

    detalle: list[dict] = []
    for fila in escaneados:
        archivo = fila["archivo"]
        ruta = pdf_dir / archivo
        inicio = time.perf_counter()
        leido = read_pdf(ruta)
        tiempo_nativo_ms = round((time.perf_counter() - inicio) * 1000, 1)
        texto_nativo = leido["texto"]
        parseable_antes = is_parseable(texto_nativo)
        puntaje_antes = puntaje_parseabilidad(texto_nativo)

        inicio = time.perf_counter()
        resultado_ocr = ocr_pdf(
            ruta,
            max_paginas=max_paginas,
            dpi=dpi,
            idioma=idioma,
        )
        tiempo_ocr_ms = round((time.perf_counter() - inicio) * 1000, 1)
        texto_ocr = resultado_ocr["texto"]
        parseable_despues = is_parseable(texto_ocr)
        puntaje_despues = puntaje_parseabilidad(texto_ocr)
        detalle.append(
            {
                "archivo": archivo,
                "parseable_antes": parseable_antes,
                "parseable_despues": parseable_despues,
                "rescate": bool(not parseable_antes and parseable_despues),
                "puntaje_parseabilidad_antes": puntaje_antes,
                "puntaje_parseabilidad_despues": puntaje_despues,
                "palabras_antes": len(texto_nativo.split()),
                "palabras_despues": len(texto_ocr.split()),
                "paginas_procesadas": resultado_ocr["paginas_procesadas"],
                "tiempo_nativo_ms": tiempo_nativo_ms,
                "tiempo_ocr_ms": tiempo_ocr_ms,
                "error_lectura": leido["error"],
                "error_ocr": resultado_ocr["error"],
            }
        )

    resumen = resumir_reales(detalle)
    return {**resumen, "detalle": detalle}


def _formatear(valor, decimales: int = 4) -> str:
    if valor is None:
        return "N/D"
    if isinstance(valor, float):
        return f"{valor:.{decimales}f}"
    return str(valor)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reporte",
        type=Path,
        default=config.MODELS_DIR / "ocr_eval_report.json",
        help="Ruta del reporte JSON de salida.",
    )
    parser.add_argument("--max-paginas", type=int, default=MAX_PAGINAS_OCR)
    parser.add_argument("--dpi", type=int, default=DPI_OCR)
    parser.add_argument("--idioma", default=IDIOMA_OCR)
    parser.add_argument(
        "--solo-sinteticos",
        action="store_true",
        help="Evalúa solo los 20 CVs sintéticos.",
    )
    parser.add_argument(
        "--solo-reales",
        action="store_true",
        help="Evalúa solo los PDFs reales escaneados.",
    )
    args = parser.parse_args()

    if args.solo_sinteticos and args.solo_reales:
        print("Elegí solo uno de --solo-sinteticos y --solo-reales.")
        return 2

    disponible, motivo = ocr_disponible()
    if not disponible:
        print(f"OCR no disponible: {motivo}")
        return 1

    reporte: dict = {
        "fecha": date.today().isoformat(),
        "config": {
            "max_paginas": args.max_paginas,
            "dpi": args.dpi,
            "idioma": args.idioma,
        },
    }
    try:
        if not args.solo_reales:
            print("Evaluando CVs sintéticos (nativo vs. imagen OCR)...", flush=True)
            reporte["sinteticos"] = evaluar_sinteticos(
                max_paginas=args.max_paginas,
                dpi=args.dpi,
                idioma=args.idioma,
            )
        if not args.solo_sinteticos:
            print("Evaluando PDFs reales escaneados únicos...", flush=True)
            reporte["reales"] = evaluar_reales(
                max_paginas=args.max_paginas,
                dpi=args.dpi,
                idioma=args.idioma,
            )
    except (FileNotFoundError, ValueError) as error:
        print(f"No se pudo evaluar OCR: {error}")
        return 1

    args.reporte.parent.mkdir(parents=True, exist_ok=True)
    args.reporte.write_text(
        json.dumps(reporte, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    if "sinteticos" in reporte:
        s = reporte["sinteticos"]
        print("\n=== OCR — CVs SINTÉTICOS ===")
        print(f"CVs evaluados              : {s['n_cvs']}")
        print(f"OCR utilizable             : {_formatear(s['tasa_ocr_utilizable'], 1)}")
        print(
            f"CER media / mediana        : {_formatear(s['cer']['media'])} / "
            f"{_formatear(s['cer']['mediana'])}"
        )
        print(
            f"WER media / mediana        : {_formatear(s['wer']['media'])} / "
            f"{_formatear(s['wer']['mediana'])}"
        )
        print(
            "Variación del puntaje (MAE): "
            f"{_formatear(s['puntaje_match']['mae'])} (n={s['puntaje_match']['n']})"
        )
        secciones = s["secciones"]
        print(
            "Secciones conservadas      : "
            f"{secciones['conserva_las_4']}/{secciones['n']} con las 4; "
            f"coincidencia media {_formatear(secciones['coincidencia_media'])}"
        )
    if "reales" in reporte:
        r = reporte["reales"]
        print("\n=== OCR — PDFs REALES ESCANEADOS ===")
        print(f"PDFs escaneados únicos     : {r['n_pdfs']}")
        print(
            f"Rescatados                 : {r['rescatados']} "
            f"({_formatear(r['tasa_rescate'], 1)})"
        )
        print(f"Pasaron de parseabilidad 0 : {r['pasaron_de_parseabilidad_cero']}")
        print(f"Errores de OCR             : {r['errores_ocr']}")
        print(
            "Tiempo mediano nativo/OCR  : "
            f"{_formatear(r['tiempo_nativo_ms']['mediana'], 1)} ms / "
            f"{_formatear(r['tiempo_ocr_ms']['mediana'], 1)} ms"
        )
        print(
            "Parseabilidad media antes/después: "
            f"{_formatear(r['puntaje_parseabilidad_antes']['media'], 1)} / "
            f"{_formatear(r['puntaje_parseabilidad_despues']['media'], 1)}"
        )

    print(f"\nReporte guardado en: {args.reporte}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
