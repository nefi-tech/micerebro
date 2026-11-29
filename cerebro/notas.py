"""Cómo se escribe una nota: un archivo .md que Obsidian entiende.

Arriba van los datos de la nota entre dos líneas `---` (Obsidian las llama
propiedades) y debajo el texto, hecho con tus frases. Los enlaces a otras notas
van entre dobles corchetes: `[[otra nota]]`.

La carpeta del cerebro queda así:

    AGENTS.md                 las reglas: qué puede y qué no puede hacer la IA
    00-Entrada/               lo que entra, tal cual, sin tocar (nunca se edita)
    05-Bandeja/               lo que no encajó en ninguna carpeta
    10-Estudio/Cálculo III/Exámenes/2026-11-24 Fecha del final.md
    ...
    90-Sistema/Indice.md      el mapa, lo rehace el programa
    90-Sistema/Registro.md    qué entró y cuándo: solo se le añade al final
    90-Sistema/estructura.json   tus dominios, intereses y partes
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime

from .almacen import Almacen

ENTRADA = "00-Entrada"
BANDEJA = "05-Bandeja"
SISTEMA = "90-Sistema"
ESTRUCTURA = f"{SISTEMA}/estructura.json"
INDICE = f"{SISTEMA}/Indice.md"
REGISTRO = f"{SISTEMA}/Registro.md"
# Cuando un archivo está distinto en la laptop y en el bucket, no se pisa: el que
# llega se guarda al lado, con una de estas marcas y una huella de su contenido
# en el nombre: «nota (del bucket 3fa9c1).md». Dos versiones distintas, dos copias.
DEL_BUCKET, DE_LA_LAPTOP = "del bucket", "de la laptop"
COPIA = re.compile(rf" \(({DEL_BUCKET}|{DE_LA_LAPTOP}) [0-9a-f]{{6}}\)\.\w+$")


def es_copia(clave: str) -> bool:
    """¿Es la copia que dejó un choque entre la laptop y el bucket?"""
    return bool(COPIA.search(clave))

PROHIBIDOS = re.compile(r'[\\/:*?"<>|#^\[\]]')


def nombre_limpio(texto: str, largo: int = 70) -> str:
    """Un nombre que sirve de archivo en Windows, Mac, Linux y S3."""
    limpio = PROHIBIDOS.sub(" ", texto)
    limpio = re.sub(r"\s+", " ", limpio).strip(" .")
    return limpio[:largo].rstrip(" .") or "sin titulo"


def sin_tildes(texto: str) -> str:
    plano = unicodedata.normalize("NFD", texto)
    return "".join(letra for letra in plano if unicodedata.category(letra) != "Mn")


@dataclass
class Nota:
    titulo: str
    texto: str
    carpeta: str = BANDEJA
    fecha: datetime = field(default_factory=datetime.now)
    tipo: str = "nota"
    tags: list[str] = field(default_factory=list)
    origen: str = ""
    relacionadas: list[str] = field(default_factory=list)
    clave: str = ""

    @property
    def lugar(self) -> tuple[str, str, str]:
        """Dominio, interés y parte, sacados de la carpeta."""
        partes = self.carpeta.split("/") + ["", "", ""]
        dominio = re.sub(r"^\d+-", "", partes[0])
        return dominio, partes[1], partes[2]

    def clave_nueva(self) -> str:
        return f"{self.carpeta}/{self.fecha:%Y-%m-%d} {nombre_limpio(self.titulo)}.md"

    def markdown(self) -> str:
        dominio, interes, parte = self.lugar
        lineas = [
            "---",
            f"titulo: {json.dumps(self.titulo, ensure_ascii=False)}",
            f"fecha: {self.fecha:%Y-%m-%dT%H:%M}",
            f"tipo: {self.tipo}",
            f"dominio: {json.dumps(dominio, ensure_ascii=False)}",
        ]
        if interes:
            lineas.append(f"interes: {json.dumps(interes, ensure_ascii=False)}")
        if parte:
            lineas.append(f"parte: {json.dumps(parte, ensure_ascii=False)}")
        lineas.append("tags: [" + ", ".join(self.tags) + "]")
        if self.origen:
            lineas.append(f'origen: "[[{self.origen.removesuffix(".md")}]]"')
        lineas += ["---", "", f"# {self.titulo}", "", self.texto.strip(), ""]
        if self.relacionadas:
            lineas += ["## Relacionadas", ""]
            lineas += [f"- [[{clave.removesuffix('.md')}]]" for clave in self.relacionadas]
            lineas.append("")
        return "\n".join(lineas)


def _sin_comillas(valor: str) -> str:
    """El título como se escribió: `markdown()` lo guarda entre comillas."""
    try:
        return str(json.loads(valor)) if valor.startswith('"') else valor
    except ValueError:
        return valor.strip('"')


def leer_nota(clave: str, contenido: str) -> Nota:
    """De un .md a una Nota. Entiende las propiedades que escribe `markdown()`
    y no se rompe con notas escritas a mano en Obsidian."""
    datos: dict[str, str] = {}
    cuerpo = contenido
    if contenido.startswith("---"):
        cabecera, _, cuerpo = contenido[3:].partition("\n---")
        for linea in cabecera.splitlines():
            nombre, separador, valor = linea.partition(":")
            if separador:
                datos[nombre.strip()] = valor.strip()
    cuerpo = cuerpo.split("\n## Relacionadas")[0].strip()
    archivo = clave.rsplit("/", 1)[-1].removesuffix(".md")
    titulo = _sin_comillas(datos.get("titulo", "")) or re.sub(r"^\d{4}-\d{2}-\d{2} ", "", archivo)
    cuerpo = re.sub(r"^# .*\n+", "", cuerpo, count=1)
    try:
        fecha = datetime.fromisoformat(datos.get("fecha", ""))
    except ValueError:
        coincide = re.match(r"\d{4}-\d{2}-\d{2}", archivo)
        fecha = datetime.fromisoformat(coincide.group()) if coincide else datetime.now()
    tags = [t.strip() for t in datos.get("tags", "").strip("[]").split(",") if t.strip()]
    return Nota(
        titulo=titulo,
        texto=cuerpo,
        carpeta=clave.rsplit("/", 1)[0] if "/" in clave else "",
        fecha=fecha,
        tipo=datos.get("tipo", "nota"),
        tags=tags,
        clave=clave,
    )


def es_nota(clave: str) -> bool:
    """Una nota es un .md que no es del sistema ni de la entrada."""
    return (
        clave.endswith(".md")
        and "/" in clave
        and not clave.startswith((f"{ENTRADA}/", f"{SISTEMA}/"))
    )


def estructura(almacen: Almacen) -> dict:
    if not almacen.existe(ESTRUCTURA):
        return {"persona": {}, "dominios": []}
    return json.loads(almacen.leer(ESTRUCTURA))


def carpetas(datos: dict) -> list[str]:
    """Todas las carpetas donde puede caer una nota, en el orden en que las
    declaraste."""
    lista: list[str] = []
    for dominio in datos.get("dominios", []):
        intereses = dominio.get("intereses", [])
        if not intereses:
            lista.append(dominio["carpeta"])
        for interes in intereses:
            base = f"{dominio['carpeta']}/{nombre_limpio(interes['nombre'])}"
            partes = interes.get("partes", [])
            if not partes:
                lista.append(base)
            lista += [f"{base}/{nombre_limpio(parte)}" for parte in partes]
    return lista
