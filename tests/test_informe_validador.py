"""Pruebas del validador: citas literales, skills inventadas y fidelidad."""

from __future__ import annotations

from src.informe.esquema import (
    Afirmacion,
    Cita,
    Informe,
    MetaInforme,
    Recomendacion,
    RequisitoExplicado,
)
from src.informe.validador import evaluar_informe, normalizar, validar_cita

from tests.fixtures_informe import CV, DIAGNOSTICO, OFERTA

def _meta() -> MetaInforme:
    return MetaInforme(modelo="prueba", version_prompt="test-v1", proveedor="test")


def _informe(**cambios) -> Informe:
    base = dict(
        resumen=Afirmacion(
            texto="El CV cubre 2 de 4 requisitos obligatorios. El match es 55.0/100.",
            citas=[Cita(fragmento="Administradora de sistemas con Linux", fuente="cv")],
        ),
        requisitos_cubiertos=[
            RequisitoExplicado(
                skill="linux",
                texto="linux aparece en la experiencia laboral.",
                citas=[Cita(fragmento="Administradora de sistemas con Linux", fuente="cv")],
            )
        ],
        requisitos_faltantes=[
            RequisitoExplicado(
                skill="azure",
                texto="La oferta pide azure y no aparece en el CV.",
                citas=[Cita(fragmento="Experiencia con Azure en entornos cloud", fuente="oferta")],
            )
        ],
        recomendaciones=[
            Recomendacion(
                texto="La oferta pide azure y el CV no lo menciona.",
                citas=[Cita(fragmento="Experiencia con Azure en entornos cloud", fuente="oferta")],
                requisito="azure",
            )
        ],
        meta=_meta(),
    )
    base.update(cambios)
    return Informe(**base)


def test_normalizar_ignora_tildes_mayusculas_y_guiones_de_corte() -> None:
    assert normalizar("Programación") == "programacion"
    assert normalizar("Cyber-\nsecurity") == "cybersecurity"
    assert normalizar("  C++  ") == "c++"


def test_cita_literal_valida_aunque_cambie_el_formato() -> None:
    cita = Cita(fragmento="administradora de SISTEMAS con linux", fuente="cv")
    valida, motivo = validar_cita(cita, CV, OFERTA)
    assert valida, motivo


def test_cita_inventada_se_detecta() -> None:
    cita = Cita(fragmento="Experiencia liderando equipos de 20 personas", fuente="cv")
    valida, motivo = validar_cita(cita, CV, OFERTA)
    assert not valida
    assert motivo == "no_aparece_en_cv"


def test_cita_en_la_fuente_equivocada_se_detecta() -> None:
    # El fragmento existe, pero en la oferta, no en el CV.
    cita = Cita(fragmento="Experiencia con Azure en entornos cloud", fuente="cv")
    valida, motivo = validar_cita(cita, CV, OFERTA)
    assert not valida
    assert motivo == "no_aparece_en_cv"


def test_cita_muy_corta_no_cuenta_como_respaldo() -> None:
    cita = Cita(fragmento="linux", fuente="cv")
    valida, motivo = validar_cita(cita, CV, OFERTA)
    assert not valida
    assert motivo == "cita_muy_corta"


def test_informe_coherente_puntua_completo() -> None:
    resultado = evaluar_informe(_informe(), CV, OFERTA, DIAGNOSTICO)
    assert resultado.afirmaciones == 4
    assert resultado.afirmaciones_respaldadas == 4
    assert resultado.citas == 4
    assert resultado.citas_validas == 4
    assert resultado.skills_inventadas == []
    assert resultado.recomendaciones_invalidas == []
    assert resultado.faltantes_mencionados == 1
    assert resultado.faltantes_totales == 2


def test_skill_que_no_esta_en_el_diagnostico_es_inventada() -> None:
    informe = _informe(
        requisitos_cubiertos=[
            RequisitoExplicado(
                skill="terraform",
                texto="terraform aparece en la experiencia laboral.",
                citas=[Cita(fragmento="Administradora de sistemas con Linux", fuente="cv")],
            )
        ]
    )
    resultado = evaluar_informe(informe, CV, OFERTA, DIAGNOSTICO)
    assert resultado.skills_inventadas == ["terraform"]


def test_recomendacion_sobre_requisito_cubierto_es_invalida() -> None:
    informe = _informe(
        recomendaciones=[
            Recomendacion(
                texto="Conviene mostrar linux en la experiencia.",
                citas=[Cita(fragmento="Administradora de sistemas con Linux", fuente="cv")],
                requisito="linux",
            )
        ]
    )
    resultado = evaluar_informe(informe, CV, OFERTA, DIAGNOSTICO)
    assert resultado.recomendaciones_invalidas == ["linux"]


def test_afirmacion_sin_citas_no_cuenta_como_respaldada() -> None:
    informe = _informe(
        resumen=Afirmacion(texto="El CV cubre 2 de 4 requisitos obligatorios.")
    )
    resultado = evaluar_informe(informe, CV, OFERTA, DIAGNOSTICO)
    assert resultado.afirmaciones_respaldadas == 3
    assert "afirmacion_sin_citas" in resultado.errores


def test_contradiccion_de_puntaje_se_detecta() -> None:
    informe = _informe(
        resumen=Afirmacion(
            texto="El match es 90/100, un encaje excelente.",
            citas=[Cita(fragmento="Administradora de sistemas con Linux", fuente="cv")],
        )
    )
    resultado = evaluar_informe(informe, CV, OFERTA, DIAGNOSTICO)
    assert resultado.contradicciones_puntaje == [
        "resumen: dice 90, el motor dice 55"
    ]


def test_un_puntaje_distinto_mencionado_fuera_del_match_no_alerta() -> None:
    # Hablar del ATS no es contradecir el match.
    informe = _informe(
        resumen=Afirmacion(
            texto="El ATS es 87.5 sobre 100 y el match es 55.0.",
            citas=[Cita(fragmento="Administradora de sistemas con Linux", fuente="cv")],
        )
    )
    resultado = evaluar_informe(informe, CV, OFERTA, DIAGNOSTICO)
    assert resultado.contradicciones_puntaje == []
