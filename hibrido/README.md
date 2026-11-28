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

**Si ya tenías credenciales de AWS en tu laptop**, esa orden las pisa. Guarda
estas con un nombre aparte, que se llama perfil:

```
aws configure --profile mi-cerebro
```

Y en el paso 3 pon ese nombre en `perfil`. Para ver los perfiles que tienes:
`aws configure list-profiles`.

Ese usuario puede leer, escribir y listar en tu bucket. No puede borrar, ni
ver otros buckets, ni crear nada. Si la clave se filtra, lo peor que pasa es
que alguien lea o agregue notas: bórrala en IAM y crea otra.

## Paso 3: dile al programa cuál es tu bucket

Abre `cerebro.json`, en la raíz del repositorio, y cambia estas líneas:

```json
{
  "almacen": "hibrido",
  "ruta": "mi-cerebro",
  "bucket": "mi-cerebro-notas-ana2026",
  "region": "us-east-1",
  "perfil": ""
}
```

Deja las demás como están. Qué significa cada una:

| Línea | Qué poner |
|---|---|
| `almacen` | `hibrido`: todo lo que anotes se escribe en tu carpeta y también en tu bucket |
| `bucket` | El nombre de tu bucket |
| `perfil` | Vacío usa tus credenciales de por defecto. Si las guardaste con `--profile mi-cerebro`, pon `mi-cerebro` |

Los tres valores de `almacen`:

| Valor | Dónde escribe | Dónde lee |
|---|---|---|
| `carpeta` | Solo tu carpeta (modo local) | Tu carpeta |
| `hibrido` | Tu carpeta y tu bucket | Tu carpeta |
| `s3` | Solo tu bucket | Tu bucket |

Comprueba que quedó bien:

```
uv run cerebro estado
```

Debe decir `Almacén: la carpeta ... y el bucket s3://...`.

## Paso 4: sube lo que ya tenías

```
uv run cerebro subir
```

Copia tu carpeta al bucket: las notas, la entrada y la estructura. Solo sube
lo que falta o cambió, y no borra nada. Míralo en la consola de S3: son las
mismas carpetas que ves en tu laptop.

Esto se hace una vez. Desde aquí, cada nota nueva se copia sola.

## Paso 5: úsalo como siempre

Con `almacen` en `hibrido`, todas las maneras de anotar escriben en los dos
lados:

- `uv run cerebro anotar "..."`
- `uv run cerebro web`, la página en tu laptop
- `uv run cerebro web --celular`, la misma página desde tu teléfono

Anota algo y mira la consola de S3: aparece en `00-Entrada/` y en su carpeta.

Si no hay internet, la nota queda en tu carpeta y el programa avisa: «no pude
copiar al bucket». No se pierde nada. Cuando vuelva el internet, corre
`uv run cerebro subir` y se empareja.

La configuración se lee al arrancar. Si cambias `cerebro.json` con la página
abierta, cierra el programa (`Ctrl+C`) y vuelve a correr `uv run cerebro web`.

## Paso 6: tráelo en otra máquina

```
uv run cerebro bajar
```

Copia del bucket a tu carpeta lo que falta o cambió. Es lo que corres en otra
computadora (con el repositorio, sus credenciales y el mismo `cerebro.json`), o
después de anotar por la página de AWS.

## Con la página de AWS

Hay dos páginas distintas y conviene no confundirlas:

| Página | Dónde corre | Necesita tu laptop prendida |
|---|---|---|
| `uv run cerebro web --celular` | En tu laptop, y tu teléfono entra por un túnel | Sí |
| La de `aws/README.md` | En AWS: un archivo en S3 y una función Lambda | No |

Este manual no sube ninguna página a S3: eso lo hace `aws/README.md`. Si la
armas con el mismo bucket de notas, las dos se juntan: lo que anotas desde el
celular con la laptop apagada cae en el bucket, y con `bajar` lo traes.

Si en la página de AWS anotas con la IA apagada, el texto queda en
`00-Entrada/` del bucket sin ordenar. Para ordenarlo con el modelo de tu
laptop, tráelo y ordénalo:

```
uv run cerebro bajar
uv run cerebro ordenar
```

`ordenar` le pasa las frases numeradas a tu Ollama y escribe las notas en tu
carpeta y en el bucket.

## Lo que no hace

- **Sube solo, no baja solo.** Lo que anotas en la laptop va al bucket al
  momento. Lo que entra al bucket por otro lado (la página de AWS, otra
  máquina) lo traes tú con `bajar`.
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

- Probado el 2026-11-28 en la laptop, con un bucket simulado: con `almacen` en
  `hibrido`, `anotar` escribe en la carpeta y en el bucket; si el bucket falla,
  avisa y la nota queda en la carpeta; un perfil que no existe da un mensaje
  claro.
- Probado el 2026-11-28 por el autor contra un bucket real: `bajar`, `estado`
  y `anotar` escribiendo en el bucket.
- **No probado contra un bucket real: el valor `hibrido`** (se agregó después
  de esa prueba), ni `perfil` con un perfil con nombre.
- Los pasos de la consola (crear el usuario y su clave) no se recorrieron uno
  por uno. Si un paso no coincide con lo que ves, abre un issue.
