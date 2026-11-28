"""Lo que entra se guarda tal cual, y la IA lo ordena en notas.

La regla que hace confiable al cerebro: **la IA ordena, no reescribe**. Para
que eso no dependa de la buena voluntad del modelo, no le pedimos que nos
devuelva el texto de cada nota. Le damos tus frases numeradas y le pedimos
solo números: «la nota 1 va de la frase 1 a la 3 y va en la carpeta 7». El
texto de la nota lo cortamos nosotros de lo que tú dijiste. Así el modelo no
puede inventar ni «mejorar» nada aunque quiera.

Pasos de `anotar`:

1. El texto entra a `00-Entrada/` sin tocar (esa carpeta nunca se edita).
2. La IA propone las notas: título, de qué frase a qué frase, carpeta y tags.
3. Se escribe cada nota con un enlace a su entrada y a las notas parecidas.
4. Se añade una línea al registro y se rehace el índice.
"""

from __future__ import annotations

import re
from datetime import datetime

from . import ia
from .almacen import Almacen
from .buscar import parecidas, todas
from .config import Config
from .notas import (
    BANDEJA,
    DE_LA_LAPTOP,
    DEL_BUCKET,
    ENTRADA,
    INDICE,
    REGISTRO,
    Nota,
    carpetas,
    es_nota,
    estructura,
    nombre_limpio,
)

REGLAS = """Ordenas las notas personales de alguien. Recibes su texto partido en pedazos numerados y la lista numerada de sus carpetas.
Divide el texto en notas: cada nota trata UN solo asunto. Si todo el texto trata un asunto, es una sola nota. Si habla de tres cosas distintas, son tres notas.
No reescribes nada: solo dices de qué pedazo a qué pedazo va cada nota.
Responde solo JSON con esta forma (el ejemplo muestra la forma, no el contenido):
{"notas": [{"titulo": "Regar las plantas del balcón", "desde": 1, "hasta": 3, "carpeta": 7, "tags": ["una-palabra", "otra"], "tipo": "nota"}]}
- "titulo": una frase corta y concreta, escrita normal (con mayúscula inicial, espacios y tildes). Sale de las palabras de ESA nota: nunca copies el título del ejemplo.
- "carpeta" es el número de la carpeta que mejor encaja con el asunto de la nota. Entre paréntesis dice para qué es cada área. Elige por de qué trata la nota entera, no por una palabra suelta: un gasto va con el dinero aunque sea de un curso. Si la nota nombra una carpeta con sus palabras (dice que es un pendiente y hay una carpeta Pendientes), va en esa. Si ninguna encaja, 0.
- "tipo" es uno de: nota, tarea, idea, reunion, referencia.
- "tags": de 1 a 4, en minúsculas, sin espacios.
- Todos los pedazos deben quedar en alguna nota, en orden y sin repetirse."""


# Lo que uno dice al cambiar de tema cuando habla de corrido, sin puntos.
CAMBIO_DE_TEMA = re.compile(
    r"\s+(?=(?:y\s+también|también\s+quiero|y\s+ahora\s+que\s+me\s+acuerdo|ahora\s+que\s+me\s+acuerdo|"
    r"por\s+cierto|otra\s+cosa|y\s+otra\s+cosa|además|aparte\s+de\s+eso|ah,?\s+y)\b)",
    re.IGNORECASE,
)


def pedazos(texto: str) -> tuple[list[str], str]:
    """El texto partido en pedazos, sin perder ni una letra, y con qué se
    vuelven a unir.

    Si lo escribiste en párrafos (separados por una línea en blanco), cada
    párrafo es un pedazo: tú ya separaste los asuntos, y la IA puede juntar
    párrafos pero no partir uno.

    Si viene todo seguido (una nota de voz, una línea suelta), se parte por
    frases, y también donde uno suele cambiar de tema al hablar («y también»,
    «ahora que me acuerdo», «por cierto»). Así una frase larga sin puntos que
    habla de tres cosas puede salir en tres notas."""
    parrafos = [parrafo.strip() for parrafo in re.split(r"\n\s*\n", texto.strip()) if parrafo.strip()]
    if len(parrafos) > 1:
        return parrafos, "\n\n"
    lista: list[str] = []
    for frase in re.split(r"(?<=[.!?…])\s+(?=[A-ZÁÉÍÓÚÑ¿¡\d\"«(-])", texto.strip()):
        for trozo in CAMBIO_DE_TEMA.split(frase):
            trozo = trozo.strip()
            if not trozo:
                continue
            if lista and len(lista[-1].split()) <= 2:  # un «y» o un «Ah,» sueltos no son un pedazo
                lista[-1] += " " + trozo
            else:
                lista.append(trozo)
    return lista, " "


