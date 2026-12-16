"""Fallback de OCR para PDFs escaneados (Entregable B1).

El flujo normal extrae texto con pdfminer.six/pdfplumber. Solo cuando ese texto
no es parseable se renderizan las primeras páginas con pypdfium2 (200 DPI) y se
leen con Tesseract vía pytesseract. El resultado conserva siempre la misma
forma para que la API y el evaluador puedan registrar qué pasó.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

try:  # Dependencias opcionales: el módulo puede importarse sin ellas.
    import pypdfium2 as pdfium
except ImportError:  # pragma: no cover - cubierto con monkeypatch en tests
    pdfium = None

try:
    import pytesseract
except ImportError:  # pragma: no cover - cubierto con monkeypatch en tests
    pytesseract = None

MAX_PAGINAS_OCR = 3
DPI_OCR = 200
IDIOMA_OCR = "eng+spa"
ADVERTENCIA_ATS_OCR = (
    "El PDF no contenía capa de texto. Fue recuperado mediante OCR, pero un "
    "sistema ATS tradicional sin OCR podría rechazarlo."
)


def _ruta_tesseract() -> str:
    """Comando de Tesseract efectivo (respeta TESSERACT_CMD)."""
    ruta_env = os.environ.get("TESSERACT_CMD", "").strip()
    if ruta_env:
        if pytesseract is not None:
            wrapper = getattr(pytesseract, "pytesseract", None)
            if wrapper is not None:
                wrapper.tesseract_cmd = ruta_env
        return ruta_env
    if pytesseract is not None:
        wrapper = getattr(pytesseract, "pytesseract", None)
        return getattr(wrapper, "tesseract_cmd", "tesseract")
    return "tesseract"


def ocr_disponible() -> tuple[bool, str | None]:
    """Comprueba librerías Python y binario Tesseract antes de renderizar."""
    if pdfium is None or pytesseract is None:
        return (
            False,
            "Faltan dependencias de OCR (pypdfium2/pytesseract). "
            "Instalá el proyecto o usá la imagen Docker.",
        )
    comando = _ruta_tesseract()
    if shutil.which(comando) is None:
        return (
            False,
            "No se encontró Tesseract. Instalalo con tesseract-ocr, "
            "tesseract-ocr-eng y tesseract-ocr-spa, o usá Docker.",
        )
    return True, None


def renderizar_paginas(
    ruta: str | Path,
    *,
    max_paginas: int = MAX_PAGINAS_OCR,
    dpi: int = DPI_OCR,
) -> list:
    """Renderiza hasta ``max_paginas`` páginas del PDF como imágenes PIL."""
    if pdfium is None:
        raise RuntimeError("No está instalada la dependencia pypdfium2.")
    if max_paginas < 1:
        raise ValueError("max_paginas debe ser al menos 1.")
    if dpi <= 0:
        raise ValueError("dpi debe ser positivo.")

    imagenes: list = []
    pdf = pdfium.PdfDocument(str(ruta))
    try:
        escala = dpi / 72.0
        for indice in range(min(len(pdf), max_paginas)):
            pagina = pdf[indice]
            try:
                bitmap = pagina.render(scale=escala)
                try:
                    imagenes.append(bitmap.to_pil().copy())
                finally:
                    bitmap.close()
            finally:
                pagina.close()
    finally:
        pdf.close()
    return imagenes


def _resultado(
    *,
    texto: str = "",
    paginas_procesadas: int = 0,
    dpi: int = DPI_OCR,
    idioma: str = IDIOMA_OCR,
    error: str | None = None,
) -> dict:
    return {
        "texto": texto,
        "paginas_procesadas": paginas_procesadas,
        "dpi": dpi,
        "idioma": idioma,
        "error": error,
    }


def ocr_pdf(
    ruta: str | Path,
    *,
    max_paginas: int = MAX_PAGINAS_OCR,
    dpi: int = DPI_OCR,
    idioma: str = IDIOMA_OCR,
) -> dict:
    """Aplica OCR a las primeras páginas y devuelve texto + diagnóstico simple.

    No lanza excepciones por errores de OCR: devuelve ``error`` con el motivo
    para que quien llama decida si responde 422 o registra el fallo.
    """
    disponible, motivo = ocr_disponible()
    if not disponible:
        return _resultado(dpi=dpi, idioma=idioma, error=motivo)

    try:
        imagenes = renderizar_paginas(ruta, max_paginas=max_paginas, dpi=dpi)
    except Exception as error:  # PDF ilegible, página dañada, etc.
        return _resultado(
            dpi=dpi,
            idioma=idioma,
            error=f"No se pudo renderizar el PDF para OCR: {type(error).__name__}: {error}",
        )

    if not imagenes:
        return _resultado(
            dpi=dpi,
            idioma=idioma,
            error="El PDF no tiene páginas para procesar con OCR.",
        )

    try:
        textos = [
            (pytesseract.image_to_string(imagen, lang=idioma) or "").strip()
            for imagen in imagenes
        ]
    except Exception as error:
        return _resultado(
            paginas_procesadas=len(imagenes),
            dpi=dpi,
            idioma=idioma,
            error=f"Falló la ejecución de Tesseract: {type(error).__name__}: {error}",
        )

    texto = "\n".join(fragmento for fragmento in textos if fragmento).strip()
    return _resultado(
        texto=texto,
        paginas_procesadas=len(imagenes),
        dpi=dpi,
        idioma=idioma,
    )
