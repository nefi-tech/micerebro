"""Arma el cerebro de Luis en una carpeta, sin usar ninguna IA.

Usa las mismas piezas del kit (`cerebro`), así que la carpeta que sale es
idéntica a la que dejaría el programa: entrada, notas, enlaces, registro e
índice. Sirve para ver un cerebro lleno sin tener que llenarlo.

    uv run python luis/generar.py                 crea luis/cerebro-de-luis
    uv run python luis/generar.py otra/carpeta
"""

from __future__ import annotations

import hashlib
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from cerebro.almacen import Carpeta  # noqa: E402
from cerebro.buscar import parecidas  # noqa: E402
from cerebro.crear import crear  # noqa: E402
from cerebro.notas import ENTRADA, REGISTRO, Nota, nombre_limpio  # noqa: E402
from cerebro.ordenar import rehacer_indice  # noqa: E402

from datos import DATOS, PERSONA  # noqa: E402


def respuestas() -> dict:
    return {
        "persona": PERSONA,
        "dominios": [
            {
                "nombre": dominio,
                "intereses": [{"nombre": interes, "partes": list(partes)} for interes, partes in intereses.items()],
            }
            for dominio, intereses in DATOS.items()
        ],
    }


def momento(fecha: str, titulo: str) -> datetime:
    """Una hora del día que parece real y siempre sale igual para la misma nota."""
    semilla = int(hashlib.sha256(titulo.encode()).hexdigest(), 16)
    return datetime.fromisoformat(fecha).replace(hour=7 + semilla % 15, minute=semilla // 15 % 60, second=semilla % 60)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    destino = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "cerebro-de-luis")
    if destino.exists():
        shutil.rmtree(destino)
    almacen = Carpeta(str(destino))
    estructura = crear(almacen, respuestas())
    carpeta_de = {dominio["nombre"]: dominio["carpeta"] for dominio in estructura["dominios"]}

    notas: list[Nota] = []
    for dominio, intereses in DATOS.items():
        for interes, partes in intereses.items():
            for parte, filas in partes.items():
                for fila in filas:
                    fecha, titulo, texto, tags = fila[:4]
                    nota = Nota(
                        titulo=titulo,
                        texto=texto,
                        carpeta=f"{carpeta_de[dominio]}/{nombre_limpio(interes)}/{nombre_limpio(parte)}",
                        fecha=momento(fecha, titulo),
                        tipo=fila[4] if len(fila) > 4 else "nota",
                        tags=tags.split(),
                    )
                    nota.origen = f"{ENTRADA}/{nota.fecha:%Y-%m-%d %H%M%S} {nombre_limpio(texto, 40)}.md"
                    nota.clave = nota.clave_nueva()
                    notas.append(nota)

    notas.sort(key=lambda nota: nota.fecha)
    registro = ["# Registro", "", "Qué entró y en qué notas quedó. Solo se añade al final.", ""]
    for posicion, nota in enumerate(notas):
        medio = "voz" if posicion % 3 else "texto"
        almacen.escribir(nota.origen, f"---\nfecha: {nota.fecha:%Y-%m-%dT%H:%M:%S}\nmedio: {medio}\n---\n\n{nota.texto}\n")
        anteriores = notas[:posicion]  # una nota solo puede enlazar a lo que ya existía
        nota.relacionadas = [n.clave for n in parecidas(anteriores, nota)]
        almacen.escribir(nota.clave, nota.markdown())
        registro.append(
            f"- {nota.fecha:%Y-%m-%d %H:%M} | {medio} | [[{nota.origen.removesuffix('.md')}]] | [[{nota.clave.removesuffix('.md')}]]"
        )
    almacen.escribir(REGISTRO, "\n".join(registro) + "\n")
    rehacer_indice(almacen)
    enlaces = sum(len(nota.relacionadas) for nota in notas)
    print(f"{len(notas)} notas, {enlaces} enlaces, {len(estructura['dominios'])} dominios en {destino}")


if __name__ == "__main__":
    main()
