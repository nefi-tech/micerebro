"""La línea de comandos: `uv run cerebro <orden>`.

    crear                      las preguntas clave y la carpeta armada
    anotar "texto"             guarda y ordena un texto (o --archivo notas.txt)
    escuchar audio.m4a         transcribe un audio y lo ordena
    preguntar "pregunta"       responde solo con tus notas
    chat                       varias preguntas seguidas
    web                        la página para anotar y preguntar desde el navegador
    ordenar                    ordena lo que se guardó sin IA
    estado                     qué está configurado y cuántas notas hay
    indice                     rehace el índice
    subir / bajar              copia el cerebro entre tu carpeta y un bucket de S3

Cada orden es una función de este archivo. Abajo, en `main`, está la lista que
une el nombre de la orden con su función.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from . import crear as creador
from .almacen import S3, Almacen, Carpeta, abrir
from .buscar import todas
from .config import ARCHIVO, Config, cargar
from .ia import ErrorDeIA
from .notas import DE_LA_LAPTOP, DEL_BUCKET, ENTRADA, ESTRUCTURA, INDICE, REGISTRO, es_copia, es_nota
from .ordenar import anotar, guardar_entrada, ordenar_entrada, ordenar_pendientes, pendientes, rehacer_indice
from .preguntar import responder
from .voz import ErrorDeVoz, transcribir


def _crear(config: Config, opciones: argparse.Namespace) -> None:
    if opciones.respuestas:
        respuestas = json.loads(_leer_texto(opciones.respuestas))
    else:
        respuestas = creador.entrevistar()
    almacen = abrir(config)
    datos = creador.crear(almacen, respuestas)
    if not Path(ARCHIVO).is_file():
        config.guardar()
    print(f"\nListo: tu cerebro está en {almacen.describe()}.\n")
    print(creador.arbol(datos["dominios"]))
    guardada = f"{config.ruta}/{ESTRUCTURA}" if config.almacen == "carpeta" else ESTRUCTURA
    print(f"\nTus respuestas quedaron guardadas en {guardada}")
    print(f"Para cambiar tus carpetas, edita ese archivo y corre: uv run cerebro crear --respuestas {guardada}")
    print('\nPrueba:  uv run cerebro anotar "lo primero que se te venga a la cabeza"')
    print("Y ábrelo con Obsidian: «Abrir carpeta como bóveda».")


def _leer_texto(ruta: str) -> str:
    """Un archivo de texto. El Bloc de notas de Windows a veces lo guarda con
    una marca invisible al inicio (BOM) o en una codificación vieja."""
    try:
        return Path(ruta).read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError(f"No pude leer {ruta}: guárdalo como UTF-8 (en el Bloc de notas: Guardar como, Codificación UTF-8).") from error


def _exige_cerebro(config: Config) -> None:
    """Sin estructura no hay dónde ordenar: mejor avisar que guardar a ciegas."""
    if not abrir(config).existe(ESTRUCTURA):
        raise ValueError("Todavía no hay un cerebro aquí. Primero: uv run cerebro crear")


def _mostrar(notas: list, segundos: float) -> None:
    if not notas:
        print("Guardado en la entrada, sin ordenar (la IA está apagada). Para ordenar: uv run cerebro ordenar")
        return
    print(f"\n{len(notas)} nota(s) en {segundos:.1f} s:")
    for nota in notas:
        print(f"  {nota.clave}")
        if nota.tags:
            print(f"      tags: {', '.join(nota.tags)}")


def _anotar(config: Config, opciones: argparse.Namespace) -> None:
    if opciones.archivo:
        texto = _leer_texto(opciones.archivo)
    else:
        texto = " ".join(opciones.texto)
    if not texto.strip():
        raise ValueError('No hay nada que anotar. Ejemplo: uv run cerebro anotar "le presté 100 soles a Marco"')
    almacen = abrir(config)
    if opciones.sin_ia:  # solo guardar: queda entero en la entrada y se ordena después con `ordenar`
        anotar(dataclasses.replace(config, ia="ninguna"), almacen, texto)
        _mostrar([], 0)
        return
    tandas = _tandas(texto)
    if len(tandas) == 1:
        inicio = time.perf_counter()
        _mostrar(anotar(config, almacen, texto), time.perf_counter() - inicio)
        return
    # Un texto largo se guarda primero, todo: la copia exacta en `archivos/` y
    # una entrada por tanda. Después se ordena tanda por tanda. Si la IA se cae
    # a la mitad, las tandas que faltan siguen ahí, pendientes, para `ordenar`.
    print(f"Es un texto largo: lo ordeno en {len(tandas)} tandas de hasta {POR_TANDA} párrafos.")
    ahora = datetime.now()
    nombre = Path(opciones.archivo).name if opciones.archivo else "texto"
    almacen.crear(f"{ENTRADA}/archivos/{ahora:%Y-%m-%d %H%M%S} {nombre}.md", texto)
    entradas = [guardar_entrada(almacen, tanda, "texto", ahora) for tanda in tandas]
    for numero, (entrada, tanda) in enumerate(zip(entradas, tandas), 1):
        inicio = time.perf_counter()
        try:
            notas = ordenar_entrada(config, almacen, entrada, tanda, ahora, "texto")
        except ErrorDeIA as error:
            faltan = len(tandas) - numero + 1
            raise ErrorDeIA(f"{error} Quedaron {faltan} tanda(s) guardadas sin ordenar. Cuando la IA responda: uv run cerebro ordenar") from error
        _mostrar(notas, time.perf_counter() - inicio)


POR_TANDA = 6


def _tandas(texto: str) -> list[str]:
    """Un texto largo, partido en tandas de pocos párrafos (los separa una
    línea en blanco). Un modelo chico ordena bien seis párrafos y se confunde
    con treinta: mejor varias preguntas cortas que una larga."""
    parrafos = [parrafo.strip() for parrafo in re.split(r"\n\s*\n", texto) if parrafo.strip()]
    return ["\n\n".join(parrafos[i : i + POR_TANDA]) for i in range(0, len(parrafos), POR_TANDA)] or [texto]


def _escuchar(config: Config, opciones: argparse.Namespace) -> None:
    inicio = time.perf_counter()
    texto = transcribir(config, opciones.audio)
    print(f"Transcrito en {time.perf_counter() - inicio:.1f} s:\n  {texto}")
    inicio = time.perf_counter()
    notas = anotar(config, abrir(config), texto, medio="voz")
    _mostrar(notas, time.perf_counter() - inicio)


def _preguntar(config: Config, opciones: argparse.Namespace) -> None:
    inicio = time.perf_counter()
    respuesta = responder(config, abrir(config), " ".join(opciones.pregunta))
    print(f"\n{respuesta.con_fuentes()}\n\n({time.perf_counter() - inicio:.1f} s, con {config.ia}: {config.modelo_efectivo})")


def _chat(config: Config, opciones: argparse.Namespace) -> None:
    almacen = abrir(config)
    notas = todas(almacen)
    print(f"{len(notas)} notas en {almacen.describe()}. Pregunta lo que quieras (Enter vacío para salir).")
    while True:
        try:
            pregunta = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not pregunta:
            break
        try:
            print("\n" + responder(config, almacen, pregunta, notas=notas).con_fuentes())
        except ErrorDeIA as error:
            print(f"  {error}")


def _unir_registros(aqui: str, llega: str) -> str:
    """El registro solo crece: se queda lo que había y se añade lo que falta."""
    lineas = aqui.rstrip("\n").splitlines()
    vistas = set(lineas)
    lineas += [linea for linea in llega.splitlines() if linea.strip() and linea not in vistas]
    return "\n".join(lineas) + "\n"


def copiar(origen: Almacen, destino: Almacen, marca: str) -> tuple[int, list[str]]:
    """Copia al destino lo que le falta. No borra y no pisa.

    Si un archivo está en los dos lados y dice cosas distintas, el del destino
    se queda como está y el que llega se guarda al lado, con `marca` en el
    nombre («nota (del bucket 3fa9c1).md»): tú decides con cuál te quedas. Devuelve
    cuántos copió y cuáles chocaron.
    """
    en_destino = set(destino.listar())
    textos = [c for c in origen.listar() if c.endswith((".md", ".json")) and c != INDICE]

    def uno(clave: str) -> tuple[int, str]:
        contenido = origen.leer(clave)
        if clave not in en_destino:
            destino.escribir(clave, contenido)
            return 1, ""
        actual = destino.leer(clave)
        if actual == contenido:
            return 0, ""
        if clave == REGISTRO:
            destino.escribir(clave, _unir_registros(actual, contenido))
            return 1, ""
        if es_copia(clave):
            return 0, ""
        # La huella va en el nombre: otra versión distinta deja otra copia, y la misma no se repite.
        huella = hashlib.sha256(contenido.encode("utf-8")).hexdigest()[:6]
        nombre, punto, extension = clave.rpartition(".")
        destino.crear(f"{nombre} ({marca} {huella}){punto}{extension}", contenido)
        return 0, clave

    with ThreadPoolExecutor(max_workers=16) as hilos:
        resultados = list(hilos.map(uno, textos))
    rehacer_indice(destino)  # el índice es una vista: se rehace con lo que quedó
    return sum(copiados for copiados, _ in resultados), sorted(choque for _, choque in resultados if choque)


def _avisar_choques(choques: list[str], marca: str) -> None:
    if not choques:
        return
    print(f"\n{len(choques)} archivo(s) están distintos en los dos lados. No pisé ninguno:")
    for clave in choques:
        print(f"  {clave}")
    print(f"El que llegó quedó al lado, con «{marca}» en el nombre. Compara, quédate con uno y borra el otro.")


def _subir(config: Config, opciones: argparse.Namespace) -> None:
    copiadas, choques = copiar(Carpeta(config.ruta), S3(config), DE_LA_LAPTOP)
    print(f"{copiadas} archivo(s) subidos de {config.ruta} a s3://{config.bucket}")
    _avisar_choques(choques, DE_LA_LAPTOP)


def _bajar(config: Config, opciones: argparse.Namespace) -> None:
    copiadas, choques = copiar(S3(config), Carpeta(config.ruta), DEL_BUCKET)
    print(f"{copiadas} archivo(s) bajados de s3://{config.bucket} a {config.ruta}")
    _avisar_choques(choques, DEL_BUCKET)


def _estado(config: Config, opciones: argparse.Namespace) -> None:
    almacen = abrir(config)
    notas = [clave for clave in almacen.listar() if es_nota(clave)]
    print(f"Almacén:  {almacen.describe()}")
    print(f"IA:       {config.ia} ({config.modelo_efectivo})")
    print(f"Voz:      {config.voz}")
    print(f"Notas:    {len(notas)}")
    print(f"Sin ordenar: {len(pendientes(almacen))}")


def _ordenar(config: Config, opciones: argparse.Namespace) -> None:
    almacen = abrir(config)
    cuantas = len(pendientes(almacen))
    if not cuantas:
        print("No hay entradas pendientes de ordenar.")
        return
    print(f"{cuantas} entrada(s) pendientes en {almacen.describe()}.")
    inicio = time.perf_counter()
    for clave, notas in ordenar_pendientes(config, almacen):
        print(f"De: {clave}")
        for nota in notas:
            print(f"    {nota.clave}")
    print(f"Ordenado en {time.perf_counter() - inicio:.1f} s.")


def _web(config: Config, opciones: argparse.Namespace) -> None:
    from .servidor import servir

    servir(config, opciones.puerto, not opciones.sin_abrir, opciones.celular)


def _indice(config: Config, opciones: argparse.Namespace) -> None:
    rehacer_indice(abrir(config))
    print("Índice rehecho.")


def main(argumentos: list[str] | None = None) -> int:
    for salida in (sys.stdout, sys.stderr):
        if hasattr(salida, "reconfigure"):
            salida.reconfigure(encoding="utf-8")
    analizador = argparse.ArgumentParser(prog="cerebro", description="Tu segundo cerebro en una carpeta.")
    ordenes = analizador.add_subparsers(dest="orden", required=True)

    orden = ordenes.add_parser("crear", help="las preguntas clave y la carpeta armada")
    orden.add_argument("--respuestas", help="un JSON con las respuestas, para no escribirlas")
    orden.set_defaults(funcion=_crear)

    orden = ordenes.add_parser("anotar", help="guarda y ordena un texto")
    orden.add_argument("texto", nargs="*")
    orden.add_argument("--archivo", help="un archivo de texto en vez de escribirlo")
    orden.add_argument("--sin-ia", action="store_true", help="solo guardar; se ordena después con ordenar")
    orden.set_defaults(funcion=_anotar)

    orden = ordenes.add_parser("escuchar", help="transcribe un audio y lo ordena")
    orden.add_argument("audio")
    orden.set_defaults(funcion=_escuchar)

    orden = ordenes.add_parser("preguntar", help="responde solo con tus notas")
    orden.add_argument("pregunta", nargs="+")
    orden.set_defaults(funcion=_preguntar)

    ordenes.add_parser("chat", help="varias preguntas seguidas").set_defaults(funcion=_chat)
    orden = ordenes.add_parser("web", help="la página para anotar y preguntar desde el navegador")
    orden.add_argument("--puerto", type=int, default=8765)
    orden.add_argument("--sin-abrir", action="store_true", help="no abrir el navegador")
    orden.add_argument("--celular", action="store_true", help="abrirla también al celular, con HTTPS y clave")
    orden.set_defaults(funcion=_web)

    ordenes.add_parser("ordenar", help="ordena lo que entró con la IA apagada").set_defaults(funcion=_ordenar)
    ordenes.add_parser("subir", help="copia tu carpeta a tu bucket").set_defaults(funcion=_subir)
    ordenes.add_parser("bajar", help="copia tu bucket a tu carpeta").set_defaults(funcion=_bajar)
    ordenes.add_parser("estado", help="qué está configurado").set_defaults(funcion=_estado)
    ordenes.add_parser("indice", help="rehace el índice").set_defaults(funcion=_indice)

    opciones = analizador.parse_args(argumentos)
    try:
        config = cargar()
        if opciones.orden not in ("crear", "bajar"):
            _exige_cerebro(config)
        opciones.funcion(config, opciones)
    except (ErrorDeIA, ErrorDeVoz, ValueError, FileNotFoundError) as error:
        print(f"\nNo se pudo: {error}", file=sys.stderr)
        return 1
    return 0
