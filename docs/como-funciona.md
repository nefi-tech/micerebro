# Cómo funciona por dentro

El detalle de lo que el `README.md` cuenta en corto: qué instala cada orden,
cómo se arma la estructura, qué pasa con un texto desde que entra hasta que
queda en notas, y cómo se responde una pregunta.

## Qué instala `uv sync` y qué es Ollama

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
| `anotar` | Una de las órdenes del programa. Están todas en el `README.md` |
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

## Dónde quedaron tus respuestas y cómo cambiarlas

Lo que respondiste en `crear` queda guardado dentro de tu cerebro, en
**`mi-cerebro/90-Sistema/estructura.json`**. No se guarda en
`ejemplos/respuestas.json`: ese archivo es solo la plantilla.

Para agregar, quitar o renombrar carpetas (un curso nuevo, un trabajo nuevo),
edita ese archivo y pásaselo a `crear`. Igual en PowerShell y en bash:

```
uv run cerebro crear --respuestas mi-cerebro/90-Sistema/estructura.json
```

No pisa tus notas: solo actualiza la estructura y las reglas, y crea las
carpetas nuevas. Ten presente:

- **Un dominio nuevo recibe el siguiente número libre**, lo pongas donde lo
  pongas en el archivo. Si ya tienes `10-`, `20-`, `30-` y `40-`, el nuevo será
  `50-`. Los que ya existían conservan su carpeta, que está en el campo
  `"carpeta"`. Al agregar uno, no escribas ese campo: lo pone el programa.
- **No borra ni mueve.** Si renombras un interés, la carpeta vieja se queda
  (bórrala a mano si está vacía) y las notas viejas no se mudan solas.
- **Para qué es cada dominio** está en el campo `"para"`. La IA lo lee al
  elegir carpeta, así que escríbelo claro.

**Si recién empiezas y te salió mal** (por ejemplo, pusiste frases en vez de
nombres), lo más simple es borrar la carpeta `mi-cerebro` y el archivo
`cerebro.json`, y correr `crear` otra vez.

## Qué pasa con lo que anotas

Con el ejemplo de anotar del `README.md`:

**1. Tu texto entra tal cual a `00-Entrada/`.** Antes de que ninguna IA lo
toque, se guarda completo, con la fecha y el medio (texto o voz). Esa carpeta
nunca se edita: es tu respaldo de lo que dijiste.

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
de tus frases, no de la respuesta de la IA. Las frases de una misma nota se
unen con un espacio (o con una línea en blanco, si venían en párrafos), así que
los saltos de línea pueden cambiar; la copia exacta de lo que escribiste es la
de `00-Entrada/`. Por eso no puede inventar ni
«mejorar» nada. Si la IA no responde (Ollama apagado, por ejemplo), no se
escribe ninguna nota: tu texto queda en `00-Entrada/`, pendiente, y
`uv run cerebro ordenar` lo retoma. Si la IA responde algo que no sirve, se le
pregunta una vez más; si insiste, el texto entero va a `05-Bandeja/`.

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
no te gusta dónde cayó una nota, muévela desde Obsidian, que corrige los enlaces. Lo que el modelo no puede hacer
es cambiar tus palabras.

**Si dice que la IA no respondió**, casi seguro Ollama está apagado (qué es
Ollama está más arriba). Ábrelo, o corre `ollama ps` en la terminal, que lo
despierta, y después `uv run cerebro ordenar`: lo que anotaste sigue guardado.

**Si las notas caen en carpetas que no tienen sentido**, revisa los nombres de
tus carpetas: la IA elige leyendo el nombre de cada carpeta y para qué es su
dominio (el campo `para` de `estructura.json`, que puedes editar).

**Cuánto acierta.** Con `ejemplos/apuntes.txt` (30 notas), en tres corridas
seguidas dejó entre 24 y 25 en la carpeta esperada y entre 5 y 6 en una
discutible, y no fueron las mismas cada vez. Es lo que da un modelo de 3 GB en
una laptop. Lo que nunca cambió fue el texto de las notas.

## Cómo se responde una pregunta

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

## La página por dentro

Son dos archivos y los puedes leer:

- `web/index.html`: toda la página, con su diseño y su JavaScript, en un solo
  archivo. Cuando pulsas un botón le manda al programa un mensaje como
  `{"accion": "nota", "texto": "..."}`.
- `cerebro/servidor.py`: un servidor web de los que trae Python. Entrega la
  página, recibe ese mensaje, llama a la misma función que usa la terminal y
  devuelve las notas.

El servidor solo escucha en tu propia laptop (`127.0.0.1`): nadie más en tu red
puede abrir la página ni escribir en tu cerebro. Por eso aquí no pide clave.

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
