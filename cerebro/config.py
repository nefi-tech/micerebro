"""La configuración: un archivo `cerebro.json` y, encima, variables de entorno.

    {
      "ruta": "mi-cerebro",          la carpeta de tu cerebro
      "ia": "ollama",                "ollama", o "ninguna" para solo guardar
      "modelo": "qwen3.5:4b-q4_K_M",
      "ia_url": "http://127.0.0.1:11434",
      "idioma": "es"                 el idioma de la voz
    }

Variables de entorno (todas opcionales): CEREBRO_RUTA, CEREBRO_IA,
CEREBRO_MODELO, CEREBRO_IA_URL, CEREBRO_IDIOMA y CEREBRO_IA_TOKEN, la clave de
un servicio propio compatible con Ollama. La clave va solo en el entorno y
nunca se escribe en el archivo.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path

ARCHIVO = "cerebro.json"
MODELO = "qwen3.5:4b-q4_K_M"


@dataclass
class Config:
    ruta: str = "mi-cerebro"
    ia: str = "ollama"
    modelo: str = ""
    ia_url: str = "http://127.0.0.1:11434"
    idioma: str = "es"

    @property
    def modelo_efectivo(self) -> str:
        return self.modelo or MODELO

    def guardar(self, carpeta: Path | None = None) -> Path:
        destino = (carpeta or Path.cwd()) / ARCHIVO
        destino.write_text(json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")
        return destino


def cargar(carpeta: Path | None = None) -> Config:
    """La configuración: valores por defecto, luego el archivo, luego el entorno."""
    config = Config()
    archivo = (carpeta or Path.cwd()) / ARCHIVO
    if archivo.is_file():
        try:
            datos = json.loads(archivo.read_text(encoding="utf-8-sig"))
        except ValueError as error:
            raise ValueError(f"{ARCHIVO} está mal escrito ({error}). Arréglalo o bórralo y corre crear de nuevo.") from error
        for campo in fields(Config):
            if campo.name in datos:
                setattr(config, campo.name, datos[campo.name])
    for campo in fields(Config):
        valor = os.environ.get(f"CEREBRO_{campo.name.upper()}")
        if valor:
            setattr(config, campo.name, valor)
    return config
