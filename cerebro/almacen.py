"""Dónde viven las notas: una carpeta de tu laptop, un bucket de S3 o los dos.

Las tres clases tienen las mismas funciones. El resto del programa no sabe cuál
está usando: por eso pasar a la nube es una línea de configuración.

    leer(clave) -> texto          escribir(clave, texto)
    listar(prefijo) -> claves     existe(clave) -> sí o no
    crear(clave, texto) -> sí o no    escribe solo si ese archivo no existía
    anadir(clave, texto)              agrega al final, sin perder lo que otro agregó

`crear` y `anadir` existen porque pueden llegar dos capturas a la vez (dos
toques al botón, la laptop y el celular). Preguntar «¿existe?» y después
escribir deja un hueco entre las dos cosas; estas dos lo hacen en un solo paso.

Una «clave» es la ruta de un archivo dentro del cerebro, con barras normales:
`10-Estudio/Cálculo III/Exámenes/2026-11-24 Fecha del final.md`.

En modo local solo se usa `Carpeta`. `S3` guarda las notas en la nube y
`Espejo` (el modo híbrido) escribe en la carpeta y en el bucket a la vez. Los
dos necesitan la librería boto3 (`uv sync --all-extras`).
"""

from __future__ import annotations

import sys
import threading
from pathlib import Path
from typing import Any, Protocol

from .config import Config


class Almacen(Protocol):
    def leer(self, clave: str) -> str: ...
    def escribir(self, clave: str, texto: str) -> None: ...
    def crear(self, clave: str, texto: str) -> bool: ...
    def anadir(self, clave: str, texto: str) -> None: ...
    def escribir_bytes(self, clave: str, datos: bytes, tipo: str = "") -> None: ...
    def listar(self, prefijo: str = "") -> list[str]: ...
    def existe(self, clave: str) -> bool: ...
    def describe(self) -> str: ...


CANDADO = threading.Lock()  # la página atiende varios pedidos a la vez


class Carpeta:
    """Una carpeta normal. La puedes abrir con Obsidian, con el Bloc de notas o
    con lo que quieras: son archivos de texto."""

    def __init__(self, ruta: str) -> None:
        self.raiz = Path(ruta).expanduser().resolve()

    def _ruta(self, clave: str) -> Path:
        # Una clave es una ruta hacia adentro: sin «..», sin unidad y sin empezar en la raíz del disco.
        partes = Path(clave).parts
        if not partes or ".." in partes or Path(clave).is_absolute() or ":" in partes[0] or clave.startswith(("/", "\\")):
            raise ValueError(f"La clave sale de la carpeta del cerebro: {clave}")
        return self.raiz / clave

    def leer(self, clave: str) -> str:
        return self._ruta(clave).read_text(encoding="utf-8")

    def escribir(self, clave: str, texto: str) -> None:
        destino = self._ruta(clave)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(texto, encoding="utf-8", newline="\n")

    def crear(self, clave: str, texto: str) -> bool:
        destino = self._ruta(clave)
        destino.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(destino, "x", encoding="utf-8", newline="\n") as archivo:  # "x": falla si ya existe
                archivo.write(texto)
        except FileExistsError:
            return False
        return True

    def anadir(self, clave: str, texto: str) -> None:
        destino = self._ruta(clave)
        destino.parent.mkdir(parents=True, exist_ok=True)
        with CANDADO, open(destino, "a", encoding="utf-8", newline="\n") as archivo:
            archivo.write(texto)

    def borrar(self, clave: str) -> None:
        """Solo lo usa el espejo, para deshacer un archivo que él mismo acaba de crear."""
        self._ruta(clave).unlink(missing_ok=True)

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


def cliente_aws(config: Config, servicio: str) -> Any:
    """Un cliente de AWS (S3, Bedrock, Transcribe) con tus credenciales.

    Las credenciales no van en el proyecto: son las que guardó `aws configure`
    en tu carpeta de usuario. Si tienes varias, `perfil` dice cuál usar; vacío
    es la de por defecto. Dentro de una función Lambda no hay perfil: se usa
    el rol de la función.
    """
    try:
        import boto3
        from botocore.exceptions import ProfileNotFound
    except ImportError as error:
        raise ValueError("Para usar AWS falta una librería. Corre: uv sync --all-extras") from error
    try:
        sesion = boto3.Session(profile_name=config.perfil or None, region_name=config.region)
    except ProfileNotFound as error:
        raise ValueError(
            f"No encuentro el perfil de AWS «{config.perfil}». Míralos con: aws configure list-profiles"
        ) from error
    return sesion.client(servicio)


