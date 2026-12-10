"""Genera el benchmark sintético versionado (mejora #8).

Uso:
    uv run python scripts/make_synthetic_benchmark.py

Produce, de forma determinista (semilla 42):

    data/benchmarks_sample/
      README.md
      cvs/                   12 CVs sintéticos en texto
      ofertas/               12 ofertas sintéticas en texto
      pares_calificados.csv  36 pares (bueno / medio / malo) con split

No usa datos reales ni PII. Las notas son de consenso sintético del generador,
no de personas: sirven para reproducibilidad y CI, no para reportar el número
final del producto.
"""

from __future__ import annotations

import argparse
import csv
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import config
from src.evaluation.split import asignar_split

SALIDA_POR_DEFECTO = config.ROOT / "data" / "benchmarks_sample"
FECHA = "2026-12-04"
CALIFICADOR = "sintetico"
NOTA_BUENA = 80.0
NOTA_MEDIA = 35.0
NOTA_MALA = 10.0
COLUMNAS = [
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
]


@dataclass(frozen=True)
class Perfil:
    clave: str
    area: str
    nombre: str
    titulo: str
    empresa: str
    email: str
    telefono: str
    ciudad: str
    resumen: str
    experiencia: str
    educacion: str
    habilidades: str
    requisitos: str
    responsabilidades: str
    deseables: str
    beneficios: str
    skills_en_experiencia: bool = True
    sin_seccion: str = ""
    nota_buena: float = NOTA_BUENA


