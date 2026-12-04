"""Regenera el snapshot versionado del diccionario de habilidades.

Uso:
    uv run python scripts/build_skill_lexicon.py

Las fuentes crudas viven en ``data/raw/referencias`` y no se versionan. El
snapshot ``src/data_loader/lexicon_skills.json`` sí, para que un clon limpio y
el CI tengan exactamente el mismo diccionario.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config
from src.data_loader.skills_lexicon import (
    FUENTES_REQUERIDAS,
    SNAPSHOT_PATH,
    build_skill_lexicon,
)


def main() -> int:
    faltantes = [
        str(config.REFS_DIR / rel)
        for rel in FUENTES_REQUERIDAS
        if not (config.REFS_DIR / rel).exists()
    ]
    if faltantes:
        print("Faltan las fuentes crudas del diccionario:")
        for ruta in faltantes:
            print(f"  - {ruta}")
        return 1

    lexicon = sorted(
        build_skill_lexicon(config.REFS_DIR, None, include_job_skills=False)
    )
    SNAPSHOT_PATH.write_text(
        json.dumps(lexicon, indent=0, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Snapshot actualizado: {SNAPSHOT_PATH} ({len(lexicon)} habilidades)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
