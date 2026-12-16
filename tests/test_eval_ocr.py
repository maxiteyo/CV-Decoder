"""Pruebas de la evaluación OCR (Entregable B2), sin requerir Tesseract."""

from __future__ import annotations

import csv
import json
from pathlib import Path

from scripts import eval_ocr as ocr_eval


def test_calcular_cer_wer_perfecto_y_valores_limite():
    assert ocr_eval.calcular_cer_wer("Hola mundo", "Hola   mundo") == {
        "cer": 0.0,
        "wer": 0.0,
    }
    assert ocr_eval.calcular_cer_wer("Hola mundo", "") == {"cer": 1.0, "wer": 1.0}
    assert ocr_eval.calcular_cer_wer("", "texto") == {"cer": 1.0, "wer": 1.0}

    errores = ocr_eval.calcular_cer_wer("abc def", "abc xyz")
    assert errores["cer"] == round(3 / 7, 4)
    assert errores["wer"] == 0.5


def test_resumir_sinteticos_calcula_mae_y_secciones():
    detalle = [
        {
            "cer": 0.1,
            "wer": 0.2,
            "ocr_parseable": True,
            "puntaje_match_nativo": 60.0,
            "puntaje_match_ocr": 55.0,
            "secciones_ocr": {
                "Contacto": True,
                "Experiencia": True,
                "Educacion": True,
                "Habilidades": True,
            },
            "secciones_detectadas_nativas": 4,
            "secciones_detectadas_ocr": 4,
            "coincidencia_secciones": 4,
            "conserva_4_secciones": True,
        },
        {
            "cer": 0.3,
            "wer": 0.4,
            "ocr_parseable": True,
            "puntaje_match_nativo": 40.0,
            "puntaje_match_ocr": 43.0,
            "secciones_ocr": {
                "Contacto": True,
                "Experiencia": True,
                "Educacion": False,
                "Habilidades": True,
            },
            "secciones_detectadas_nativas": 4,
            "secciones_detectadas_ocr": 3,
            "coincidencia_secciones": 3,
            "conserva_4_secciones": False,
        },
    ]

    resumen = ocr_eval.resumir_sinteticos(detalle)

    assert resumen["n_cvs"] == 2
    assert resumen["tasa_ocr_utilizable"] == 1.0
    assert resumen["cer"]["media"] == 0.2
    assert resumen["wer"]["media"] == 0.3
    assert resumen["puntaje_match"] == {"mae": 4.0, "n": 2, "max_abs": 5.0}
    assert resumen["secciones"]["n"] == 2
    assert resumen["secciones"]["conserva_las_4"] == 1
    assert resumen["secciones"]["promedio_detectadas_ocr"] == 3.5
    assert resumen["secciones"]["coincidencia_media"] == 3.5


def test_resumir_reales_calcula_rescate_y_tiempos():
    detalle = [
        {
            "parseable_despues": True,
            "puntaje_parseabilidad_antes": 0.0,
            "puntaje_parseabilidad_despues": 100.0,
            "tiempo_nativo_ms": 10.0,
            "tiempo_ocr_ms": 100.0,
            "error_ocr": None,
        },
        {
            "parseable_despues": False,
            "puntaje_parseabilidad_antes": 0.0,
            "puntaje_parseabilidad_despues": 0.0,
            "tiempo_nativo_ms": 20.0,
            "tiempo_ocr_ms": 300.0,
            "error_ocr": "Tesseract no pudo leer",
        },
        {
            "parseable_despues": True,
            "puntaje_parseabilidad_antes": 0.0,
            "puntaje_parseabilidad_despues": 50.0,
            "tiempo_nativo_ms": 30.0,
            "tiempo_ocr_ms": 200.0,
            "error_ocr": None,
        },
    ]

    resumen = ocr_eval.resumir_reales(detalle)

    assert resumen["n_pdfs"] == 3
    assert resumen["rescatados"] == 2
    assert resumen["tasa_rescate"] == round(2 / 3, 4)
    assert resumen["pasaron_de_parseabilidad_cero"] == 2
    assert resumen["errores_ocr"] == 1
    assert resumen["tiempo_nativo_ms"]["mediana"] == 20.0
    assert resumen["tiempo_ocr_ms"]["mediana"] == 200.0
    assert resumen["tiempo_ocr_rescatados_ms"]["mediana"] == 150.0


