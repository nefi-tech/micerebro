"""De audio a texto.

- `whisper`: el modelo Whisper en tu laptop, con la librería faster-whisper
  (`uv sync --extra voz`). Gratis y privado. La primera vez descarga el
  modelo.
- `transcribe`: Amazon Transcribe. El audio se sube a tu bucket, Transcribe lo
  lee de ahí y deja el resultado en el mismo bucket. Se paga por minuto de audio.

Las dos devuelven lo mismo: el texto de lo que dijiste.
"""

from __future__ import annotations

import json
import time
import uuid
from pathlib import Path

from .config import Config
from .notas import ENTRADA

FORMATOS = {
    ".mp3": "mp3", ".mp4": "mp4", ".m4a": "m4a", ".wav": "wav",
    ".flac": "flac", ".ogg": "ogg", ".webm": "webm", ".amr": "amr",
}  # fmt: skip
IDIOMAS = {"es": "es-US", "en": "en-US", "pt": "pt-BR"}


class ErrorDeVoz(Exception):
    """No se pudo transcribir. El mensaje dice qué revisar."""


def _whisper(config: Config, ruta: Path) -> str:
    try:
        from faster_whisper import WhisperModel
    except ImportError as error:
        raise ErrorDeVoz("Falta la librería: uv sync --extra voz") from error
    modelo = WhisperModel("small", device="cpu", compute_type="int8")
    try:
        segmentos, _ = modelo.transcribe(str(ruta), language=config.idioma, vad_filter=True)
    except TypeError:
        # Algunas versiones de faster-whisper no se entienden con la librería que
        # abre el audio. Lo abrimos nosotros con ffmpeg y le pasamos las muestras.
        segmentos, _ = modelo.transcribe(_muestras(ruta), language=config.idioma, vad_filter=True)
    return " ".join(segmento.text.strip() for segmento in segmentos).strip()


def _muestras(ruta: Path):
    """El audio como lo quiere Whisper: mono, 16 kHz, números entre -1 y 1."""
    import subprocess

    import numpy

    orden = ["ffmpeg", "-v", "error", "-i", str(ruta), "-f", "f32le", "-ac", "1", "-ar", "16000", "-"]
    try:
        crudo = subprocess.run(orden, capture_output=True, check=True).stdout
    except (FileNotFoundError, subprocess.CalledProcessError) as error:
        raise ErrorDeVoz("No pude abrir el audio. Instala ffmpeg y revisa que el archivo sea un audio.") from error
    return numpy.frombuffer(crudo, dtype=numpy.float32)


def transcribir_en_s3(config: Config, bucket: str, clave: str, espera: int = 300) -> str:
    """Transcribe con Amazon Transcribe un audio que ya está en el bucket."""
    import boto3

    formato = FORMATOS.get(Path(clave).suffix.lower())
    if not formato:
        raise ErrorDeVoz(f"Transcribe no acepta este formato: {Path(clave).suffix}")
    transcribe = boto3.client("transcribe", region_name=config.region)
    trabajo = f"cerebro-{uuid.uuid4().hex[:16]}"
    salida = f"{ENTRADA}/transcripciones/{trabajo}.json"
    transcribe.start_transcription_job(
        TranscriptionJobName=trabajo,
        Media={"MediaFileUri": f"s3://{bucket}/{clave}"},
        MediaFormat=formato,
        LanguageCode=IDIOMAS.get(config.idioma, "es-US"),
        OutputBucketName=bucket,
        OutputKey=salida,
    )
    limite = time.monotonic() + espera
    while time.monotonic() < limite:
        estado = transcribe.get_transcription_job(TranscriptionJobName=trabajo)["TranscriptionJob"]
        if estado["TranscriptionJobStatus"] == "COMPLETED":
            objeto = boto3.client("s3", region_name=config.region).get_object(Bucket=bucket, Key=salida)
            datos = json.loads(objeto["Body"].read())
            return str(datos["results"]["transcripts"][0]["transcript"]).strip()
        if estado["TranscriptionJobStatus"] == "FAILED":
            raise ErrorDeVoz(f"Transcribe falló: {estado.get('FailureReason', 'sin detalle')}")
        time.sleep(2)
    raise ErrorDeVoz("Transcribe tardó más de lo esperado.")


def _transcribe(config: Config, ruta: Path) -> str:
    import boto3

    if not config.bucket:
        raise ErrorDeVoz("Amazon Transcribe lee el audio desde S3: falta `bucket` en la configuración.")
    clave = f"{ENTRADA}/audio/{time.strftime('%Y-%m-%d %H%M%S')}{ruta.suffix.lower()}"
    boto3.client("s3", region_name=config.region).upload_file(str(ruta), config.bucket, clave)
    return transcribir_en_s3(config, config.bucket, clave)


def transcribir(config: Config, ruta: str) -> str:
    """El texto de un archivo de audio, con el motor configurado."""
    archivo = Path(ruta)
    if not archivo.is_file():
        raise ErrorDeVoz(f"No encuentro el audio: {ruta}")
    motor = {"whisper": _whisper, "transcribe": _transcribe}.get(config.voz)
    if motor is None:
        raise ErrorDeVoz(f"No conozco el motor de voz «{config.voz}». Usa: whisper o transcribe.")
    texto = motor(config, archivo)
    if not texto:
        raise ErrorDeVoz("El audio no tiene voz que se entienda.")
    return texto
