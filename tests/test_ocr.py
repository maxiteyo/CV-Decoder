"""Pruebas del fallback OCR (Entregable B1), sin requerir Tesseract instalado."""

from __future__ import annotations

from types import SimpleNamespace

from fpdf import FPDF

from src.parsing import ocr as ocr_mod
from src.parsing.ocr import (
    DPI_OCR,
    IDIOMA_OCR,
    MAX_PAGINAS_OCR,
    ocr_disponible,
    ocr_pdf,
    renderizar_paginas,
)
from src.parsing.quality import is_parseable, necesita_ocr


def _pdf_multipagina(ruta, paginas: int = 4) -> None:
    pdf = FPDF()
    pdf.set_font("Helvetica", size=12)
    for numero in range(1, paginas + 1):
        pdf.add_page()
        pdf.cell(0, 10, f"Pagina {numero}")
    pdf.output(str(ruta))


def test_necesita_ocr_es_lo_contrario_de_parseable():
    texto_util = "experiencia en python sql y desarrollo backend " * 10
    assert is_parseable(texto_util)
    assert necesita_ocr(texto_util) is False
    assert necesita_ocr("Curriculum escaneado") is True
    assert necesita_ocr("!!!! ???? #### $$$$ " * 10) is True


def test_renderizar_paginas_limita_el_maximo_y_devuelve_imagenes(tmp_path):
    ruta = tmp_path / "cuatro_paginas.pdf"
    _pdf_multipagina(ruta, paginas=4)

    imagenes = renderizar_paginas(ruta, max_paginas=2, dpi=72)

    assert len(imagenes) == 2
    assert all(imagen.width > 0 and imagen.height > 0 for imagen in imagenes)


def test_renderizar_paginas_valida_argumentos(tmp_path):
    ruta = tmp_path / "vacio.pdf"
    _pdf_multipagina(ruta, paginas=1)
    try:
        renderizar_paginas(ruta, max_paginas=0)
    except ValueError as error:
        assert "max_paginas" in str(error)
    else:  # pragma: no cover
        raise AssertionError("Debía rechazar max_paginas=0")


def test_ocr_pdf_usa_idioma_dpi_y_une_paginas(monkeypatch):
    llamadas = []

    def image_to_string(imagen, lang):
        llamadas.append((imagen, lang))
        return f"texto de {imagen}"

    monkeypatch.setattr(ocr_mod, "ocr_disponible", lambda: (True, None))
    monkeypatch.setattr(
        ocr_mod,
        "renderizar_paginas",
        lambda ruta, **kwargs: ["pagina-1", "pagina-2"],
    )
    monkeypatch.setattr(
        ocr_mod,
        "pytesseract",
        SimpleNamespace(image_to_string=image_to_string),
    )

    resultado = ocr_pdf("cv.pdf", max_paginas=2, dpi=150, idioma="spa")

    assert resultado["texto"] == "texto de pagina-1\ntexto de pagina-2"
    assert resultado["paginas_procesadas"] == 2
    assert resultado["dpi"] == 150
    assert resultado["idioma"] == "spa"
    assert resultado["error"] is None
    assert llamadas == [("pagina-1", "spa"), ("pagina-2", "spa")]


def test_ocr_pdf_no_disponible_no_renderiza(monkeypatch):
    llamado = False

    def renderizar(*args, **kwargs):
        nonlocal llamado
        llamado = True
        return []

    monkeypatch.setattr(ocr_mod, "ocr_disponible", lambda: (False, "sin tesseract"))
    monkeypatch.setattr(ocr_mod, "renderizar_paginas", renderizar)

    resultado = ocr_pdf("cv.pdf")

    assert resultado["texto"] == ""
    assert resultado["error"] == "sin tesseract"
    assert llamado is False


def test_ocr_pdf_sin_paginas_informa_error(monkeypatch):
    monkeypatch.setattr(ocr_mod, "ocr_disponible", lambda: (True, None))
    monkeypatch.setattr(ocr_mod, "renderizar_paginas", lambda ruta, **kwargs: [])
    resultado = ocr_pdf("cv.pdf")
    assert resultado["texto"] == ""
    assert "páginas" in resultado["error"]


def test_ocr_pdf_atrapa_falla_de_tesseract(monkeypatch):
    def falla(*args, **kwargs):
        raise RuntimeError("Tesseract not found")

    monkeypatch.setattr(ocr_mod, "ocr_disponible", lambda: (True, None))
    monkeypatch.setattr(
        ocr_mod, "renderizar_paginas", lambda ruta, **kwargs: ["pagina"]
    )
    monkeypatch.setattr(ocr_mod, "pytesseract", SimpleNamespace(image_to_string=falla))

    resultado = ocr_pdf("cv.pdf")

    assert resultado["texto"] == ""
    assert resultado["paginas_procesadas"] == 1
    assert "Tesseract not found" in resultado["error"]


def test_ocr_disponible_false_si_faltan_dependencias(monkeypatch):
    monkeypatch.setattr(ocr_mod, "pdfium", None)
    monkeypatch.setattr(ocr_mod, "pytesseract", None)
    disponible, motivo = ocr_disponible()
    assert disponible is False
    assert "pypdfium2" in motivo


def test_constantes_ocr():
    assert MAX_PAGINAS_OCR == 3
    assert DPI_OCR == 200
    assert IDIOMA_OCR == "eng+spa"
