# Tu cerebro en una carpeta

Tu memoria, tu conocimiento y tus pendientes, en archivos que son tuyos.

Sueltas lo que tienes en la cabeza. Se guarda tal cual, una IA lo parte en notas
y las ordena en tus carpetas, y después le preguntas a tus notas.

Todo pasa en tu laptop: las notas son archivos `.md` en una carpeta tuya y la IA
es un modelo abierto que corre en tu máquina con Ollama. No cuesta nada y
funciona sin internet.

La regla del kit: **la IA ordena, no reescribe**. El texto de cada nota son tus
palabras. Una fecha de examen «mejorada» por un modelo es una fecha en la que ya
no puedes confiar.

Son unas 1,600 líneas de Python sin frameworks, en la carpeta `cerebro/`, y una
página web de un solo archivo, en `web/`. La idea es que lo leas, lo entiendas y
lo cambies.

## El recorrido

| Paso | Qué haces | Orden |
|---|---|---|
| 1 | Instalas lo necesario y clonas este repositorio | `uv sync` |
| 2 | Armas tu estructura: tus dominios y tus intereses | `uv run cerebro crear` |
| 3 | Metes información | `uv run cerebro anotar "..."` |
| 4 | Miras qué pasó con lo que metiste | (se lee, no se corre) |
| 5 | Le preguntas a tus notas | `uv run cerebro preguntar "..."` |
| 6 | Haces lo mismo desde una página web, con botones | `uv run cerebro web` |
| 7 | Abres tu carpeta en Obsidian y ves el grafo | «Abrir carpeta como bóveda» |

**Sobre las órdenes de este manual:** casi todas se escriben igual en Windows
(PowerShell), Mac y Linux (bash), y por eso aparecen una sola vez. Cuando
cambian, hay un bloque para cada uno, con su nombre encima.

## Paso 1: instalar

Necesitas cuatro cosas:

| Qué | Para qué | Dónde |
|---|---|---|
| Git | Copiar este repositorio a tu laptop | <https://git-scm.com/downloads> |
| Python 3.11 o más nuevo | Correr el kit | <https://www.python.org/downloads/> |
| uv | Instalar el kit con una sola orden | <https://docs.astral.sh/uv/> |
| Ollama y un modelo | La IA que ordena y responde, en tu laptop | <https://ollama.com> |

