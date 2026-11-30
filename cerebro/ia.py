"""Quién ordena y quién responde: el modelo de lenguaje.

Tres maneras de llamar a un modelo, con la misma función de entrada:

    preguntar(config, sistema, mensaje, json=False) -> texto

- `ollama`: un modelo abierto en tu laptop (https://ollama.com). Gratis y sin
  internet. También sirve para cualquier servicio que hable el mismo idioma que
  Ollama (por ejemplo, una GPU alquilada por segundos): se cambia `ia_url` y,
  si pide clave, CEREBRO_IA_TOKEN.
- `bedrock`: un modelo de Amazon Bedrock. No hay clave que guardar: usa tu
  perfil de AWS o el rol de la función Lambda.
- `claude`: la API de Anthropic directa, con ANTHROPIC_API_KEY.

Los tres reciben lo mismo (un texto de «sistema» con las reglas y un mensaje)
y devuelven un texto. Cambia a dónde se manda y cómo se paga.
"""

from __future__ import annotations

import json as jsonlib
import os
import urllib.error
import urllib.request
from typing import Any

from .almacen import cliente_aws
from .config import Config

SEGUNDOS = 600  # un modelo que estaba apagado puede tardar en despertar


class ErrorDeIA(Exception):
    """El modelo no respondió. El mensaje dice qué revisar."""


class RespuestaMala(ErrorDeIA):
    """El modelo sí respondió, pero no lo que se le pidió (vacío, o sin JSON).
    Se distingue porque se trata distinto: si no hay modelo se espera a que
    vuelva; si respondió mal se le pregunta otra vez."""


def _post(url: str, cuerpo: dict[str, Any], cabeceras: dict[str, str]) -> dict[str, Any]:
    pedido = urllib.request.Request(
        url,
        data=jsonlib.dumps(cuerpo).encode("utf-8"),
        headers={"Content-Type": "application/json", **cabeceras},
    )
    try:
        with urllib.request.urlopen(pedido, timeout=SEGUNDOS) as respuesta:
            return jsonlib.loads(respuesta.read())
    except urllib.error.HTTPError as error:
        detalle = error.read().decode("utf-8", "replace")[:300]
        raise ErrorDeIA(f"El modelo respondió con un error {error.code}: {detalle}") from error
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise ErrorDeIA(f"No pude hablar con el modelo en {url}: {error}") from error


def _ollama(config: Config, sistema: str, mensaje: str, json: bool) -> str:
    cuerpo: dict[str, Any] = {
        "model": config.modelo_efectivo,
        "stream": False,
        "think": False,
        "options": {"temperature": 0, "num_ctx": 8192},
        "messages": [
            {"role": "system", "content": sistema},
            {"role": "user", "content": mensaje},
        ],
    }
    if json:
        cuerpo["format"] = "json"
    cabeceras = {}
    if os.environ.get("CEREBRO_IA_TOKEN"):
        cabeceras["Authorization"] = f"Bearer {os.environ['CEREBRO_IA_TOKEN']}"
    try:
        datos = _post(f"{config.ia_url.rstrip('/')}/api/chat", cuerpo, cabeceras)
    except ErrorDeIA as error:
        if "not found" in str(error):
            raise ErrorDeIA(f"Falta bajar el modelo. Corre: ollama pull {config.modelo_efectivo}") from error
        if "No pude hablar" in str(error):
            raise ErrorDeIA("Ollama no está corriendo. Ábrelo (o corre: ollama ps) y vuelve a intentar.") from error
        raise
    return str(datos.get("message", {}).get("content", ""))


def _bedrock(config: Config, sistema: str, mensaje: str, json: bool) -> str:
    cliente = cliente_aws(config, "bedrock-runtime")
    try:
        respuesta = cliente.converse(
            modelId=config.modelo_efectivo,
            system=[{"text": sistema}],
            messages=[{"role": "user", "content": [{"text": mensaje}]}],
            inferenceConfig={"maxTokens": 4096, "temperature": 0},
        )
    except Exception as error:
        codigo = getattr(error, "response", {}).get("Error", {}).get("Code", type(error).__name__)
        pista = (
            "la cuenta todavía no tiene cuota para este modelo: se pide con un caso a AWS Support (aumento de cuota de Bedrock)."
            if codigo == "ThrottlingException"
            else str(error)[:200]
        )
        raise ErrorDeIA(f"Bedrock no respondió con {config.modelo_efectivo} ({codigo}): {pista}") from error
    # Algunos modelos devuelven primero un bloque de razonamiento: nos quedamos con el texto.
    return "".join(bloque.get("text", "") for bloque in respuesta["output"]["message"]["content"])


def _claude(config: Config, sistema: str, mensaje: str, json: bool) -> str:
    """La API de Anthropic con su librería oficial (`uv sync --all-extras`).
    La clave se lee sola de la variable ANTHROPIC_API_KEY."""
    try:
        import anthropic
    except ImportError as error:
        raise ErrorDeIA("Falta la librería: uv sync --all-extras") from error
    try:
        respuesta = anthropic.Anthropic().beta.messages.create(
            model=config.modelo_efectivo,
            max_tokens=16000,
            system=sistema,
            messages=[{"role": "user", "content": mensaje}],
            output_config={"effort": "low"},  # ordenar notas no necesita pensar mucho: más rápido y barato
            # Si el modelo declina por una política, la API reintenta sola con otro modelo.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
    except anthropic.AuthenticationError as error:
        raise ErrorDeIA("La clave de Anthropic no es válida: revisa ANTHROPIC_API_KEY.") from error
    except anthropic.RateLimitError as error:
        raise ErrorDeIA("Anthropic pide esperar: demasiadas llamadas seguidas.") from error
    except anthropic.APIStatusError as error:
        raise ErrorDeIA(f"Anthropic respondió con un error {error.status_code}: {error.message}") from error
    except anthropic.APIConnectionError as error:
        raise ErrorDeIA("No pude conectar con Anthropic: revisa tu internet.") from error
    if respuesta.stop_reason == "refusal":
        raise ErrorDeIA("El modelo declinó responder a este texto.")
    return "".join(bloque.text for bloque in respuesta.content if bloque.type == "text")


MOTORES = {"ollama": _ollama, "bedrock": _bedrock, "claude": _claude}


def preguntar(config: Config, sistema: str, mensaje: str, *, json: bool = False) -> str:
    """Le hace una pregunta al modelo configurado y devuelve su respuesta."""
    motor = MOTORES.get(config.ia)
    if motor is None:
        raise ErrorDeIA(f"No conozco el motor de IA «{config.ia}». Usa: {', '.join(MOTORES)}.")
    texto = motor(config, sistema, mensaje, json).strip()
    if not texto:
        raise RespuestaMala("El modelo devolvió una respuesta vacía.")
    return texto


def extraer_json(texto: str) -> Any:
    """El JSON que viene dentro de una respuesta, aunque el modelo lo haya
    envuelto en un bloque de código o le haya puesto una frase delante."""
    limpio = texto.strip()
    if "```" in limpio:
        limpio = limpio.split("```")[1]
        limpio = limpio[4:] if limpio.lower().startswith("json") else limpio
    inicio = min((i for i in (limpio.find("{"), limpio.find("[")) if i >= 0), default=-1)
    if inicio < 0:
        raise RespuestaMala("El modelo no devolvió JSON.")
    cierre = max(limpio.rfind("}"), limpio.rfind("]"))
    try:
        return jsonlib.loads(limpio[inicio : cierre + 1])
    except ValueError as error:
        raise RespuestaMala("El modelo devolvió un JSON que no se puede leer.") from error
