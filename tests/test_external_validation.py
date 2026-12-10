"""Pruebas de preparación e importación de la validación externa."""

from __future__ import annotations

import sys

import pytest

from src import config

sys.path.insert(0, str(config.ROOT / "scripts"))

import import_external_ratings  # noqa: E402
import prepare_external_validation  # noqa: E402


def test_anonimiza_datos_personales_y_conserva_anios():
    texto = (
        "Ana Perez\nana.perez@example.com\n"
        "+54 11 5555-0101\nhttps://example.com/perfil\n"
        "Trabajó entre 2020-2024 en Buenos Aires."
    )

    limpio = prepare_external_validation._anonimizar(
        texto,
        nombres=["Ana Perez"],
        ubicaciones=["Buenos Aires"],
    )

    assert "[NOMBRE]" in limpio
    assert "[EMAIL]" in limpio
    assert "[TELEFONO]" in limpio
    assert "[URL]" in limpio
    assert "[UBICACION]" in limpio
    assert "2020-2024" in limpio
    assert "Ana Perez" not in limpio
    assert "ana.perez@example.com" not in limpio


def test_combinar_promedia_dos_calificadores():
    candidatos = [
        {"par_id": "a", "cv_texto": "cv", "oferta_texto": "oferta"},
        {"par_id": "b", "cv_texto": "cv", "oferta_texto": "oferta"},
    ]

    filas = import_external_ratings.combinar(
        candidatos,
        [{"a": 80.0, "b": 10.0}, {"a": 60.0, "b": 20.0}],
        "externo_1+externo_2",
    )

    assert [f["puntaje_humano"] for f in filas] == ["70", "15"]
    assert {f["calificador"] for f in filas} == {"externo_1+externo_2"}


def test_combinar_falla_si_falta_un_par():
    with pytest.raises(ValueError, match="Faltan"):
        import_external_ratings.combinar(
            [{"par_id": "a"}, {"par_id": "b"}],
            [{"a": 80.0}],
            "externo_1",
        )


def test_nota_fuera_de_rango_falla():
    with pytest.raises(ValueError, match="0–100"):
        import_external_ratings._nota("101", "a")


def test_nota_normaliza_escala_1_a_10():
    assert import_external_ratings._nota("1", "a", escala_max=10) == 10.0
    assert import_external_ratings._nota("8", "a", escala_max=10) == 80.0
    assert import_external_ratings._nota("10", "a", escala_max=10) == 100.0


def test_nota_fuera_de_escala_1_a_10_falla():
    with pytest.raises(ValueError, match="0–10"):
        import_external_ratings._nota("11", "a", escala_max=10)


def test_acuerdo_reporta_spearman_y_diferencia():
    resultado = import_external_ratings.acuerdo(
        [{"a": 80, "b": 40, "c": 10}, {"a": 70, "b": 50, "c": 20}]
    )

    assert resultado["pares"] == 3
    assert -1 <= resultado["spearman"] <= 1
    assert resultado["diferencia_abs_media"] > 0
