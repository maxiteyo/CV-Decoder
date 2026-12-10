"""Prepara una validación externa ciega de 20 pares buenos + 10 controles.

Uso:
    uv run python scripts/prepare_external_validation.py
    uv run python scripts/prepare_external_validation.py --n-buenos 20 --n-control 10

Genera en ``data/benchmarks/externo/``:

- ``candidatos.csv``: pares anonimizados con metadata y nota vacía.
- ``planilla_ciega.csv``: solo par_id, textos, nota y comentario; es la que se
  comparte con el calificador externo.
- ``README.md``: instrucciones para el calificador y para el coordinador.

No usa CVs del benchmark actual ni CVs de entrenamiento del NER: toma dev/test
de DataTurks que no estén en ``pares_calificados.csv`` ni en ``pares_buenos.csv``.
"""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_ceiling_pairs import (  # noqa: E402
    GRADOS,
    _candidatos,
    _cargar_cvs,
    _cargar_ofertas,
    _tokens_titulo,
)
from src import config  # noqa: E402
from src.core.nlp_engine import get_skill_lexicon  # noqa: E402

EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b")
URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
HEX_RE = re.compile(r"\b[a-f0-9]{16,}\b", re.IGNORECASE)
PHONE_RE = re.compile(r"\+?\d[\d\s().-]{7,}\d")

COLUMNAS_CANDIDATOS = [
    "par_id",
    "cv_id",
    "cv_designacion",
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
    "skills_compartidas",
]
COLUMNAS_CIEJAS = ["par_id", "cv_texto", "oferta_texto", "puntaje_humano", "comentario"]
COLUMNAS_REVISION = [
    "par_id",
    "tipo",
    "cv_id",
    "cv_designacion",
    "oferta_titulo",
    "skills_compartidas",
    "comentario",
]


def _leer_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _cargar_usados() -> tuple[set[str], set[str]]:
    cvs, ofertas = set(), set()
    for nombre in ("pares_calificados.csv", "pares_para_calificar.csv", "pares_buenos.csv"):
        path = config.BENCHMARKS_DIR / nombre
        if not path.exists():
            continue
        for fila in _leer_csv(path):
            if fila.get("cv_id"):
                cvs.add(str(fila["cv_id"]).strip())
            if fila.get("oferta_id"):
                ofertas.add(str(fila["oferta_id"]).strip())
    return cvs, ofertas


def _cargar_cvs_holdout(usados: set[str]) -> list[dict]:
    cvs = []
    for nombre in ("dev", "test"):
        path = config.NER_DIR / f"{nombre}.jsonl"
        if not path.exists():
            continue
        with open(path, encoding="utf-8") as handle:
            for linea in handle:
                if not linea.strip():
                    continue
                obj = json.loads(linea)
                cv_id = str(obj.get("id", "")).strip()
                if not cv_id or cv_id in usados:
                    continue
                texto = obj.get("text") or ""
                designaciones, nombres, ubicaciones = [], [], []
                for entidad in obj.get("entities", []):
                    etiqueta = entidad.get("label")
                    inicio, fin = entidad.get("start"), entidad.get("end")
                    if not isinstance(inicio, int) or not isinstance(fin, int):
                        continue
                    fragmento = " ".join(texto[inicio:fin].split())
                    if etiqueta == "PUESTO":
                        tokens = _tokens_titulo(fragmento)
                        if tokens and not tokens <= GRADOS:
                            designaciones.append((fragmento, tokens))
                    elif etiqueta == "PERSONA":
                        nombres.append(fragmento)
                    elif etiqueta == "UBICACION":
                        ubicaciones.append(fragmento)
                vistas = set()
                unicas = []
                for titulo, tokens in designaciones:
                    if titulo not in vistas:
                        vistas.add(titulo)
                        unicas.append((titulo, tokens))
                designaciones = unicas
                if designaciones:
                    cvs.append(
                        {
                            "id": cv_id,
                            "text": texto,
                            "designaciones": designaciones,
                            "nombres": [n for n in nombres if n],
                            "ubicaciones": [u for u in ubicaciones if u],
                        }
                    )
    return cvs


def _reemplazar_telefonos(texto: str) -> str:
    def _reemplazo(match: re.Match) -> str:
        valor = match.group(0)
        digitos = sum(c.isdigit() for c in valor)
        if digitos < 9:
            return valor
        if re.fullmatch(r"\d{4}[-/]\d{4}", valor.strip()):
            return valor
        return "[TELEFONO]"

    return PHONE_RE.sub(_reemplazo, texto)


def _anonimizar(texto: str, nombres: list[str] | None = None, ubicaciones: list[str] | None = None) -> str:
    for nombre in sorted(nombres or [], key=len, reverse=True):
        if nombre:
            texto = re.sub(re.escape(nombre), "[NOMBRE]", texto, flags=re.IGNORECASE)
    for ubicacion in sorted(ubicaciones or [], key=len, reverse=True):
        if ubicacion:
            texto = re.sub(re.escape(ubicacion), "[UBICACION]", texto, flags=re.IGNORECASE)
    texto = EMAIL_RE.sub("[EMAIL]", texto)
    texto = URL_RE.sub("[URL]", texto)
    texto = HEX_RE.sub("[ID]", texto)
    return _reemplazar_telefonos(texto)




