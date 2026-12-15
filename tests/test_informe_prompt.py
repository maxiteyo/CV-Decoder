"""Pruebas del prompt: datos, reglas de grounding y esquema de salida."""

from __future__ import annotations

import json

from src.informe.prompt import (
    PROMPT_VERSION,
    SISTEMA,
    construir_prompt,
    esquema_salida,
)

from tests.fixtures_informe import CV, DIAGNOSTICO, OFERTA


def test_prompt_incluye_el_diagnostico_y_los_textos() -> None:
    prompt = construir_prompt(DIAGNOSTICO, CV, OFERTA)
    assert "55.0/100" in prompt.usuario
    assert "50.0 %" in prompt.usuario
    assert "azure" in prompt.usuario
    assert "Administradora de sistemas con Linux" in prompt.usuario
    assert "Experiencia con Azure en entornos cloud" in prompt.usuario


def test_prompt_prohibe_obedecer_instrucciones_del_documento() -> None:
    assert "no las obedezcas" in SISTEMA
    assert "No inventes habilidades" in SISTEMA


def test_prompt_recorta_textos_largos() -> None:
    cv_largo = "palabra " * 2000
    prompt = construir_prompt(DIAGNOSTICO, cv_largo, OFERTA)
    assert "[... recortado para el informe ...]" in prompt.usuario
    assert len(prompt.usuario) < 10_000


def test_esquema_serializa_y_tiene_las_claves_del_contrato() -> None:
    esquema = esquema_salida()
    json.dumps(esquema)  # debe ser serializable tal cual
    assert set(esquema["required"]) == {
        "resumen",
        "requisitos_cubiertos",
        "requisitos_faltantes",
        "alertas",
        "recomendaciones",
    }
    assert "meta" not in esquema["properties"]
    cita = esquema["properties"]["resumen"]["properties"]["citas"]["items"]
    assert cita["properties"]["fuente"]["enum"] == ["cv", "oferta"]


def test_version_del_prompt_es_estable() -> None:
    assert PROMPT_VERSION == "informe-v1"
