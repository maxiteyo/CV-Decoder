"""Pruebas del diccionario de habilidades y su snapshot versionado."""

from __future__ import annotations

import json

from src import config
from src.data_loader.skills_lexicon import (
    FUENTES_REQUERIDAS,
    SNAPSHOT_PATH,
    build_skill_lexicon,
)


def test_snapshot_tiene_habilidades_conocidas():
    lexicon = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))

    assert len(lexicon) >= 500
    assert {"python", "sql", "java", "docker"} <= set(lexicon)


def test_clon_limpio_usa_el_snapshot(tmp_path):
    """Sin data/raw/referencias, el léxico sale del snapshot versionado."""
    lexicon = build_skill_lexicon(tmp_path, None, include_job_skills=False)
    snapshot = set(json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8")))

    assert lexicon == snapshot


def test_snapshot_coincide_con_las_fuentes_si_estan():
    """Si las fuentes crudas están, el snapshot no puede haber quedado viejo."""
    if not all((config.REFS_DIR / rel).exists() for rel in FUENTES_REQUERIDAS):
        return

    construido = build_skill_lexicon(config.REFS_DIR, None, include_job_skills=False)
    snapshot = set(json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8")))

    assert construido == snapshot, (
        "El snapshot quedó desactualizado: corré scripts/build_skill_lexicon.py"
    )