def _seleccionar(candidatos: list[dict], n: int, max_por_oficio: int = 4) -> list[dict]:
    elegidos, ofertas_usadas, cvs_usados = [], set(), set()
    por_oficio: dict[tuple, int] = {}
    for candidato in candidatos:
        oficio = tuple(sorted(_tokens_titulo(candidato["designacion"])))
        if candidato["oferta"]["id"] in ofertas_usadas:
            continue
        if candidato["cv"]["id"] in cvs_usados:
            continue
        if por_oficio.get(oficio, 0) >= max_por_oficio:
            continue
        elegidos.append(candidato)
        ofertas_usadas.add(candidato["oferta"]["id"])
        cvs_usados.add(candidato["cv"]["id"])
        por_oficio[oficio] = por_oficio.get(oficio, 0) + 1
        if len(elegidos) == n:
            break
    return elegidos

def _controles(
    cvs: list[dict],
    ofertas: list[dict],
    cv_usados: set[str],
    oferta_usadas: set[str],
    n: int,
    semilla: int,
) -> list[dict]:
    generador = random.Random(semilla)
    disponibles = [cv for cv in cvs if cv["id"] not in cv_usados]
    generador.shuffle(disponibles)
    controles = []
    for cv in disponibles:
        if len(controles) == n:
            break
        tokens_cv = set()
        for _, tokens in cv["designaciones"]:
            tokens_cv |= tokens
        opciones = [
            oferta
            for oferta in ofertas
            if oferta["id"] not in oferta_usadas and not (oferta["tokens"] & tokens_cv)
        ]
        if not opciones:
            continue
        oferta = generador.choice(opciones)
        oferta_usadas.add(oferta["id"])
        cv_usados.add(cv["id"])
        controles.append(
            {
                "cv": cv,
                "oferta": oferta,
                "skills_compartidas": [],
                "designacion": cv["designaciones"][0][0],
            }
        )
    return controles


def _fila(par_id: str, candidato: dict, tipo: str, fecha: str) -> dict:
    cv, oferta = candidato["cv"], candidato["oferta"]
    comentario = (
        "Par bueno por construcción (mismo oficio + skills); validar a mano."
        if tipo == "bueno"
        else "Control por construcción (oferta de otro oficio); validar a mano."
    )
    return {
        "par_id": par_id,
        "cv_id": cv["id"],
        "cv_designacion": candidato.get("designacion", ""),
        "oferta_id": oferta["id"],
        "oferta_titulo": oferta["titulo"],
        "cv_texto": _anonimizar(cv["text"], cv.get("nombres"), cv.get("ubicaciones")),
        "oferta_texto": _anonimizar(oferta["texto"]),
        "puntaje_humano": "",
        "calificador": "externo_1",
        "split": "test",
        "tipo": tipo,
        "fecha": fecha,
        "comentario": comentario,
        "skills_compartidas": ", ".join(candidato.get("skills_compartidas", [])),
    }


