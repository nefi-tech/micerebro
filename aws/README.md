# Tu cerebro en AWS: anota desde el celular

Con esto abres una página en tu teléfono, escribes o hablas, y la nota queda
ordenada en un bucket tuyo. Es el mismo programa de tu laptop, puesto en AWS.

Todo se crea a mano, en la consola de AWS, para que veas cada pieza. No hay
nada que se cree solo. Son cuatro piezas:

| Pieza | Qué es | Para qué |
|---|---|---|
| Bucket de notas | Una carpeta en la nube (S3), privada | Ahí viven tus notas y tus audios |
| Bucket de la página | Otro bucket, con un solo archivo | Guarda `index.html`, la página que abres en el celular |
| Función Lambda | Tu programa, que AWS enciende solo cuando lo llaman | Guarda, ordena y responde |
| Rol de IAM | Una lista de permisos | Dice qué puede tocar la función, y nada más |

La función usa dos servicios más, que no hay que crear: **Transcribe** (pasa tu
voz a texto) y **Bedrock** (el modelo que ordena y responde).

Haz primero el modo local (el `README.md` de la raíz). Este manual da por
hecho que ya tienes el repositorio, `uv` y tu cerebro creado.

## Antes de empezar: la plata

- **Cuánto cuesta.** Con 20 notas y 10 preguntas al día, la mitad por voz,
  sale cerca de 1.90 dólares al mes: 0.88 de Bedrock (Nova 2 Lite), 0.90 de
  Transcribe (150 minutos) y 0.12 de S3. Lambda queda en cero. Es un cálculo
  con los precios oficiales de `us-east-1` leídos el 2026-11-27, no una
  factura. Si no usas la voz ni la IA, son centavos.
- **Pon una alarma antes de crear nada.** En la consola busca «Budgets», crea
  un presupuesto de costo mensual de 1 dólar y pon tu correo. Si algo se sale
  de lo esperado, te enteras ese día y no a fin de mes.
- **Necesitas una cuenta de AWS** y entrar a la consola con un usuario que
  pueda crear buckets, roles y funciones. Si es tu cuenta personal recién
  creada, sirve.
- Trabaja siempre en la misma región. Este manual usa **us-east-1** (Norte de
  Virginia): mírala arriba a la derecha en la consola antes de cada paso.

## Paso 1: elige dos nombres

Los nombres de bucket son únicos en todo el mundo, así que ponles algo tuyo.
Solo minúsculas, números y guiones. Por ejemplo:

- notas: `mi-cerebro-notas-ana2026`
- página: `mi-cerebro-web-ana2026`

En lo que sigue, donde veas esos dos nombres, pon los tuyos.

## Paso 2: arma los archivos que vas a subir

En la carpeta del repositorio. Igual en PowerShell y en bash:

```
uv run python aws/empaquetar.py --notas mi-cerebro-notas-ana2026 --web mi-cerebro-web-ana2026
```

Esto no toca AWS. Solo escribe cinco archivos en `aws/salida/`:

| Archivo | Qué es | En qué paso lo usas |
|---|---|---|
| `funcion.zip` | El programa: `aws/funcion.py` y el paquete `cerebro` | 5 |
| `permisos.json` | Lo que la función puede hacer | 4 |
| `cors-notas.json` | Deja que la página suba el audio a tu bucket de notas | 3 |
| `politica-web.json` | Deja que cualquiera lea la página, y solo la página | 3 |
| `origen.txt` | La dirección desde donde se abre la página | 3 y 6 |

Ábrelos con un editor: son texto y se entienden. `permisos.json` es la parte
que más te van a preguntar en una entrevista: la función puede leer y escribir
en **tu** bucket de notas, pedir transcripciones, llamar a un modelo y escribir
su registro. No puede borrar nada ni tocar otro bucket.

## Paso 3: los dos buckets

En la consola, entra a **S3** y pulsa «Create bucket».

**El de notas** (`mi-cerebro-notas-ana2026`):

1. Pon el nombre y deja todo como viene. «Block all public access» se queda
   marcado: este bucket es privado.
