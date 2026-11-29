"""Crear tu cerebro: unas preguntas clave y sale la carpeta armada.

No hay una estructura correcta para todos. Hay una base que sí es igual
(entrada, bandeja, sistema, reglas) y una parte que es tuya: tus dominios
(las áreas grandes de tu vida), los intereses de cada uno (los temas que
tienes abiertos hoy) y, si hace falta, sus partes. Los tres son carpetas, una
dentro de la otra, y las notas son los archivos que caen adentro:

    10-Estudio/                    dominio: una carpeta principal
      Cálculo III/                 interés: una carpeta dentro del dominio
        Exámenes/                  parte: una carpeta dentro del interés (opcional)
          2026-11-24 Fecha del final.md      la nota

La estructura no es para siempre: es un archivo (`90-Sistema/estructura.json`)
que puedes editar cuando tu vida cambie. Las notas viejas no se mueven solas.
"""

from __future__ import annotations

import json
import re
from datetime import date

from .almacen import Almacen
from .notas import BANDEJA, ENTRADA, ESTRUCTURA, INDICE, REGISTRO, SISTEMA, carpetas, nombre_limpio

SUGERIDOS = {
    "estudio": ["Estudio", "Proyectos", "Comunidades", "Carrera", "Finanzas", "Salud", "Personal", "Ideas"],
    "trabajo": ["Trabajo", "Clientes", "Proyectos", "Aprendizaje", "Finanzas", "Salud", "Personal", "Ideas"],
    "ambos": ["Estudio", "Trabajo", "Proyectos", "Comunidades", "Finanzas", "Salud", "Personal", "Ideas"],
}

PARA = {
    "Estudio": "cursos, clases, exámenes y trabajos",
    "Trabajo": "lo del trabajo o las prácticas: tareas, reuniones, acuerdos",
    "Clientes": "lo que pide y lo que se acordó con cada cliente",
    "Proyectos": "proyectos propios, con principio y fin",
    "Comunidades": "comunidades, voluntariados, eventos y charlas",
    "Carrera": "CV, postulaciones, entrevistas y certificaciones",
    "Aprendizaje": "cursos, libros y lo que voy aprendiendo",
    "Finanzas": "gastos, pagos, deudas y ahorros",
    "Salud": "citas, ejercicio, sueño y cómo me siento",
    "Personal": "familia, amigos, viajes y pendientes de casa",
    "Ideas": "ideas sueltas que todavía no son de ningún proyecto",
}

REGLAS = """# Reglas de este cerebro

Esta carpeta es la memoria de {nombre}. Este archivo le dice a cualquier
asistente de IA (y a cualquier persona) cómo se trabaja aquí. Si usas un agente
como Claude Code, Codex o Cursor dentro de esta carpeta, lo lee solo.

## Quién es

{sobre}

## Cómo está ordenada

| Carpeta | Qué hay | Quién escribe |
|---|---|---|
| `{entrada}/` | Lo que entra, tal cual: texto pegado, transcripciones, audios | Solo se añade. Nunca se edita ni se borra |
| `{bandeja}/` | Notas que no encajaron en ninguna carpeta | La IA; la persona las reubica |
{filas}
| `90-Sistema/` | El índice, el registro y la estructura | El programa |

## Las reglas

1. **La IA ordena, no reescribe.** El texto de una nota son las palabras de la
   persona. No se resume, no se corrige el estilo, no se completa.
2. **Lo que entró no se toca.** `{entrada}/` no se edita ni se borra. El texto
   de una nota tampoco se corrige: volver sobre un tema es una nota nueva. Una
   nota sí se puede cambiar de carpeta, y conviene hacerlo desde Obsidian, que
   corrige los enlaces que apuntan a ella.
3. **Una nota, un asunto.** Si una entrada habla de tres cosas, son tres notas.
4. **Toda nota dice de dónde salió**: la propiedad `origen` enlaza a su entrada.
5. **Al responder, solo las notas.** Cada dato lleva la nota de donde salió y su
   fecha. Si no está en las notas, se dice «no lo tengo en tus notas».
6. **Lo que la IA redacta con sus palabras va aparte** (una respuesta, un
   resumen): nunca dentro de una nota, y siempre citando las notas que usó.

## Formato de una nota

```markdown
---
titulo: "Fecha del examen final"
fecha: 2026-11-24T18:30
tipo: nota            (nota, tarea, idea, reunion, referencia)
dominio: "Estudio"
interes: "Cálculo III"
parte: "Exámenes"
tags: [examen, fechas]
origen: "[[{entrada}/2026-11-24 183000 el profe dijo que el final]]"
---

# Fecha del examen final

El texto, con las palabras de la persona.

## Relacionadas

- [[10-Estudio/Cálculo III/Exámenes/2026-11-10 Temas del parcial]]
```

El archivo se llama `AAAA-MM-DD Título.md` y vive en `dominio/interés/parte/`.

## Las tres operaciones

- **Anotar**: guardar la entrada en `{entrada}/`, partirla en notas, enlazarlas
  con las parecidas, añadir una línea a `90-Sistema/Registro.md` y rehacer
  `90-Sistema/Indice.md`.
- **Preguntar**: buscar las notas que hablan del tema y responder solo con ellas.
- **Revisar** (de vez en cuando): notas en la bandeja sin reubicar, carpetas que
  crecieron demasiado, temas que ya merecen su propio interés.
"""


