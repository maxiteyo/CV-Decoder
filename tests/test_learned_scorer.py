"""Pruebas del extractor de características del meta-modelo (Entregable A2)."""

from __future__ import annotations

import math

import pytest

from src import config
from src.models.learned_scorer import (
    NOMBRES_FEATURES,
    extraer_caracteristicas,
    vector_caracteristicas,
)

pytestmark = pytest.mark.skipif(
    not (config.MODELS_DIR / "ner_dataturks_sm").exists(),
    reason="Requiere el modelo NER (correr scripts/train_ner.py o download_model.py).",
)

CV_BASE = """Sofia Perez
Senior Java Developer
sofia@example.com

WORK EXPERIENCE
Software Developer at Acme, 2020-2024. Built backend services with Java, Spring, SQL, Docker and Python.

EDUCATION
BSc in Computer Science, University of Buenos Aires, 2019

SKILLS
Java, Spring, SQL, Docker, Kubernetes, AWS, React
"""

OFERTA = """Senior Java Developer
Responsibilities: build backend services, design APIs and maintain databases.
Requirements: 5+ years of Java, Spring, SQL, Docker, Kubernetes, AWS, Azure and Kotlin.
Nice to have: Python, React.
"""

CV_STUFFED = CV_BASE + "\nAzure, Kotlin, Terraform, Machine Learning, TypeScript\n"


def test_extraer_caracteristicas_devuelve_las_ocho_features_en_orden():
    features = extraer_caracteristicas(CV_BASE, OFERTA)

    assert tuple(features) == NOMBRES_FEATURES
    assert len(features) == 8
    assert all(math.isfinite(valor) for valor in features.values())
    assert 0.0 <= features["similitud_tfidf_global"] <= 1.0
    assert 0.0 <= features["similitud_seccion_experiencia"] <= 1.0
    assert 0.0 <= features["similitud_seccion_habilidades"] <= 1.0
    assert 0.0 <= features["cobertura_obligatorios"] <= 1.0
    assert 0.0 <= features["cobertura_deseables"] <= 1.0
    assert 0.0 <= features["ratio_skills_con_evidencia"] <= 1.0
    assert features["skills_solo_lista"] >= 0.0
    assert 0.0 <= features["deficit_seniority"] <= 1.0


def test_vector_respeta_el_orden_de_nombres():
    features = extraer_caracteristicas(CV_BASE, OFERTA)

    assert vector_caracteristicas(CV_BASE, OFERTA) == [
        features[nombre] for nombre in NOMBRES_FEATURES
    ]


def test_cobertura_deseables_es_proporcion_de_cumplidos():
    features = extraer_caracteristicas(CV_BASE, OFERTA)

    assert features["cobertura_deseables"] == pytest.approx(0.5)


def test_keyword_stuffing_aumenta_skills_solo_lista_y_baja_ratio():
    base = extraer_caracteristicas(CV_BASE, OFERTA)
    stuffed = extraer_caracteristicas(CV_STUFFED, OFERTA)

    assert base["skills_solo_lista"] >= 3.0
    assert stuffed["skills_solo_lista"] > base["skills_solo_lista"]
    assert stuffed["ratio_skills_con_evidencia"] < base["ratio_skills_con_evidencia"]


def test_deficit_seniority_normaliza_anos_y_nivel():
    cv_junior = """Ana Junior
Junior Java Developer
ana@example.com

WORK EXPERIENCE
Junior Java Developer at Acme, 2023-2024. Built APIs with Java and SQL.

EDUCATION
BSc in Computer Science, 2023

SKILLS
Java, SQL
"""
    oferta_senior = """Senior Java Developer
Requirements: 5+ years of Java and SQL.
Responsibilities: build backend services and maintain APIs.
"""
    features = extraer_caracteristicas(cv_junior, oferta_senior)

    assert features["deficit_seniority"] == pytest.approx(0.6, abs=0.05)
