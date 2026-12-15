"""Pruebas de anonimización para proveedores remotos."""

from __future__ import annotations

from src.informe.privacidad import anonimizar, contiene_datos_personales

CV = """John Smith
john.smith@example.com
+91 98765 43210
https://linkedin.com/in/johnsmith
Experiencia
2019 - 2021: Analista de datos en Acme Corp.
Skills: Python, SQL, Excel.
"""


def test_quita_email_telefono_url_y_nombre() -> None:
    texto, mapa = anonimizar(CV)
    assert "john.smith@example.com" not in texto
    assert "98765 43210" not in texto
    assert "linkedin.com/in/johnsmith" not in texto
    assert "John Smith" not in texto
    assert "[EMAIL_1]" in texto
    assert "[TELEFONO_1]" in texto
    assert "[NOMBRE_1]" in texto
    assert mapa["[EMAIL_1]"] == "john.smith@example.com"


def test_conserva_fechas_y_skills() -> None:
    texto, _ = anonimizar(CV)
    assert "2019 - 2021" in texto
    assert "Python" in texto
    assert "Acme Corp" in texto


def test_telefono_con_formato_estadounidense() -> None:
    texto, _ = anonimizar("Llamar al (555) 123-4567 por la tarde.")
    assert "(555) 123-4567" not in texto
    assert "[TELEFONO_1]" in texto


def test_diez_digitos_seguidos() -> None:
    texto, _ = anonimizar("Contacto: 9876543210")
    assert "9876543210" not in texto


def test_contiene_datos_personales() -> None:
    assert contiene_datos_personales(CV)
    assert not contiene_datos_personales("Skills: Python, SQL, Excel.")