def _dominios(respuestas: dict) -> list[dict]:
    """Los dominios con su carpeta. Un dominio que ya tenía carpeta la conserva
    (así sus notas no quedan huérfanas); uno nuevo recibe el siguiente número
    libre, esté donde esté en la lista."""
    pedidos = respuestas.get("dominios", [])[:8]
    for dominio in pedidos:
        if not isinstance(dominio, dict) or not str(dominio.get("nombre", "")).strip():
            raise ValueError('Cada dominio necesita un "nombre". Mira ejemplos/respuestas.json.')
    usados = {int(str(d["carpeta"]).split("-")[0]) for d in pedidos if re.match(r"\d+-", str(d.get("carpeta", "")))}
    dominios = []
    for dominio in pedidos:
        nombre = str(dominio["nombre"]).strip()
        carpeta = str(dominio.get("carpeta", ""))
        if not re.match(r"\d+-", carpeta):
            numero = next(n for n in range(10, 90, 10) if n not in usados)
            usados.add(numero)
            carpeta = f"{numero}-{nombre_limpio(nombre)}"
        intereses = [
            {"nombre": str(i["nombre"]).strip(), "partes": [str(p).strip() for p in i.get("partes", [])]}
            for i in dominio.get("intereses", [])
        ]
        dominios.append(
            {"nombre": nombre, "carpeta": carpeta, "para": dominio.get("para") or PARA.get(nombre, ""), "intereses": intereses}
        )
    return dominios


def crear(almacen: Almacen, respuestas: dict) -> dict:
    """Arma el cerebro en el almacén a partir de las respuestas. No pisa un
    cerebro que ya existe: solo actualiza la estructura y las reglas."""
    persona = respuestas.get("persona", {})
    datos = {"persona": persona, "creado": f"{date.today()}", "dominios": _dominios(respuestas)}
    almacen.escribir(ESTRUCTURA, json.dumps(datos, ensure_ascii=False, indent=2))

    filas = "\n".join(
        f"| `{d['carpeta']}/` | {d['para'] or d['nombre']} | La IA ordena; la persona manda |"
        for d in datos["dominios"]
    )
    almacen.escribir(
        "AGENTS.md",
        REGLAS.format(
            nombre=persona.get("nombre", "su dueño"),
            sobre=persona.get("sobre") or persona.get("ocupacion") or "(sin descripción)",
            entrada=ENTRADA,
            bandeja=BANDEJA,
            filas=filas,
        ),
    )
    if not almacen.existe(REGISTRO):
        almacen.escribir(REGISTRO, f"# Registro\n\nQué entró y en qué notas quedó. Solo se añade al final.\n\n- {date.today()} | cerebro creado\n")
    if not almacen.existe(INDICE):
        almacen.escribir(INDICE, "# Índice\n\nTodavía no hay notas. Anota algo: `uv run cerebro anotar \"...\"`\n")
    raiz = getattr(almacen, "raiz", None)
    if raiz is not None:  # en una carpeta de verdad, las carpetas vacías se ven
        for carpeta in [ENTRADA, BANDEJA, *carpetas(datos)]:
            (raiz / carpeta).mkdir(parents=True, exist_ok=True)
        _colores_del_grafo(raiz, datos["dominios"])
    return datos


# Un color por dominio para el grafo de Obsidian, como números: 0xFF9900 es naranja.
COLORES = [0xFF9900, 0x42B4FF, 0x00E582, 0xFF57E9, 0xAD5CFF, 0xFFD23F, 0xFF6B6B, 0x4ECDC4]
GRIS = 0x8A94A3


def _colores_del_grafo(raiz, dominios: list[dict]) -> None:
    """Deja en `.obsidian/graph.json` un color por dominio, para que al abrir el
    grafo cada tema se distinga de un vistazo. Si ya tienes ese archivo, no lo
    toca: ahí mandan los ajustes que hiciste en Obsidian."""
    archivo = raiz / ".obsidian" / "graph.json"
    if archivo.exists():
        return
    grupos = [
        {"query": f'path:"{dominio["carpeta"]}"', "color": {"a": 1, "rgb": COLORES[i % len(COLORES)]}}
        for i, dominio in enumerate(dominios)
    ]
    for carpeta in (ENTRADA, BANDEJA, SISTEMA):
        grupos.append({"query": f'path:"{carpeta}"', "color": {"a": 1, "rgb": GRIS}})
    ajustes = {
        "colorGroups": grupos,
        "collapse-color-groups": False,
        "showOrphans": True,
        "nodeSizeMultiplier": 1.3,
        "lineSizeMultiplier": 0.8,
        "centerStrength": 0.5,
        "repelStrength": 12,
        "linkStrength": 1,
        "linkDistance": 160,
    }
    archivo.parent.mkdir(exist_ok=True)
    archivo.write_text(json.dumps(ajustes, ensure_ascii=False, indent=2), encoding="utf-8")


