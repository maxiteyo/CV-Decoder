"""Informe determinista sin LLM: la línea base contra la que se mide.

Misma estructura y mismas reglas que la salida del modelo, pero armada con
plantillas de texto y búsqueda literal de fragmentos. Sirve para dos cosas:

1. Tener un informe útil aunque Ollama no esté disponible.
2. Ser el punto de comparación honesto: si el LLM no supera esto, no aporta.
"""

from __future__ import annotations

import re

from src.informe.esquema import (
    Afirmacion,
    AlertaExplicada,
    Cita,
    Fuente,
    Informe,
    MetaInforme,
    Recomendacion,
    RequisitoExplicado,
)

MAX_CUBIERTOS = 8
MAX_FALTANTES = 8
MAX_RECOMENDACIONES = 5
MAX_CARACTERES_FRAGMENTO = 380

_SEPARADOR_HABILIDAD = r"[\s\-_/\.]+"


def _patron_habilidad(habilidad: str) -> re.Pattern[str] | None:
    partes = [re.escape(p) for p in re.split(_SEPARADOR_HABILIDAD, habilidad) if p]
    if not partes:
        return None
    return re.compile(
        r"(?<!\w)" + _SEPARADOR_HABILIDAD.join(partes) + r"(?!\w)", re.IGNORECASE
    )


def _inicio_ventana(texto: str, posicion: int, atras: int = 90) -> int:
    """Busca un corte natural antes de la coincidencia: renglón u oración."""
    limite = max(0, posicion - atras)
    salto = texto.rfind("\n", limite, posicion)
    if salto != -1:
        return salto + 1
    oracion = max(texto.rfind(". ", limite, posicion), texto.rfind("; ", limite, posicion))
    if oracion != -1:
        return oracion + 2
    while limite > 0 and not texto[limite - 1].isspace():
        limite -= 1
    return limite


def _fin_ventana(texto: str, posicion: int, adelante: int = 140) -> int:
    """Corta en el próximo renglón u oración, sin dejar el término afuera."""
    limite = min(len(texto), posicion + adelante)
    salto = texto.find("\n", posicion, limite)
    if salto != -1:
        return salto
    oracion = texto.find(". ", posicion, limite)
    if oracion != -1:
        return oracion + 1
    while limite < len(texto) and not texto[limite].isspace():
        limite += 1
    return limite


def buscar_fragmento(
    texto: str, aguja: str, max_caracteres: int = MAX_CARACTERES_FRAGMENTO
) -> str | None:
    """Devuelve un fragmento literal de `texto` que contiene `aguja`.

    La ventana arranca y termina en un corte natural (renglón u oración) para
    que la cita se lea como parte del CV y no como un recorte arbitrario. Lo
    devuelto es siempre una porción exacta del texto original: por eso el
    validador la puede encontrar después.
    """
    patron = _patron_habilidad(aguja)
    if patron is None:
        return None
    coincidencia = patron.search(texto)
    if coincidencia is None:
        return None
    inicio = _inicio_ventana(texto, coincidencia.start())
    fin = _fin_ventana(texto, coincidencia.end())
    fragmento = texto[inicio:fin].strip()
    if len(fragmento) > max_caracteres:
        corte = fragmento.rfind(" ", 0, max_caracteres)
        fragmento = fragmento[: corte if corte > 0 else max_caracteres].strip()
    return fragmento or None


def _cita_de(texto: str, aguja: str, fuente: Fuente) -> Cita | None:
    fragmento = buscar_fragmento(texto, aguja)
    if not fragmento:
        return None
    return Cita(fragmento=fragmento, fuente=fuente)


def _donde_aparece(skill: str, evidencia: dict) -> str:
    if skill in (evidencia.get("en_experiencia") or []):
        return "aparece en la experiencia laboral"
    if skill in (evidencia.get("en_resumen") or []):
        return "aparece en el resumen o en proyectos"
    if skill in (evidencia.get("en_educacion") or []):
        return "aparece en la formación"
    if skill in (evidencia.get("solo_en_lista") or []):
        return "aparece solo en la lista de habilidades, sin un rol que lo respalde"
    return "aparece en el texto del CV"


def _resumen(diagnostico: dict, cv_texto: str, oferta_texto: str) -> Afirmacion:
    requisitos = diagnostico.get("requisitos", {}) or {}
    cubiertos = requisitos.get("obligatorios_cumplidos", []) or []
    faltantes = requisitos.get("obligatorios_faltantes", []) or []
    total = len(cubiertos) + len(faltantes)
    cobertura = requisitos.get("cobertura_obligatorios", 0.0)
    match = diagnostico.get("puntaje_match", 0.0)
    nivel = diagnostico.get("nivel_match", "sin nivel")

    if total:
        texto = (
            f"El CV cubre {len(cubiertos)} de {total} requisitos obligatorios "
            f"({cobertura:.1f} %). El match es {match:.1f}/100 ({nivel})."
        )
    else:
        texto = (
            "La oferta no tenía requisitos detectables, así que el match se apoya "
            f"solo en la similitud de texto: {match:.1f}/100 ({nivel})."
        )

    cap = requisitos.get("cap_match")
    if cap is not None and abs(float(match) - float(cap)) < 0.05 and float(cap) < 100.0:
        texto += (
            f" El match queda limitado a {float(cap):.1f} porque falta al menos un "
            f"requisito central: la cobertura de obligatorios es del {cobertura:.1f} %."
        )

    citas: list[Cita] = []
    if cubiertos:
        cita = _cita_de(cv_texto, cubiertos[0], "cv")
        if cita:
            citas.append(cita)
    if faltantes:
        cita = _cita_de(oferta_texto, faltantes[0], "oferta")
        if cita:
            citas.append(cita)
    return Afirmacion(texto=texto, citas=citas)


