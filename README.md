# Tu cerebro en una carpeta

Sueltas lo que tienes en la cabeza, escrito o hablado. Se guarda tal como
entró, una IA propone cómo partirlo en notas y en qué carpeta va cada una, y
después le preguntas a tus notas.

Las notas son archivos de texto en una carpeta de tu laptop. La IA es un
modelo abierto que corre en tu máquina con Ollama: no cuesta nada y funciona
sin internet. Y solo ordena: el texto de cada nota sale de tus palabras, no de
la IA.

## Los tres modos

| Modo | Dónde están tus notas | Quién ordena | Cuesta | Manual |
|---|---|---|---|---|
| Local | Una carpeta en tu laptop | Un modelo en tu laptop | Nada | Este archivo |
| Híbrido | Tu carpeta y un bucket de S3 tuyo | El modelo de tu laptop | Centavos al mes | [hibrido/README.md](hibrido/README.md) |
| Todo en AWS | Un bucket de S3 tuyo | Amazon Bedrock | Cerca de 2 dólares al mes con uso diario | [aws/README.md](aws/README.md) |

Empieza por el local. Los otros dos se suman después.

## 1. Instalar

| Qué | Para qué | Dónde |
|---|---|---|
| Git | Copiar este repositorio | <https://git-scm.com/downloads> |
| Python 3.11 o más nuevo | Correr el programa | <https://www.python.org/downloads/> |
| uv | Instalarlo con una orden | <https://docs.astral.sh/uv/> |
| Ollama | La IA, en tu laptop | <https://ollama.com> |