def _intereses(texto: str) -> list[dict]:
    """«Cálculo III (Clases/Exámenes), Tesis» -> dos intereses, el primero con partes."""
    intereses = []
    for trozo in re.split(r",(?![^(]*\))", texto):
        coincide = re.match(r"\s*([^()]+?)\s*(?:\(([^)]*)\))?\s*$", trozo)
        if not coincide or not coincide.group(1).strip():
            continue
        partes = [p.strip() for p in re.split(r"[/,]", coincide.group(2) or "") if p.strip()]
        intereses.append({"nombre": coincide.group(1).strip(), "partes": partes})
    return intereses


def _largos(intereses: list[dict]) -> list[str]:
    """Los nombres que parecen una frase y no el nombre de una carpeta."""
    nombres = [i["nombre"] for i in intereses] + [parte for i in intereses for parte in i["partes"]]
    return [nombre for nombre in nombres if len(nombre) > 30 or len(nombre.split()) > 4]


def _pedir_intereses(entrada, dominio: str) -> list[dict]:
    pista = f" ({PARA[dominio]})" if dominio in PARA else ""
    respuesta = entrada(f"   {dominio}{pista}: ")
    while True:
        intereses = _intereses(respuesta)
        largos = _largos(intereses)
        if not largos:
            return intereses
        print(f"      «{largos[0]}» es muy largo para ser el nombre de una carpeta.")
        print("      Pon solo el nombre del tema (Rock, Conservatorio, Alumnos). Lo que piensas de él lo anotas después.")
        nueva = entrada(f"      {dominio}, de nuevo (o Enter para dejarlo así): ").strip()
        if not nueva:
            return intereses
        respuesta = nueva


def arbol(dominios: list[dict]) -> str:
    """Las carpetas que van a salir, dibujadas una dentro de otra."""
    lineas = []
    for posicion, dominio in enumerate(dominios[:8], 1):
        carpeta = dominio.get("carpeta") or f"{posicion * 10}-{nombre_limpio(str(dominio['nombre']))}"
        lineas.append(f"   {carpeta}/")
        for interes in dominio.get("intereses", []):
            lineas.append(f"      {nombre_limpio(interes['nombre'])}/")
            lineas += [f"         {nombre_limpio(parte)}/" for parte in interes.get("partes", [])]
    return "\n".join(lineas)


def entrevistar(entrada=input) -> dict:
    """Las preguntas clave. Enter acepta lo sugerido."""
    print("\nVamos a armar tu cerebro. Son cuatro preguntas; Enter acepta lo sugerido.\n")
    nombre = entrada("1. ¿Cómo te llamas? ").strip() or "Yo"
    perfil = entrada("2. ¿Hoy estudias, trabajas o ambos? [estudio/trabajo/ambos] ").strip().lower()
    perfil = perfil if perfil in SUGERIDOS else "ambos"
    sobre = entrada("3. En una línea: ¿qué estudias o en qué trabajas, y qué te quita el sueño? ").strip()
    sugeridos = SUGERIDOS[perfil]
    while True:
        print("\n4. Tus dominios: las áreas grandes de tu vida (máximo 8).")
        print("   Cada dominio va a ser una CARPETA principal. Una o dos palabras cada uno.")
        print(f"   Sugeridos: {', '.join(sugeridos)}")
        elegidos = entrada("   Escribe los tuyos separados por comas, o Enter para usar los sugeridos: ").strip()
        nombres = [n.strip() for n in elegidos.split(",") if n.strip()][:8] or sugeridos
        print("\nAhora, por cada dominio, tus intereses: los temas que tienes abiertos HOY.")
        print("Cada interés va a ser una CARPETA dentro de su dominio, así que escribe NOMBRES")
        print("cortos separados por comas, no frases. Enter si todavía no tienes ninguno.")
        print("Si un interés tiene partes (carpetas dentro de él), van entre paréntesis:")
        print("   Cálculo III (Clases/Exámenes), Tesis, Inglés\n")
        dominios = [{"nombre": dominio, "intereses": _pedir_intereses(entrada, dominio)} for dominio in nombres]
        print("\nEstas son las carpetas que voy a crear:\n")
        print(arbol(dominios))
        if entrada("\n¿Las creo así? Enter para crear, o escribe n para volver a la pregunta 4: ").strip().lower() != "n":
            break
    return {"persona": {"nombre": nombre, "perfil": perfil, "sobre": sobre}, "dominios": dominios}