def _entero(valor: object, defecto: int) -> int:
    try:
        return int(valor)  # type: ignore[call-overload]
    except (TypeError, ValueError):
        return defecto


def _tags(valor: object) -> list[str]:
    if not isinstance(valor, list):
        return []
    limpios = [re.sub(r"[^\w-]", "", str(tag).lower().replace(" ", "-")) for tag in valor]
    return [tag for tag in limpios if tag][:4]


def _cortes(propuestas: list[dict], total: int) -> list[dict]:
    """Corrige lo que proponga el modelo para que las notas cubran todas las
    frases, en orden y sin pisarse."""
    validas = [p for p in propuestas if isinstance(p, dict)]
    validas.sort(key=lambda p: _entero(p.get("desde"), 1))
    cortes: list[dict] = []
    siguiente = 1
    for propuesta in validas:
        if siguiente > total:
            break
        hasta = min(max(_entero(propuesta.get("hasta"), siguiente), siguiente), total)
        cortes.append({**propuesta, "desde": siguiente, "hasta": hasta})
        siguiente = hasta + 1
    if not cortes:
        return [{"desde": 1, "hasta": total}]
    cortes[-1]["hasta"] = total
    return cortes


def proponer(config: Config, texto: str, lugares: list[str], para: dict[str, str] | None = None) -> list[Nota]:
    """Las notas que salen de un texto. Si el modelo falla, el texto entero es
    una nota en la bandeja: nunca se pierde nada.

    `para` dice para qué es cada dominio («10-Finanzas»: «gastos, pagos...»):
    el modelo elige mejor la carpeta si sabe eso además del nombre."""
    partes, union = pedazos(texto)
    if not partes:
        return []
    para = para or {}

    def descrita(lugar: str) -> str:
        ayuda = para.get(lugar.split("/")[0], "")
        return lugar.replace("/", " > ") + (f"  ({ayuda})" if ayuda else "")

    numeradas = "\n".join(f"[{i}] {frase}" for i, frase in enumerate(partes, 1))
    lista = "\n".join(f"{i}. {descrita(lugar)}" for i, lugar in enumerate(lugares, 1))
    mensaje = f"CARPETAS:\n{lista or '(ninguna)'}\n\nTEXTO:\n{numeradas}"
    try:
        respuesta = ia.extraer_json(ia.preguntar(config, REGLAS, mensaje, json=True))
        propuestas = respuesta.get("notas", []) if isinstance(respuesta, dict) else respuesta
    except ia.ErrorDeIA as error:
        print(f"  (la IA no pudo ordenar: {error}. Va entero a la bandeja.)")
        propuestas = []
    notas = []
    for corte in _cortes(propuestas if isinstance(propuestas, list) else [], len(partes)):
        cuerpo = union.join(partes[corte["desde"] - 1 : corte["hasta"]])
        numero = _entero(corte.get("carpeta"), 0)
        titulo = " ".join(str(corte.get("titulo") or "").split()) or partes[corte["desde"] - 1][:70].rstrip(" .")
        tipo = str(corte.get("tipo") or "nota").lower()
        notas.append(
            Nota(
                titulo=titulo[:90],
                texto=cuerpo,
                carpeta=lugares[numero - 1] if 1 <= numero <= len(lugares) else BANDEJA,
                tipo=tipo if tipo in {"nota", "tarea", "idea", "reunion", "referencia"} else "nota",
                tags=_tags(corte.get("tags")),
            )
        )
    return notas


def anotar(config: Config, almacen: Almacen, texto: str, *, medio: str = "texto") -> list[Nota]:
    """Guarda una entrada y la convierte en notas. Devuelve las notas escritas.

    Con la IA apagada (`"ia": "ninguna"`) solo guarda la entrada: queda
    pendiente y se ordena después con `ordenar_pendientes`, desde donde sí haya
    un modelo (tu laptop, por ejemplo)."""
    if not texto.strip():
        return []
    ahora = datetime.now()
    origen = guardar_entrada(almacen, texto, medio, ahora)
    if config.ia == "ninguna":
        return []
    return ordenar_entrada(config, almacen, origen, texto.strip(), ahora, medio)


