"""La página web, en tu laptop: `uv run cerebro web`.

Es lo mismo que hacen las órdenes `anotar` y `preguntar`, pero con una página
delante. Son dos piezas:

1. Un servidor web chiquito (viene con Python: `http.server`) que entrega el
   archivo `web/index.html` cuando abres http://127.0.0.1:8765.
2. Una sola dirección, `/api`, a la que la página le manda un JSON con una
   `accion`. El servidor llama a la misma función que usa la terminal y
   devuelve el resultado en JSON.

    {"accion": "estado"}                                 cuántas notas hay y qué IA usa
    {"accion": "nota", "texto": "...", "con_ia": true}   guarda un texto (y lo ordena si con_ia)
    {"accion": "preguntar", "pregunta": "...", "con_ia": true}
    {"accion": "subida", "tipo": "audio/webm"}           dónde dejar un audio grabado
    {"accion": "audio", "clave": "...", "con_ia": true}  transcribe ese audio y lo guarda

El servidor solo escucha en 127.0.0.1: nadie más en tu red puede entrar. Por
eso aquí no hay clave.

Para usarla desde el celular: `uv run cerebro web --celular`. El navegador del
celular solo presta el micrófono a páginas con HTTPS, y tu laptop no tiene
HTTPS. Así que se abre un «túnel»: un programa aparte (cloudflared) le pide a
Cloudflare una dirección https://algo.trycloudflare.com y todo lo que llega ahí
lo reenvía a este servidor. Como esa dirección se puede abrir desde cualquier
parte de internet, en ese modo la página sí pide una clave, que se inventa de
nuevo cada vez.
"""

from __future__ import annotations

import dataclasses
import hmac
import json
import re
import secrets
import shutil
import subprocess
import threading
import time
import urllib.parse
import urllib.request
import uuid
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .almacen import abrir
from .config import Config
from .ia import ErrorDeIA
from .notas import ENTRADA, es_nota
from .ordenar import anotar, pendientes
from .preguntar import responder
from .voz import ErrorDeVoz, transcribir

PAGINA = Path(__file__).resolve().parent.parent / "web" / "index.html"
EXTENSIONES = {"audio/webm": ".webm", "audio/mp4": ".mp4", "audio/ogg": ".ogg", "audio/mpeg": ".mp3", "audio/wav": ".wav"}
AUDIO = re.compile(rf"^{ENTRADA}/audio/[\w -]+\.(webm|mp4|ogg|mp3|wav)$")
INTENTOS = 20  # claves malas que aguanta la página abierta al celular
MAXIMO = 50 * 1024 * 1024  # un audio de más de 50 MB no es una nota de voz


def _nota(nota) -> dict:
    return {
        "titulo": nota.titulo,
        "carpeta": nota.carpeta,
        "clave": nota.clave,
        "fecha": f"{nota.fecha:%Y-%m-%d}",
        "tags": nota.tags,
        "texto": nota.texto,
    }