2. Créalo. Entra al bucket, pestaña «Permissions», baja hasta «Cross-origin
   resource sharing (CORS)», pulsa «Edit», pega el contenido de
   `cors-notas.json` y guarda. Sin esto el celular no puede subir el audio.

**El de la página** (`mi-cerebro-web-ana2026`):

1. Pon el nombre. En «Block Public Access», desmarca «Block all public access»
   y deja marcadas solo las dos casillas que hablan de «access control lists
   (ACLs)». Acepta el aviso.
2. Créalo. Entra al bucket, pestaña «Permissions», «Bucket policy», «Edit»,
   pega el contenido de `politica-web.json` y guarda.

Este segundo bucket queda público a propósito: solo va a tener la página, que
no guarda ningún dato. Tus notas están en el otro. No actives «Static website
hosting»: esa opción no tiene HTTPS, y sin HTTPS el celular no deja usar el
micrófono.

## Paso 4: el rol (los permisos de la función)

1. En la consola entra a **IAM**, «Roles», «Create role».
2. «Trusted entity type»: «AWS service». «Use case»: «Lambda». Siguiente.
3. No marques ninguna política. Siguiente.
4. Nombre: `mi-cerebro-funcion`. Crea el rol.
5. Abre el rol que creaste. En «Permissions», «Add permissions», «Create
   inline policy». Cambia a la vista «JSON», borra lo que hay, pega el
   contenido de `permisos.json`. Siguiente, nombre `cerebro`, crea la política.

## Paso 5: la función

1. En la consola entra a **Lambda**, «Create function», «Author from scratch».
2. Nombre: `mi-cerebro`. «Runtime»: **Python 3.13**.
3. En «Change default execution role» elige «Use an existing role» y busca
   `mi-cerebro-funcion`. Crea la función.
4. En la pestaña «Code», «Upload from», «.zip file», y sube
   `aws/salida/funcion.zip`.
5. Más abajo, en «Runtime settings», «Edit», pon en «Handler»:
   `funcion.handler`.
6. Pestaña «Configuration», «General configuration», «Edit»: memoria **512
   MB** y «Timeout» **5 min 0 sec**. Guarda. (Transcribir un audio largo tarda;
   con los 3 segundos que vienen por defecto se corta.)
7. Pestaña «Configuration», «Environment variables», «Edit». Agrega estas:

| Nombre | Valor |
|---|---|
| `CEREBRO_ALMACEN` | `s3` |
| `CEREBRO_BUCKET` | `mi-cerebro-notas-ana2026` (tu bucket de notas) |
| `CEREBRO_REGION` | `us-east-1` |
| `CEREBRO_IA` | `bedrock` (o `ninguna` si solo quieres guardar) |
| `CEREBRO_VOZ` | `transcribe` |
| `CEREBRO_IDIOMA` | `es` |
| `CLAVE` | una clave tuya, de letras minúsculas y números, de 10 o más |
| `TZ` | `America/Lima` (para que la fecha de la nota sea la de tu reloj) |

La `CLAVE` es lo único que separa tu cerebro de cualquiera que tenga el enlace.
No uses una que ya uses en otro lado y no la subas a ningún repositorio.

## Paso 6: la dirección de la función

1. En la función, pestaña «Configuration», «Function URL», «Create function
   URL».
2. «Auth type»: «NONE». No es que quede abierta: la función pide tu `CLAVE` en
   cada llamada.
3. Abre «Additional settings» y marca «Configure cross-origin resource sharing
   (CORS)»:
   - «Allow origin»: el contenido de `origen.txt` (borra el `*` que viene).
   - «Allow headers»: `content-type` y `x-clave`.
   - «Allow methods»: `POST`.
4. Guarda y copia la «Function URL». Se ve como
   `https://abc123.lambda-url.us-east-1.on.aws/`.

## Paso 7: la página

Con la dirección que copiaste:

```
uv run python aws/empaquetar.py --url https://abc123.lambda-url.us-east-1.on.aws/
```

Sale `aws/salida/index.html`: es la misma página de `web/`, con una sola línea
cambiada, la que dice a dónde hablarle. Ábrela con un editor y busca
`const API` para verla.

