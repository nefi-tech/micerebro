"""Dónde viven las notas: una carpeta de tu laptop.

El resto del programa solo usa estas funciones, nunca abre archivos por su
cuenta. Si mañana las notas viven en otro lado, se cambia este archivo y nada más.

    leer(clave) -> texto          escribir(clave, texto)
    listar(prefijo) -> claves     existe(clave) -> sí o no
    crear(clave, texto) -> sí o no    escribe solo si ese archivo no existía
    anadir(clave, texto)              agrega al final, sin perder lo que otro agregó

`crear` y `anadir` existen porque pueden llegar dos capturas a la vez (dos
toques al botón, la laptop y el celular por la página). Preguntar «¿existe?» y después
escribir deja un hueco entre las dos cosas; estas dos lo hacen en un solo paso.

Una «clave» es la ruta de un archivo dentro del cerebro, con barras normales:
`10-Estudio/Cálculo III/Exámenes/2026-11-24 Fecha del final.md`.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Protocol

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


def crear_con_numero(almacen: Almacen, base: str, extension: str, texto: str) -> str:
    """Crea `base + extension`. Si ese nombre ya está tomado prueba con
    «base (2)», «base (3)»... Devuelve la clave que quedó. Es la única manera
    en que el kit escribe algo nuevo: así nada nuevo pisa a nada viejo."""
    clave, numero = f"{base}{extension}", 2
    while not almacen.crear(clave, texto):
        clave, numero = f"{base} ({numero}){extension}", numero + 1
    return clave


def abrir(config: Config) -> Almacen:
    return Carpeta(config.ruta)
