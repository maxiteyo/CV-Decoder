"""Pruebas de las verificaciones del bootstrap (mejora #5c)."""

from __future__ import annotations

import json
import sys

from src import config

sys.path.insert(0, str(config.ROOT / "scripts"))

import bootstrap  # noqa: E402


def test_python_312_pasa():
    ok, mensaje = bootstrap.verificar_python((3, 12))
    assert ok is True
    assert "Python" in mensaje


def test_lexico_real_tiene_el_minimo():
    ok, mensaje = bootstrap.verificar_lexico()
    assert ok is True
    assert "811" in mensaje or "habilidades" in mensaje


def test_lexico_inexistente_falla(tmp_path):
    ok, mensaje = bootstrap.verificar_lexico(tmp_path / "no-existe.json")
    assert ok is False
    assert "No existe" in mensaje


def test_lexico_demasiado_chico_falla(tmp_path):
    ruta = tmp_path / "lexicon.json"
    ruta.write_text(json.dumps(["python", "sql"]), encoding="utf-8")

    ok, mensaje = bootstrap.verificar_lexico(ruta)

    assert ok is False
    assert "al menos" in mensaje
