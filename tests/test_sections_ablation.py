"""Pruebas de los flags de ablación de secciones (mejora #7)."""

from __future__ import annotations

from src.core.diagnostico import detectar_secciones

TEXTO = """Ana Perez
ana.perez@example.com

WORK EXPERIENCE
Data Analyst at Acme, 2020-2024.

EDUCATION
BSc in Computer Science, 2019.

SKILLS
Python, SQL, Docker
"""


def test_sin_ner_usa_encabezados_y_reglas():
    secciones = detectar_secciones(
        TEXTO,
        set(),
        usar_ner=False,
        usar_encabezados=True,
        usar_diccionario=False,
        usar_contacto_regex=True,
    )

    assert secciones["Contacto"] is True
    assert secciones["Experiencia"] is True
    assert secciones["Educacion"] is True
    assert secciones["Habilidades"] is True


def test_solo_ner_no_usa_encabezados_ni_email():
    secciones = detectar_secciones(
        TEXTO,
        {"EMPRESA"},
        usar_ner=True,
        usar_encabezados=False,
        usar_diccionario=False,
        usar_contacto_regex=False,
    )

    assert secciones["Contacto"] is False
    assert secciones["Experiencia"] is True
    assert secciones["Educacion"] is False
    assert secciones["Habilidades"] is False


def test_sin_encabezados_ni_ner_no_inventa_secciones():
    secciones = detectar_secciones(
        TEXTO,
        set(),
        usar_ner=False,
        usar_encabezados=False,
        usar_diccionario=False,
        usar_contacto_regex=False,
    )

    assert not any(secciones.values())


def test_diccionario_detecta_lista_sin_encabezado():
    texto = "Ana Perez\nana.perez@example.com\n\nPython, SQL, Docker"
    secciones_sin = detectar_secciones(
        texto,
        set(),
        usar_ner=False,
        usar_encabezados=False,
        usar_diccionario=False,
        usar_contacto_regex=False,
    )
    secciones_con = detectar_secciones(
        texto,
        set(),
        habilidades=["python", "sql", "docker"],
        usar_ner=False,
        usar_encabezados=False,
        usar_diccionario=True,
        usar_contacto_regex=False,
    )

    assert secciones_sin["Habilidades"] is False
    assert secciones_con["Habilidades"] is True