PERFILES = (
    Perfil(
        clave="data_analyst",
        area="datos",
        nombre="Ana Torres",
        titulo="Data Analyst",
        empresa="Northwind Analytics",
        email="ana.torres@example.com",
        telefono="+54 11 5555-0101",
        ciudad="Buenos Aires",
        resumen="Analista de datos con foco en tableros, SQL y métricas de producto.",
        experiencia=(
            "Data Analyst at Northwind Analytics, 2021-2024. Built dashboards in "
            "Power BI, wrote SQL queries and automated reports with Python and Excel."
        ),
        educacion="BSc in Statistics, University of Buenos Aires, 2020",
        habilidades="Python, SQL, Power BI, Excel, Tableau, Statistics",
        requisitos="Python, SQL, Excel, Power BI and strong analytical skills",
        responsabilidades=(
            "Build dashboards, maintain SQL reports and communicate findings to "
            "product and sales teams."
        ),
        deseables="Tableau, statistics and experience with A/B testing",
        beneficios="Health insurance, learning budget and hybrid work",
    ),
    Perfil(
        clave="backend_developer",
        area="desarrollo",
        nombre="Bruno Diaz",
        titulo="Backend Developer",
        empresa="Lumen Software",
        email="bruno.diaz@example.com",
        telefono="+54 11 5555-0102",
        ciudad="Cordoba",
        resumen="Desarrollador backend orientado a APIs, bases de datos y despliegues.",
        experiencia=(
            "Backend Developer at Lumen Software, 2020-2024. Built REST APIs with "
            "Python, FastAPI, PostgreSQL, Docker and AWS; maintained CI pipelines."
        ),
        educacion="BSc in Computer Science, National University of Cordoba, 2019",
        habilidades="Python, FastAPI, PostgreSQL, Docker, AWS, CI/CD, Git",
        requisitos="Python, FastAPI, PostgreSQL, Docker and AWS",
        responsabilidades=(
            "Design and maintain REST APIs, optimize database queries and support "
            "production deployments."
        ),
        deseables="Kubernetes, Terraform and event-driven architecture",
        beneficios="Remote-friendly, training budget and stock options",
    ),
    Perfil(
        clave="qa_stuffed",
        area="calidad",
        nombre="Carla Mendez",
        titulo="QA Automation Analyst",
        empresa="Helix Quality",
        email="carla.mendez@example.com",
        telefono="+54 11 5555-0103",
        ciudad="Rosario",
        resumen="Analista QA con experiencia en pruebas funcionales y automatización.",
        experiencia=(
            "QA Analyst at Helix Quality, 2022-2024. Planned test cases, reported "
            "defects and coordinated releases with product teams."
        ),
        educacion="BSc in Information Systems, University of Rosario, 2021",
        habilidades=(
            "Python, Selenium, pytest, Postman, SQL, Jira, API testing, regression"
        ),
        requisitos="Python, Selenium, pytest, Postman, SQL and API testing",
        responsabilidades=(
            "Automate regression tests, validate APIs and maintain test data for "
            "mobile and web releases."
        ),
        deseables="Appium, performance testing and CI/CD",
        beneficios="Flexible hours and certification budget",
        skills_en_experiencia=False,
        nota_buena=60.0,
    ),
    Perfil(
        clave="accountant",
        area="administracion",
        nombre="Diego Fernandez",
        titulo="Accountant",
        empresa="Rios y Asociados",
        email="diego.fernandez@example.com",
        telefono="+54 11 5555-0104",
        ciudad="Mendoza",
        resumen="Contador con experiencia en impuestos, conciliaciones y cierres mensuales.",
        experiencia=(
            "Accountant at Rios y Asociados, 2019-2024. Prepared tax filings, bank "
            "reconciliations and monthly closing reports with Excel and accounting software."
        ),
        educacion="Public Accountant, National University of Cuyo, 2018",
        habilidades="Accounting, Excel, Tax filing, Reconciliation, SAP, Reporting",
        requisitos="Accounting, Excel, tax filing, reconciliation and reporting",
        responsabilidades=(
            "Prepare monthly closings, reconcile bank accounts and support external audits."
        ),
        deseables="SAP, payroll and IFRS knowledge",
        beneficios="Annual bonus and professional development",
    ),
    Perfil(
        clave="admin_assistant",
        area="administracion",
        nombre="Elena Suarez",
        titulo="Administrative Assistant",
        empresa="Pampa Services",
        email="elena.suarez@example.com",
        telefono="+54 11 5555-0105",
        ciudad="La Plata",
        resumen="Asistente administrativa con foco en agenda, compras y atención al cliente.",
        experiencia=(
            "Administrative Assistant at Pampa Services, 2020-2024. Managed calendars, "
            "purchase orders, invoices and customer requests with Excel and Google Workspace."
        ),
        educacion="Associate Degree in Business Administration, 2019",
        habilidades="Excel, Google Workspace, Customer service, Scheduling, Invoicing",
        requisitos="Excel, scheduling, customer service and invoice management",
        responsabilidades=(
            "Coordinate agendas, process purchase orders and respond to internal and "
            "external requests."
        ),
        deseables="SAP, English and event coordination",
        beneficios="Meal vouchers and transportation allowance",
    ),
    Perfil(
        clave="nurse",
        area="salud",
        nombre="Florencia Lopez",
        titulo="Registered Nurse",
        empresa="San Rafael Clinic",
        email="florencia.lopez@example.com",
        telefono="+54 11 5555-0106",
        ciudad="Salta",
        resumen="Enfermera registrada con experiencia en internación y cuidado del paciente.",
        experiencia=(
            "Registered Nurse at San Rafael Clinic, 2018-2024. Provided patient care, "
            "administered medication and coordinated with physicians in inpatient wards."
        ),
        educacion="Nursing Degree, National University of Salta, 2017",
        habilidades="Patient care, Medication administration, Triage, Vital signs",
        requisitos="Patient care, medication administration and triage",
        responsabilidades=(
            "Provide direct patient care, monitor vital signs and document clinical "
            "observations during shifts."
        ),
        deseables="Intensive care experience and bilingual communication",
        beneficios="Health coverage and shift bonuses",
        sin_seccion="Habilidades",
        nota_buena=75.0,
    ),
    Perfil(
        clave="nursing_assistant",
        area="salud",
        nombre="Gabriel Rojas",
        titulo="Nursing Assistant",
        empresa="Santa Clara Home Care",
        email="gabriel.rojas@example.com",
        telefono="+54 11 5555-0107",
        ciudad="Tucuman",
        resumen="Asistente de enfermería con experiencia en cuidado domiciliario y movilidad.",
        experiencia=(
            "Nursing Assistant at Santa Clara Home Care, 2021-2024. Assisted patients "
            "with mobility, hygiene and medication reminders; recorded vital signs."
        ),
        educacion="Nursing Assistant Certificate, 2020",
        habilidades="Patient care, Mobility support, Vital signs, Hygiene, First aid",
        requisitos="Patient care, mobility support, vital signs and first aid",
        responsabilidades=(
            "Support daily patient care, mobility and hygiene while documenting changes."
        ),
        deseables="Home care experience and driver license",
        beneficios="Flexible shifts and training",
    ),
    Perfil(
        clave="math_teacher",
        area="docencia",
        nombre="Helena Castro",
        titulo="Mathematics Teacher",
        empresa="Colegio del Sol",
        email="helena.castro@example.com",
        telefono="+54 11 5555-0108",
        ciudad="Santa Fe",
        resumen="Profesora de matemática con experiencia en secundaria y planificación por competencias.",
        experiencia=(
            "Mathematics Teacher at Colegio del Sol, 2019-2024. Designed lesson plans, "
            "assessed students and coordinated remedial workshops."
        ),
        educacion="Teaching Degree in Mathematics, National University of Litoral, 2018",
        habilidades="Lesson planning, Mathematics, Assessment, Classroom management",
        requisitos="Mathematics teaching, lesson planning and student assessment",
        responsabilidades=(
            "Teach mathematics, prepare assessments and support students with different "
            "learning rhythms."
        ),
        deseables="STEM projects and digital classroom tools",
        beneficios="School holidays and training days",
    ),
    Perfil(
        clave="english_teacher",
        area="docencia",
        nombre="Ivan Molina",
        titulo="English Teacher",
        empresa="Bridge Language Institute",
        email="ivan.molina@example.com",
        telefono="+54 11 5555-0109",
        ciudad="Mar del Plata",
        resumen="Profesor de inglés con experiencia en adultos y preparación de exámenes.",
        experiencia=(
            "English Teacher at Bridge Language Institute, 2020-2024. Taught general "
            "English, prepared exam candidates and designed speaking activities."
        ),
        educacion="Teaching Degree in English, National University of Mar del Plata, 2019",
        habilidades="English teaching, Lesson planning, Assessment, Public speaking",
        requisitos="English teaching, lesson planning and exam preparation",
        responsabilidades=(
            "Deliver communicative English classes and prepare students for international exams."
        ),
        deseables="CELTA, online teaching and business English",
        beneficios="Flexible schedule and course discounts",
    ),
    Perfil(
        clave="electrician",
        area="oficios",
        nombre="Jorge Benitez",
        titulo="Electrician",
        empresa="Volt Energy",
        email="jorge.benitez@example.com",
        telefono="+54 11 5555-0110",
        ciudad="Bahia Blanca",
        resumen="Electricista matriculado con experiencia en instalaciones industriales.",
        experiencia=(
            "Electrician at Volt Energy, 2017-2024. Installed industrial wiring, "
            "diagnosed electrical faults and performed preventive maintenance."
        ),
        educacion="Electrical Technician Certificate, 2016",
        habilidades="Electrical installation, Maintenance, Wiring, Safety, Troubleshooting",
        requisitos="Electrical installation, maintenance, wiring and safety",
        responsabilidades=(
            "Install and repair electrical systems, diagnose faults and follow safety procedures."
        ),
        deseables="PLC basics and industrial automation",
        beneficios="Safety equipment and overtime pay",
    ),
    Perfil(
        clave="mechanic",
        area="oficios",
        nombre="Karina Sosa",
        titulo="Automotive Mechanic",
        empresa="Taller Central",
        email="karina.sosa@example.com",
        telefono="+54 11 5555-0111",
        ciudad="Neuquen",
        resumen="Mecánica automotriz con experiencia en diagnóstico y mantenimiento preventivo.",
        experiencia=(
            "Automotive Mechanic at Taller Central, 2018-2024. Performed engine diagnostics, "
            "brake repairs and scheduled maintenance on light vehicles."
        ),
        educacion="Automotive Technician Certificate, 2017",
        habilidades="Engine diagnostics, Brake repair, Maintenance, Customer service",
        requisitos="Engine diagnostics, brake repair and preventive maintenance",
        responsabilidades=(
            "Diagnose mechanical issues, repair vehicles and explain maintenance needs "
            "to customers."
        ),
        deseables="Hybrid vehicles and air conditioning",
        beneficios="Tools allowance and technical training",
    ),
    Perfil(
        clave="project_coordinator",
        area="mixto",
        nombre="Lucia Herrera",
        titulo="Project Coordinator",
        empresa="Andes Consulting",
        email="lucia.herrera@example.com",
        telefono="+54 11 5555-0112",
        ciudad="Buenos Aires",
        resumen="Coordinadora de proyectos con experiencia en equipos multidisciplinarios.",
        experiencia=(
            "Project Coordinator at Andes Consulting, 2020-2024. Coordinated schedules, "
            "tracked budgets and facilitated communication between technical and business teams."
        ),
        educacion="BSc in Business Administration, University of Buenos Aires, 2019",
        habilidades="Project coordination, Excel, Stakeholder management, Budget tracking",
        requisitos="Project coordination, Excel, stakeholder management and budget tracking",
        responsabilidades=(
            "Coordinate project timelines, track budgets and document decisions across teams."
        ),
        deseables="Agile, Jira and bilingual communication",
        beneficios="Hybrid work and learning budget",
    ),
)


