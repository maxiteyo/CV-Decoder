"""Verificación del informe: citas literales, skills inventadas y fidelidad.

No intenta arreglar el informe. Cuenta lo que se puede verificar, que es lo que
convierte "¿el LLM inventó?" en un número comparable entre la plantilla y el
modelo.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field

from src.informe.esquema import Cita, Informe

# Un fragmento más corto que esto no prueba nada: "aws" aparece en cualquier
# lado. Se exige algo de contexto para que la cita sea verificable.
MIN_CARACTERES_CITA = 12

_PUNTAJE_MATCH = re.compile(r"\bmatch\b[^\d\n]{0,25}(\d{1,3}(?:[.,]\d)?)", re.IGNORECASE)


def normalizar(texto: str) -> str:
    """Forma canónica para comparar fragmentos.

    Minúsculas, sin tildes, sin guiones de corte de línea y con espacios
    colapsados. La puntuación se vuelve espacio para que "5+ years" y "5 years"
    comparen igual; se conservan ``+`` y ``#`` para no confundir C con C++ o C#.
    """
    if not texto:
        return ""
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = texto.lower().replace("\u00ad", "")
    # Palabra partida por guion al final de línea: "cyber-\nsecurity".
    texto = re.sub(r"-\s*\n\s*", "", texto)
    texto = re.sub(r"[^\w\s+#]", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def validar_cita(cita: Cita, cv_texto: str, oferta_texto: str) -> tuple[bool, str]:
    """Devuelve (válida, motivo). El motivo es estable para poder contarlo."""
    fuente = cv_texto if cita.fuente == "cv" else oferta_texto
    fragmento = normalizar(cita.fragmento)
    if len(fragmento) < MIN_CARACTERES_CITA:
        return False, "cita_muy_corta"
    if fragmento not in normalizar(fuente):
        return False, f"no_aparece_en_{cita.fuente}"
    return True, "ok"


def skills_conocidas(diagnostico: dict) -> set[str]:
    """Todas las skills que el diagnóstico ya reconoce (CV u oferta)."""
    requisitos = diagnostico.get("requisitos", {}) or {}
    evidencia = diagnostico.get("evidencia_skills", {}) or {}
    gap = (diagnostico.get("dimensiones", {}) or {}).get("keyword_gap", {}) or {}
    nombres: list[str] = []
    for clave in (
        "obligatorios_cumplidos",
        "obligatorios_faltantes",
        "deseables_cumplidos",
        "deseables_faltantes",
    ):
        nombres += requisitos.get(clave, []) or []
    for clave in ("en_experiencia", "en_resumen", "en_educacion", "solo_en_lista"):
        nombres += evidencia.get(clave, []) or []
    nombres += gap.get("coincidencias", []) or []
    nombres += gap.get("faltantes", []) or []
    return {normalizar(n) for n in nombres if normalizar(n)}


@dataclass
class ValidacionInforme:
    """Conteos verificables de un informe."""

    afirmaciones: int = 0
    afirmaciones_respaldadas: int = 0
    citas: int = 0
    citas_validas: int = 0
    citas_muy_cortas: int = 0
    faltantes_totales: int = 0
    faltantes_mencionados: int = 0
    skills_inventadas: list[str] = field(default_factory=list)
    recomendaciones_invalidas: list[str] = field(default_factory=list)
    contradicciones_puntaje: list[str] = field(default_factory=list)
    errores: list[str] = field(default_factory=list)

    @staticmethod
    def _pct(parte: int, total: int) -> float:
        return round(100.0 * parte / total, 1) if total else 0.0

    @property
    def citas_validas_pct(self) -> float:
        return self._pct(self.citas_validas, self.citas)

    @property
    def afirmaciones_respaldadas_pct(self) -> float:
        return self._pct(self.afirmaciones_respaldadas, self.afirmaciones)

    @property
    def cobertura_faltantes_pct(self) -> float:
        return self._pct(self.faltantes_mencionados, self.faltantes_totales)

    def to_dict(self) -> dict:
        return {
            "afirmaciones": self.afirmaciones,
            "afirmaciones_respaldadas": self.afirmaciones_respaldadas,
            "afirmaciones_respaldadas_pct": self.afirmaciones_respaldadas_pct,
            "citas": self.citas,
            "citas_validas": self.citas_validas,
            "citas_validas_pct": self.citas_validas_pct,
            "citas_muy_cortas": self.citas_muy_cortas,
            "faltantes_totales": self.faltantes_totales,
            "faltantes_mencionados": self.faltantes_mencionados,
            "cobertura_faltantes_pct": self.cobertura_faltantes_pct,
            "skills_inventadas": self.skills_inventadas,
            "recomendaciones_invalidas": self.recomendaciones_invalidas,
            "contradicciones_puntaje": self.contradicciones_puntaje,
            "errores": self.errores,
        }


def _textos(informe: Informe) -> list[tuple[str, str]]:
    """(ubicación, texto) de todas las afirmaciones del informe."""
    items = [("resumen", informe.resumen.texto)]
    items += [(f"cubierto:{r.skill}", r.texto) for r in informe.requisitos_cubiertos]
    items += [(f"faltante:{r.skill}", r.texto) for r in informe.requisitos_faltantes]
    items += [(f"alerta:{a.codigo}", a.texto) for a in informe.alertas]
    items += [(f"recomendacion:{r.requisito}", r.texto) for r in informe.recomendaciones]
    return items


def _contradicciones(informe: Informe, puntaje_match: float) -> list[str]:
    halladas = []
    for ubicacion, texto in _textos(informe):
        for bruto in _PUNTAJE_MATCH.findall(texto):
            valor = float(bruto.replace(",", "."))
            if abs(valor - puntaje_match) > 0.6:
                halladas.append(f"{ubicacion}: dice {valor:g}, el motor dice {puntaje_match:g}")
    return halladas


def evaluar_informe(
    informe: Informe,
    cv_texto: str,
    oferta_texto: str,
    diagnostico: dict,
) -> ValidacionInforme:
    """Verifica un informe contra las fuentes y el diagnóstico."""
    resultado = ValidacionInforme()

    afirmaciones = [
        informe.resumen,
        *informe.requisitos_cubiertos,
        *informe.requisitos_faltantes,
        *informe.alertas,
        *informe.recomendaciones,
    ]
    for afirmacion in afirmaciones:
        resultado.afirmaciones += 1
        respaldada = True
        if not afirmacion.citas:
            respaldada = False
            resultado.errores.append("afirmacion_sin_citas")
        for cita in afirmacion.citas:
            resultado.citas += 1
            valida, motivo = validar_cita(cita, cv_texto, oferta_texto)
            if valida:
                resultado.citas_validas += 1
            else:
                respaldada = False
                if motivo == "cita_muy_corta":
                    resultado.citas_muy_cortas += 1
                resultado.errores.append(f"{motivo}: {cita.fragmento[:60]}")
        if respaldada:
            resultado.afirmaciones_respaldadas += 1

    conocidas = skills_conocidas(diagnostico)
    for nombre in informe.skills_mencionadas():
        if normalizar(nombre) not in conocidas:
            resultado.skills_inventadas.append(nombre)

    requisitos = diagnostico.get("requisitos", {}) or {}
    faltantes = {normalizar(s) for s in requisitos.get("obligatorios_faltantes", []) or []}
    resultado.faltantes_totales = len(faltantes)
    explicados = {
        normalizar(r.skill)
        for r in informe.requisitos_faltantes
        if r.citas and all(validar_cita(c, cv_texto, oferta_texto)[0] for c in r.citas)
    }
    resultado.faltantes_mencionados = len(explicados & faltantes)

    for recomendacion in informe.recomendaciones:
        if normalizar(recomendacion.requisito) not in faltantes:
            resultado.recomendaciones_invalidas.append(recomendacion.requisito)

    resultado.contradicciones_puntaje = _contradicciones(
        informe, float(diagnostico.get("puntaje_match", 0.0))
    )
    return resultado
