"""Informe explicativo del diagnóstico, generado a partir de evidencia citada.

El motor determinista decide el puntaje; este paquete solo redacta y verifica.
"""

from src.informe.esquema import (
    Afirmacion,
    AlertaExplicada,
    BorradorInforme,
    Cita,
    Informe,
    MetaInforme,
    Recomendacion,
    RequisitoExplicado,
)
from src.informe.generador import InformeGenerado, generar_informe
from src.informe.plantilla import generar_plantilla
from src.informe.validador import ValidacionInforme, evaluar_informe, validar_cita

__all__ = [
    "Afirmacion",
    "AlertaExplicada",
    "BorradorInforme",
    "Cita",
    "Informe",
    "InformeGenerado",
    "MetaInforme",
    "Recomendacion",
    "RequisitoExplicado",
    "ValidacionInforme",
    "evaluar_informe",
    "generar_informe",
    "generar_plantilla",
    "validar_cita",
]