class Cerebro:
    """Las acciones de la página. Cada una llama a lo mismo que la terminal."""

    def __init__(self, config: Config, clave: str = "") -> None:
        self.clave = clave  # vacía en tu laptop; con valor cuando se abre al celular
        self.fallos = 0  # cuántas claves malas llegaron
        if config.almacen not in ("carpeta", "hibrido"):
            raise ValueError('La página de tu laptop necesita tu carpeta: pon "almacen": "carpeta" o "hibrido" en cerebro.json.')
        self.con_ia = config
        self.sin_ia = dataclasses.replace(config, ia="ninguna")
        self.hay_ia = config.ia != "ninguna"
        self.almacen = abrir(config)
        self.raiz = Path(config.ruta).resolve()

    def _config(self, datos: dict) -> Config:
        """Con modelo solo si hay uno configurado y la página lo pidió."""
        if not (self.hay_ia and datos.get("con_ia")):
            return self.sin_ia
        if self.con_ia.ia == "ollama":
            # Si Ollama está apagado es mejor decirlo antes de guardar, para que
            # puedas elegir entre abrirlo o guardar sin ordenar.
            try:
                urllib.request.urlopen(self.con_ia.ia_url.rstrip("/") + "/api/tags", timeout=3).close()
            except OSError as error:
                raise ErrorDeIA(
                    "Ollama no está corriendo. Ábrelo y vuelve a intentar, o apaga «Usar IA» para solo guardar."
                ) from error
        return self.con_ia

    def _guardar(self, datos: dict, texto: str, medio: str) -> dict:
        config = self._config(datos)
        notas = anotar(config, self.almacen, texto, medio=medio)
        return {"notas": [_nota(nota) for nota in notas], "ordenado": config.ia != "ninguna"}

    def estado(self, datos: dict) -> dict:
        return {
            "notas": sum(1 for clave in self.almacen.listar() if es_nota(clave)),
            "pendientes": len(pendientes(self.almacen)),
            "almacen": self.almacen.describe(),
            "hay_ia": self.hay_ia,
            "ia": f"{self.con_ia.ia}: {self.con_ia.modelo_efectivo}" if self.hay_ia else "ninguna",
        }

    def nota(self, datos: dict) -> dict:
        texto = str(datos.get("texto", ""))
        if not texto.strip():
            raise ValueError("La nota está vacía.")
        return self._guardar(datos, texto, "texto")  # entra como se escribió, con sus espacios

    def preguntar(self, datos: dict) -> dict:
        respuesta = responder(self._config(datos), self.almacen, str(datos.get("pregunta", "")))
        return {
            "respuesta": respuesta.texto,
            "fuentes": [{"numero": numero, **_nota(nota)} for numero, nota in respuesta.citadas()],
            "apoyo": respuesta.apoyo,
        }

    def subida(self, datos: dict) -> dict:
        """Le dice a la página a qué dirección mandar el audio grabado."""
        tipo = str(datos.get("tipo", "audio/webm")).split(";")[0]
        if tipo not in EXTENSIONES:
            raise ValueError(f"No acepto este tipo de audio: {tipo}")
        clave = f"{ENTRADA}/audio/{time.strftime('%Y-%m-%d %H%M%S')} {uuid.uuid4().hex[:6]}{EXTENSIONES[tipo]}"
        enlace = "/subir?clave=" + urllib.parse.quote(clave)
        return {"clave": clave, "enlace": enlace, "tipo": tipo}

    def recibir_audio(self, clave: str, contenido: bytes) -> None:
        """El audio queda en `00-Entrada/audio/`, tal cual se grabó."""
        if not AUDIO.match(clave):
            raise ValueError("Esa clave no es un audio de la entrada.")
        self.almacen.escribir_bytes(clave, contenido)  # en modo híbrido, también al bucket

    def audio(self, datos: dict) -> dict:
        clave = str(datos.get("clave", ""))
        if not AUDIO.match(clave) or not (self.raiz / clave).is_file():
            raise ValueError("Esa clave no es un audio de la entrada.")
        self._config(datos)  # si el modelo está apagado, que avise antes de transcribir
        texto = transcribir(self.con_ia, str(self.raiz / clave))
        if not texto:
            raise ErrorDeVoz("El audio no tiene voz que se entienda.")
        return {"transcripcion": texto, **self._guardar(datos, texto, "voz")}


class Servidor(ThreadingHTTPServer):
    # Sin esto, en Windows dos páginas pueden prenderse en el mismo puerto sin
    # que ninguna avise, y los pedidos le llegan a la que no esperabas.
    allow_reuse_address = False