def _cv_texto(perfil: Perfil) -> str:
    secciones = [
        perfil.nombre,
        f"{perfil.email} | {perfil.telefono} | {perfil.ciudad}",
        "",
        "SUMMARY",
        perfil.resumen,
        "",
    ]
    if perfil.sin_seccion != "Experiencia":
        secciones += ["WORK EXPERIENCE", perfil.experiencia, ""]
    if perfil.sin_seccion != "Educacion":
        secciones += ["EDUCATION", perfil.educacion, ""]
    if perfil.sin_seccion != "Habilidades":
        secciones += ["SKILLS", perfil.habilidades, ""]
    return "\n".join(secciones).strip() + "\n"


def _oferta_texto(perfil: Perfil) -> str:
    return (
        f"{perfil.titulo}\n"
        f"{perfil.empresa}\n\n"
        "Responsibilities:\n"
        f"{perfil.responsabilidades}\n\n"
        "Requirements:\n"
        f"{perfil.requisitos}\n\n"
        "Nice to have:\n"
        f"{perfil.deseables}\n\n"
        "Benefits:\n"
        f"{perfil.beneficios}\n"
    )


def _pares(perfiles: tuple[Perfil, ...]) -> list[dict]:
    pares = []
    for indice, perfil in enumerate(perfiles):
        cv_id = f"sint_cv_{indice + 1:02d}"
        cv_texto = _cv_texto(perfil)
        combinaciones = (
            ("bueno", indice, perfil.nota_buena, "mismo perfil y skills"),
            ("medio", (indice + 1) % len(perfiles), NOTA_MEDIA, "perfil cercano"),
            ("malo", (indice + 4) % len(perfiles), NOTA_MALA, "perfil de otra area"),
        )
        for tipo, oferta_indice, nota, comentario in combinaciones:
            oferta = perfiles[oferta_indice]
            pares.append(
                {
                    "par_id": f"sint_{indice + 1:02d}_{tipo}",
                    "cv_id": cv_id,
                    "oferta_id": f"sint_of_{oferta_indice + 1:02d}",
                    "oferta_titulo": oferta.titulo,
                    "cv_texto": cv_texto,
                    "oferta_texto": _oferta_texto(oferta),
                    "puntaje_humano": nota,
                    "calificador": CALIFICADOR,
                    "tipo": "bueno" if nota >= 20 else "aleatorio",
                    "fecha": FECHA,
                    "comentario": f"Par sintetico de consenso: {comentario}.",
                }
            )
    return pares