Instalar uv. En Windows (PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

En Mac o Linux (bash):

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Bajar el modelo, que pesa 3.3 GB. Igual en PowerShell y en bash:

```
ollama pull qwen3.5:4b-q4_K_M
```

Clonar e instalar. Igual en PowerShell y en bash:

```
git clone https://github.com/nefi-tech/micerebro.git
cd micerebro
uv sync
```

Todas las órdenes de este manual se corren desde la carpeta `micerebro`.

### Qué acabas de instalar

**`uv sync` prepara el proyecto, no baja librerías de terceros.** En modo local
el kit usa solo lo que ya trae Python, así que no hay nada externo que
descargar. Lo que sí hace `uv sync`:

1. Crea la carpeta `.venv/`: un Python aparte, solo para este proyecto, que no
   se mezcla con lo demás que tengas instalado.
2. Instala ahí este kit y crea la orden `cerebro`.

**De dónde sale la orden `cerebro`.** No es un programa que bajaste: la define
este repositorio. En `pyproject.toml` hay una línea que dice
`cerebro = "cerebro.cli:main"`, o sea: «cuando alguien escriba `cerebro`, corre
la función `main` del archivo `cerebro/cli.py`». Por eso, cuando escribes:

```
uv run cerebro anotar "le presté 100 soles a Marco"
```

| Pedazo | Qué es |
|---|---|
| `uv` | El gestor del proyecto: sabe dónde está el Python de este proyecto |
| `run` | Una orden de uv: «corre lo que sigue dentro de este proyecto» |
| `cerebro` | El programa de este kit (`cerebro/cli.py`) |
| `anotar` | Una de las órdenes del programa. Están todas en la tabla «Todas las órdenes», más abajo |
| `"..."` | El texto que le pasas a esa orden |

**Qué es Ollama.** Es el programa que hace correr modelos de IA en tu laptop,
sin internet. Piensa en un reproductor de música: Ollama es el reproductor y el
modelo es la canción. El modelo (`qwen3.5:4b-q4_K_M`) es un archivo de 3.3 GB
que no hace nada solo; Ollama lo carga en la memoria y le pasa tus preguntas.

| Orden | Qué hace | En el ejemplo del reproductor |
|---|---|---|
| `ollama pull qwen3.5:4b-q4_K_M` | Descarga el modelo a tu disco. Una sola vez | Bajar la canción |
| `ollama list` | Los modelos que tienes descargados | Tu lista de canciones |
| `ollama ps` | El modelo que está cargado en memoria ahora | Lo que está sonando |

El kit le habla a Ollama por ti: tú nunca escribes `ollama` para anotar ni para
preguntar. La primera vez que anotas, Ollama carga el modelo en memoria (por eso
tarda más) y lo suelta solo cuando pasan unos minutos sin uso. Si Ollama está
cerrado, el kit no tiene a quién preguntarle: ábrelo desde el menú de inicio o
corre `ollama ps`, que lo despierta.

## Paso 2: armar tu estructura

Tu cerebro es una carpeta con carpetas adentro. Hay una base igual para
cualquiera (entrada, bandeja, sistema) y una parte que es tuya, en tres niveles.
**Los tres niveles son carpetas, una dentro de la otra. Las notas son los
archivos que caen adentro.**

```
mi-cerebro/
  10-Estudio/                                  DOMINIO: una carpeta principal
    Cálculo III/                               INTERÉS: una carpeta dentro del dominio
      Exámenes/                                PARTE: una carpeta dentro del interés (opcional)
        2026-11-27 Final de Cálculo III.md     NOTA: un archivo. Las crea el kit cuando anotas
      Clases/
    Tesis/                                     un interés sin partes: las notas caen directo aquí
  20-Finanzas/
    Gastos del mes/
```

| Nivel | Qué es | Cómo se nombra | Ejemplos |
|---|---|---|---|
| Dominio | Una carpeta principal: un área grande de tu vida. Máximo 8 | Una o dos palabras | Estudio, Trabajo, Finanzas, Música |
| Interés | Una carpeta dentro de un dominio: un tema que tienes abierto hoy | El nombre del tema, corto | Cálculo III, Tesis, Alumnos, Rock |
| Parte | Una carpeta dentro de un interés. Es opcional | Una palabra | Clases, Exámenes, Pagos |
| Nota | Un archivo `.md` dentro de la última carpeta | No la nombras tú: la crea el kit | |

**Lo que más confunde:** aquí solo pones nombres de carpetas. No escribas
frases como «me gusta el rock y estudio en el conservatorio»: eso es contenido,
y el contenido se anota después, en el paso 3. Si pones una frase, esa frase
termina siendo el nombre de una carpeta. Por eso `crear` te avisa cuando un
nombre es muy largo y te muestra las carpetas antes de crearlas.

La IA usa estos nombres para decidir dónde va cada nota. Con nombres claros
ordena bien; con frases largas, ordena mal.

Tienes dos maneras de armarla. Las dos órdenes son iguales en PowerShell y en
bash.

**Respondiendo preguntas:**

```
uv run cerebro crear
```

Son cuatro preguntas. Enter acepta lo sugerido:

1. ¿Cómo te llamas?
2. ¿Hoy estudias, trabajas o ambos? De eso salen los dominios sugeridos.
3. En una línea: ¿qué estudias o en qué trabajas, y qué te quita el sueño?
4. Tus dominios, separados por comas. Luego, por cada dominio, sus intereses,
   también separados por comas. Si un interés tiene partes, van entre
   paréntesis: `Cálculo III (Clases/Exámenes), Tesis, Inglés`

Así se ve la pregunta 4 bien respondida:

```
Escribe los tuyos separados por comas, o Enter para usar los sugeridos: Estudio, Trabajo, Música

   Estudio (cursos, clases, exámenes y trabajos): Conservatorio (Clases/Partituras), Inglés
   Trabajo (lo del trabajo o las prácticas: tareas, reuniones, acuerdos): Alumnos (Horarios/Pagos)
   Música: Rock, Composiciones, Conciertos
```

Antes de crear nada te muestra las carpetas que van a salir y te pregunta si
están bien. Si no, escribes `n` y vuelves a la pregunta 4.

**Con un archivo**, si prefieres pensarlo con calma. `ejemplos/respuestas.json`
es una plantilla con datos de mentira, no tus respuestas: cópiala, cámbiale los
nombres y pásala:

```
uv run cerebro crear --respuestas ejemplos/respuestas.json
```

Lo que queda (con el archivo de ejemplo):

```
micerebro/
  cerebro.json                   tu configuración: dónde está tu cerebro y qué IA usa
  mi-cerebro/                    TU CEREBRO. Esta es la carpeta que abres en Obsidian
    AGENTS.md                    las reglas: qué puede y qué no puede hacer la IA
    00-Entrada/                  lo que entra, tal cual. Nunca se edita ni se borra
    05-Bandeja/                  lo que no encajó en ninguna carpeta
    10-Estudio/Cálculo III/Clases/
    10-Estudio/Cálculo III/Exámenes/
    10-Estudio/Tesis/
    20-Proyectos/Mi primer proyecto/Ideas/
    20-Proyectos/Mi primer proyecto/Pendientes/
    30-Finanzas/Gastos del mes/
    40-Personal/
    90-Sistema/Indice.md         el mapa (lo rehace el programa)
    90-Sistema/Registro.md       qué entró y cuándo (solo se le añade al final)
    90-Sistema/estructura.json   tus dominios, intereses y partes
```

`cerebro.json` y `mi-cerebro/` están en el `.gitignore`: tus notas no se suben a
ningún repositorio por accidente.

### Dónde quedaron tus respuestas y cómo cambiarlas

Lo que respondiste en `crear` queda guardado dentro de tu cerebro, en
**`mi-cerebro/90-Sistema/estructura.json`**. No se guarda en
`ejemplos/respuestas.json`: ese archivo es solo la plantilla.

Para agregar, quitar o renombrar carpetas (un curso nuevo, un trabajo nuevo),
edita ese archivo y pásaselo a `crear`. Igual en PowerShell y en bash:

```
uv run cerebro crear --respuestas mi-cerebro/90-Sistema/estructura.json
```

No pisa tus notas: solo actualiza la estructura y las reglas, y crea las
carpetas nuevas. Tres cosas que conviene saber:

- **Un dominio nuevo recibe el siguiente número libre**, lo pongas donde lo
  pongas en el archivo. Si ya tienes `10-`, `20-`, `30-` y `40-`, el nuevo será
  `50-`. Los que ya existían conservan su carpeta, que está en el campo
  `"carpeta"`. Al agregar uno, no escribas ese campo: lo pone el programa.
- **No borra ni mueve.** Si renombras un interés, la carpeta vieja se queda
  (bórrala a mano si está vacía) y las notas viejas no se mudan solas.
- **Para qué es cada dominio** está en el campo `"para"`. La IA lo lee al
  elegir carpeta, así que vale la pena escribirlo bien.

**Si recién empiezas y te salió mal** (por ejemplo, pusiste frases en vez de
nombres), lo más simple es borrar la carpeta `mi-cerebro` y el archivo
`cerebro.json`, y correr `crear` otra vez.

## Paso 3: meter información

Escribe como hablas, con varios asuntos mezclados si quieres. Igual en
PowerShell y en bash:

```
uv run cerebro anotar "Hoy el profe dijo que el final de Cálculo III es el 16 de diciembre y entra integrales triples. Ah, y le presté 100 soles a Marco, me paga el viernes."
```

Responde con las notas que salieron:

```
2 nota(s) en 5.1 s:
  10-Estudio/Cálculo III/Exámenes/2026-11-27 Final de Cálculo III e integrales triples.md
      tags: fecha, materia
  40-Personal/2026-11-27 Préstamo a Marco.md
      tags: dinero, amigo
```

Otras maneras de meter información:

| Qué tienes | Orden |
|---|---|
| Un texto largo en un archivo | `uv run cerebro anotar --archivo ejemplos/apuntes.txt` |
| Algo que solo quieres guardar y ordenar después | `uv run cerebro anotar --sin-ia "..."` y luego `uv run cerebro ordenar` |
| Un audio (una nota de voz del celular) | `uv run cerebro escuchar audio.m4a` |
| Ganas de usar botones en vez de la terminal | La página del paso 6 |

`ejemplos/apuntes.txt` viene con el kit para que lo pruebes: son 30 párrafos de
la vida de un estudiante (clases y exámenes de Cálculo III, la tesis, ideas y
pendientes de un proyecto, gastos, cosas personales), pensados para la
estructura de `ejemplos/respuestas.json`. Salen 30 notas y deja tu cerebro con
qué preguntar. Para tus propios apuntes, cambia la ruta por la de tu archivo. El
audio no trae ejemplo: usa una nota de voz tuya.

Dos cosas pasan con un archivo así:

- **Cada párrafo es un asunto.** Si separas tu texto con una línea en blanco, la
  IA puede juntar dos párrafos que hablan de lo mismo, pero no parte un párrafo
  en dos. Si viene todo seguido, se parte por frases, como en el ejemplo de
  arriba.
- **Se ordena por tandas de seis párrafos**, y vas viendo las notas aparecer. Un
  modelo chico ordena bien seis párrafos y se confunde con treinta. En la prueba
  los 30 tardaron dos minutos en total, unos 20 a 30 segundos por tanda.

Para el audio hace falta instalar el transcriptor con `uv sync --all-extras` y
tener [ffmpeg](https://ffmpeg.org) instalado. Transcribe en tu laptop con
Whisper: el audio no sale de tu máquina.

## Paso 4: qué pasó con lo que metiste

Este es el corazón del kit. Con el ejemplo de arriba:

**1. Tu texto entra tal cual a `00-Entrada/`.** Antes de que ninguna IA lo
toque, se guarda completo, con la fecha y el medio (texto o voz). Esa carpeta
nunca se edita: es tu respaldo de lo que de verdad dijiste.

```
00-Entrada/2026-11-27 131958 Hoy el profe dijo que el final de Cálcul.md
```

**2. El programa parte el texto en frases y las numera.** Esto lo hace Python,
no la IA:

```
[1] Hoy el profe dijo que el final de Cálculo III es el 16 de diciembre y entra integrales triples.
[2] Ah, y le presté 100 soles a Marco, me paga el viernes.
```

Dónde corta, en este orden:

| Si tu texto | Corta en | Ejemplo |
|---|---|---|
| Viene en párrafos, con una línea en blanco entre ellos | Cada párrafo | `ejemplos/apuntes.txt` |
| Tiene puntos | Cada frase | El ejemplo de arriba |
| Es una frase larga sin puntos, como cuando hablas | Donde cambias de tema: «y también», «ahora que me acuerdo», «por cierto», «además», «otra cosa» | «Quiero clases de natación, y también leer un libro, y ahora que me acuerdo le presté plata a Josefina» sale en tres pedazos |

La IA solo puede cortar entre un pedazo y otro. Por eso una frase larga, sin
puntos y sin ninguna de esas palabras, sale siempre como una sola nota: no hay
dónde cortarla. Si te pasa, ponle puntos.

**3. La IA recibe las frases numeradas y la lista numerada de tus carpetas.** Se
le pide que responda solo con números y etiquetas, no con texto. Devuelve algo
así:

```json
{"notas": [
  {"titulo": "Final de Cálculo III e integrales triples", "desde": 1, "hasta": 1, "carpeta": 2, "tags": ["fecha", "materia"], "tipo": "nota"},
  {"titulo": "Préstamo a Marco", "desde": 2, "hasta": 2, "carpeta": 7, "tags": ["dinero", "amigo"], "tipo": "nota"}
]}
```

O sea, la IA decide cuatro cosas: **dónde se corta** (de qué frase a qué frase
es un asunto), **a qué carpeta va**, **qué título lleva** y **qué etiquetas**
(de 1 a 4) y tipo (nota, tarea, idea, reunion, referencia).

**4. El programa corta tu texto y escribe cada nota.** El cuerpo de la nota sale
de tus frases, no de la respuesta de la IA. Por eso no puede inventar ni
«mejorar» nada. Si la IA falla o responde mal, el texto entero va a
`05-Bandeja/`: nunca se pierde.

```markdown
---
titulo: "Final de Cálculo III e integrales triples"
fecha: 2026-11-27T13:19
tipo: nota
dominio: "Estudio"
interes: "Cálculo III"
parte: "Exámenes"
tags: [fecha, materia]
origen: "[[00-Entrada/2026-11-27 131958 Hoy el profe dijo que el final de Cálcul]]"
---

# Final de Cálculo III e integrales triples

Hoy el profe dijo que el final de Cálculo III es el 16 de diciembre y entra integrales triples.
```

Lo que va entre las líneas `---` son las propiedades de la nota (Obsidian las
muestra arriba). El dominio, el interés y la parte salen de la carpeta donde
cayó. `origen` es un enlace a la entrada de donde salió. Si ya hay notas
parecidas, se agrega al final una sección «Relacionadas» con enlaces a ellas: de
ahí sale el grafo de Obsidian.

**5. Se actualizan el registro y el índice.** A `90-Sistema/Registro.md` se le
añade una línea (qué entró y en qué notas quedó) y `90-Sistema/Indice.md` se
rehace con todas las notas por carpeta.

Dónde está cada cosa en el código, por si quieres leerlo o cambiarlo:

| Qué | Archivo |
|---|---|
| Partir en frases, pedirle los números a la IA, cortar y escribir | `cerebro/ordenar.py` |
| Cómo se escribe una nota y sus propiedades | `cerebro/notas.py` |
| Hablar con el modelo | `cerebro/ia.py` |
| Las preguntas y la estructura | `cerebro/crear.py` |
| Encontrar notas (por palabras, sin IA) | `cerebro/buscar.py` |
| Pedir palabras relacionadas y responder con citas | `cerebro/preguntar.py` |
| La página web y el programa que la atiende | `web/index.html` y `cerebro/servidor.py` |

El modelo de la laptop es chico y a veces elige una carpeta discutible: en una
prueba mandó el préstamo a `Finanzas/Gastos del mes` y en otra a `Personal`. Si
no te gusta dónde cayó una nota, muévela a mano. Lo que el modelo no puede hacer
es cambiar tus palabras.

**Si todo cae entero en `05-Bandeja/`**, casi seguro Ollama está apagado (qué es
Ollama está en el paso 1). Ábrelo, o corre `ollama ps` en la terminal, que lo
despierta, y vuelve a anotar.

**Si las notas caen en carpetas que no tienen sentido**, revisa los nombres de
tus carpetas: la IA elige leyendo el nombre de cada carpeta y para qué es su
dominio (el campo `para` de `estructura.json`, que puedes editar).

**Cuánto acierta.** Con `ejemplos/apuntes.txt` (30 notas), en tres corridas
seguidas dejó entre 24 y 25 en la carpeta esperada y entre 5 y 6 en una
discutible, y no fueron las mismas cada vez. Es lo que da un modelo de 3 GB en
una laptop. Lo que nunca cambió fue el texto de las notas.

## Paso 5: preguntar

Igual en PowerShell y en bash:

```
uv run cerebro preguntar "¿cuándo es el final?"
```

```
El final de Cálculo III es el 16 de diciembre [1].

Salió de estas notas:
  [1] 2026-11-27  Final de Cálculo III e integrales triples  (10-Estudio/Cálculo III/Exámenes)
```

Al final de cada respuesta sale además cuánto tardó y con qué modelo.

Para varias preguntas seguidas: `uv run cerebro chat` (Enter vacío para salir).

Cómo responde:

1. Le pide al modelo palabras que hablen de lo mismo que tu pregunta.
2. Busca las notas que comparten palabras con tu pregunta o con esas. Sin IA.
3. Le pasa al modelo solo esas notas, numeradas y con su fecha.
4. Le exige responder solo con eso y citar el número de la nota.

Si no está en tus notas, lo dice: «No lo tengo en tus notas». No rellena con lo
que el modelo «sabe».

**Por qué existe el paso 1.** La búsqueda es por palabras, no por significado:
el programa cuenta qué palabras de tu pregunta aparecen en cada nota, sin tildes
y recortadas (por eso «examen» encuentra «exámenes»). Si preguntas «¿quién me
debe?» y tu nota dice «le presté 100 soles a Marco», no hay ninguna palabra en
común. Para una persona es lo mismo; para una búsqueda por palabras, no.

Por eso antes de buscar se le pide al modelo palabras relacionadas, y se busca
también con ellas. Valen la mitad que las tuyas: lo que escribiste manda. La
respuesta te muestra cuáles usó:

```
uv run cerebro preguntar "¿quién me debe?"

Marco te debe cien soles [1].

Salió de estas notas:
  [1] 2026-11-27  Préstamo a Marco  (40-Personal)

También busqué: debería, me lo pidió, se le debía, el presté, la cobré, lo vendí, otro, ahora
```

El modelo solo propone palabras para buscar. La respuesta sigue saliendo de tus
notas, y si ninguna sirve, sigue diciendo que no lo tiene.

**El límite que queda:** las palabras las propone un modelo chico y a veces no
acierta (mira «otro» y «ahora» en el ejemplo). Si no encuentra algo que sabes
que anotaste, pregunta con las palabras que usarías al anotar. La solución de
fondo es buscar por significado, con *embeddings*; este kit todavía no lo hace.
El código de este paso está en `cerebro/preguntar.py`, en la función `ampliar`.

## Paso 6: la página web

Lo mismo que los pasos 3 y 5, pero con botones. Igual en PowerShell y en bash:

```
uv run cerebro web
```

Se abre el navegador en <http://127.0.0.1:8765>. La terminal se queda ocupada
mientras la página está viva; para apagarla, Ctrl+C.

| En la página | Qué hace | Equivale a |
|---|---|---|
| Pestaña «Anotar», botón «Guardar nota» | Guarda lo que escribiste y muestra las notas que salieron, cada una con su carpeta | `cerebro anotar` |
| El botón redondo del micrófono | Graba tu voz, la transcribe en tu laptop y la guarda | `cerebro escuchar` |
| Pestaña «Preguntar» | Responde con tus notas y dice de cuál salió cada dato | `cerebro preguntar` |
| Interruptor «Usar IA» | Apagado, solo guarda en la entrada, sin ordenar. Lo ordenas después con `uv run cerebro ordenar` | `cerebro anotar --sin-ia` |

**El interruptor es de ese navegador, no de todo el kit.** Apagarlo en el
celular no lo apaga en la laptop ni en la terminal: cada navegador recuerda el
suyo. La terminal siempre ordena con IA, salvo que se lo pidas:

```
uv run cerebro anotar --sin-ia "esto solo se guarda, lo ordeno después"
uv run cerebro estado
uv run cerebro ordenar
```

Lo que sí comparten todos es la carpeta. Lo que guardaste sin ordenar desde el
celular aparece en `estado` como «Sin ordenar», y `ordenar` lo procesa igual que
si lo hubieras anotado con IA: mismo corte, mismas carpetas.

El micrófono necesita lo mismo que `escuchar`: `uv sync --all-extras` y ffmpeg.

**No es una caja negra.** Son dos archivos y los puedes leer:

- `web/index.html`: toda la página, con su diseño y su JavaScript, en un solo
  archivo. Cuando pulsas un botón le manda al programa un mensaje como
  `{"accion": "nota", "texto": "..."}`.
- `cerebro/servidor.py`: un servidor web de los que trae Python. Entrega la
  página, recibe ese mensaje, llama a la misma función que usa la terminal y
  devuelve las notas.

El servidor solo escucha en tu propia laptop (`127.0.0.1`): nadie más en tu red
puede abrir la página ni escribir en tu cerebro. Por eso aquí no pide clave.

### La página desde tu celular

El celular no puede entrar a `127.0.0.1` (esa dirección es «mi propia laptop»),
y además el navegador solo presta el micrófono a páginas con HTTPS. Las dos
cosas se resuelven con un **túnel**: un programa que le pide a un servicio de
internet una dirección `https://...` temporal y reenvía a tu laptop todo lo que
llega ahí. Tus notas siguen en tu laptop; el túnel solo las deja pasar.

Hace falta instalar el programa del túnel, `cloudflared` (gratis, sin cuenta), y
la librería que dibuja el QR. En Windows (PowerShell):

```powershell
winget install Cloudflare.cloudflared
uv sync --all-extras
```

En Mac (bash):

```bash
brew install cloudflared
uv sync --all-extras
```

En Linux, `cloudflared` se instala con las instrucciones de su página:
<https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/downloads/>

Después de instalar `cloudflared`, abre una terminal nueva. Y luego, igual en
PowerShell y en bash:

```
uv run cerebro web --celular
```

La terminal muestra una dirección, una clave y un QR. Apunta la cámara del
celular al QR y la página se abre ya con la clave puesta.

```
En el celular abre:  https://palabras-al-azar.trycloudflare.com
Clave:               581f80cf
```

Tres cosas que conviene saber:

- **La dirección es pública.** Mientras la página esté prendida, quien tenga la
  dirección y la clave puede leer y escribir en tu cerebro. Por eso en este modo
  sí hay clave, y se inventa una nueva cada vez.
- **Se apaga con Ctrl+C.** Al apagar, la dirección y la clave dejan de servir.
- **Necesita internet** en la laptop y en el celular, aunque estén en redes
  distintas. El resto del kit sigue funcionando sin internet.

## Paso 7: abrirlo en Obsidian

1. Instala Obsidian: <https://obsidian.md>. Es gratis.
2. Elige **«Abrir carpeta como bóveda»** (no «Crear bóveda nueva»).
3. Elige la carpeta **`mi-cerebro`**, la que está dentro de `micerebro`. No
   elijas `micerebro`: esa tiene el código, no tus notas.

Vas a ver tus dominios como carpetas y las propiedades arriba de cada nota. Lo
que anotes con `cerebro` o con la página aparece ahí al momento.

**Para ver el grafo** (los puntos unidos por líneas): pulsa `Ctrl+G` en Windows
y Linux o `Cmd+G` en Mac. También está en la paleta de órdenes (`Ctrl+P`),
escribiendo «grafo». Cada punto es una nota y cada línea es un enlace: los de
la sección «Relacionadas», el de `origen` hacia su entrada, y los del índice,
que enlaza a todas. Con dos o tres notas el grafo se ve casi vacío: para verlo
lleno, abre el cerebro de Luis (más abajo).

**Los colores.** Al crear tu cerebro, el programa deja en
`mi-cerebro/.obsidian/graph.json` un color por dominio: las notas de Estudio de
un color, las de Finanzas de otro. Si ya tenías ese archivo no lo toca. Para
cambiarlos, en el grafo abre el engranaje y entra a «Grupos»: cada grupo es una
búsqueda como `path:"10-Estudio"` con su color. Si en tu versión de
Obsidian no aparecen, créalos ahí mismo a mano.

«Conectar Obsidian Sync» es otra cosa: el servicio de pago de Obsidian para
sincronizar entre equipos. No hace falta para nada de este manual.

## Todas las órdenes

| Orden | Qué hace |
|---|---|
| `uv run cerebro crear` | Las preguntas y la carpeta armada |
| `uv run cerebro anotar "texto"` | Guarda y ordena un texto. También `--archivo notas.txt` |
| `uv run cerebro escuchar audio.m4a` | Transcribe un audio y lo ordena |
| `uv run cerebro preguntar "..."` | Responde solo con tus notas y dice de cuál salió cada dato |
| `uv run cerebro chat` | Varias preguntas seguidas |
| `uv run cerebro web` | La página para anotar y preguntar. Otro puerto: `--puerto 9000`. Para el celular: `--celular` |
| `uv run cerebro ordenar` | Ordena lo que se guardó con la IA apagada |
| `uv run cerebro estado` | Dónde está tu cerebro, qué IA usa y cuántas notas hay |
| `uv run cerebro indice` | Rehace el índice (por si moviste notas a mano) |

Sin uv también funciona, porque el kit no depende de nada: `python -m cerebro
crear` (en Mac y Linux, `python3 -m cerebro crear`).

## Un cerebro lleno para mirar: Luis

En `luis/` hay un ejemplo con 110 notas escritas a mano. Luis Martínez es un
personaje inventado: 22 años, noveno ciclo de Ingeniería de Sistemas,
practicante de backend. Sirve para ver cómo se ve un cerebro con meses de uso
sin tener que llenarlo. Se arma sin IA, en un segundo. Igual en PowerShell y en
bash:

```
uv run python luis/generar.py
cd luis
uv run cerebro estado
uv run cerebro preguntar "¿cuándo entrego el capítulo dos de la tesis?"
cd ..
```

Para usar la página con el cerebro de Luis, corre `uv run cerebro web` estando
dentro de `luis/`.

Las órdenes leen el `cerebro.json` de la carpeta donde las corres. Dentro de
`luis/` trabajas con el cerebro de Luis (`luis/cerebro-de-luis`); en la raíz,
con el tuyo (`mi-cerebro`). No se mezclan.

Para verlo en Obsidian: «Abrir carpeta como bóveda», eliges
`luis/cerebro-de-luis` y pulsas `Ctrl+G`. Son 110 notas y 680 enlaces: 238 entre
notas parecidas, y el resto son los de cada nota a su entrada y los del índice.

## Los otros dos modos: tus notas en la nube

Este manual cubre el modo local. El mismo programa corre de dos maneras más,
cada una con su manual. Hazlas después de tener el modo local andando.

| Modo | Qué cambia | Cuesta | Manual |
|---|---|---|---|
| Híbrido | Tus notas se copian a un bucket de S3 tuyo. La IA sigue en tu laptop | Centavos al mes | [hibrido/README.md](hibrido/README.md) |
| Todo en AWS | Una página para anotar y preguntar desde el celular. La IA es Amazon Bedrock | Cerca de 2 dólares al mes con uso diario | [aws/README.md](aws/README.md) |

En los dos, lo que hay que crear en AWS se crea a mano en la consola, paso a
paso, para que veas cada pieza: no hay nada que se cree solo. Los pasos de la
consola todavía no se recorrieron a mano uno por uno; cada manual dice qué se
probó y qué no.

## Lo opcional se instala una sola vez

La voz, el QR del celular y la nube usan librerías que el modo local no
necesita. Se instalan todas juntas con una orden:

```
uv sync --all-extras
```

Hazlo así y no de a una. `uv sync --extra voz` instala la voz pero **quita** las
demás, porque `uv sync` deja la carpeta exactamente con lo que le nombras. Lo
mismo pasa si después corres `uv sync` a secas: se van todas. Si un día el
programa te dice que falta una librería que ya habías instalado, es eso:
vuelve a correr `uv sync --all-extras`.

## Qué se probó y qué no

Probado el 2026-11-27 en una laptop con Windows 10, con Python 3.14, uv 0.13
y el modelo `qwen3.5:4b-q4_K_M`, siguiendo este manual desde una carpeta recién
creada, en PowerShell y en bash sobre Windows (Git Bash y MSYS2):

- `uv sync`, `crear` (con preguntas y con archivo), `anotar`, `preguntar` y
  `estado`. Anotar tardó entre 5 y 20 segundos y preguntar entre 1 y 5, con el
  modelo ya despierto. La primera orden después de prender la laptop tarda más,
  porque Ollama tiene que cargar el modelo.
- La página, pulsando sus botones en un navegador a 390 px de ancho: guardar una
  nota (salieron 2 notas, cada una en su carpeta), preguntar (con su cita) y el
  aviso cuando Ollama está apagado.
- El camino del audio de la página (guardar el archivo, transcribir con Whisper
  y ordenar: 21 segundos para un audio de 8), mandándole un archivo de audio.
- Grabar con el micrófono desde el botón de la página, hablando en español:
  Whisper transcribió bien.
- Escribir tildes al responder las preguntas de `crear` («Música» quedó como
  `20-Música`).
- El cerebro de Luis: `generar.py`, `estado`, `preguntar`, y que sus 680
  enlaces apuntan a notas que existen.
- La búsqueda con palabras relacionadas, con 8 preguntas: encontró «¿quién me
  debe?» y «¿cuánta plata llevo juntada para la compu?», y respondió «no lo
  tengo» a lo que no estaba en las notas. Suma entre 1 y 2 segundos por
  pregunta.
- `web --celular` en Windows: abrió el túnel, mostró dirección, clave y QR, la
  dirección `https` respondió desde fuera, y sin la clave rechazó los pedidos.

No probado:

- Abrir esa dirección en un celular de verdad y grabar con su micrófono. Se
  probó la dirección con un programa, no con un teléfono.
- macOS y Linux, incluida la instalación de `cloudflared` con `brew`.

## De dónde sale la idea

- **Niklas Luhmann** (sociólogo, 1927 a 1998) escribió más de 70 libros con un
  fichero de unas 90,000 tarjetas enlazadas entre sí. Es el método Zettelkasten.
- **Tiago Forte** le puso el nombre que usamos hoy: *Building a Second Brain*
  (curso desde 2017, libro en 2022).
- **Andrej Karpathy** publicó en abril de 2026 la idea de un «LLM Wiki»: una
  carpeta con las fuentes que nadie toca, una wiki en Markdown que escribe el
  modelo, un archivo de reglas, un índice y un registro.
  <https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f>

Este kit toma esa estructura y le cambia una regla: aquí la IA ordena, no
reescribe.