def _manejador(cerebro: Cerebro, propios: set[str]) -> type[BaseHTTPRequestHandler]:
    acciones = {
        "estado": cerebro.estado,
        "nota": cerebro.nota,
        "preguntar": cerebro.preguntar,
        "subida": cerebro.subida,
        "audio": cerebro.audio,
    }

    class Manejador(BaseHTTPRequestHandler):
        def log_message(self, formato: str, *valores: object) -> None:  # sin ruido en la terminal
            pass

        def _responder(self, codigo: int, cuerpo: bytes, tipo: str) -> None:
            self.send_response(codigo)
            self.send_header("content-type", tipo)
            self.send_header("content-length", str(len(cuerpo)))
            self.send_header("cache-control", "no-store")
            self.end_headers()
            self.wfile.write(cuerpo)

        def _json(self, codigo: int, datos: dict) -> None:
            self._responder(codigo, json.dumps(datos, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

        def _permitido(self) -> bool:
            """Quién puede escribir en tu cerebro.

            En tu laptop: solo la página que entrega este servidor (otra web
            abierta en tu navegador no). Abierto al celular: quien tenga la
            clave, que viaja en una cabecera y no en la dirección. Después de
            `INTENTOS` claves malas la página deja de aceptar claves."""
            if cerebro.clave:
                if cerebro.fallos >= INTENTOS:
                    return False
                dada = self.headers.get("x-clave", "")
                if hmac.compare_digest(dada.encode(), cerebro.clave.encode()):
                    return True
                cerebro.fallos += 1
                if cerebro.fallos == INTENTOS:
                    print(f"\n{INTENTOS} claves incorrectas: la página dejó de aceptar claves. Apágala (Ctrl+C) y vuelve a prenderla.")
                return False
            origen = self.headers.get("origin")
            return origen is None or origen in propios

        def _cuerpo(self) -> bytes:
            largo = int(self.headers.get("content-length") or 0)
            if largo > MAXIMO:
                raise ValueError("Es demasiado grande.")
            return self.rfile.read(largo)

        def do_GET(self) -> None:
            if self.path.split("?")[0] in ("/", "/index.html"):
                self._responder(200, PAGINA.read_bytes(), "text/html; charset=utf-8")
            else:
                self._json(404, {"error": "No existe."})

        def do_POST(self) -> None:
            if self.path != "/api":
                self._json(404, {"error": "No existe."})
                return
            if not self._permitido():
                if cerebro.clave:
                    self._json(401, {"error": self._sin_permiso()})
                else:
                    self._json(403, {"error": "Esta página solo se puede usar desde la misma laptop. Para el celular: uv run cerebro web --celular"})
                return
            try:
                datos = json.loads(self._cuerpo() or b"{}")
                if not isinstance(datos, dict):
                    raise ValueError("El pedido tiene que ser un objeto JSON.")
                accion = acciones.get(datos.get("accion", ""))
                if accion is None:
                    self._json(400, {"error": "No conozco esa acción."})
                    return
                inicio = time.perf_counter()
                resultado = accion(datos)
                resultado["segundos"] = round(time.perf_counter() - inicio, 1)
                self._json(200, resultado)
            except (ErrorDeIA, ErrorDeVoz, ValueError) as error:
                self._json(422, {"error": str(error)})
            except Exception as error:  # que un error inesperado no deje a la página esperando
                print(f"  Error al atender la página: {error!r}")
                self._json(500, {"error": "Algo falló en el programa. Mira la terminal donde corre la página."})

        def _sin_permiso(self) -> str:
            if cerebro.fallos >= INTENTOS:
                return "Demasiadas claves incorrectas. Apaga la página en la laptop y vuelve a prenderla."
            return "La clave no es correcta."

        def do_PUT(self) -> None:
            direccion = urllib.parse.urlsplit(self.path)
            campos = urllib.parse.parse_qs(direccion.query)
            if direccion.path != "/subir" or "clave" not in campos:
                self._json(404, {"error": "No existe."})
                return
            if not self._permitido():
                self._json(401, {"error": self._sin_permiso()})
                return
            try:
                cerebro.recibir_audio(campos["clave"][0], self._cuerpo())
                self._json(200, {})
            except ValueError as error:
                self._json(422, {"error": str(error)})

    return Manejador


def _tunel(puerto: int) -> tuple[subprocess.Popen, str]:
    """Abre el túnel con cloudflared y devuelve su dirección https."""
    programa = shutil.which("cloudflared")
    if not programa:
        raise ValueError(
            "Para el celular hace falta cloudflared. En Windows: winget install Cloudflare.cloudflared. "
            "En Mac: brew install cloudflared. Después abre una terminal nueva."
        )
    proceso = subprocess.Popen(
        [programa, "tunnel", "--url", f"http://127.0.0.1:{puerto}"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    encontrada: list[str] = []
    lista = threading.Event()

    def leer() -> None:  # cloudflared escribe su dirección entre muchas otras líneas
        for linea in proceso.stderr:  # type: ignore[union-attr]
            coincide = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", linea)
            if coincide and not encontrada:
                encontrada.append(coincide.group())
                lista.set()
        lista.set()

    threading.Thread(target=leer, daemon=True).start()
    lista.wait(timeout=40)
    if not encontrada:
        proceso.terminate()
        raise ValueError("cloudflared no pudo abrir el túnel. Revisa tu conexión a internet.")
    return proceso, encontrada[0]


def _qr(direccion: str) -> None:
    """Dibuja un QR en la terminal para abrir la página con la cámara del celular."""
    try:
        import segno
    except ImportError:
        print("(Para ver aquí un QR y no tipear la dirección: uv sync --all-extras)")
        return
    segno.make(direccion, error="l").terminal(compact=True, border=2)


def servir(config: Config, puerto: int = 8765, abrir_navegador: bool = True, celular: bool = False) -> None:
    """Levanta la página y se queda escuchando hasta que pulses Ctrl+C."""
    clave = secrets.token_hex(8) if celular else ""
    cerebro = Cerebro(config, clave)
    if not cerebro.almacen.existe("90-Sistema/estructura.json"):
        raise ValueError("Todavía no hay un cerebro aquí. Primero: uv run cerebro crear")
    propios = {f"http://127.0.0.1:{puerto}", f"http://localhost:{puerto}"}
    try:
        servidor = Servidor(("127.0.0.1", puerto), _manejador(cerebro, propios))
    except OSError as error:
        raise ValueError(
            f"Ya hay algo prendido en el puerto {puerto}: seguramente otra página de cerebro en otra terminal. "
            f"Apágala con Ctrl+C y vuelve a intentar, o usa otro puerto: uv run cerebro web --puerto {puerto + 1}"
        ) from error
    direccion = f"http://127.0.0.1:{puerto}"
    tunel = None
    try:
        print(f"Tu cerebro ({cerebro.almacen.describe()}) está en {direccion}", flush=True)
        if celular:
            print("Abriendo el túnel para el celular...", flush=True)
            tunel, publica = _tunel(puerto)
            direccion += f"/#clave={clave}"
            print(f"\nEn el celular abre:  {publica}")
            print(f"Clave:               {clave}\n")
            _qr(f"{publica}/#clave={clave}")
            print("Mientras esto esté prendido, quien tenga esa dirección y esa clave puede")
            print("leer y escribir en tu cerebro. Al apagar, la dirección y la clave dejan de servir.")
        print("Para apagar la página: Ctrl+C", flush=True)
        if abrir_navegador:
            webbrowser.open(direccion)
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nPágina apagada. Tus notas siguen en su carpeta.")
    finally:
        if tunel:
            tunel.terminate()
        servidor.server_close()
