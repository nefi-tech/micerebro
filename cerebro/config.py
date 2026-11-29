"""La configuración: un archivo `cerebro.json` y, encima, variables de entorno.

Lo que no es secreto va en el archivo (qué almacén, qué modelo). Lo secreto
(claves) va solo en variables de entorno y nunca se escribe en el archivo.

    {
      "almacen": "carpeta",          "carpeta", "s3" o "hibrido" (carpeta y bucket a la vez)
      "ruta": "mi-cerebro",          la carpeta, si el almacén es una carpeta
      "bucket": "",                  el bucket, si el almacén es S3
      "region": "us-east-1",
      "perfil": "",                  tu perfil de AWS; vacío usa el de por defecto
      "ia": "ollama",                "ollama", "bedrock", "claude" o "ninguna" (solo guardar)
      "modelo": "qwen3.5:4b-q4_K_M",
      "ia_url": "http://127.0.0.1:11434",
      "voz": "whisper",              "whisper" o "transcribe"
      "idioma": "es"
    }

Variables de entorno (todas opcionales): CEREBRO_ALMACEN, CEREBRO_RUTA,
CEREBRO_BUCKET, CEREBRO_REGION, CEREBRO_PERFIL, CEREBRO_IA, CEREBRO_MODELO, CEREBRO_IA_URL,
CEREBRO_VOZ, CEREBRO_IDIOMA, y los secretos CEREBRO_IA_TOKEN (un servicio
propio compatible con Ollama) y ANTHROPIC_API_KEY (la API de Claude).
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, fields
from pathlib import Path

ARCHIVO = "cerebro.json"

MODELOS = {
    "ollama": "qwen3.5:4b-q4_K_M",
    "bedrock": "us.amazon.nova-2-lite-v1:0",
    "claude": "claude-haiku-5-5",  # ordenar notas no pide el modelo más caro
}


@dataclass
class Config:
    almacen: str = "carpeta"
    ruta: str = "mi-cerebro"
    bucket: str = ""
    region: str = "us-east-1"
    perfil: str = ""
    ia: str = "ollama"
    modelo: str = ""
    ia_url: str = "http://127.0.0.1:11434"
    voz: str = "whisper"
    idioma: str = "es"

    @property
    def modelo_efectivo(self) -> str:
        return self.modelo or MODELOS.get(self.ia, "")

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
