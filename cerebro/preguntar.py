"""Un chat que responde solo con tus notas, y dice de cuál salió cada cosa.

Esto es lo que la gente llama RAG, y son tres pasos que caben en esta página:

1. Buscar las notas que hablan de la pregunta (`buscar.py`, sin IA).
2. Pasarle al modelo SOLO esas notas, numeradas, con su fecha.
3. Pedirle que responda solo con eso y que cite el número de la nota.

Si en tus notas no está, el chat lo dice. No rellena con lo que «sabe» el
modelo: ese es todo el punto de tener un cerebro propio.

Antes del paso 1 hay una ayuda: la búsqueda es por palabras, así que «¿quién
me debe?» no encontraría una nota que dice «le presté 100 soles a Marco». Por
eso primero se le pide al modelo palabras que hablen de lo mismo («prestar»,
«deuda», «pagar») y se busca también con esas. El modelo solo propone palabras
para buscar: la respuesta sigue saliendo de tus notas.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime

from . import ia
from .almacen import Almacen
from .buscar import buscar, palabras, todas
from .config import Config
from .notas import Nota

REGLAS = """Eres la memoria de una persona. Respondes su pregunta usando SOLO las notas que recibes, que son suyas.
- No uses nada que no esté en las notas.
- Algunas notas no tendrán que ver con la pregunta: ignóralas en silencio, no las menciones ni las cites.
- Solo si NINGUNA nota sirve para responder, tu respuesta completa es: "No lo tengo en tus notas."
- Después de cada dato pon entre corchetes el número de la nota de donde salió, así: [2].
- Cuando la fecha importe, dila. Hoy es {hoy}.
- Responde en español, directo y breve, hablándole de tú."""

SIN_NOTAS = "No lo tengo en tus notas: no encontré ninguna que hable de eso."

AMPLIAR = """Alguien busca en sus notas personales, escritas en español. Recibes su pregunta.
Devuelve palabras que podrían aparecer en la nota que la responde, aunque no estén en la pregunta:
- sinónimos y palabras del mismo asunto;
- el hecho contrario o anterior que la explica: lo que se debe antes se prestó, lo que se entrega antes se pidió, lo que se cobra antes se vendió;
- los verbos también en pasado y en primera persona.
Responde solo JSON con esta forma: {"palabras": ["una", "otra"]}
De 8 a 12 palabras sueltas, en minúsculas. No repitas las de la pregunta."""


def ampliar(config: Config, pregunta: str) -> list[str]:
    """Palabras que hablan de lo mismo que la pregunta, propuestas por el
    modelo. Si el modelo falla, se busca solo con la pregunta: no es grave."""
    try:
        respuesta = ia.extraer_json(ia.preguntar(config, AMPLIAR, pregunta, json=True))
    except ia.ErrorDeIA as error:
        if "Ollama no está" in str(error) or "Falta bajar" in str(error):
            raise  # sin modelo no hay respuesta: mejor decirlo ya
        return []
    lista = respuesta.get("palabras", []) if isinstance(respuesta, dict) else respuesta
    return [str(palabra) for palabra in lista][:12] if isinstance(lista, list) else []


@dataclass
class Respuesta:
    texto: str
    fuentes: list[Nota]
    apoyo: list[str] = field(default_factory=list)  # las palabras que se sumaron a la búsqueda

    def con_fuentes(self) -> str:
        lineas = [self.texto]
        citadas = self.citadas()
        if citadas:
            lineas += ["", "Salió de estas notas:"]
            lineas += [f"  [{i}] {nota.fecha:%Y-%m-%d}  {nota.titulo}  ({nota.carpeta})" for i, nota in citadas]
        if self.apoyo:
            lineas += ["", "También busqué: " + ", ".join(self.apoyo)]
        return "\n".join(lineas)

    def citadas(self) -> list[tuple[int, Nota]]:
        """Las notas que la respuesta citó de verdad, con su número."""
        numeros = {int(n) for n in re.findall(r"\[(\d+)\]", self.texto)}
        return [(i, nota) for i, nota in enumerate(self.fuentes, 1) if i in numeros]


def _lo_que_toca(texto: str, buscadas: set[str], largo: int = 1500) -> str:
    """Lo que el modelo lee de una nota. Si es corta, entera. Si es larga, los
    pedazos que comparten palabras con la pregunta, en su orden, hasta `largo`
    letras: así un dato que está al final no se queda fuera por estar al final."""
    if len(texto) <= largo:
        return texto
    frases = [p.strip() for p in re.split(r"\n\s*\n|(?<=[.!?])\s+", texto) if p.strip()]
    # Una frase sin puntos puede ser más larga que todo el cupo: se parte cada 300 letras, entre palabras.
    pedazos = [trozo for frase in frases for trozo in re.findall(r".{1,300}(?:\s+|$)", frase, flags=re.S)]
    pedazos = [p.strip() for p in pedazos if p.strip()]
    por_puntaje = sorted(range(len(pedazos)), key=lambda i: -len(buscadas & set(palabras(pedazos[i]))))
    elegidos, total = [], 0
    for i in por_puntaje:
        if total + len(pedazos[i]) > largo and elegidos:
            continue
        elegidos.append(i)
        total += len(pedazos[i])
    return " [...] ".join(pedazos[i][:largo] for i in sorted(elegidos))


def responder(
    config: Config, almacen: Almacen, pregunta: str, *, notas: list[Nota] | None = None, cuantas: int = 8
) -> Respuesta:
    """Responde una pregunta con las notas del cerebro. `notas` permite no
    volver a leerlas todas en cada pregunta de un chat."""
    apoyo = ampliar(config, pregunta) if config.ia != "ninguna" else []
    resultados = buscar(notas if notas is not None else todas(almacen), pregunta, cuantas, apoyo)
    mejor = resultados[0][1] if resultados else 0.0
    # Lo que apenas roza la pregunta distrae al modelo: fuera lo que puntúa muy por debajo de la mejor.
    encontradas = [nota for nota, puntaje in resultados if puntaje >= mejor * 0.4]
    if not encontradas:
        return Respuesta(SIN_NOTAS, [], apoyo)
    if config.ia == "ninguna":
        # Sin modelo no hay quien redacte, pero la búsqueda sigue funcionando.
        lineas = [f"[{i}] {nota.titulo}: {nota.texto[:200]}" for i, nota in enumerate(encontradas[:5], 1)]
        return Respuesta("La IA está apagada. Estas notas hablan de eso:\n\n" + "\n\n".join(lineas), encontradas[:5])
    buscadas = set(palabras(pregunta + " " + " ".join(apoyo)))
    bloques = [
        f"[{i}] {nota.fecha:%Y-%m-%d} | {nota.carpeta.replace('/', ' > ')} | {nota.titulo}\n"
        + _lo_que_toca(nota.texto, buscadas)
        for i, nota in enumerate(encontradas, 1)
    ]
    mensaje = "NOTAS:\n\n" + "\n\n".join(bloques) + f"\n\nPREGUNTA: {pregunta}"
    texto = ia.preguntar(config, REGLAS.format(hoy=f"{datetime.now():%Y-%m-%d}"), mensaje)
    return Respuesta(texto, encontradas, apoyo)
