"""Tu cerebro en una carpeta.

Cada pieza está en su archivo, para que se puedan leer en una tarde. Este es
un buen orden para leerlas:

    notas.py       cómo se escribe una nota (.md con formato Obsidian)
    crear.py       las preguntas clave y la estructura de carpetas
    ordenar.py     lo que entra se guarda tal cual y la IA lo parte en notas
    buscar.py      encontrar notas por palabras, sin IA
    preguntar.py   responder solo con tus notas, y decir de cuál salió
    ia.py          hablar con el modelo (Ollama en tu laptop)
    voz.py         de audio a texto (Whisper en tu laptop)
    almacen.py     dónde viven las notas (una carpeta)
    config.py      la configuración (cerebro.json)
    cli.py         las órdenes de la terminal
    servidor.py    la página web

`ia.py`, `voz.py` y `almacen.py` también saben hablar con servicios de AWS
(Bedrock, Transcribe, S3). En modo local no se usan.
"""

__version__ = "0.1.0"
