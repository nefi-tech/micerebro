"""Deja listos los archivos que vas a subir a AWS a mano.

No crea nada en AWS: solo escribe archivos en `aws/salida/`. Tú los subes por
la consola, siguiendo `aws/README.md`.

    uv run python aws/empaquetar.py --notas mi-cerebro-notas-ana --web mi-cerebro-web-ana
    uv run python aws/empaquetar.py --url https://abc123.lambda-url.us-east-1.on.aws/

La primera orden escribe:

    funcion.zip         el programa: `funcion.py` y el paquete `cerebro`
    permisos.json       lo que la función puede hacer, y nada más
    cors-notas.json     deja que la página suba el audio a tu bucket de notas
    politica-web.json   deja que cualquiera lea la página (solo la página)
    origen.txt          la dirección desde donde se abre la página

La segunda, cuando la función ya tiene dirección, escribe `index.html`: la
misma página de `web/`, pero hablándole a tu función.
"""

from __future__ import annotations

import argparse
import json
import sys
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
SALIDA = AQUI / "salida"
LOCAL = 'const API = "/api";'


def guardar(nombre: str, contenido: str | dict | list) -> None:
    if not isinstance(contenido, str):
        contenido = json.dumps(contenido, ensure_ascii=False, indent=2)
    (SALIDA / nombre).write_text(contenido + "\n", encoding="utf-8", newline="\n")
    print(f"  aws/salida/{nombre}")


def el_zip() -> None:
    """Lambda recibe el programa como un zip: `funcion.py` arriba y el paquete en su carpeta."""
    with zipfile.ZipFile(SALIDA / "funcion.zip", "w", zipfile.ZIP_DEFLATED) as archivo:
        archivo.write(AQUI / "funcion.py", "funcion.py")
        for modulo in sorted((RAIZ / "cerebro").glob("*.py")):
            archivo.write(modulo, f"cerebro/{modulo.name}")
    print("  aws/salida/funcion.zip")


def los_permisos(notas: str, web: str, region: str) -> None:
    origen = f"https://{web}.s3.{region}.amazonaws.com"
    bucket = f"arn:aws:s3:::{notas}"
    guardar("permisos.json", {
        "Version": "2012-10-17",
        "Statement": [
            {"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject"], "Resource": f"{bucket}/*"},
            {"Effect": "Allow", "Action": "s3:ListBucket", "Resource": bucket},
            {"Effect": "Allow", "Action": ["transcribe:StartTranscriptionJob", "transcribe:GetTranscriptionJob"], "Resource": "*"},
            {"Effect": "Allow", "Action": "bedrock:InvokeModel", "Resource": "*"},
            {"Effect": "Allow", "Action": ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"], "Resource": "*"},
        ],
    })
    guardar("cors-notas.json", [
        {"AllowedOrigins": [origen], "AllowedMethods": ["PUT"], "AllowedHeaders": ["*"], "MaxAgeSeconds": 3600},
    ])
    guardar("politica-web.json", {
        "Version": "2012-10-17",
        "Statement": [
            {"Effect": "Allow", "Principal": "*", "Action": "s3:GetObject", "Resource": f"arn:aws:s3:::{web}/*"},
        ],
    })
    guardar("origen.txt", origen)


def la_pagina(url: str) -> None:
    if not url.startswith("https://"):
        raise SystemExit("La dirección de la función empieza con https://. Cópiala completa de la consola de Lambda.")
    pagina = (RAIZ / "web" / "index.html").read_text(encoding="utf-8")
    if LOCAL not in pagina:
        raise SystemExit(f"No encontré la línea {LOCAL} en web/index.html. ¿La cambiaste?")
    guardar("index.html", pagina.replace(LOCAL, f"const API = {json.dumps(url)};").rstrip("\n"))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    opciones = argparse.ArgumentParser(description="Deja en aws/salida lo que vas a subir a AWS a mano.")
    opciones.add_argument("--notas", help="el nombre de tu bucket de notas")
    opciones.add_argument("--web", help="el nombre de tu bucket de la página")
    opciones.add_argument("--region", default="us-east-1")
    opciones.add_argument("--url", help="la dirección de tu función (Function URL)")
    pedido = opciones.parse_args()
    if bool(pedido.notas) != bool(pedido.web):
        raise SystemExit("Los dos buckets van juntos: --notas y --web.")
    if not (pedido.notas or pedido.url):
        raise SystemExit("Dime los buckets (--notas y --web) o la dirección de la función (--url). Mira aws/README.md.")

    SALIDA.mkdir(exist_ok=True)
    print("Listo para subir:")
    if pedido.notas:
        el_zip()
        los_permisos(pedido.notas, pedido.web, pedido.region)
    if pedido.url:
        la_pagina(pedido.url)


if __name__ == "__main__":
    main()
