"""Encontrar las notas que hablan de algo, sin IA y sin base de datos.

Es la búsqueda de toda la vida: se cuentan las palabras de la pregunta que
aparecen en cada nota, y pesan más las palabras raras (las que salen en pocas
notas) y las que están en el título. Para unos cientos de notas alcanza y
sobra, y no cuesta nada. Cuando tengas miles, aquí es donde entrarían los
«embeddings» (buscar por parecido de significado).
"""

from __future__ import annotations

import math
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from .almacen import Almacen
from .notas import Nota, es_nota, leer_nota, sin_tildes

VACIAS = set(
    "a al algo como con cual cuando de del donde el ella ellos en entre era es esa ese eso esta "
    "este esto fue ha hay la las le lo los mas me mi mis muy no nos o para pero por que quien se "
    "si sin sobre su sus te tengo tiene tu un una uno unos y ya yo cuales cuanto cuantos dije "
    "dijo hice hizo tenia sobre acerca fueron son ser estar".split()
)


def palabras(texto: str) -> list[str]:
    """Las palabras que importan, sin tildes y recortadas a su raíz (para que
    «examen» encuentre «exámenes»)."""
    crudas = re.findall(r"[a-z0-9]+", sin_tildes(texto.lower()))
    return [p[:6] for p in crudas if p not in VACIAS and len(p) > 1]


def todas(almacen: Almacen) -> list[Nota]:
    """Todas las notas del cerebro. Se leen varias a la vez: en S3 cada lectura
    es un viaje por la red."""
    claves = [clave for clave in almacen.listar() if es_nota(clave)]
    with ThreadPoolExecutor(max_workers=16) as hilos:
        contenidos = list(hilos.map(almacen.leer, claves))
    return [leer_nota(clave, contenido) for clave, contenido in zip(claves, contenidos)]


def _lugar(nota: Nota) -> str:
    return " ".join(nota.lugar) + " " + " ".join(nota.tags)


def buscar(
    notas: list[Nota], consulta: str, cuantas: int = 8, apoyo: list[str] | None = None
) -> list[tuple[Nota, float]]:
    """Las notas que mejor responden a la consulta, con su puntaje.

    `apoyo` son palabras que no están en la pregunta pero hablan de lo mismo
    («debe» -> «prestar», «deuda»). Valen la mitad que las de la pregunta: lo
    que tú escribiste manda."""
    propias = set(palabras(consulta))
    peso = {termino: 0.5 for termino in palabras(" ".join(apoyo or []))} | {termino: 1.0 for termino in propias}
    terminos = list(peso)
    if not terminos or not notas:
        return []
    bolsas = [
        Counter(palabras(nota.texto)) + Counter(palabras(nota.titulo) * 3) + Counter(palabras(_lugar(nota)) * 2)
        for nota in notas
    ]
    promedio = sum(sum(bolsa.values()) for bolsa in bolsas) / len(bolsas) or 1
    aparece = Counter(termino for bolsa in bolsas for termino in set(bolsa))
    resultados = []
    for nota, bolsa in zip(notas, bolsas):
        largo = sum(bolsa.values()) or 1
        puntaje = 0.0
        for termino in set(terminos):
            veces = bolsa.get(termino, 0)
            if not veces:
                continue
            rareza = math.log(1 + (len(notas) - aparece[termino] + 0.5) / (aparece[termino] + 0.5))
            puntaje += peso[termino] * rareza * veces * 2.2 / (veces + 1.2 * (0.25 + 0.75 * largo / promedio))
        if puntaje > 0:
            resultados.append((nota, puntaje))
    resultados.sort(key=lambda par: (-par[1], -par[0].fecha.timestamp()))
    return resultados[:cuantas]


def parecidas(notas: list[Nota], nota: Nota, cuantas: int = 3, minimo: float = 5.0) -> list[Nota]:
    """Las notas que tratan de lo mismo que esta, para enlazarlas. Se compara
    por título, tags e interés (no por el texto entero, que comparte muchas
    palabras comunes con cualquier otra) y se exige un parecido mínimo: mejor
    ningún enlace que un enlace que no viene al caso."""
    consulta = f"{nota.titulo} {' '.join(nota.tags)} {nota.lugar[1]}"
    interes = nota.carpeta.split("/")[:2]
    candidatas = [
        (otra, puntaje + (3.0 if otra.carpeta.split("/")[:2] == interes else 0.0))
        for otra, puntaje in buscar(notas, consulta, 12)
    ]
    candidatas.sort(key=lambda par: -par[1])
    return [otra for otra, puntaje in candidatas[:cuantas] if puntaje >= minimo]