En S3, entra a tu bucket de la página, «Upload», sube `index.html` y listo.

## Paso 8: pruébala

Abre en el celular (cambia el nombre por el de tu bucket de la página):

```
https://mi-cerebro-web-ana2026.s3.us-east-1.amazonaws.com/index.html
```

Pide la clave: es la que pusiste en `CLAVE`. Después:

1. Escribe una nota con dos temas y guárdala. Deben salir dos notas.
2. Pregunta algo que esté en esa nota.
3. Graba un audio corto. La primera vez el navegador pide permiso para el
   micrófono.

Tu bucket empieza vacío. Para que la función sepa en qué carpetas ordenar,
sube primero tu cerebro desde la laptop: mira `hibrido/README.md`, que explica
`uv run cerebro subir`. Sin eso lo que anotes se guarda en `00-Entrada/`, pero
la función no tiene carpetas donde ordenarlo.

## Si algo falla

| Lo que ves | Qué revisar |
|---|---|
| «La clave no es correcta» | La variable `CLAVE` de la función. La página le quita espacios y mayúsculas a lo que escribes: usa solo minúsculas y números |
| «La página no pudo hablar con el programa» | El CORS de la Function URL (paso 6): el origen tiene que ser igual a `origen.txt`, sin barra al final |
| Tarda 3 segundos y falla | El «Timeout» de la función (paso 5.6) |
| Un error que habla de `AccessDenied` y S3 | El nombre del bucket en `CEREBRO_BUCKET` y en `permisos.json` tiene que ser el mismo |
| Un error que habla de Bedrock o de `AccessDeniedException` | En la consola de Bedrock, mira que tu cuenta tenga acceso al modelo Amazon Nova 2 Lite. En cuentas nuevas la cuota puede venir en cero: hay que pedirla en «Service Quotas». Mientras tanto pon `CEREBRO_IA` en `ninguna` |
| El audio no sube | El CORS del bucket de notas (paso 3) |
| Quieres ver el error completo | En la función, pestaña «Monitor», «View CloudWatch logs» |

Con `CEREBRO_IA` en `ninguna` la página igual guarda y transcribe. Lo que
entra queda en `00-Entrada/` y lo ordenas después desde tu laptop, con tu
modelo local: `uv run cerebro ordenar` en modo híbrido.

## Cuando cambies el programa

Si cambias algo en `cerebro/` o en `aws/funcion.py`, vuelve a correr la primera
orden del paso 2 y sube el `funcion.zip` nuevo (paso 5.4). Si cambias
`web/index.html`, repite el paso 7.

## Para borrarlo todo

En este orden, en la consola:

1. Lambda: borra la función `mi-cerebro`.
2. IAM: borra el rol `mi-cerebro-funcion`.
3. S3: vacía y borra el bucket de la página.
4. S3: **antes** de borrar el bucket de notas, baja tus notas a la laptop
   (`uv run cerebro bajar`, en `hibrido/README.md`). Después vacíalo y bórralo.
5. CloudWatch, «Log groups»: borra `/aws/lambda/mi-cerebro`.

## Qué se probó y qué no

- Probado el 2026-11-28: `empaquetar.py` (las dos órdenes) y la función
  cargada desde `funcion.zip` en una laptop, con una carpeta en lugar del
  bucket y la IA apagada: la clave, el estado, guardar una nota, buscar y los
  errores.
- Probado el 2026-11-27 con las mismas piezas (dos buckets, el rol, la función
  con su dirección, Transcribe y Bedrock con Nova 2 Lite), pero creadas con
  Terraform para una demo y con una versión anterior de este programa: la
  página guardó, transcribió, ordenó y respondió.
- **No probado: estos pasos hechos a mano en la consola**, uno por uno. Están
  escritos a partir de lo que crea esa demo. Los nombres de los botones pueden
  variar si tu consola está en otro idioma o AWS los cambió. Si un paso no
  coincide con lo que ves, abre un issue en el repositorio.
- No probado: el botón de grabar desde un celular real.
