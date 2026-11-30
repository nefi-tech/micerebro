"""La función Lambda: el mismo cerebro, pero en AWS.

Es el mismo paquete `cerebro` que corre en tu laptop. Aquí solo hay una puerta
web delante: la página manda un JSON con una `accion` y la función responde.
Hace lo mismo que `cerebro/servidor.py` en tu laptop, con dos cambios: las
notas viven en un bucket y la voz la transcribe Amazon Transcribe.

    {"accion": "nota", "texto": "...", "con_ia": true}   guarda un texto (y lo ordena si con_ia)
    {"accion": "subida", "tipo": "audio/webm"}           da un enlace firmado para subir el audio a S3
    {"accion": "audio", "clave": "...", "con_ia": true}  transcribe ese audio (Amazon Transcribe) y lo guarda
    {"accion": "preguntar", "pregunta": "...", "con_ia": true}
    {"accion": "estado"}                                 cuántas notas hay y qué IA está disponible

El interruptor de IA tiene dos niveles. Al desplegar se decide si la función
PUEDE usar un modelo (`CEREBRO_IA`: "ninguna" o "bedrock"). Y en cada pedido la
página dice si QUIERE usarlo (`con_ia`). Con la IA apagada lo que entra se
guarda tal cual en la entrada y se ordena después desde tu laptop
(`uv run cerebro ordenar`, con el modo híbrido); preguntar devuelve las notas encontradas, sin
redactar.

No hay ninguna clave de AWS: la función usa su rol. La única clave es la de la
página (CLAVE), para que no cualquiera con el enlace escriba en tu cerebro.
"""

from __future__ import annotations

import base64
import dataclasses
import hmac
import json
import os
import time
import uuid

import boto3
from botocore.config import Config as ConfigBoto

from cerebro.almacen import abrir
from cerebro.config import Config, cargar
from cerebro.ia import ErrorDeIA
from cerebro.notas import ENTRADA, es_nota
from cerebro.ordenar import anotar, pendientes
from cerebro.preguntar import responder
from cerebro.voz import ErrorDeVoz, transcribir_en_s3

CON_IA = cargar()
SIN_IA = dataclasses.replace(CON_IA, ia="ninguna")
HAY_IA = CON_IA.ia != "ninguna"
ALMACEN = abrir(CON_IA)
S3 = boto3.client(
    "s3",
    region_name=CON_IA.region,
    endpoint_url=f"https://s3.{CON_IA.region}.amazonaws.com",
    config=ConfigBoto(signature_version="s3v4", s3={"addressing_style": "virtual"}),
)
EXTENSIONES = {"audio/webm": ".webm", "audio/mp4": ".mp4", "audio/ogg": ".ogg", "audio/mpeg": ".mp3", "audio/wav": ".wav"}


def _config(datos: dict) -> Config:
    """La configuración de este pedido: con modelo solo si se puede y se pidió."""
    return CON_IA if HAY_IA and datos.get("con_ia") else SIN_IA


def _nota(nota) -> dict:
    return {
        "titulo": nota.titulo,
        "carpeta": nota.carpeta,
        "clave": nota.clave,
        "fecha": f"{nota.fecha:%Y-%m-%d}",
        "tags": nota.tags,
        "texto": nota.texto,
    }


def _guardar(datos: dict, texto: str, medio: str) -> dict:
    config = _config(datos)
    try:
        notas = anotar(config, ALMACEN, texto, medio=medio)
    except ErrorDeIA as error:
        # Ya está guardado: no es un fallo, es un aviso. La página lo muestra y limpia el cuadro.
        return {"notas": [], "ordenado": False, "aviso": str(error)}
    return {"notas": [_nota(nota) for nota in notas], "ordenado": config.ia != "ninguna"}


def _accion_nota(datos: dict) -> dict:
    texto = str(datos.get("texto", ""))
    if not texto.strip():
        raise ValueError("La nota está vacía.")
    return _guardar(datos, texto, "texto")


def _accion_subida(datos: dict) -> dict:
    tipo = str(datos.get("tipo", "audio/webm")).split(";")[0]
    if tipo not in EXTENSIONES:
        raise ValueError(f"No acepto este tipo de audio: {tipo}")
    clave = f"{ENTRADA}/audio/{time.strftime('%Y-%m-%d %H%M%S')} {uuid.uuid4().hex[:6]}{EXTENSIONES[tipo]}"
    enlace = S3.generate_presigned_url(
        "put_object",
        Params={"Bucket": CON_IA.bucket, "Key": clave, "ContentType": tipo},
        ExpiresIn=300,
    )
    return {"clave": clave, "enlace": enlace, "tipo": tipo}


def _accion_audio(datos: dict) -> dict:
    clave = str(datos.get("clave", ""))
    if not clave.startswith(f"{ENTRADA}/audio/"):
        raise ValueError("Esa clave no es un audio de la entrada.")
    # La función se apaga a los 5 minutos: se espera a Transcribe 4, para alcanzar a avisar.
    texto = transcribir_en_s3(CON_IA, CON_IA.bucket, clave, espera=240)
    if not texto:
        raise ErrorDeVoz("El audio no tiene voz que se entienda.")
    return {"transcripcion": texto, **_guardar(datos, texto, "voz")}


def _accion_preguntar(datos: dict) -> dict:
    respuesta = responder(_config(datos), ALMACEN, str(datos.get("pregunta", "")))
    return {
        "respuesta": respuesta.texto,
        "apoyo": respuesta.apoyo,
        "fuentes": [{"numero": numero, **_nota(nota)} for numero, nota in respuesta.citadas()],
    }


def _accion_estado(datos: dict) -> dict:
    return {
        "notas": sum(1 for clave in ALMACEN.listar() if es_nota(clave)),
        "pendientes": len(pendientes(ALMACEN)),
        "almacen": ALMACEN.describe(),
        "hay_ia": HAY_IA,
        "ia": f"{CON_IA.ia}: {CON_IA.modelo_efectivo}" if HAY_IA else "ninguna",
    }


ACCIONES = {
    "nota": _accion_nota,
    "subida": _accion_subida,
    "audio": _accion_audio,
    "preguntar": _accion_preguntar,
    "estado": _accion_estado,
}


def _respuesta(codigo: int, cuerpo: dict) -> dict:
    return {
        "statusCode": codigo,
        "headers": {"content-type": "application/json; charset=utf-8"},
        "body": json.dumps(cuerpo, ensure_ascii=False),
    }


def handler(event: dict, context: object) -> dict:
    cabeceras = {nombre.lower(): valor for nombre, valor in (event.get("headers") or {}).items()}
    clave = os.environ.get("CLAVE", "")
    if not clave or not hmac.compare_digest(cabeceras.get("x-clave", "").encode(), clave.encode()):
        return _respuesta(401, {"error": "La clave no es correcta."})
    cuerpo = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        cuerpo = base64.b64decode(cuerpo).decode("utf-8")
    try:
        datos = json.loads(cuerpo)
        accion = ACCIONES.get(datos.get("accion", ""))
        if accion is None:
            return _respuesta(400, {"error": "No conozco esa acción."})
        inicio = time.perf_counter()
        resultado = accion(datos)
        resultado["segundos"] = round(time.perf_counter() - inicio, 1)
        return _respuesta(200, resultado)
    except (ErrorDeIA, ErrorDeVoz, ValueError) as error:
        return _respuesta(422, {"error": str(error)})
    except Exception as error:  # que la página reciba un mensaje y no una respuesta rota
        print(f"Error inesperado: {error!r}")
        return _respuesta(500, {"error": "Algo falló en la función. El detalle está en su registro de CloudWatch."})
