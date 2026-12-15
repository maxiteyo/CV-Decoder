"""Datos compartidos por las pruebas del informe (no es un módulo de test)."""

from __future__ import annotations

CV = (
    "Ana Perez\n"
    "Experiencia\n"
    "Administradora de sistemas con Linux y Security en produccion.\n"
    "Programacion en Python y automatizacion de despliegues.\n"
    "Formacion\n"
    "Licenciada en Sistemas.\n"
)

OFERTA = (
    "Requisitos\n"
    "Experiencia con Azure en entornos cloud.\n"
    "Buenas communication skills para trabajar con equipos.\n"
)

DIAGNOSTICO = {
    "puntaje_match": 55.0,
    "puntaje_ats": 87.5,
    "nivel_match": "bueno",
    "requisitos": {
        "obligatorios_cumplidos": ["linux", "security"],
        "obligatorios_faltantes": ["azure", "communication"],
        "deseables_cumplidos": [],
        "deseables_faltantes": [],
        "cobertura_obligatorios": 50.0,
        "cap_match": 55.0,
        "bono_skills": 0.0,
    },
    "evidencia_skills": {
        "en_experiencia": ["linux", "security", "python"],
        "en_resumen": [],
        "en_educacion": [],
        "solo_en_lista": [],
        "confianza": "alta",
    },
    "alertas": [],
    "seniority": {"anos_cv": 6, "anos_pedidos": None, "ajuste": 1.0},
    "dimensiones": {
        "keyword_gap": {
            "coincidencias": ["linux", "security"],
            "faltantes": ["azure", "communication"],
            "total_oferta": 4,
            "total_cv": 3,
        }
    },
}

CITA_CV = {"fragmento": "Administradora de sistemas con Linux", "fuente": "cv"}
CITA_OFERTA = {"fragmento": "Experiencia con Azure en entornos cloud", "fuente": "oferta"}

BORRADOR_VALIDO = {
    "resumen": {
        "texto": "El CV cubre 2 de 4 requisitos obligatorios. El match es 55.0/100.",
        "citas": [CITA_CV],
    },
    "requisitos_cubiertos": [
        {
            "skill": "linux",
            "texto": "linux aparece en la experiencia laboral.",
            "citas": [CITA_CV],
        }
    ],
    "requisitos_faltantes": [
        {
            "skill": "azure",
            "texto": "La oferta pide azure y no aparece en el CV.",
            "citas": [CITA_OFERTA],
        }
    ],
    "alertas": [],
    "recomendaciones": [
        {
            "texto": "La oferta pide azure y el CV no lo menciona.",
            "requisito": "azure",
            "citas": [CITA_OFERTA],
        }
    ],
}
