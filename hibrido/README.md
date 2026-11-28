# Modo híbrido: tus notas en la nube, la IA en tu laptop

En el modo local todo vive en tu laptop. En el híbrido cambia una sola cosa:
**tus notas se guardan también en un bucket de S3 tuyo**. La IA sigue siendo
el modelo de tu laptop (Ollama), así que no pagas por ella.

Sirve para tres cosas:

- **Respaldo.** Si se malogra la laptop, tus notas siguen en tu bucket.
- **Otra máquina.** Bajas tu cerebro en otra computadora y sigues ahí.
- **Ordenar lo del celular.** Si usas la página de AWS (`aws/README.md`) con
  la IA apagada, lo que anotas desde el teléfono queda guardado sin ordenar.
  Desde tu laptop lo ordenas con tu modelo local, gratis.

Cuesta centavos al mes: mil notas pesan menos que una foto.

Haz primero el modo local (el `README.md` de la raíz).

## Lo que necesitas

1. Una cuenta de AWS, con una alarma de presupuesto de 1 dólar (consola,
   «Budgets»). Ponla antes de crear nada.
2. La librería para hablar con S3. En la carpeta del repositorio:

```
uv sync --extra nube
```

   Ojo: `uv sync` deja instalado solo lo que le nombras. Si ya usabas la voz o
   el QR del celular, nómbralos también: `uv sync --extra nube --extra voz
   --extra celular`.
3. El programa de AWS para la terminal (AWS CLI), para guardar tus
   credenciales: <https://aws.amazon.com/cli/>.

## Paso 1: el bucket

Si ya hiciste `aws/README.md`, tu bucket de notas ya existe: usa ese y salta
al paso 2.

Si no: en la consola entra a **S3**, «Create bucket», ponle un nombre tuyo
(solo minúsculas, números y guiones, por ejemplo `mi-cerebro-notas-ana2026`),
deja marcado «Block all public access» y créalo. Queda privado.

## Paso 2: un usuario que solo pueda tocar ese bucket

Tu laptop necesita permiso para leer y escribir ahí. No uses tu usuario
principal: crea uno que solo sirva para esto.

1. Abre `hibrido/permisos.json` y cambia las dos veces que dice
   `TU-BUCKET-DE-NOTAS` por el nombre de tu bucket.
2. En la consola entra a **IAM**, «Users», «Create user». Nombre:
   `mi-cerebro-laptop`. No le des acceso a la consola. Siguiente.
3. «Attach policies directly», sin marcar ninguna. Crea el usuario.
4. Abre el usuario. En «Permissions», «Add permissions», «Create inline
   policy», vista «JSON», pega tu `permisos.json`. Nombre `cerebro`. Crea.
5. En «Security credentials», «Create access key», elige «Command Line
   Interface (CLI)». Te da dos valores: la clave de acceso y la clave secreta.
   La secreta se ve una sola vez.

Guárdalas en tu laptop. Igual en PowerShell y en bash:

```
aws configure
```

Te pide la clave de acceso, la secreta, la región (`us-east-1`) y el formato
(deja vacío). Quedan en tu carpeta de usuario, fuera del repositorio. Nunca
las pegues en un archivo del proyecto ni en un chat.

Ese usuario puede leer, escribir y listar en tu bucket. No puede borrar, ni
ver otros buckets, ni crear nada. Si la clave se filtra, lo peor que pasa es
que alguien lea o agregue notas: bórrala en IAM y crea otra.

## Paso 3: dile al programa cuál es tu bucket

Abre `cerebro.json`, en la raíz del repositorio, y pon el nombre en `bucket`:

```json
{
  "almacen": "carpeta",
  "ruta": "mi-cerebro",
  "bucket": "mi-cerebro-notas-ana2026",
  "region": "us-east-1"
}
```

Deja las demás líneas como están.

## Paso 4: sube tu cerebro

```
uv run cerebro subir
```

Copia tu carpeta al bucket: las notas, la entrada y la estructura. Solo sube
lo que falta o cambió, y no borra nada. Míralo en la consola de S3: son las
mismas carpetas que ves en tu laptop.

## Paso 5: tráelo de vuelta

```
uv run cerebro bajar
```

Copia del bucket a tu carpeta lo que falta o cambió. Es lo que corres en otra
máquina, o después de anotar desde el celular, para ver las notas nuevas en
Obsidian.

El día a día queda así: trabajas en tu laptop como siempre y, cuando quieras
respaldar, `subir`. Antes de abrir Obsidian después de usar el celular,
`bajar`.

## Ordenar desde la laptop lo que entró por el celular

Si en la página de AWS anotas con la IA apagada, el texto queda en
`00-Entrada/` del bucket, sin ordenar. Para ordenarlo con tu modelo local hay
que decirle al programa, solo por esa vez, que trabaje directo sobre el bucket.

PowerShell:

```powershell
$env:CEREBRO_ALMACEN = "s3"
uv run cerebro estado
uv run cerebro ordenar
Remove-Item Env:CEREBRO_ALMACEN
uv run cerebro bajar
```

bash:

```bash
CEREBRO_ALMACEN=s3 uv run cerebro estado
CEREBRO_ALMACEN=s3 uv run cerebro ordenar
uv run cerebro bajar
```

`estado` te dice cuántas entradas hay pendientes. `ordenar` las lee del
bucket, le pasa las frases numeradas a tu Ollama y escribe las notas en el
bucket. `bajar` las trae a tu carpeta.

Con `CEREBRO_ALMACEN=s3` también funcionan `anotar` y `preguntar`, leyendo y
escribiendo en el bucket. Es más lento que la carpeta, porque cada nota viaja
por internet.

## Lo que no hace

- **No sincroniza solo.** `subir` y `bajar` los corres tú.
- **No borra.** Si borras una nota en tu laptop, sigue en el bucket, y el
  próximo `bajar` la trae de vuelta. Para borrarla de verdad, bórrala también
  en la consola de S3.
- **No resuelve choques.** Si cambias la misma nota en dos lados, gana la
  última copia que corras. Para una persona con una laptop y un celular no
  suele pasar, porque el celular solo agrega notas.
- **Copia solo texto** (`.md` y `.json`). Los audios que grabaste se quedan
  donde se grabaron.

## Para dejar de usarlo

1. `uv run cerebro bajar`, para tener todo en tu laptop.
2. En S3, vacía y borra el bucket.
3. En IAM, borra el usuario `mi-cerebro-laptop`.

Tu carpeta local queda intacta y sigues en modo local.

## Qué se probó y qué no

- Probado el 2026-11-27 con una versión anterior de este mismo programa,
  contra un bucket de una demo: `subir`, `bajar`, y `ordenar` y `preguntar`
  trabajando directo sobre el bucket con el modelo de la laptop.
- **No probado con esta versión del repositorio contra un bucket**, ni los
  pasos de la consola (crear el usuario y su clave) hechos a mano uno por uno.
  El código de `subir`, `bajar` y del almacén S3 no cambió desde aquella
  prueba. Si un paso no coincide con lo que ves, abre un issue.
