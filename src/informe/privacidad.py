"""Anonimización para proveedores remotos.

Ollama local no necesita esto: el CV no sale de la máquina. Un proveedor remoto
sí, así que antes de enviar se tachan los datos de contacto y el nombre del
candidato. Lo que se tacha se guarda en un mapa para poder auditar la corrida
(sin publicarlo).
"""

from __future__ import annotations

import re

_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
_URL = re.compile(
    r"\b(?:https?://|www\.)\S+|\b(?:linkedin\.com|github\.com)/\S+", re.IGNORECASE
)
# Teléfonos: internacional explícito, formato con separadores o 10 dígitos
# seguidos. Se evita a propósito el patrón laxo, que confunde rangos de años
# ("2019 - 2021") con teléfonos.
_TELEFONOS = (
    re.compile(r"\+\d{1,3}[\s.-]?(?:\d[\s.-]?){6,14}\d"),
    re.compile(r"(?<!\d)\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)"),
    re.compile(r"(?<!\d)\d{10}(?!\d)"),
)
_NOMBRE = re.compile(r"^[A-ZÁÉÍÓÚÑ][\w'.-]*(?:\s+[A-ZÁÉÍÓÚÑ][\w'.-]*){1,4}$")


def _es_nombre(linea: str) -> bool:
    limpia = linea.strip()
    if not limpia or len(limpia) > 45:
        return False
    if any(c.isdigit() or c in "@:/" for c in limpia):
        return False
    return bool(_NOMBRE.match(limpia))


def anonimizar(texto: str) -> tuple[str, dict[str, str]]:
    """Reemplaza datos de contacto y el nombre por marcadores estables.

    Devuelve el texto anonimizado y el mapa marcador -> valor original. El mapa
    no se versiona: sirve para explicar qué se quitó en una corrida puntual.
    """
    mapa: dict[str, str] = {}
    contadores = {"EMAIL": 0, "URL": 0, "TELEFONO": 0, "NOMBRE": 0}

    def _reemplazar(etiqueta: str):
        def _sub(match: re.Match[str]) -> str:
            contadores[etiqueta] += 1
            marcador = f"[{etiqueta}_{contadores[etiqueta]}]"
            mapa[marcador] = match.group(0)
            return marcador

        return _sub

    resultado = _EMAIL.sub(_reemplazar("EMAIL"), texto)
    resultado = _URL.sub(_reemplazar("URL"), resultado)
    for patron in _TELEFONOS:
        resultado = patron.sub(_reemplazar("TELEFONO"), resultado)

    # El nombre suele ser la primera línea con texto del CV.
    lineas = resultado.splitlines()
    for indice, linea in enumerate(lineas[:6]):
        if not linea.strip():
            continue
        if _es_nombre(linea):
            contadores["NOMBRE"] += 1
            mapa[f"[NOMBRE_{contadores['NOMBRE']}]"] = linea.strip()
            lineas[indice] = f"[NOMBRE_{contadores['NOMBRE']}]"
        break

    return "\n".join(lineas), mapa


def contiene_datos_personales(texto: str) -> bool:
    """Chequeo rápido para tests y para decidir si hace falta anonimizar."""
    if _EMAIL.search(texto) or _URL.search(texto):
        return True
    return any(patron.search(texto) for patron in _TELEFONOS)