def guardar_entrada(almacen: Almacen, texto: str, medio: str, ahora: datetime) -> str:
    """Lo que entra a `00-Entrada/`, sin quitarle ni un espacio. Devuelve su clave.

    Una captura nunca pisa a otra: si ya hay una entrada con ese nombre (dos
    capturas en el mismo segundo que empiezan igual), a esta se le pone un número."""
    base = f"{ENTRADA}/{ahora:%Y-%m-%d %H%M%S} {nombre_limpio(texto, 40)}"
    origen, numero = f"{base}.md", 2
    while almacen.existe(origen):
        origen, numero = f"{base} ({numero}).md", numero + 1
    final = "" if texto.endswith("\n") else "\n"
    almacen.escribir(origen, f"---\nfecha: {ahora:%Y-%m-%dT%H:%M:%S}\nmedio: {medio}\n---\n\n{texto}{final}")
    return origen


def pendientes(almacen: Almacen) -> list[str]:
    """Las entradas que todavía no se ordenaron: las que el registro no nombra."""
    registro = almacen.leer(REGISTRO) if almacen.existe(REGISTRO) else ""
    entradas = [
        c
        for c in almacen.listar(f"{ENTRADA}/")
        if c.endswith(".md") and c.count("/") == 1 and not c.endswith((f"{DEL_BUCKET}.md", f"{DE_LA_LAPTOP}.md"))
    ]
    return [clave for clave in entradas if f"[[{clave.removesuffix('.md')}]]" not in registro]


def ordenar_pendientes(config: Config, almacen: Almacen) -> list[tuple[str, list[Nota]]]:
    """Ordena cada entrada pendiente, con la fecha en que entró."""
    hechas = []
    for clave in pendientes(almacen):
        cabecera, _, texto = almacen.leer(clave).removeprefix("---").partition("\n---")
        datos = dict(linea.split(": ", 1) for linea in cabecera.strip().splitlines() if ": " in linea)
        try:
            fecha = datetime.fromisoformat(datos.get("fecha", ""))
        except ValueError:
            fecha = datetime.now()
        notas = ordenar_entrada(config, almacen, clave, texto.strip(), fecha, datos.get("medio", "texto"))
        hechas.append((clave, notas))
    return hechas


def ordenar_entrada(
    config: Config, almacen: Almacen, origen: str, texto: str, ahora: datetime, medio: str
) -> list[Nota]:
    """La IA parte una entrada en notas y se escriben en sus carpetas."""
    existentes = todas(almacen)
    datos = estructura(almacen)
    para = {dominio["carpeta"]: dominio.get("para", "") for dominio in datos.get("dominios", [])}
    notas = proponer(config, texto, carpetas(datos), para)
    usadas = {nota.clave for nota in existentes}
    for nota in notas:
        nota.fecha = ahora
        nota.origen = origen
        nota.relacionadas = [parecida.clave for parecida in parecidas(existentes, nota)]
        clave = nota.clave_nueva()
        numero = 2
        while clave in usadas:
            clave = nota.clave_nueva().removesuffix(".md") + f" ({numero}).md"
            numero += 1
        usadas.add(clave)
        nota.clave = clave
        almacen.escribir(clave, nota.markdown())

    linea = f"- {ahora:%Y-%m-%d %H:%M} | {medio} | [[{origen.removesuffix('.md')}]] | " + ", ".join(
        f"[[{nota.clave.removesuffix('.md')}]]" for nota in notas
    )
    registro = almacen.leer(REGISTRO) if almacen.existe(REGISTRO) else "# Registro\n\n"
    almacen.escribir(REGISTRO, registro.rstrip("\n") + "\n" + linea + "\n")
    rehacer_indice(almacen)
    return notas


def rehacer_indice(almacen: Almacen) -> str:
    """El mapa del cerebro: cada carpeta con sus notas, la más reciente arriba.
    Se rehace entero cada vez; es una vista, no un dato."""
    por_carpeta: dict[str, list[str]] = {}
    for clave in almacen.listar():
        if es_nota(clave):
            por_carpeta.setdefault(clave.rsplit("/", 1)[0], []).append(clave)
    total = sum(len(claves) for claves in por_carpeta.values())
    lineas = ["# Índice", "", f"{total} notas en {len(por_carpeta)} carpetas.", ""]
    for carpeta in sorted(por_carpeta):
        lineas += [f"## {carpeta.replace('/', ' > ')} ({len(por_carpeta[carpeta])})", ""]
        for clave in sorted(por_carpeta[carpeta], reverse=True):
            nombre = clave.rsplit("/", 1)[-1].removesuffix(".md")
            lineas.append(f"- [[{clave.removesuffix('.md')}|{nombre}]]")
        lineas.append("")
    texto = "\n".join(lineas)
    almacen.escribir(INDICE, texto)
    return texto