def _escribir_csv(path: Path, filas: list[dict], columnas: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columnas, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(filas)


def _readme(n_buenos: int, n_control: int) -> str:
    return f"""# Validación externa ciega

Este directorio se genera con `scripts/prepare_external_validation.py`. Los
textos están anonimizados y son solo para calificar; no se versionan.

Archivos:

| Archivo | Uso |
|---|---|
| `candidatos.csv` | Metadata completa y textos. No compartir completo. |
| `revision.csv` | Resumen sin textos para revisar que los pares buenos sean coherentes. |
| `planilla_ciega.csv` | **Esto se le manda al calificador externo.** |
| `README.md` | Estas instrucciones. |

Guía completa: `docs/informe/README-validacion-externa.md`.

## Para el calificador externo

Vas a leer {n_buenos + n_control} pares de CV y oferta. Para cada par, asigná
una nota de 0 a 100 según cuánto encaja el CV con la oferta:

- 0–20: no encaja.
- 21–40: encaje débil.
- 41–60: encaje parcial.
- 61–80: buen encaje.
- 81–100: encaje muy alto.

Reglas:

1. No uses el sistema ni mires puntajes automáticos antes de calificar.
2. Leé el CV y la oferta completos.
3. Si el CV solo copia palabras de la oferta pero no las demuestra en la
   experiencia, bajá la nota.
4. Completá `puntaje_humano` con un número entero o decimal entre 0 y 100.
   Si preferís usar una escala 1–10, avisá: el importador la normaliza con
   `--escala-max 10`.
5. Usá `comentario` para una justificación breve.
6. No cambies los `par_id`.

## Para el coordinador

1. Revisá `candidatos.csv` y confirmá que los pares identificados como `bueno`
   sean realmente del mismo oficio.
2. Enviá solo `planilla_ciega.csv` al calificador.
3. Al volver, importá las notas:

```bash
uv run python scripts/import_external_ratings.py \\
  --candidatos data/benchmarks/externo/candidatos.csv \\
  --entrada data/benchmarks/externo/planilla_ciega_completada.csv \\
  --salida data/benchmarks/externo/pares_externos.csv
```

4. Evaluá sin recalibrar:

```bash
uv run python scripts/eval_match.py \\
  --archivo data/benchmarks/externo/pares_externos.csv \\
  --split test \\
  --json models/match_report_externo.json
```

El resultado es una **validación externa separada**. No reemplaza el test
congelado ni se usa para elegir parámetros.
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n-buenos", type=int, default=20)
    parser.add_argument("--n-control", type=int, default=10)
    parser.add_argument(
        "--min-skills",
        type=int,
        default=3,
        help="Skills compartidas mínimas para considerar un par bueno.",
    )
    parser.add_argument("--semilla", type=int, default=config.SEED)
    parser.add_argument(
        "--salida",
        type=Path,
        default=config.BENCHMARKS_DIR / "externo",
    )
    parser.add_argument("--forzar", action="store_true")
    args = parser.parse_args()

    if args.n_buenos < 10 or args.n_control < 1:
        print("Se necesitan al menos 10 pares buenos y 1 control.")
        return 1

    candidatos_path = args.salida / "candidatos.csv"
    if candidatos_path.exists() and not args.forzar:
        print(
            f"Ya existe {candidatos_path}. No lo piso sin --forzar para no perder "
            "la revisión humana."
        )
        return 1

    cv_usados, oferta_usadas = _cargar_usados()
    cvs = _cargar_cvs_holdout(cv_usados)
    crudos = {cv["id"]: cv for cv in _cargar_cvs(config.DATATURKS_PATH)}
    for cv in cvs:
        if cv["id"] in crudos:
            cv["designaciones"] = crudos[cv["id"]]["designaciones"]
    if not cvs:
        print("No quedan CVs de dev/test fuera del benchmark actual.")
        return 1

    tokens_objetivo = {
        token for cv in cvs for _, tokens in cv["designaciones"] for token in tokens
    }
    ofertas = [
        oferta
        for oferta in _cargar_ofertas(config.POSTINGS_CSV, tokens_objetivo)
        if oferta["id"] not in oferta_usadas
    ]

    lexico = get_skill_lexicon()
    candidatos = [
        candidato
        for candidato in _candidatos(cvs, ofertas, lexico)
        if len(candidato["skills_compartidas"]) >= args.min_skills
    ]
    buenos = _seleccionar(candidatos, args.n_buenos)
    if len(buenos) < args.n_buenos:
        print(
            f"Aviso: solo se pudieron construir {len(buenos)} pares buenos de "
            f"{args.n_buenos}. Revisá la cobertura de oficios."
        )

    cv_buenos = {c["cv"]["id"] for c in buenos}
    ofertas_buenas = {c["oferta"]["id"] for c in buenos}
    controles = _controles(
        cvs,
        ofertas,
        cv_buenos,
        ofertas_buenas,
        args.n_control,
        args.semilla,
    )
    if len(controles) < args.n_control:
        print(
            f"Aviso: solo se pudieron construir {len(controles)} controles de "
            f"{args.n_control}."
        )

    fecha = date.today().isoformat()
    filas = [
        _fila("", candidato, "bueno", fecha)
        for candidato in buenos
    ]
    filas += [
        _fila("", candidato, "aleatorio", fecha)
        for candidato in controles
    ]
    if not filas:
        print("No se generó ningún par.")
        return 1

    random.Random(args.semilla).shuffle(filas)
    for indice, fila in enumerate(filas, start=1):
        fila["par_id"] = f"externo_{indice:02d}"

    _escribir_csv(candidatos_path, filas, COLUMNAS_CANDIDATOS)
    orden = {"bueno": 0, "aleatorio": 1}
    revision = sorted(filas, key=lambda fila: (orden.get(fila["tipo"], 2), fila["par_id"]))
    _escribir_csv(
        args.salida / "revision.csv",
        [{columna: fila.get(columna, "") for columna in COLUMNAS_REVISION} for fila in revision],
        COLUMNAS_REVISION,
    )

    ciegas = [
        {
            "par_id": fila["par_id"],
            "cv_texto": fila["cv_texto"],
            "oferta_texto": fila["oferta_texto"],
            "puntaje_humano": "",
            "comentario": "",
        }
        for fila in filas
    ]
    random.Random(args.semilla).shuffle(ciegas)
    _escribir_csv(args.salida / "planilla_ciega.csv", ciegas, COLUMNAS_CIEJAS)
    (args.salida / "README.md").write_text(
        _readme(len(buenos), len(controles)),
        encoding="utf-8",
    )

    print(f"Candidatos: {len(filas)} ({len(buenos)} buenos, {len(controles)} controles)")
    print(f"Metadata   : {candidatos_path}")
    print(f"Revisión   : {args.salida / 'revision.csv'}")
    print(f"Planilla   : {args.salida / 'planilla_ciega.csv'}")
    print(f"Instrucciones: {args.salida / 'README.md'}")
    print("Siguiente paso: revisar candidatos y enviar solo la planilla ciega.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