class S3:
    """Un bucket de Amazon S3: disponible a toda hora y desde cualquier equipo."""

    def __init__(self, config: Config) -> None:
        if not config.bucket:
            raise ValueError("Falta el nombre del bucket (CEREBRO_BUCKET o `bucket` en cerebro.json).")
        self.bucket = config.bucket
        self.cliente = cliente_aws(config, "s3")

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

    def _poner(self, clave: str, texto: str, **condicion: str) -> bool:
        """Escribe con una condición de S3 (`IfNoneMatch="*"`: solo si no existe;
        `IfMatch=etiqueta`: solo si nadie lo cambió). Dice si se escribió."""
        try:
            self.cliente.put_object(
                Bucket=self.bucket,
                Key=clave,
                Body=texto.encode("utf-8"),
                ContentType="text/markdown; charset=utf-8",
                **condicion,
            )
        except Exception as error:
            codigo = getattr(error, "response", {}).get("Error", {}).get("Code", "")
            if codigo in ("PreconditionFailed", "ConditionalRequestConflict", "412", "409"):
                return False
            raise
        return True

    def crear(self, clave: str, texto: str) -> bool:
        return self._poner(clave, texto, IfNoneMatch="*")

    def anadir(self, clave: str, texto: str) -> None:
        for _ in range(10):  # si otro escribió entre que leí y escribí, vuelvo a leer
            try:
                objeto = self.cliente.get_object(Bucket=self.bucket, Key=clave)
            except Exception as error:
                if getattr(error, "response", {}).get("Error", {}).get("Code", "") != "NoSuchKey":
                    raise
                if self._poner(clave, texto, IfNoneMatch="*"):
                    return
                continue
            actual = objeto["Body"].read().decode("utf-8")
            if self._poner(clave, actual + texto, IfMatch=objeto["ETag"]):
                return
        raise ValueError(f"No pude añadir a {clave}: demasiadas escrituras a la vez. Vuelve a intentar.")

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


class Espejo:
    """El modo híbrido: todo se escribe en tu carpeta y también en tu bucket.

    Se lee siempre de la carpeta, que es rápida y es la que abre Obsidian. Si
    el bucket no responde (sin internet, credenciales vencidas), la nota queda
    igual en la carpeta y se avisa una vez: después se empareja con `subir`.
    """

    def __init__(self, config: Config) -> None:
        self.carpeta = Carpeta(config.ruta)
        self.nube = S3(config)
        self.raiz = self.carpeta.raiz
        self.avisado = False

    def _al_bucket(self, accion):
        """Hace algo en el bucket. Si no se puede, avisa una vez y sigue: lo de
        la carpeta ya está a salvo. Devuelve lo que devuelva la acción, o None."""
        try:
            return accion()
        except Exception as error:
            if not self.avisado:
                print(
                    f"Aviso: no pude copiar al bucket ({type(error).__name__}). Quedó en tu carpeta. "
                    "Cuando se arregle, corre: uv run cerebro subir",
                    file=sys.stderr,
                )
                self.avisado = True
            return None

    def leer(self, clave: str) -> str:
        return self.carpeta.leer(clave)

    def escribir(self, clave: str, texto: str) -> None:
        self.carpeta.escribir(clave, texto)
        self._al_bucket(lambda: self.nube.escribir(clave, texto))

    def crear(self, clave: str, texto: str) -> bool:
        """Crea en los dos lados o en ninguno. Si ese nombre ya era de otra
        cosa en el bucket (una captura que entró por el celular), no la pisa:
        deshace lo de la carpeta y dice que no, para que se pruebe otro nombre."""
        if not self.carpeta.crear(clave, texto):
            return False
        libre = self._al_bucket(lambda: self.nube.crear(clave, texto) or self.nube.leer(clave) == texto)
        if libre is False:
            self.carpeta.borrar(clave)
            return False
        return True  # se creó en los dos, o no hay internet y quedó en la carpeta

    def anadir(self, clave: str, texto: str) -> None:
        self.carpeta.anadir(clave, texto)
        self._al_bucket(lambda: self.nube.anadir(clave, texto))  # añade allá: no reemplaza lo que allá hubiera

    def escribir_bytes(self, clave: str, datos: bytes, tipo: str = "") -> None:
        self.carpeta.escribir_bytes(clave, datos, tipo)
        self._al_bucket(lambda: self.nube.escribir_bytes(clave, datos, tipo))

    def listar(self, prefijo: str = "") -> list[str]:
        return self.carpeta.listar(prefijo)

    def existe(self, clave: str) -> bool:
        return self.carpeta.existe(clave)

    def describe(self) -> str:
        return f"{self.carpeta.describe()} y {self.nube.describe()}"


def crear_con_numero(almacen: Almacen, base: str, extension: str, texto: str) -> str:
    """Crea `base + extension`. Si ese nombre ya está tomado prueba con
    «base (2)», «base (3)»... Devuelve la clave que quedó. Es la única manera
    en que el kit escribe algo nuevo: así nada nuevo pisa a nada viejo."""
    clave, numero = f"{base}{extension}", 2
    while not almacen.crear(clave, texto):
        clave, numero = f"{base} ({numero}){extension}", numero + 1
    return clave


def abrir(config: Config) -> Almacen:
    if config.almacen == "s3":
        return S3(config)
    if config.almacen == "hibrido":
        return Espejo(config)
    return Carpeta(config.ruta)
