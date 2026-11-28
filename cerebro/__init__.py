"""Tu segundo cerebro en una carpeta.

Cuatro piezas, cada una en su archivo, para que se puedan leer en una tarde:

    almacen.py     dónde viven las notas: una carpeta de tu laptop o un bucket de S3
    ia.py          quién ordena y responde: Ollama (local), Amazon Bedrock o la API de Claude
    voz.py         de audio a texto: Whisper local o Amazon Transcribe
    notas.py       cómo se escribe una nota (.md con formato Obsidian)
    ordenar.py     lo que entra se guarda tal cual y la IA lo parte en notas
    preguntar.py   un chat que responde solo con tus notas, y dice de cuál salió

Cambiar de «todo en mi laptop» a «todo en AWS» es cambiar la configuración, no
el código: por eso cada pieza tiene una sola puerta de entrada.
"""

__version__ = "0.1.0"
