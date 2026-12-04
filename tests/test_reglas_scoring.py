"""Pruebas de integración de las reglas centrales del scoring.

A diferencia de los tests unitarios de ``cap_por_requisitos`` o
``bono_por_skills``, acá se ejecuta ``analizar()`` completo: lo que importa es
que las reglas se apliquen al resultado final, no que existan como función.

Cubren los puntos que el profesor marcó en la devolución del MVP:
  - el bono se sumaba después del ajuste por seniority;
  - el cap por requisitos faltantes no se verificaba de punta a punta;
  - un CV de 4 años contra una oferta "Senior 8+" daba 100;
  - una skill en la lista contaba igual que una skill demostrada en experiencia.
"""

from __future__ import annotations

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from src import config
from src.core.diagnostico import (
    _ajuste_seniority,
    analizar,
    bono_por_skills,
    cap_por_requisitos,
)
from src.models.calibration import Anclas, calibrar

pytestmark = pytest.mark.skipif(
    not (config.MODELS_DIR / "ner_dataturks_sm").exists(),
    reason="Requiere el modelo NER (correr scripts/train_ner.py).",
)

OFERTA_SEIS_SKILLS = (
    "Software Engineer\n"
    "Responsibilities: build and maintain APIs.\n"
    "Requirements: Python, SQL, Docker, Kubernetes, AWS and Java.\n"
)


def _cv_con_skills_en_experiencia(skills: list[str]) -> str:
    detalle = ", ".join(skills) if skills else "general business tasks"
    return (
        "Ana Perez\n"
        "Email: ana.perez@example.com\n"
        "Work Experience\n"
        f"Software Engineer at Acme, 2020-2024. Worked with {detalle}.\n"
        "Education\n"
        "BSc in Computer Science, 2019\n"
        "Skills\n"
        f"{', '.join(skills) if skills else 'none'}\n"
    )


# --- Casos sintéticos -------------------------------------------------------

CV_CONTADORA_CON_SKILLS_COPIADAS = (
    "Ana Contadora\n"
    "Email: ana.contadora@example.com\n"
    "Work Experience\n"
    "Contadora en Estudio Perez, 2018-2024. Liquidacion de sueldos e impuestos.\n"
    "Education\n"
    "Contadora Publica, Universidad Nacional, 2017\n"
    "Skills\n"
    "Python, SQL, Docker, Kubernetes, AWS, Java, Spring, React, .NET, CI/CD\n"
)

OFERTA_DATA_ENGINEER = (
    "Data Engineer\n"
    "Requirements: Python, SQL, Docker, Kubernetes, AWS, Java, Spring, React, "
    ".NET and CI/CD.\n"
    "Responsibilities: build and maintain data pipelines.\n"
)

CV_DATA_ENGINEER_CON_EXPERIENCIA = (
    "Juan Perez\n"
    "Email: juan.perez@example.com\n"
    "Work Experience\n"
    "Data Engineer at Acme, 2020-2024. Built pipelines with Python, SQL, Docker, "
    "Kubernetes, AWS, Java, Spring, React, .NET and CI/CD.\n"
    "Education\n"
    "BSc Computer Science, 2019\n"
    "Skills\n"
    "Python, SQL\n"
)

OFERTA_SENIOR_DATA_ENGINEER = (
    "Senior Data Engineer\n"
    "Requirements: 8+ years of experience with Python, SQL, Docker, Kubernetes, "
    "AWS, Java, Spring, React, .NET and CI/CD.\n"
    "Responsibilities: lead data platform projects.\n"
)


# --- Cap por requisitos faltantes -------------------------------------------

@pytest.mark.parametrize(
    "skills,cobertura,cap",
    [
        ([], 0.0, 25.0),
        (["Python"], 16.7, 55.0),
        (["Python", "SQL"], 33.3, 75.0),
        (["Python", "SQL", "Docker"], 50.0, None),
    ],
)
def test_cap_gradual_se_aplica_al_resultado_final(skills, cobertura, cap):
    """El cap por cobertura se aplica último y manda sobre similitud y bono."""
    resultado = analizar(
        _cv_con_skills_en_experiencia(skills),
        OFERTA_SEIS_SKILLS,
        motor_similitud="tfidf",
    )
    requisitos = resultado["requisitos"]

    assert requisitos["cobertura_obligatorios"] == pytest.approx(cobertura, abs=0.2)
    assert requisitos["cap_match"] == cap
    if cap is not None:
        assert resultado["puntaje_match"] <= cap
        assert resultado["puntaje_match"] == pytest.approx(cap, abs=0.1)


