"""Contrato del informe explicativo.

El motor determinista decide el puntaje y la evidencia; el informe solo la
redacta. Este módulo fija la forma exacta de esa redacción: toda afirmación de
contenido lleva **citas literales** del CV o de la oferta, y `meta` lo completa
el código, nunca el modelo.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Fuente = Literal["cv", "oferta"]


class Cita(BaseModel):
    """Fragmento literal del CV o de la oferta que respalda una afirmación."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    fragmento: str = Field(
        min_length=1,
        max_length=400,
        description="Texto tal cual aparece en la fuente (se compara normalizado)",
    )
    fuente: Fuente = Field(description="De dónde sale el fragmento: cv u oferta")


class Afirmacion(BaseModel):
    """Una frase del informe con la evidencia que la respalda."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    texto: str = Field(min_length=1, max_length=1200)
    citas: list[Cita] = Field(default_factory=list, max_length=6)


class RequisitoExplicado(Afirmacion):
    """Explicación de un requisito obligatorio, cubierto o faltante."""

    skill: str = Field(min_length=1, max_length=80)


class AlertaExplicada(Afirmacion):
    """Explicación de una alerta del motor (por ejemplo, keyword stuffing)."""

    codigo: str = Field(min_length=1, max_length=60)


class Recomendacion(Afirmacion):
    """Sugerencia anclada a un requisito que la oferta pide y el CV no cubre."""

    requisito: str = Field(min_length=1, max_length=80)


class MetaInforme(BaseModel):
    """Datos de la corrida. Los completa el código, no el modelo."""

    model_config = ConfigDict(extra="forbid")

    modelo: str = Field(description="Modelo usado o 'ninguno' si es la plantilla")
    version_prompt: str = Field(description="Identificador del prompt, para reproducir")
    proveedor: str = Field(description="ollama, openai_compatible o plantilla")
    temperatura: float = Field(default=0.0, ge=0.0, le=2.0)
    degradado: bool = Field(
        default=False,
        description="True si se pidió LLM y hubo que devolver la plantilla",
    )
    motivo_degradacion: str | None = Field(
        default=None,
        description="Por qué se degradó: timeout, error_http, json_invalido, esquema_invalido",
    )
    latencia_ms: int = Field(default=0, ge=0)
    tokens_entrada: int | None = Field(default=None, ge=0)
    tokens_salida: int | None = Field(default=None, ge=0)


class BorradorInforme(BaseModel):
    """Cuerpo del informe tal como lo devuelve el modelo (sin `meta`)."""

    model_config = ConfigDict(extra="forbid")

    resumen: Afirmacion
    requisitos_cubiertos: list[RequisitoExplicado] = Field(default_factory=list, max_length=20)
    requisitos_faltantes: list[RequisitoExplicado] = Field(default_factory=list, max_length=20)
    alertas: list[AlertaExplicada] = Field(default_factory=list, max_length=10)
    recomendaciones: list[Recomendacion] = Field(default_factory=list, max_length=10)

    def skills_mencionadas(self) -> list[str]:
        """Skills nombradas explícitamente en el informe (campos, no texto libre)."""
        nombres = [r.skill for r in self.requisitos_cubiertos]
        nombres += [r.skill for r in self.requisitos_faltantes]
        nombres += [r.requisito for r in self.recomendaciones]
        return nombres


class Informe(BorradorInforme):
    """Salida completa del generador de informe."""

    meta: MetaInforme