def _cubiertos(diagnostico: dict, cv_texto: str) -> list[RequisitoExplicado]:
    requisitos = diagnostico.get("requisitos", {}) or {}
    evidencia = diagnostico.get("evidencia_skills", {}) or {}
    explicados: list[RequisitoExplicado] = []
    for skill in (requisitos.get("obligatorios_cumplidos") or [])[:MAX_CUBIERTOS]:
        cita = _cita_de(cv_texto, skill, "cv")
        if cita is None:
            continue
        explicados.append(
            RequisitoExplicado(
                skill=skill,
                texto=f"{skill}: {_donde_aparece(skill, evidencia)}.",
                citas=[cita],
            )
        )
    return explicados


def _faltantes(diagnostico: dict, cv_texto: str, oferta_texto: str) -> list[RequisitoExplicado]:
    requisitos = diagnostico.get("requisitos", {}) or {}
    evidencia = diagnostico.get("evidencia_skills", {}) or {}
    solo_lista = set(evidencia.get("solo_en_lista") or [])
    explicados: list[RequisitoExplicado] = []
    for skill in (requisitos.get("obligatorios_faltantes") or [])[:MAX_FALTANTES]:
        if skill in solo_lista:
            cita = _cita_de(cv_texto, skill, "cv")
            texto = (
                f"La oferta pide {skill}; en el CV aparece solo en la lista de "
                f"habilidades, sin evidencia en la experiencia."
            )
        else:
            cita = _cita_de(oferta_texto, skill, "oferta")
            texto = f"La oferta pide {skill} y no aparece en el CV."
        if cita is None:
            continue
        explicados.append(RequisitoExplicado(skill=skill, texto=texto, citas=[cita]))
    return explicados


def _alertas(diagnostico: dict, cv_texto: str) -> list[AlertaExplicada]:
    requisitos = diagnostico.get("requisitos", {}) or {}
    evidencia = diagnostico.get("evidencia_skills", {}) or {}
    oferta_skills = set(requisitos.get("obligatorios_cumplidos") or [])
    oferta_skills |= set(requisitos.get("obligatorios_faltantes") or [])
    solo_lista = [
        s for s in (evidencia.get("solo_en_lista") or []) if s in oferta_skills
    ]
    salida: list[AlertaExplicada] = []
    for codigo in diagnostico.get("alertas", []) or []:
        if codigo == "POSIBLE_KEYWORD_STUFFING" and solo_lista:
            cita = _cita_de(cv_texto, solo_lista[0], "cv")
            if cita is None:
                continue
            salida.append(
                AlertaExplicada(
                    codigo=codigo,
                    texto=(
                        "Varias habilidades que pide la oferta aparecen solo en la "
                        "lista de habilidades del CV, sin un rol que las respalde."
                    ),
                    citas=[cita],
                )
            )
    return salida


def _recomendaciones(diagnostico: dict, oferta_texto: str) -> list[Recomendacion]:
    requisitos = diagnostico.get("requisitos", {}) or {}
    evidencia = diagnostico.get("evidencia_skills", {}) or {}
    solo_lista = set(evidencia.get("solo_en_lista") or [])
    salida: list[Recomendacion] = []
    for skill in (requisitos.get("obligatorios_faltantes") or [])[:MAX_RECOMENDACIONES]:
        cita = _cita_de(oferta_texto, skill, "oferta")
        if cita is None:
            continue
        if skill in solo_lista:
            texto = (
                f"La oferta pide {skill}. En el CV figura solo en la lista de "
                f"habilidades: si hay experiencia concreta, conviene mostrarla "
                f"dentro de un rol con logros."
            )
        else:
            texto = (
                f"La oferta pide {skill} y el CV no lo menciona. Si el candidato "
                f"tiene experiencia, conviene incorporarla con un ejemplo concreto "
                f"en la experiencia laboral."
            )
        salida.append(Recomendacion(texto=texto, citas=[cita], requisito=skill))
    return salida


def generar_plantilla(
    diagnostico: dict,
    cv_texto: str,
    oferta_texto: str,
    meta: MetaInforme | None = None,
) -> Informe:
    """Arma el informe sin LLM a partir del diagnóstico y los dos textos."""
    if meta is None:
        meta = MetaInforme(
            modelo="ninguno", version_prompt="plantilla-v1", proveedor="plantilla"
        )
    return Informe(
        resumen=_resumen(diagnostico, cv_texto, oferta_texto),
        requisitos_cubiertos=_cubiertos(diagnostico, cv_texto),
        requisitos_faltantes=_faltantes(diagnostico, cv_texto, oferta_texto),
        alertas=_alertas(diagnostico, cv_texto),
        recomendaciones=_recomendaciones(diagnostico, oferta_texto),
        meta=meta,
    )