def test_cap_no_se_aplica_si_la_cobertura_llega_al_50_por_ciento():
    resultado = analizar(
        _cv_con_skills_en_experiencia(["Python", "SQL", "Docker"]),
        OFERTA_SEIS_SKILLS,
        motor_similitud="tfidf",
    )

    assert resultado["requisitos"]["cap_match"] is None
    assert resultado["puntaje_match"] > 75.0


# --- Bono por skills --------------------------------------------------------

def test_bono_se_suma_antes_del_ajuste_seniority():
    """El bono no se suma después del ajuste: el déficit también lo castiga."""
    resultado = analizar(
        CV_DATA_ENGINEER_CON_EXPERIENCIA,
        OFERTA_SENIOR_DATA_ENGINEER,
        motor_similitud="tfidf",
    )

    similitud = resultado["dimensiones"]["similitud"]["puntaje"]
    bono = resultado["requisitos"]["bono_skills"]
    ajuste = resultado["seniority"]["ajuste"]
    cap = resultado["requisitos"]["cap_match"]

    assert bono > 0
    assert ajuste < 1.0

    con_bono = min(100.0, similitud + bono)
    esperado = min(con_bono * ajuste, cap) if cap is not None else con_bono * ajuste

    assert resultado["puntaje_match"] == pytest.approx(esperado, abs=0.1)


def test_bono_por_skills_coincidentes():
    """Con 4 o más coincidencias el bono es 8 por skill, con tope 40."""
    assert bono_por_skills(3) == 0.0
    assert bono_por_skills(4) == 32.0
    assert bono_por_skills(5) == 40.0
    assert bono_por_skills(10) == 40.0

    resultado = analizar(
        _cv_con_skills_en_experiencia(["Python", "SQL", "Docker", "Kubernetes"]),
        OFERTA_SEIS_SKILLS,
        motor_similitud="tfidf",
    )
    assert resultado["requisitos"]["bono_skills"] == 32.0


# --- Evidencia de skills ----------------------------------------------------

def test_skills_solo_en_lista_no_cuentan_para_cobertura_ni_bono():
    resultado = analizar(
        CV_CONTADORA_CON_SKILLS_COPIADAS,
        OFERTA_DATA_ENGINEER,
        motor_similitud="tfidf",
    )

    assert resultado["requisitos"]["cobertura_obligatorios"] == 0.0
    assert resultado["requisitos"]["bono_skills"] == 0.0
    assert set(resultado["evidencia_skills"]["en_experiencia"]) == set()
    assert "python" in resultado["evidencia_skills"]["solo_en_lista"]


def test_contadora_que_copia_la_oferta_no_llega_a_match_alto():
    resultado = analizar(
        CV_CONTADORA_CON_SKILLS_COPIADAS,
        OFERTA_DATA_ENGINEER,
        motor_similitud="tfidf",
    )

    assert resultado["puntaje_match"] <= 25.0
    assert "POSIBLE_KEYWORD_STUFFING" in resultado["alertas"]


def test_mismas_skills_en_experiencia_suben_el_match():
    copiadas = analizar(
        CV_CONTADORA_CON_SKILLS_COPIADAS,
        OFERTA_DATA_ENGINEER,
        motor_similitud="tfidf",
    )
    demostradas = analizar(
        CV_CONTADORA_CON_SKILLS_COPIADAS.replace(
            "Liquidacion de sueldos e impuestos.",
            "Liquidacion de sueldos e impuestos con Python, SQL, Docker, "
            "Kubernetes, AWS, Java, Spring, React, .NET y CI/CD.",
        ),
        OFERTA_DATA_ENGINEER,
        motor_similitud="tfidf",
    )

    assert demostradas["puntaje_match"] > copiadas["puntaje_match"]
    assert "POSIBLE_KEYWORD_STUFFING" not in demostradas["alertas"]


def test_sin_experiencia_detectada_usa_fallback_y_lo_declara():
    cv_sin_experiencia = (
        "Ana Developer\n"
        "Email: ana@example.com\n"
        "Education\n"
        "BSc Computer Science, 2024\n"
        "Skills\n"
        "Python, SQL, Docker, Kubernetes\n"
    )
    resultado = analizar(cv_sin_experiencia, OFERTA_SEIS_SKILLS, motor_similitud="tfidf")

    assert resultado["evidencia_skills"]["confianza"] == "baja"
    assert resultado["requisitos"]["cobertura_obligatorios"] > 0


