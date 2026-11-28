"""Dónde viven las notas: una carpeta de tu laptop o un bucket de S3.

Las dos clases tienen las mismas funciones. El resto del programa no sabe cuál
está usando: por eso pasar a la nube es una línea de configuración.

    leer(clave) -> texto          escribir(clave, texto)
    listar(prefijo) -> claves     existe(clave) -> sí o no

Una «clave» es la ruta de un archivo dentro del cerebro, con barras normales:
`10-Estudio/Cálculo III/Exámenes/2026-11-24 Fecha del final.md`.

En modo local solo se usa `Carpeta`. `S3` es para guardar las notas en la nube
y necesita la librería boto3 (`uv sync --extra nube`).
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from .config import Config


class Almacen(Protocol):
    def leer(self, clave: str) -> str: ...
    def escribir(self, clave: str, texto: str) -> None: ...
    def escribir_bytes(self, clave: str, datos: bytes, tipo: str = "") -> None: ...
    def listar(self, prefijo: str = "") -> list[str]: ...
    def existe(self, clave: str) -> bool: ...
    def describe(self) -> str: ...


class Carpeta:
    """Una carpeta normal. La puedes abrir con Obsidian, con el Bloc de notas o
    con lo que quieras: son archivos de texto."""

    def __init__(self, ruta: str) -> None:
        self.raiz = Path(ruta).expanduser().resolve()

    def _ruta(self, clave: str) -> Path:
        destino = (self.raiz / clave).resolve()
        if self.raiz not in destino.parents and destino != self.raiz:
            raise ValueError(f"La clave sale de la carpeta del cerebro: {clave}")
        return destino

    def leer(self, clave: str) -> str:
        return self._ruta(clave).read_text(encoding="utf-8")

    def escribir(self, clave: str, texto: str) -> None:
        destino = self._ruta(clave)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8", newline="\n")

    def escribir_bytes(self, clave: str, datos: bytes, tipo: str = "") -> None:
        destino = self._ruta(clave)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(datos)

    def listar(self, prefijo: str = "") -> list[str]:
        if not self.raiz.is_dir():
            return []
        claves = (p.relative_to(self.raiz).as_posix() for p in self.raiz.rglob("*") if p.is_file())
        return sorted(c for c in claves if c.startswith(prefijo) and "/." not in f"/{c}")

    def existe(self, clave: str) -> bool:
        return self._ruta(clave).is_file()

    def describe(self) -> str:
        return f"la carpeta {self.raiz}"


class S3:
    """Un bucket de Amazon S3: disponible a toda hora y desde cualquier equipo.

    Las credenciales no van aquí: son las de tu perfil de AWS (`aws configure`)
    o, dentro de una función Lambda, las de su rol.
    """

    def __init__(self, bucket: str, region: str) -> None:
        try:
            import boto3
        except ImportError as error:
            raise ValueError("Para usar S3 falta una librería. Corre: uv sync --extra nube") from error

        if not bucket:
            raise ValueError("Falta el nombre del bucket (CEREBRO_BUCKET o `bucket` en cerebro.json).")
        self.bucket = bucket
        self.cliente = boto3.client("s3", region_name=region)

    def leer(self, clave: str) -> str:
        objeto = self.cliente.get_object(Bucket=self.bucket, Key=clave)
        return objeto["Body"].read().decode("utf-8")

    def escribir(self, clave: str, texto: str) -> None:
        self.cliente.put_object(
            Bucket=self.bucket,
            Key=clave,
            Body=texto.encode("utf-8"),
            ContentType="text/markdown; charset=utf-8",
        )

    def escribir_bytes(self, clave: str, datos: bytes, tipo: str = "") -> None:
        self.cliente.put_object(
            Bucket=self.bucket, Key=clave, Body=datos, ContentType=tipo or "application/octet-stream"
        )

    def listar(self, prefijo: str = "") -> list[str]:
        claves: list[str] = []
        paginas = self.cliente.get_paginator("list_objects_v2")
        for pagina in paginas.paginate(Bucket=self.bucket, Prefix=prefijo):
            claves += [item["Key"] for item in pagina.get("Contents", [])]
        return sorted(claves)

    def existe(self, clave: str) -> bool:
        respuesta = self.cliente.list_objects_v2(Bucket=self.bucket, Prefix=clave, MaxKeys=1)
        return any(item["Key"] == clave for item in respuesta.get("Contents", []))

    def describe(self) -> str:
        return f"el bucket s3://{self.bucket}"


def abrir(config: Config) -> Almacen:
    if config.almacen == "s3":
        return S3(config.bucket, config.region)
    return Carpeta(config.ruta)
