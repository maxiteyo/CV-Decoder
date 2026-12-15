"""Pruebas del generador: proveedor válido, degradación y anonimización."""

from __future__ import annotations

import json

from src.informe.generador import generar_informe
from src.informe.proveedores import ErrorProveedor, RespuestaLLM

from tests.fixtures_informe import BORRADOR_VALIDO, CV, DIAGNOSTICO, OFERTA


class ProveedorFalso:
    nombre = "falso"
    modelo = "modelo-falso"

    def __init__(self, respuesta: str | None = None, error: Exception | None = None) -> None:
        self.respuesta = respuesta
        self.error = error
        self.prompt = None
        self.esquema = None

    def generar(self, prompt, esquema) -> RespuestaLLM:
        self.prompt = prompt
        self.esquema = esquema
        if self.error is not None:
            raise self.error
        return RespuestaLLM(
            texto=self.respuesta or json.dumps(BORRADOR_VALIDO),
            tokens_entrada=100,
            tokens_salida=50,
        )


def _generar(proveedor: ProveedorFalso, cv: str = CV, oferta: str = OFERTA, **kwargs):
    return generar_informe(
        DIAGNOSTICO, cv, oferta, proveedor=proveedor, **kwargs
    )


def test_proveedor_valido_produce_informe_sin_degradar() -> None:
    generado = _generar(ProveedorFalso())
    assert generado.informe.meta.degradado is False
    assert generado.informe.meta.motivo_degradacion is None
    assert generado.informe.meta.proveedor == "falso"
    assert generado.informe.meta.modelo == "modelo-falso"
    assert generado.informe.meta.tokens_entrada == 100
    assert generado.informe.meta.tokens_salida == 50
    assert generado.validacion.citas_validas == generado.validacion.citas
    assert generado.validacion.skills_inventadas == []


def test_timeout_degrada_a_plantilla() -> None:
    generado = _generar(ProveedorFalso(error=ErrorProveedor("timeout", "tardó")))
    assert generado.informe.meta.degradado is True
    assert generado.informe.meta.motivo_degradacion == "timeout"
    assert generado.informe.resumen.texto.startswith("El CV cubre")
    # La plantilla también pasa el validador.
    assert generado.validacion.citas_validas == generado.validacion.citas


def test_json_invalido_degrada_a_plantilla() -> None:
    generado = _generar(ProveedorFalso(respuesta="esto no es json"))
    assert generado.informe.meta.degradado is True
    assert generado.informe.meta.motivo_degradacion == "json_invalido"


def test_json_que_no_cumple_el_esquema_degrada() -> None:
    incompleto = json.dumps({"requisitos_cubiertos": [], "requisitos_faltantes": []})
    generado = _generar(ProveedorFalso(respuesta=incompleto))
    assert generado.informe.meta.degradado is True
    assert generado.informe.meta.motivo_degradacion == "esquema_invalido"


def test_acepta_json_encerrado_en_markdown() -> None:
    respuesta = "```json\n" + json.dumps(BORRADOR_VALIDO) + "\n```"
    generado = _generar(ProveedorFalso(respuesta=respuesta))
    assert generado.informe.meta.degradado is False


def test_el_esquema_no_detecta_una_skill_inventada() -> None:
    # Un JSON válido puede mentir: por eso además del esquema está el validador.
    datos = json.loads(json.dumps(BORRADOR_VALIDO))
    datos["requisitos_cubiertos"][0]["skill"] = "terraform"
    generado = _generar(ProveedorFalso(respuesta=json.dumps(datos)))
    assert generado.informe.meta.degradado is False
    assert generado.validacion.skills_inventadas == ["terraform"]


def test_por_defecto_ollama_no_anonimiza() -> None:
    proveedor = ProveedorFalso()
    proveedor.nombre = "ollama"
    cv = "John Smith\njohn.smith@example.com\n" + CV
    _generar(proveedor, cv=cv)
    assert "john.smith@example.com" in proveedor.prompt.usuario


def test_proveedor_remoto_anonimiza_antes_de_enviar() -> None:
    proveedor = ProveedorFalso()
    cv = "John Smith\njohn.smith@example.com\n+91 98765 43210\n" + CV
    generado = _generar(proveedor, cv=cv, anonimizar_textos=True)
    assert "john.smith@example.com" not in proveedor.prompt.usuario
    assert "98765 43210" not in proveedor.prompt.usuario
    assert "[EMAIL_1]" in proveedor.prompt.usuario
    assert generado.informe.meta.degradado is False


def test_configuracion_remota_sin_clave_degrada(monkeypatch) -> None:
    monkeypatch.setenv("INFORME_PROVEEDOR", "openai_compatible")
    monkeypatch.delenv("INFORME_API_KEY", raising=False)
    generado = generar_informe(DIAGNOSTICO, CV, OFERTA)
    assert generado.informe.meta.degradado is True
    assert generado.informe.meta.motivo_degradacion == "falta_api_key"