# --- Seniority --------------------------------------------------------------

def test_cv_4_anios_vs_senior_8_no_da_100():
    """El caso que marcó el profesor: el ajuste por seniority debe notarse."""
    resultado = analizar(
        CV_DATA_ENGINEER_CON_EXPERIENCIA,
        OFERTA_SENIOR_DATA_ENGINEER,
        motor_similitud="tfidf",
    )

    assert resultado["seniority"]["anos_cv"] == 4
    assert resultado["seniority"]["anos_pedidos"] == 8
    assert resultado["seniority"]["ajuste"] < 1.0
    assert resultado["puntaje_match"] < 100.0


def test_seniority_no_bonifica_experiencia_de_mas():
    resultado = analizar(
        CV_DATA_ENGINEER_CON_EXPERIENCIA.replace("2020-2024", "2010-2024"),
        "Data Engineer\nResponsibilities: build APIs.\nRequirements: Python and SQL.\n",
        motor_similitud="tfidf",
    )
    assert resultado["seniority"]["ajuste"] == 1.0


# --- Independencia de ATS ---------------------------------------------------

def test_ats_no_depende_de_la_oferta():
    oferta_a = "Data Engineer\nRequirements: Python, SQL and Docker.\n"
    oferta_b = "Chef\nRequirements: cooking, kitchen and planning.\n"

    a = analizar(CV_DATA_ENGINEER_CON_EXPERIENCIA, oferta_a, motor_similitud="tfidf")
    b = analizar(CV_DATA_ENGINEER_CON_EXPERIENCIA, oferta_b, motor_similitud="tfidf")

    assert a["puntaje_ats"] == b["puntaje_ats"]
    assert a["puntaje_match"] != b["puntaje_match"]


@pytest.mark.parametrize(
    "cv,oferta",
    [
        (CV_CONTADORA_CON_SKILLS_COPIADAS, OFERTA_DATA_ENGINEER),
        (CV_DATA_ENGINEER_CON_EXPERIENCIA, OFERTA_SENIOR_DATA_ENGINEER),
        (_cv_con_skills_en_experiencia([]), OFERTA_SEIS_SKILLS),
    ],
)
def test_match_y_ats_siempre_en_rango(cv, oferta):
    resultado = analizar(cv, oferta, motor_similitud="tfidf")
    assert 0.0 <= resultado["puntaje_match"] <= 100.0
    assert 0.0 <= resultado["puntaje_ats"] <= 100.0
    assert 0.5 <= resultado["seniority"]["ajuste"] <= 1.0


# --- Propiedades ------------------------------------------------------------

@settings(max_examples=200, deadline=None)
@given(
    x=st.floats(min_value=0.0, max_value=1.0),
    y=st.floats(min_value=0.0, max_value=1.0),
)
def test_calibrar_es_monotono_y_queda_en_rango(x, y):
    anclas = Anclas(a0=0.0, a1=0.03, a2=0.05, a3=0.16)
    px, py = calibrar(x, anclas), calibrar(y, anclas)

    assert 0.0 <= px <= 100.0
    if x <= y:
        assert px <= py


@settings(max_examples=200, deadline=None)
@given(cobertura=st.floats(min_value=0.0, max_value=100.0))
def test_cap_es_monotono_no_creciente(cobertura):
    cap = cap_por_requisitos(cobertura)
    assert cap in {None, 25.0, 55.0, 75.0}
    if cap is not None:
        assert cap <= 75.0
    if cobertura >= 50.0:
        assert cap is None


@settings(max_examples=200, deadline=None)
@given(coincidencias=st.integers(min_value=0, max_value=100))
def test_bono_en_rango_y_monotono(coincidencias):
    bono = bono_por_skills(coincidencias)
    assert 0.0 <= bono <= 40.0
    assert bono_por_skills(coincidencias + 1) >= bono


@settings(max_examples=200, deadline=None)
@given(
    anos_cv=st.integers(min_value=0, max_value=40),
    anos_pedidos=st.integers(min_value=1, max_value=40),
    nivel_cv=st.sampled_from([None, "junior", "mid", "senior", "lead"]),
    nivel_oferta=st.sampled_from([None, "junior", "mid", "senior", "lead"]),
)
def test_ajuste_seniority_queda_entre_0_5_y_1(anos_cv, anos_pedidos, nivel_cv, nivel_oferta):
    ajuste = _ajuste_seniority(anos_cv, anos_pedidos, nivel_cv, nivel_oferta)
    assert 0.5 <= ajuste <= 1.0