def test_cargar_ofertas_sinteticas_usa_par_o_reutiliza_deterministico(tmp_path):
    ruta = tmp_path / "pares.csv"
    with open(ruta, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["cv_id", "oferta_id", "oferta_texto"]
        )
        writer.writeheader()
        writer.writerow(
            {
                "cv_id": "cv_1",
                "oferta_id": "of_1",
                "oferta_texto": "Requirements: Python and SQL.",
            }
        )

    ofertas = ocr_eval.cargar_ofertas_sinteticas(
        ["cv_1", "cv_sin_par"], fuentes=(ruta,)
    )

    assert ofertas["cv_1"]["oferta_origen"] == "benchmark"
    assert ofertas["cv_1"]["oferta_texto"] == "Requirements: Python and SQL."
    assert ofertas["cv_sin_par"]["oferta_origen"] == "reutilizada"
    assert ofertas["cv_sin_par"]["oferta_texto"] == "Requirements: Python and SQL."


def test_evaluar_reales_excluye_duplicados_y_usa_ocr(monkeypatch, tmp_path):
    labels = tmp_path / "labels.csv"
    with open(labels, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=["archivo", "categoria", "duplicado_de"]
        )
        writer.writeheader()
        writer.writerow({"archivo": "cv1.pdf", "categoria": "escaneado", "duplicado_de": ""})
        writer.writerow({"archivo": "cv2.pdf", "categoria": "escaneado", "duplicado_de": "cv1.pdf"})
        writer.writerow({"archivo": "cv3.pdf", "categoria": "legible", "duplicado_de": ""})

    texto_ocr = "experiencia en python sql desarrollo backend " * 10
    monkeypatch.setattr(
        ocr_eval,
        "read_pdf",
        lambda ruta: {"texto": "", "error": None},
    )
    monkeypatch.setattr(
        ocr_eval,
        "ocr_pdf",
        lambda ruta, **kwargs: {
            "texto": texto_ocr,
            "paginas_procesadas": 1,
            "error": None,
        },
    )

    resultado = ocr_eval.evaluar_reales(labels, tmp_path)

    assert resultado["n_pdfs"] == 1
    assert resultado["rescatados"] == 1
    assert resultado["tasa_rescate"] == 1.0
    assert resultado["detalle"][0]["archivo"] == "cv1.pdf"
    assert resultado["detalle"][0]["parseable_antes"] is False
    assert resultado["detalle"][0]["parseable_despues"] is True


def test_evaluar_sinteticos_estructura_con_ocr_simulado(monkeypatch, tmp_path):
    manifest = [
        {
            "pdf": "cv1_simple.pdf",
            "origen": "cv1",
            "maqueta": "simple",
        },
        {
            "pdf": "cv1_escaneado.pdf",
            "origen": "cv1",
            "maqueta": "escaneado",
        },
    ]
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    texto_nativo = "Contacto Experiencia Educacion Habilidades " * 10
    texto_ocr = texto_nativo
    monkeypatch.setattr(
        ocr_eval,
        "read_pdf",
        lambda ruta: {"texto": texto_nativo, "error": None},
    )
    monkeypatch.setattr(
        ocr_eval,
        "ocr_pdf",
        lambda ruta, **kwargs: {
            "texto": texto_ocr,
            "paginas_procesadas": 1,
            "error": None,
        },
    )
    monkeypatch.setattr(
        ocr_eval,
        "analizar",
        lambda cv, oferta: {
            "puntaje_match": 50.0,
            "dimensiones": {
                "secciones": {
                    "detalle": {
                        "Contacto": True,
                        "Experiencia": True,
                        "Educacion": True,
                        "Habilidades": True,
                    }
                }
            },
        },
    )

    resultado = ocr_eval.evaluar_sinteticos(
        tmp_path,
        ofertas={
            "cv1": {
                "oferta_texto": "Python SQL",
                "oferta_id": "of1",
                "oferta_origen": "benchmark",
            }
        },
    )

    assert resultado["n_cvs"] == 1
    assert resultado["cer"]["media"] == 0.0
    assert resultado["wer"]["media"] == 0.0
    assert resultado["puntaje_match"]["mae"] == 0.0
    assert resultado["secciones"]["conserva_las_4"] == 1
    assert resultado["detalle"][0]["cv_id"] == "cv1"
