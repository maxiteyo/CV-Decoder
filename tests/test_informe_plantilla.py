"""Pruebas del informe plantilla: determinista, citado y sin inventar."""

from __future__ import annotations

from src.informe.plantilla import buscar_fragmento, generar_plantilla
from src.informe.validador import evaluar_informe

from tests.fixtures_informe import CV, DIAGNOSTICO, OFERTA


def test_buscar_fragmento_devuelve_texto_literal() -> None:
    fragmento = buscar_fragmento(CV, "linux")
    assert fragmento is not None
    assert fragmento in CV
    assert "linux" in fragmento.lower()


def test_buscar_fragmento_acepta_variantes_con_guion() -> None:
    texto = "Trabajé en problem-solving y en atención al cliente."
    fragmento = buscar_fragmento(texto, "problem solving")
    assert fragmento is not None
    assert fragmento in texto


def test_buscar_fragmento_devuelve_none_si_no_esta() -> None:
    assert buscar_fragmento(CV, "kubernetes") is None


def test_plantilla_arma_un_informe_que_el_validador_acepta() -> None:
    informe = generar_plantilla(DIAGNOSTICO, CV, OFERTA)
    resultado = evaluar_informe(informe, CV, OFERTA, DIAGNOSTICO)
    assert resultado.citas > 0
    assert resultado.citas_validas == resultado.citas
    assert resultado.afirmaciones_respaldadas == resultado.afirmaciones
    assert resultado.skills_inventadas == []


def test_plantilla_explica_el_cap_cuando_lo_aplica() -> None:
    informe = generar_plantilla(DIAGNOSTICO, CV, OFERTA)
    assert "limitado a 55.0" in informe.resumen.texto
    assert "cobertura de obligatorios" in informe.resumen.texto


def test_plantilla_solo_recomienda_requisitos_faltantes() -> None:
    informe = generar_plantilla(DIAGNOSTICO, CV, OFERTA)
    faltantes = {
        r.skill for r in informe.requisitos_faltantes
    }
    assert informe.recomendaciones
    assert all(r.requisito in faltantes for r in informe.recomendaciones)


def test_plantilla_no_inventa_skills() -> None:
    informe = generar_plantilla(DIAGNOSTICO, CV, OFERTA)
    conocidas = set(DIAGNOSTICO["requisitos"]["obligatorios_cumplidos"])
    conocidas |= set(DIAGNOSTICO["requisitos"]["obligatorios_faltantes"])
    for skill in informe.skills_mencionadas():
        assert skill in conocidas


def test_plantilla_marca_skills_que_solo_estan_en_la_lista() -> None:
    diagnostico = {
        **DIAGNOSTICO,
        "requisitos": {
            **DIAGNOSTICO["requisitos"],
            "obligatorios_cumplidos": ["linux", "docker"],
            "obligatorios_faltantes": ["azure"],
        },
        "evidencia_skills": {
            **DIAGNOSTICO["evidencia_skills"],
            "solo_en_lista": ["docker"],
        },
        "alertas": ["POSIBLE_KEYWORD_STUFFING"],
    }
    cv = CV + "Habilidades: Docker, Linux, Python.\n"
    oferta = OFERTA + "Se valora Docker para contenedores.\n"
    informe = generar_plantilla(diagnostico, cv, oferta)
    explicado = {r.skill: r.texto for r in informe.requisitos_cubiertos}
    assert "solo en la lista de habilidades" in explicado["docker"]
    assert informe.alertas
    assert informe.alertas[0].codigo == "POSIBLE_KEYWORD_STUFFING"


def test_plantilla_sin_requisitos_no_falla() -> None:
    diagnostico = {
        **DIAGNOSTICO,
        "puntaje_match": 18.0,
        "nivel_match": "bajo",
        "requisitos": {
            "obligatorios_cumplidos": [],
            "obligatorios_faltantes": [],
            "deseables_cumplidos": [],
            "deseables_faltantes": [],
            "cobertura_obligatorios": 0.0,
            "cap_match": None,
            "bono_skills": 0.0,
        },
    }
    informe = generar_plantilla(diagnostico, CV, OFERTA)
    assert "no tenía requisitos detectables" in informe.resumen.texto
    assert informe.requisitos_cubiertos == []
    assert informe.requisitos_faltantes == []
