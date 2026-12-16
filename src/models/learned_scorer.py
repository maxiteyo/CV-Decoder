"""Características tabulares para el meta-modelo supervisado (Entregable A2).

Cada par CV-oferta se representa con ocho señales del pipeline. Las similitudes
se calculan con TF-IDF crudo (0 a 1) y las coberturas como proporciones (0 a 1).
Las características anti-manipulación separan las skills respaldadas por
experiencia/resumen de las que solo aparecen en una lista suelta.
"""

from __future__ import annotations

from functools import lru_cache

import joblib
import numpy as np

from src import config
from src.core.diagnostico import (
    NIVEL_VALORES,
    _evidencia_habilidades,
    _habilidades_de_texto,
    analizar,
    segmentar_cv,
    segmentar_oferta,
)
from src.core.nlp_engine import get_nlp
from src.models.similarity import get_similarity_model

RUTA_MODELO_RIDGE = config.MODELS_DIR / "meta_scorer_ridge.joblib"
RUTA_MODELO_ARBOL = config.MODELS_DIR / "meta_scorer_arbol.joblib"

NOMBRES_FEATURES = (
    "similitud_tfidf_global",
    "similitud_seccion_experiencia",
    "similitud_seccion_habilidades",
    "cobertura_obligatorios",
    "cobertura_deseables",
    "ratio_skills_con_evidencia",
    "skills_solo_lista",
    "deficit_seniority",
)


def _similitud_seccion(modelo, texto_a: str, texto_b: str) -> float:
    if not texto_a.strip() or not texto_b.strip():
        return 0.0
    return round(float(modelo.similitud(texto_a, texto_b)), 6)


def _deficit_seniority(diagnostico: dict) -> float:
    seniority = diagnostico["seniority"]
    componentes: list[float] = []

    anos_cv = seniority.get("anos_cv")
    anos_pedidos = seniority.get("anos_pedidos")
    if anos_cv is not None and anos_pedidos:
        componentes.append(max(0.0, (anos_pedidos - anos_cv) / anos_pedidos))

    nivel_cv = seniority.get("nivel_cv")
    nivel_oferta = seniority.get("nivel_oferta")
    if nivel_cv in NIVEL_VALORES and nivel_oferta in NIVEL_VALORES:
        max_nivel = max(NIVEL_VALORES.values())
        diferencia = NIVEL_VALORES[nivel_oferta] - NIVEL_VALORES[nivel_cv]
        componentes.append(max(0.0, diferencia / max_nivel))

    if not componentes:
        return 0.0
    return round(sum(componentes) / len(componentes), 4)


def extraer_caracteristicas(
    cv_texto: str,
    oferta_texto: str,
    diagnostico: dict | None = None,
) -> dict[str, float]:
    """Extrae el vector de características de un par CV-oferta.

    ``diagnostico`` permite reutilizar un resultado de ``analizar`` ya calculado
    (por ejemplo, en la API) para no procesar el CV dos veces.
    """
    if diagnostico is None:
        diagnostico = analizar(cv_texto, oferta_texto, motor_similitud="tfidf")
    nlp = get_nlp()
    modelo = get_similarity_model("tfidf")
    cv_secciones = segmentar_cv(cv_texto)
    oferta_secciones = segmentar_oferta(oferta_texto)
    evidencia = _evidencia_habilidades(cv_secciones, nlp)

    requisitos = oferta_secciones["requisitos"]
    if not (oferta_secciones["requisitos"] or oferta_secciones["deseables"]):
        requisitos = oferta_texto
    responsabilidades = oferta_secciones["responsabilidades"]

    habilidades_lista = _habilidades_de_texto(
        cv_secciones.get("habilidades", ""), nlp
    )
    skills_con_evidencia = (
        set(evidencia["en_experiencia"])
        | set(evidencia["en_resumen"])
        | set(evidencia["en_educacion"])
    )
    habilidades_filtradas = " ".join(
        sorted(habilidades_lista & skills_con_evidencia)
    )

    fuertes = set(evidencia["en_experiencia"]) | set(evidencia["en_resumen"])
    todas_las_skills = (
        fuertes
        | set(evidencia["en_educacion"])
        | set(evidencia["solo_en_lista"])
    )
    ratio_skills = (
        len(fuertes) / len(todas_las_skills) if todas_las_skills else 0.0
    )

    requisitos_oferta = (
        set(diagnostico["requisitos"]["obligatorios_cumplidos"])
        | set(diagnostico["requisitos"]["obligatorios_faltantes"])
        | set(diagnostico["requisitos"]["deseables_cumplidos"])
        | set(diagnostico["requisitos"]["deseables_faltantes"])
    )
    skills_solo_lista = len(set(evidencia["solo_en_lista"]) & requisitos_oferta)

    deseables_cumplidos = len(diagnostico["requisitos"]["deseables_cumplidos"])
    deseables_faltantes = len(diagnostico["requisitos"]["deseables_faltantes"])
    total_deseables = deseables_cumplidos + deseables_faltantes
    cobertura_deseables = (
        deseables_cumplidos / total_deseables if total_deseables else 1.0
    )

    return {
        "similitud_tfidf_global": round(
            float(modelo.similitud(cv_texto, oferta_texto)), 6
        ),
        "similitud_seccion_experiencia": _similitud_seccion(
            modelo, cv_secciones.get("experiencia", ""), responsabilidades
        ),
        "similitud_seccion_habilidades": _similitud_seccion(
            modelo, habilidades_filtradas, requisitos
        ),
        "cobertura_obligatorios": round(
            float(diagnostico["requisitos"]["cobertura_obligatorios"]) / 100.0,
            6,
        ),
        "cobertura_deseables": round(cobertura_deseables, 6),
        "ratio_skills_con_evidencia": round(ratio_skills, 6),
        "skills_solo_lista": float(skills_solo_lista),
        "deficit_seniority": _deficit_seniority(diagnostico),
    }


def vector_caracteristicas(
    cv_texto: str,
    oferta_texto: str,
    diagnostico: dict | None = None,
) -> list[float]:
    """Devuelve el vector en el orden fijo de ``NOMBRES_FEATURES``."""
    datos = extraer_caracteristicas(cv_texto, oferta_texto, diagnostico=diagnostico)
    return [datos[nombre] for nombre in NOMBRES_FEATURES]


def predecir_meta(
    modelo,
    cv_texto: str,
    oferta_texto: str,
    diagnostico: dict | None = None,
) -> float:
    """Predice el puntaje 0-100 de un pipeline supervisado ya entrenado."""
    vector = vector_caracteristicas(cv_texto, oferta_texto, diagnostico=diagnostico)
    valor = float(modelo.predict(np.asarray([vector], dtype=float))[0])
    return round(max(0.0, min(100.0, valor)), 1)


@lru_cache(maxsize=1)
def get_meta_modelo_ridge():
    if not RUTA_MODELO_RIDGE.exists():
        raise FileNotFoundError(
            f"No se encontró el meta-modelo Ridge en {RUTA_MODELO_RIDGE}. "
            "Entrenalo con: uv run python scripts/train_meta_scorer.py"
        )
    return joblib.load(RUTA_MODELO_RIDGE)
