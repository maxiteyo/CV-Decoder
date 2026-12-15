"""Pruebas del endpoint POST /api/v1/informe (rama feat/informe-llm)."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from src.api.main import app

ROOT = Path(__file__).resolve().parents[1]
CV_EJEMPLO = ROOT / "data" / "ejemplos" / "cv_ejemplo.pdf"
OFERTA_EJEMPLO = (ROOT / "data" / "ejemplos" / "oferta_ejemplo.txt").read_text(encoding="utf-8")


def test_informe_plantilla_no_modifica_el_puntaje() -> None:
    client = TestClient(app)
    with CV_EJEMPLO.open("rb") as f:
        r_base = client.post(
            "/api/v1/analyze-cv",
            files={"cv": ("cv_ejemplo.pdf", f, "application/pdf")},
            data={"oferta": OFERTA_EJEMPLO},
        )
    assert r_base.status_code == 200
    base = r_base.json()

    with CV_EJEMPLO.open("rb") as f:
        r_inf = client.post(
            "/api/v1/informe",
            files={"cv": ("cv_ejemplo.pdf", f, "application/pdf")},
            data={"oferta": OFERTA_EJEMPLO, "modo": "plantilla"},
        )
    assert r_inf.status_code == 200
    body = r_inf.json()

    assert body["diagnostico"]["puntaje_match"] == base["puntaje_match"]
    assert body["diagnostico"]["puntaje_ats"] == base["puntaje_ats"]
    assert body["informe"]["meta"]["degradado"] is False
    assert body["validacion"]["citas_validas_pct"] == 100.0
    assert body["validacion"]["skills_inventadas"] == []


def test_informe_degrada_si_el_proveedor_no_responde(monkeypatch) -> None:
    monkeypatch.setenv("INFORME_PROVEEDOR", "ollama")
    monkeypatch.setenv("INFORME_BASE_URL", "http://127.0.0.1:1")
    monkeypatch.setenv("INFORME_TIMEOUT", "1")

    client = TestClient(app)
    with CV_EJEMPLO.open("rb") as f:
        r_inf = client.post(
            "/api/v1/informe",
            files={"cv": ("cv_ejemplo.pdf", f, "application/pdf")},
            data={"oferta": OFERTA_EJEMPLO, "modo": "llm"},
        )
    assert r_inf.status_code == 200
    body = r_inf.json()
    assert body["informe"]["meta"]["degradado"] is True
    assert body["informe"]["meta"]["motivo_degradacion"] in {"sin_conexion", "timeout"}
    assert body["diagnostico"]["puntaje_match"] == 100.0