def _readme() -> str:
    return """# Benchmark sintético mínimo

Este directorio permite repetir una evaluación desde un clon limpio sin usar
CVs reales ni datos personales.

- **100% sintético.** Los nombres, correos (`@example.com`), teléfonos y
  empresas son ficticios.
- **Generado por** `scripts/make_synthetic_benchmark.py` con semilla 42.
- **No reemplaza al benchmark real.** Sirve para reproducibilidad, smoke tests y
  CI; el número final del producto se mide sobre el test real.
- **Notas sintéticas.** La columna `puntaje_humano` es un consenso del generador
  (`calificador = sintetico`), no una calificación humana.
- **Split.** Los pares se separan por `cv_id`; ningún CV aparece a la vez en
  calibración y test.

## Archivos

| Archivo | Contenido |
|---|---|
| `cvs/` | 12 CVs sintéticos en texto, con secciones Contacto/Experiencia/Educación/Habilidades. |
| `ofertas/` | 12 ofertas sintéticas del mismo conjunto de perfiles. |
| `pares_calificados.csv` | 36 pares: 12 buenos, 12 medios y 12 malos, con `split`. En `tipo`, los 24 no buenos se agrupan como `aleatorio`. |

Casos incluidos a propósito:

- un CV con skills solo en la lista de Habilidades (`qa_stuffed`),
- un CV con skills demostradas en la experiencia,
- un CV sin sección de Habilidades (`nurse`), para ver un ATS más bajo.

## Reproducir

```bash
uv run python scripts/make_synthetic_benchmark.py
uv run python scripts/eval_match.py \\
  --archivo data/benchmarks_sample/pares_calificados.csv \\
  --split all
```

> Si `data/benchmarks/pares_buenos.csv` no existe, el evaluador omite esa
> sección. Para calibrar con el set sintético se puede usar el mismo CSV, pero el
> resultado no debe reportarse como métrica real.
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=SALIDA_POR_DEFECTO)
    args = parser.parse_args()

    salida = args.salida
    (salida / "cvs").mkdir(parents=True, exist_ok=True)
    (salida / "ofertas").mkdir(parents=True, exist_ok=True)

    for perfil in PERFILES:
        (salida / "cvs" / f"{perfil.clave}.txt").write_text(
            _cv_texto(perfil), encoding="utf-8"
        )
        (salida / "ofertas" / f"{perfil.clave}.txt").write_text(
            _oferta_texto(perfil), encoding="utf-8"
        )

    pares = _pares(PERFILES)
    resultado = asignar_split(pares, calibracion=18, test=18, semilla=config.SEED)
    if resultado.cv_calibracion & resultado.cv_test:
        print("Error interno: el set sintético comparte CVs entre splits.")
        return 1

    with open(salida / "pares_calificados.csv", "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=COLUMNAS, extrasaction="ignore", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(resultado.filas)

    (salida / "README.md").write_text(_readme(), encoding="utf-8")
    print(f"Generado: {salida}")
    print(f"  CVs: {len(PERFILES)} | ofertas: {len(PERFILES)} | pares: {len(pares)}")
    for nombre in ("calibracion", "test"):
        datos = resultado.resumen()[nombre]
        print(
            f"  {nombre:12s}: {datos['pares']} pares, {datos['cvs']} CVs, "
            f"{datos['buenos']} buenos, {datos['aleatorios']} aleatorios"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