Instalar uv. En Windows (PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

En Mac o Linux (bash):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Lo demás es igual en PowerShell y en bash:

```
ollama pull qwen3.5:4b-q4_K_M
git clone https://github.com/nefi-tech/micerebro.git
cd micerebro
uv sync
```

El modelo pesa 3.3 GB y se baja una sola vez. Todas las órdenes de este manual
se corren desde la carpeta `micerebro`.

Con eso basta para anotar y preguntar: el programa usa solo lo que trae
Python. La voz, el QR para el celular y la nube necesitan librerías aparte. El
día que las quieras, instálalas todas juntas:

```
uv sync --all-extras
```

No las instales de a una (`--extra voz`): cada orden quita las anteriores.

## 2. Crear tu cerebro

```
uv run cerebro crear
```

Son cuatro preguntas. La importante es la última: tus **dominios** (áreas
grandes de tu vida) y, dentro de cada uno, tus **intereses** (los temas que
tienes abiertos hoy). Son nombres de carpetas, no frases.

```
mi-cerebro/
  00-Entrada/              lo que entra, tal cual. Nunca se edita ni se borra
  05-Bandeja/              lo que no encajó en ninguna carpeta
  10-Estudio/              un dominio
    Cálculo III/           un interés
      Exámenes/            una parte (opcional)
    Tesis/
  20-Finanzas/
    Gastos del mes/
  90-Sistema/              el índice, el registro y tu estructura
```

Si prefieres no responder preguntas, hay una plantilla lista:

```
uv run cerebro crear --respuestas ejemplos/respuestas.json
```

## 3. Anotar

Escribe como hablas, con varios asuntos mezclados:

```
uv run cerebro anotar "Hoy el profe dijo que el final de Cálculo III es el 16 de diciembre. Ah, y le presté 100 soles a Marco, me paga el viernes."
```

```
2 nota(s) en 5.1 s:
  10-Estudio/Cálculo III/Exámenes/2026-11-27 Final de Cálculo III.md
  40-Personal/2026-11-27 Préstamo a Marco.md
```

Para llenarlo rápido, el kit trae 30 párrafos de ejemplo:

```
uv run cerebro anotar --archivo ejemplos/apuntes.txt
```

Qué pasa por dentro:

1. Tu texto se guarda en `00-Entrada/` sin quitarle ni un espacio. Esa copia
   no se edita ni se pisa.
2. El programa lo parte en frases y las numera.
3. La IA recibe las frases numeradas y propone, para cada nota: de qué frase a
   qué frase va, en qué carpeta, un título y unas etiquetas.
4. El programa corta tu texto por esos números y escribe las notas. El título
   y las etiquetas son de la IA; el cuerpo de la nota son tus frases.

## 4. Preguntar

```
uv run cerebro preguntar "¿quién me debe plata?"
```

```
Marco te debe 100 soles [1].

Salió de estas notas:
  [1] 2026-11-27  Préstamo a Marco  (40-Personal)
```

El modelo recibe solo las notas que el programa encontró y se le exige citar.
Cada número es una nota que puedes abrir para comprobar: un modelo puede citar
mal, así que la cita es una referencia, no una garantía. Si no encuentra nada,
responde «No lo tengo en tus notas».

## 5. La página

Lo mismo, con botones. El micrófono necesita `uv sync --all-extras` y
[ffmpeg](https://ffmpeg.org):

```
uv run cerebro web
```

Se abre en <http://127.0.0.1:8765>. Para apagarla, `Ctrl+C`.

**Desde tu celular.** Necesita `uv sync --all-extras` y el programa del túnel. En Windows
(PowerShell): `winget install Cloudflare.cloudflared`. En Mac (bash):
`brew install cloudflared`. Abre una terminal nueva y corre:

```
uv run cerebro web --celular
```

La terminal muestra un QR. Lo escaneas con el celular y la página se abre con
la clave puesta. Mientras esté prendida, quien tenga la dirección y la clave
puede entrar a tu cerebro; al apagarla dejan de servir. A las 20 claves
incorrectas la página deja de aceptar claves hasta que la apagues y la vuelvas
a prender.

## 6. Verlo en Obsidian

1. Instala Obsidian: <https://obsidian.md>. Es gratis.
2. Elige «Abrir carpeta como bóveda» y abre la carpeta `mi-cerebro`.
3. Pulsa `Ctrl+G` (en Mac, `Cmd+G`) para ver el grafo: cada punto es una nota y
   cada color, un dominio.

## Un cerebro lleno para mirar: Luis

Luis es un estudiante inventado, con 110 notas escritas a mano. Sirve para ver
un cerebro con meses de uso sin tener que llenarlo:

```
uv run python luis/generar.py
cd luis
uv run cerebro preguntar "¿cuándo entrego el capítulo dos de la tesis?"
uv run cerebro web
```

En Obsidian, abre como bóveda la carpeta `luis/cerebro-de-luis`.

Las órdenes usan el cerebro de la carpeta donde las corres: dentro de `luis/`,
el de Luis; en la raíz, el tuyo.

## Todas las órdenes

| Orden | Qué hace |
|---|---|
| `uv run cerebro crear` | Las preguntas y la carpeta armada |
| `uv run cerebro anotar "texto"` | Guarda y ordena un texto. También `--archivo notas.txt` |
| `uv run cerebro anotar --sin-ia "texto"` | Solo guarda. Se ordena después con `ordenar` |
| `uv run cerebro escuchar audio.m4a` | Transcribe un audio y lo ordena (necesita [ffmpeg](https://ffmpeg.org)) |
| `uv run cerebro preguntar "..."` | Responde con tus notas |
| `uv run cerebro chat` | Varias preguntas seguidas |
| `uv run cerebro web` | La página. Para el celular: `--celular` |
| `uv run cerebro ordenar` | Ordena lo que se guardó sin IA |
| `uv run cerebro estado` | Dónde está tu cerebro, qué IA usa y cuántas notas hay |
| `uv run cerebro subir` y `bajar` | Copian entre tu carpeta y tu bucket (modo híbrido) |

## Si algo falla

| Lo que ves | Qué hacer |
|---|---|
| «Ollama no está corriendo» | Ábrelo o corre `ollama ps`. Lo que anotaste quedó guardado: `uv run cerebro ordenar` lo retoma |
| «Falta la librería» | `uv sync --all-extras` |
| «Todavía no hay un cerebro aquí» | `uv run cerebro crear` |
| Una nota cayó en una carpeta que no era | Muévela desde Obsidian, que corrige los enlaces. Un modelo chico a veces elige mal la carpeta |
| No encuentra algo que anotaste | Pregunta con las palabras que usaste al anotar |

## Para leer el código

Son unas 2,000 líneas de Python sin frameworks, en `cerebro/`, y una página de
un solo archivo, en `web/`. Empieza por `cerebro/ordenar.py`.

El detalle de cómo funciona cada paso está en
[docs/como-funciona.md](docs/como-funciona.md).

Las pruebas no usan IA ni internet. Corren las mismas reglas contra una
carpeta, un bucket simulado y los dos a la vez, y GitHub las corre en cada
cambio:

```
uv run python -m unittest discover pruebas
```
