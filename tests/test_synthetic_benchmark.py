"""Pruebas del benchmark sintético versionado (mejora #8)."""

from __future__ import annotations

import csv
import json
import subprocess
import sys

import pytest

from src import config

SAMPLE = config.ROOT / "data" / "benchmarks_sample"
CSV = SAMPLE / "pares_calificados.csv"

pytestmark = pytest.mark.skipif(
    not (config.MODELS_DIR / "ner_dataturks_sm").exists(),
    reason="Requiere el modelo NER (correr scripts/download_model.py).",
)


def _filas() -> list[dict]:
    with open(CSV, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_archivos_del_set_sintetico_existen():
    assert (SAMPLE / "README.md").exists()
    assert len(list((SAMPLE / "cvs").glob("*.txt"))) == 12
    assert len(list((SAMPLE / "ofertas").glob("*.txt"))) == 12
    assert CSV.exists()


def test_csv_tiene_contrato_y_no_mezcla_cvs():
    filas = _filas()
    requeridas = {
        "par_id",
        "cv_id",
        "oferta_id",
        "oferta_titulo",
        "cv_texto",
        "oferta_texto",
        "puntaje_humano",
        "calificador",
        "split",
        "tipo",
        "fecha",
        "comentario",
    }

    assert len(filas) == 36
    assert requeridas <= set(filas[0])
    assert {f["split"] for f in filas} == {"calibracion", "test"}
    assert {f["calificador"] for f in filas} == {"sintetico"}
    assert not (
        {f["cv_id"] for f in filas if f["split"] == "calibracion"}
        & {f["cv_id"] for f in filas if f["split"] == "test"}
    )
    assert any(float(f["puntaje_humano"]) >= 20 for f in filas)
    assert any(float(f["puntaje_humano"]) < 20 for f in filas)


def test_casos_especiales_estan_en_el_set():
    cv_qa = (SAMPLE / "cvs" / "qa_stuffed.txt").read_text(encoding="utf-8")
    cv_nurse = (SAMPLE / "cvs" / "nurse.txt").read_text(encoding="utf-8")

    assert "SKILLS" in cv_qa
    assert "Selenium" not in cv_qa.split("SKILLS")[0]
    assert "SKILLS" not in cv_nurse


def test_no_hay_correos_reales_obvios():
    filas = _filas()
    for fila in filas:
        assert "@example.com" in fila["cv_texto"]
        assert "@gmail.com" not in fila["cv_texto"]
        assert "@hotmail.com" not in fila["cv_texto"]


def test_smoke_eval_match_sobre_el_set_sintetico(tmp_path):
    reporte = tmp_path / "sintetico.json"
    comando = [
        sys.executable,
        "scripts/eval_match.py",
        "--archivo",
        str(CSV),
        "--buenos",
        str(tmp_path / "no-existe.csv"),
        "--split",
        "all",
        "--max",
        "12",
        "--json",
        str(reporte),
    ]

    resultado = subprocess.run(
        comando,
        cwd=config.ROOT,
        capture_output=True,
        text=True,
        check=False,
    )

    assert resultado.returncode in {0, 1}, resultado.stderr
    datos = json.loads(reporte.read_text(encoding="utf-8"))
    assert datos["pares"] == 12
    assert datos["split"] == "all"
    assert -1.0 <= datos["spearman"] <= 1.0
    assert "calibracion" in datos
