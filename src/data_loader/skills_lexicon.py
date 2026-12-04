"""Construcción de un diccionario curado de habilidades.

Se combinan tres fuentes (todas dentro de data/raw/referencias y data/raw):
  1. keyword + synonyms del dataset "ats-resume-keyword-dataset" (MIT),
  2. lista de habilidades y sinónimos del proyecto "ats-screener" (MIT),
  3. nombres de habilidades más frecuentes de job_skills.csv (muestra).

El diccionario sirve para LIMPIAR el dataset ruidoso de 5029 CVs: sólo se
conservan como "habilidad" las marcas que estén en este diccionario.

Reproducibilidad: las fuentes crudas no se versionan. Por eso hay un snapshot
``lexicon_skills.json`` al lado de este archivo. Si las fuentes no están (clon
limpio, CI), se usa el snapshot. Para regenerarlo después de cambiar las
fuentes:

    uv run python scripts/build_skill_lexicon.py
"""

import json
import re
from pathlib import Path

SNAPSHOT_PATH = Path(__file__).with_name("lexicon_skills.json")

# Archivos mínimos que tienen que existir para construir desde las fuentes.
FUENTES_REQUERIDAS = (
    Path("ats_resume_keyword_dataset") / "keywords.json",
    Path("ats_screener") / "skills-taxonomy.ts",
    Path("ats_screener") / "synonyms.ts",
)

# Palabras genéricas que NO son habilidades. Se excluyen siempre.
BLACKLIST: set[str] = {
    "skills", "skill", "work", "personal", "information", "knowledge",
    "nationality", "company", "companies", "project", "projects", "name",
    "address", "email", "phone", "mobile", "objective", "summary", "profile",
    "reference", "references", "hobby", "hobbies", "declaration", "date",
    "birth", "gender", "marital", "status", "year", "years", "month",
    "experience", "education", "details", "resume", "cv", "page", "total",
}

# Palabras del inglés general o abreviaturas ambiguas que en CVs reales generan
# falsos positivos (aparecen en cualquier frase, no identifican una habilidad).
# Se detectaron midiendo el banco de 187 CVs reales: "qualification" aparecía en
# 96 CVs, "ms" en 80, "word" en 54. Las formas específicas ("ms office",
# "ms word", "communication skills", "graphic design") se mantienen.
# Nota: términos genéricos que sí son competencias ("communication", "planning",
# "design", "monitoring") se conservan a propósito.
RUIDO_CVS_REALES: set[str] = {
    "qualification", "qualifications", "technology", "technologies", "word",
    "objectives", "mba", "ip", "target", "expansion", "interviews",
    "instruction", "legal", "express", "rice", "ts", "ms", "pt",
    "years of experience", "years experience",
}

# Términos técnicos específicos que faltaban en las fuentes originales. Se
# agregan a mano porque son señales fuertes en ofertas de QA/mobile y evitan
# que el diccionario los ignore (antes "Espresso" y "XCUITest" no existían).
REFUERZO_TECNICO: set[str] = {
    "qa", "espresso", "xcuitest", "appium", "katalon", "selendroid",
    "monkeytalk", "postman", "intellij http client", "charles proxy",
    "splunk", "sentry", "functional programming", "test planning",
    "test strategy", "ui automation", "mobile app automation", "api",
    "api testing", "oop", "object-oriented programming",
}

# Extrae cadenas entre comillas simples o dobles de un archivo TypeScript.
_TS_STRING = re.compile(r"['\"]([A-Za-z0-9+#./&\- ]{2,40})['\"]")


def _strings_from_ts(path: Path) -> set[str]:
    if not path.exists():
        return set()
    text = path.read_text(encoding="utf-8", errors="replace")
    return {match.strip().lower() for match in _TS_STRING.findall(text)}


def _load_keyword_dataset(refs_dir: Path) -> set[str]:
    lexicon: set[str] = set()
    json_path = refs_dir / "ats_resume_keyword_dataset" / "keywords.json"
    if not json_path.exists():
        return lexicon
    for entry in json.loads(json_path.read_text(encoding="utf-8")):
        lexicon.add(entry["keyword"].strip().lower())
        for synonym in entry.get("synonyms", []):
            lexicon.add(str(synonym).strip().lower())
    return lexicon


def _load_screener(refs_dir: Path) -> set[str]:
    base = refs_dir / "ats_screener"
    lexicon = _strings_from_ts(base / "skills-taxonomy.ts")
    lexicon |= _strings_from_ts(base / "synonyms.ts")
    return lexicon


def _load_job_skills(csv_path: Path, max_rows: int = 50_000) -> set[str]:
    """Toma nombres de habilidades de las primeras filas de job_skills.csv."""
    lexicon: set[str] = set()
    if not csv_path.exists():
        return lexicon
    with open(csv_path, encoding="utf-8", errors="replace") as handle:
        for index, line in enumerate(handle):
            if index == 0 or index > max_rows:
                continue
            parts = line.split(",", 1)
            if len(parts) < 2:
                continue
            for skill in parts[1].split(","):
                skill = skill.strip().strip('"').lower()
                if 1 < len(skill) <= 40:
                    lexicon.add(skill)
    return lexicon


def _load_snapshot(path: Path = SNAPSHOT_PATH) -> set[str]:
    """Carga el snapshot versionado del diccionario (para clones limpios/CI)."""
    if not path.exists():
        return set()
    try:
        datos = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()
    return {
        str(item).strip().lower()
        for item in datos
        if isinstance(item, str) and len(item.strip()) >= 2
    }


def build_skill_lexicon(
    refs_dir: Path,
    job_skills_csv: Path | None = None,
    include_job_skills: bool = True,
) -> set[str]:
    # Clon limpio o CI: no están las fuentes crudas, se usa el snapshot.
    if not all((refs_dir / rel).exists() for rel in FUENTES_REQUERIDAS):
        lexicon = _load_snapshot()
        if include_job_skills and job_skills_csv is not None:
            lexicon |= _load_job_skills(job_skills_csv)
        return lexicon

    lexicon = set()
    lexicon |= _load_keyword_dataset(refs_dir)
    lexicon |= _load_screener(refs_dir)
    lexicon |= REFUERZO_TECNICO
    if include_job_skills and job_skills_csv is not None:
        lexicon |= _load_job_skills(job_skills_csv)

    # Saneamos: quitamos lista negra y cadenas demasiado cortas.
    return {
        item
        for item in lexicon
        if item not in BLACKLIST and item not in RUIDO_CVS_REALES and len(item) >= 2
    }
