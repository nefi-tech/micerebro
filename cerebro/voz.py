"""De audio a texto, con el modelo Whisper en tu laptop.

Usa la librería faster-whisper (`uv sync --all-extras`). Es gratis y el audio
no sale de tu máquina. La primera vez descarga el modelo.
"""

from __future__ import annotations

import functools
from pathlib import Path

from .config import Config


class ErrorDeVoz(Exception):
    """No se pudo transcribir. El mensaje dice qué revisar."""


@functools.cache
def _modelo_de_voz():
    """Cargar Whisper tarda unos segundos: se hace una vez y se reusa."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as error:
        raise ErrorDeVoz("Falta la librería: uv sync --all-extras") from error
    return WhisperModel("small", device="cpu", compute_type="int8")


def _whisper(config: Config, ruta: Path) -> str:
    modelo = _modelo_de_voz()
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


def transcribir(config: Config, ruta: str) -> str:
    """El texto de un archivo de audio."""
    archivo = Path(ruta)
    if not archivo.is_file():
        raise ErrorDeVoz(f"No encuentro el audio: {ruta}")
    texto = _whisper(config, archivo)
    if not texto:
        raise ErrorDeVoz("El audio no tiene voz que se entienda.")
    return texto
