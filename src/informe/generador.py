"""Generador del informe: orquesta prompt, proveedor, validación y degradación.

Contrato de robustez: este módulo **nunca** deja escapar una excepción al
llamador. Si el proveedor falla, tarda, devuelve JSON inválido o no cumple el
esquema, se devuelve la plantilla determinista con `meta.degradado = true` y el
motivo. El diagnóstico nunca se cae por el informe.
"""

from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass

from pydantic import ValidationError

from src.informe.esquema import BorradorInforme, Informe, MetaInforme
from src.informe.plantilla import generar_plantilla
from src.informe.privacidad import anonimizar
from src.informe.prompt import PROMPT_VERSION, construir_prompt, esquema_salida
from src.informe.proveedores import (
    ErrorProveedor,
    ProveedorInforme,
    proveedor_desde_entorno,
)
from src.informe.validador import ValidacionInforme, evaluar_informe

log = logging.getLogger(__name__)


@dataclass
class InformeGenerado:
    """Informe y el resultado de verificarlo contra las fuentes."""

    informe: Informe
    validacion: ValidacionInforme


def _texto_json(bruto: str) -> str:
    """Quita los cercos de markdown que algunos modelos agregan igual."""
    limpio = bruto.strip()
    if limpio.startswith("```"):
        lineas = limpio.splitlines()
        lineas = lineas[1:]
        if lineas and lineas[-1].strip().startswith("```"):
            lineas = lineas[:-1]
        limpio = "\n".join(lineas).strip()
    return limpio


def _debe_anonimizar(proveedor: ProveedorInforme) -> bool:
    configurado = os.getenv("INFORME_ANONIMIZAR")
    if configurado is not None:
        return configurado.strip().lower() in {"1", "true", "si", "sí", "yes"}
    return proveedor.nombre != "ollama"


def _meta(
    proveedor: ProveedorInforme | None,
    *,
    degradado: bool,
    motivo: str | None,
    latencia_ms: int,
    tokens_entrada: int | None,
    tokens_salida: int | None,
) -> MetaInforme:
    return MetaInforme(
        modelo=proveedor.modelo if proveedor is not None else "ninguno",
        version_prompt=PROMPT_VERSION,
        proveedor=proveedor.nombre if proveedor is not None else "plantilla",
        temperatura=0.0,
        degradado=degradado,
        motivo_degradacion=motivo,
        latencia_ms=latencia_ms,
        tokens_entrada=tokens_entrada,
        tokens_salida=tokens_salida,
    )


def generar_informe(
    diagnostico: dict,
    cv_texto: str,
    oferta_texto: str,
    *,
    proveedor: ProveedorInforme | None = None,
    anonimizar_textos: bool | None = None,
    titulo_oferta: str | None = None,
) -> InformeGenerado:
    """Genera el informe o, si algo falla, la plantilla con el motivo."""
    inicio = time.perf_counter()

    try:
        if proveedor is None:
            proveedor = proveedor_desde_entorno()
    except ErrorProveedor as exc:
        latencia = int((time.perf_counter() - inicio) * 1000)
        informe = generar_plantilla(
            diagnostico,
            cv_texto,
            oferta_texto,
            meta=_meta(None, degradado=True, motivo=exc.motivo, latencia_ms=latencia,
                       tokens_entrada=None, tokens_salida=None),
        )
        return InformeGenerado(
            informe=informe,
            validacion=evaluar_informe(informe, cv_texto, oferta_texto, diagnostico),
        )

    if anonimizar_textos is None:
        anonimizar_textos = _debe_anonimizar(proveedor)
    cv_usado, oferta_usada = cv_texto, oferta_texto
    if anonimizar_textos:
        cv_usado, _ = anonimizar(cv_texto)
        oferta_usada, _ = anonimizar(oferta_texto)

    prompt = construir_prompt(diagnostico, cv_usado, oferta_usada, titulo_oferta)

    try:
        respuesta = proveedor.generar(prompt, esquema_salida())
    except ErrorProveedor as exc:
        return _degradar(
            diagnostico, cv_usado, oferta_usada, proveedor, exc.motivo, inicio
        )
    except Exception as exc:  # noqa: BLE001 - el informe no puede tumbar el análisis
        log.warning("Proveedor de informe falló: %s", exc)
        return _degradar(
            diagnostico, cv_usado, oferta_usada, proveedor, "error_inesperado", inicio
        )

    latencia = int((time.perf_counter() - inicio) * 1000)
    try:
        datos = json.loads(_texto_json(respuesta.texto))
    except json.JSONDecodeError:
        return _degradar(
            diagnostico, cv_usado, oferta_usada, proveedor, "json_invalido", inicio,
            respuesta=respuesta,
        )
    try:
        borrador = BorradorInforme.model_validate(datos)
    except ValidationError:
        return _degradar(
            diagnostico, cv_usado, oferta_usada, proveedor, "esquema_invalido", inicio,
            respuesta=respuesta,
        )

    informe = Informe(
        **borrador.model_dump(),
        meta=_meta(
            proveedor,
            degradado=False,
            motivo=None,
            latencia_ms=latencia,
            tokens_entrada=respuesta.tokens_entrada,
            tokens_salida=respuesta.tokens_salida,
        ),
    )
    return InformeGenerado(
        informe=informe,
        validacion=evaluar_informe(informe, cv_usado, oferta_usada, diagnostico),
    )


def _degradar(
    diagnostico: dict,
    cv_texto: str,
    oferta_texto: str,
    proveedor: ProveedorInforme,
    motivo: str,
    inicio: float,
    respuesta=None,
) -> InformeGenerado:
    latencia = int((time.perf_counter() - inicio) * 1000)
    log.warning("Informe degradado a plantilla (%s)", motivo)
    informe = generar_plantilla(
        diagnostico,
        cv_texto,
        oferta_texto,
        meta=_meta(
            proveedor,
            degradado=True,
            motivo=motivo,
            latencia_ms=latencia,
            tokens_entrada=getattr(respuesta, "tokens_entrada", None),
            tokens_salida=getattr(respuesta, "tokens_salida", None),
        ),
    )
    return InformeGenerado(
        informe=informe,
        validacion=evaluar_informe(informe, cv_texto, oferta_texto, diagnostico),
    )
