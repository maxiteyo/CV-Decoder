"""Proveedores del informe.

Dos implementaciones y una regla: cualquier falla se traduce a `ErrorProveedor`
con un motivo estable, y el generador decide degradar. Acá no se atrapa nada
para "seguir igual": si el proveedor no responde, se levanta.
"""

from __future__ import annotations

import json
import os
import socket
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from src.informe.prompt import Prompt

MODELO_POR_DEFECTO = "qwen2.5:3b-instruct"
BASE_URL_POR_DEFECTO = "http://localhost:11434"
TIMEOUT_POR_DEFECTO = 420.0


class ErrorProveedor(Exception):
    """Falla del proveedor, con un motivo que se guarda en `meta`."""

    def __init__(self, motivo: str, detalle: str = "") -> None:
        super().__init__(f"{motivo}: {detalle}" if detalle else motivo)
        self.motivo = motivo
        self.detalle = detalle


@dataclass
class RespuestaLLM:
    """Texto crudo devuelto por el modelo y su consumo."""

    texto: str
    tokens_entrada: int | None = None
    tokens_salida: int | None = None


class ProveedorInforme(Protocol):
    nombre: str
    modelo: str

    def generar(self, prompt: Prompt, esquema: dict) -> RespuestaLLM: ...


def _post_json(url: str, cuerpo: dict, cabeceras: dict, timeout: float) -> dict:
    datos = json.dumps(cuerpo).encode("utf-8")
    pedido = urllib.request.Request(
        url,
        data=datos,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "cv-decoder/0.1",
            **cabeceras,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(pedido, timeout=timeout) as respuesta:
            return json.loads(respuesta.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detalle = exc.read().decode("utf-8", errors="replace")[:300]
        raise ErrorProveedor("error_http", f"{exc.code} {detalle}") from exc
    except (TimeoutError, socket.timeout) as exc:
        raise ErrorProveedor("timeout", str(exc)) from exc
    except urllib.error.URLError as exc:
        motivo = "timeout" if isinstance(exc.reason, socket.timeout) else "sin_conexion"
        raise ErrorProveedor(motivo, str(exc.reason)) from exc
    except json.JSONDecodeError as exc:
        raise ErrorProveedor("respuesta_no_json", str(exc)) from exc


class OllamaProveedor:
    """Modelo local vía Ollama. Sin clave y sin que el CV salga de la máquina."""

    nombre = "ollama"

    def __init__(
        self,
        modelo: str = MODELO_POR_DEFECTO,
        base_url: str = BASE_URL_POR_DEFECTO,
        timeout: float = TIMEOUT_POR_DEFECTO,
    ) -> None:
        self.modelo = modelo
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def generar(self, prompt: Prompt, esquema: dict) -> RespuestaLLM:
        cuerpo = {
            "model": self.modelo,
            "system": prompt.sistema,
            "prompt": prompt.usuario,
            "stream": False,
            "format": esquema,
            "options": {
                "temperature": 0,
                "seed": 42,
                "num_predict": 2600,
                "num_ctx": 8192,
            },
        }
        datos = _post_json(f"{self.base_url}/api/generate", cuerpo, {}, self.timeout)
        texto = datos.get("response", "")
        if not texto:
            raise ErrorProveedor("respuesta_vacia", str(datos)[:200])
        return RespuestaLLM(
            texto=texto,
            tokens_entrada=datos.get("prompt_eval_count"),
            tokens_salida=datos.get("eval_count"),
        )


class OpenAICompatibleProveedor:
    """Proveedor remoto compatible con la API de OpenAI (Gemini, Groq, etc.)."""

    nombre = "openai_compatible"

    def __init__(
        self,
        modelo: str,
        base_url: str,
        api_key: str,
        timeout: float = TIMEOUT_POR_DEFECTO,
    ) -> None:
        self.modelo = modelo
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def generar(self, prompt: Prompt, esquema: dict) -> RespuestaLLM:
        cuerpo = {
            "model": self.modelo,
            "messages": [
                {"role": "system", "content": prompt.sistema},
                {
                    "role": "user",
                    "content": prompt.usuario
                    + "\n\nRespondé solo JSON que cumpla este esquema:\n"
                    + json.dumps(esquema, ensure_ascii=False),
                },
            ],
            "temperature": 0,
            "max_tokens": 4096,
            "response_format": {"type": "json_object"},
        }
        datos = _post_json(
            f"{self.base_url}/chat/completions",
            cuerpo,
            {"Authorization": f"Bearer {self.api_key}"},
            self.timeout,
        )
        try:
            texto = datos["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ErrorProveedor("respuesta_invalida", str(datos)[:200]) from exc
        uso = datos.get("usage") or {}
        return RespuestaLLM(
            texto=texto,
            tokens_entrada=uso.get("prompt_tokens"),
            tokens_salida=uso.get("completion_tokens"),
        )


def _cargar_env_local() -> None:
    """Carga variables de `.env` en la raíz del repo sin pisar el entorno actual."""
    if "PYTEST_CURRENT_TEST" in os.environ:
        return
    ruta = Path(__file__).resolve().parents[2] / ".env"
    if not ruta.is_file():
        return
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        limpia = linea.strip()
        if not limpia or limpia.startswith("#") or "=" not in limpia:
            continue
        clave, valor = limpia.split("=", 1)
        clave = clave.strip()
        valor = valor.strip().strip('"').strip("'")
        if clave:
            os.environ.setdefault(clave, valor)


def proveedor_desde_entorno() -> ProveedorInforme:
    """Lee la configuración de variables de entorno (ver `.env.example`)."""
    _cargar_env_local()
    tipo = os.getenv("INFORME_PROVEEDOR", "ollama").strip().lower()
    timeout = float(os.getenv("INFORME_TIMEOUT", str(TIMEOUT_POR_DEFECTO)))
    if tipo == "ollama":
        return OllamaProveedor(
            modelo=os.getenv("INFORME_MODELO", MODELO_POR_DEFECTO),
            base_url=os.getenv("INFORME_BASE_URL", BASE_URL_POR_DEFECTO),
            timeout=timeout,
        )
    if tipo == "openai_compatible":
        api_key = os.getenv("INFORME_API_KEY", "").strip()
        if not api_key:
            raise ErrorProveedor("falta_api_key", "INFORME_API_KEY no está definida")
        return OpenAICompatibleProveedor(
            modelo=os.getenv("INFORME_MODELO", ""),
            base_url=os.getenv("INFORME_BASE_URL", ""),
            api_key=api_key,
            timeout=timeout,
        )
    raise ErrorProveedor("proveedor_desconocido", tipo)


def proveedor_por_nombre(nombre: str) -> ProveedorInforme:
    """Devuelve un proveedor explícito ('ollama', 'groq', 'gemini' o 'default')."""
    _cargar_env_local()
    clave = (nombre or "default").strip().lower()
    if clave == "default":
        return proveedor_desde_entorno()
    if clave == "ollama":
        return OllamaProveedor(
            modelo=os.getenv("OLLAMA_MODELO", MODELO_POR_DEFECTO),
            base_url=os.getenv("OLLAMA_BASE_URL", BASE_URL_POR_DEFECTO),
            timeout=float(os.getenv("INFORME_TIMEOUT", str(TIMEOUT_POR_DEFECTO))),
        )
    if clave == "groq":
        api_key = os.getenv("GROQ_API_KEY", "").strip()
        if not api_key:
            raise ErrorProveedor("falta_api_key", "GROQ_API_KEY no está definida")
        return OpenAICompatibleProveedor(
            modelo=os.getenv("GROQ_MODELO", "openai/gpt-oss-20b"),
            base_url="https://api.groq.com/openai/v1",
            api_key=api_key,
            timeout=60.0,
        )
    if clave == "gemini":
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise ErrorProveedor("falta_api_key", "GEMINI_API_KEY no está definida")
        return OpenAICompatibleProveedor(
            modelo=os.getenv("GEMINI_MODELO", "gemini-2.5-flash"),
            base_url="https://generativelanguage.googleapis.com/v1beta/openai",
            api_key=api_key,
            timeout=60.0,
        )
    raise ErrorProveedor("proveedor_desconocido", clave)
