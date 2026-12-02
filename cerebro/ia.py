"""Quién ordena y quién responde: el modelo de lenguaje.

Todo el programa le habla al modelo con una sola función:

    preguntar(config, sistema, mensaje, json=False) -> texto

Recibe un texto de «sistema» con las reglas y un mensaje, y devuelve un texto.
Por dentro le habla a Ollama (https://ollama.com), que corre un modelo abierto
en tu laptop: gratis y sin internet. También sirve para cualquier servicio que
hable el mismo idioma que Ollama: se cambia `ia_url` y, si pide clave,
CEREBRO_IA_TOKEN.
"""

from __future__ import annotations

import json as jsonlib
import os
import urllib.error
import urllib.request
from typing import Any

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


MOTORES = {"ollama": _ollama}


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
