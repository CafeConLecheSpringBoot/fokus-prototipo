"""Servidor de Fokus para la red local: sirve la web y guarda los datos de cada usuario.

Solo usa la biblioteca estándar de Python.

    python3 servidor/servidor.py                  # HTTPS en la red (8443) y HTTP en este equipo (8765)
    python3 servidor/servidor.py --datos ~/fokus  # carpeta para la base de datos y el certificado

- Sirve únicamente index.html: nada más del repositorio queda a la vista.
- Cuentas con usuario y contraseña. Las contraseñas se guardan con scrypt y sal, nunca en claro.
- La sesión va en una cookie HttpOnly y SameSite=Strict; en el servidor solo se guarda su hash.
- Cada usuario tiene un documento JSON con sus ajustes, calibración e historial (lo mismo que la web
  guardaba en localStorage). Se guarda en SQLite, en la carpeta de datos.
- HTTPS con un certificado propio: los navegadores solo dejan usar la cámara en localhost o por HTTPS.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import hmac
import http.server
import json
import os
import re
import secrets
import socket
import sqlite3
import ssl
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

RAIZ = Path(__file__).resolve().parent.parent
WEB = RAIZ / "index.html"
COOKIE = "fokus_sesion"
SESION_DIAS = 30
MAX_AUTH = 4 * 1024
MAX_DATOS = 8 * 1024 * 1024
NOMBRE_RE = re.compile(r"^[a-z0-9._-]{3,32}$")
MIN_CLAVE = 8
FALLOS_MAX, BLOQUEO_S = 5, 60
SCRYPT = dict(n=2**14, r=8, p=1, dklen=32)


# ---------------------------------------------------------------- base de datos
class Almacen:
    def __init__(self, ruta: Path):
        self.ruta = ruta
        self.lock = threading.Lock()
        with self._con() as c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS usuarios(
                    id INTEGER PRIMARY KEY, nombre TEXT UNIQUE NOT NULL, sal BLOB NOT NULL, hash BLOB NOT NULL,
                    creado INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS sesiones(
                    token TEXT PRIMARY KEY, usuario INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
                    expira INTEGER NOT NULL);
                CREATE TABLE IF NOT EXISTS datos(
                    usuario INTEGER PRIMARY KEY REFERENCES usuarios(id) ON DELETE CASCADE, json TEXT NOT NULL,
                    actualizado INTEGER NOT NULL);
            """)

    @contextlib.contextmanager
    def _con(self):
        """Conexión que confirma los cambios al terminar y siempre se cierra."""
        c = sqlite3.connect(self.ruta, timeout=10)
        try:
            c.execute("PRAGMA foreign_keys=ON")
            with c:
                yield c
        finally:
            c.close()

    @staticmethod
    def _hash_clave(clave: str, sal: bytes) -> bytes:
        return hashlib.scrypt(clave.encode(), salt=sal, **SCRYPT)

    @staticmethod
    def _hash_token(token: str) -> str:
        return hashlib.sha256(token.encode()).hexdigest()

    def crear_usuario(self, nombre: str, clave: str) -> int | None:
        sal = secrets.token_bytes(16)
        h = self._hash_clave(clave, sal)
        with self.lock, self._con() as c:
            try:
                cur = c.execute("INSERT INTO usuarios(nombre, sal, hash, creado) VALUES(?,?,?,?)",
                                (nombre, sal, h, int(time.time())))
                return cur.lastrowid
            except sqlite3.IntegrityError:
                return None

    def comprobar(self, nombre: str, clave: str) -> int | None:
        with self._con() as c:
            fila = c.execute("SELECT id, sal, hash FROM usuarios WHERE nombre=?", (nombre,)).fetchone()
        if fila is None:
            self._hash_clave(clave, b"0" * 16)  # mismo coste, para no delatar qué usuarios existen
            return None
        return fila[0] if hmac.compare_digest(self._hash_clave(clave, fila[1]), fila[2]) else None

    def abrir_sesion(self, usuario: int) -> str:
        token = secrets.token_urlsafe(32)
        ahora = int(time.time())
        with self.lock, self._con() as c:
            c.execute("DELETE FROM sesiones WHERE expira<?", (ahora,))
            c.execute("INSERT INTO sesiones VALUES(?,?,?)",
                      (self._hash_token(token), usuario, ahora + SESION_DIAS * 86400))
        return token

    def usuario_de(self, token: str | None) -> tuple[int, str] | None:
        if not token:
            return None
        with self._con() as c:
            return c.execute(
                "SELECT u.id, u.nombre FROM sesiones s JOIN usuarios u ON u.id=s.usuario "
                "WHERE s.token=? AND s.expira>=?", (self._hash_token(token), int(time.time()))).fetchone()

    def cerrar_sesion(self, token: str) -> None:
        with self.lock, self._con() as c:
            c.execute("DELETE FROM sesiones WHERE token=?", (self._hash_token(token),))

    def leer(self, usuario: int) -> str | None:
        with self._con() as c:
            fila = c.execute("SELECT json FROM datos WHERE usuario=?", (usuario,)).fetchone()
        return fila[0] if fila else None

    def guardar(self, usuario: int, texto: str) -> None:
        with self.lock, self._con() as c:
            c.execute("INSERT INTO datos VALUES(?,?,?) ON CONFLICT(usuario) DO UPDATE SET json=excluded.json, "
                      "actualizado=excluded.actualizado", (usuario, texto, int(time.time())))

    def borrar_usuario(self, usuario: int) -> None:
        with self.lock, self._con() as c:
            c.execute("DELETE FROM usuarios WHERE id=?", (usuario,))


# ---------------------------------------------------------------- HTTP
class Limitador:
    """Tras varios intentos fallidos de entrar desde la misma IP, espera un minuto."""

    def __init__(self):
        self.fallos: dict[str, list[float]] = {}
        self.lock = threading.Lock()

    def bloqueado(self, ip: str) -> bool:
        with self.lock:
            f = [t for t in self.fallos.get(ip, []) if time.time() - t < BLOQUEO_S]
            self.fallos[ip] = f
            return len(f) >= FALLOS_MAX

    def fallo(self, ip: str) -> None:
        with self.lock:
            self.fallos.setdefault(ip, []).append(time.time())

    def limpiar(self, ip: str) -> None:
        with self.lock:
            self.fallos.pop(ip, None)


def manejador(alm: Almacen, lim: Limitador, tls: bool):
    class H(http.server.BaseHTTPRequestHandler):
        server_version = "Fokus"
        sys_version = ""

        def log_message(self, fmt, *args):  # sin IPs ni rutas en la consola
            pass

        # -- utilidades
        def _cabeceras_comunes(self):
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Frame-Options", "SAMEORIGIN")

        def _json(self, code: int, obj, cookie: str | None = None):
            cuerpo = json.dumps(obj, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store")
            if cookie is not None:
                self.send_header("Set-Cookie", cookie)
            self._cabeceras_comunes()
            self.end_headers()
            self.wfile.write(cuerpo)

        def _crudo(self, code: int, cuerpo: bytes, tipo: str):
            self.send_response(code)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(cuerpo)))
            self.send_header("Cache-Control", "no-store" if code != 200 else "no-cache")
            self._cabeceras_comunes()
            self.end_headers()
            self.wfile.write(cuerpo)

        def _cookie(self, token: str, borrar: bool = False) -> str:
            partes = [f"{COOKIE}={'' if borrar else token}", "Path=/", "HttpOnly", "SameSite=Strict",
                      f"Max-Age={0 if borrar else SESION_DIAS * 86400}"]
            if tls:
                partes.append("Secure")
            return "; ".join(partes)

        def _token(self) -> str | None:
            for trozo in (self.headers.get("Cookie") or "").split(";"):
                k, _, v = trozo.strip().partition("=")
                if k == COOKIE and v:
                    return v
            return None

        def _cuerpo(self, maximo: int):
            try:
                n = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                n = -1
            if n < 0 or n > maximo:
                self._json(413, {"error": "Demasiados datos."})
                return None
            if not (self.headers.get("Content-Type") or "").startswith("application/json"):
                self._json(415, {"error": "Se espera JSON."})
                return None
            try:
                return json.loads(self.rfile.read(n) or b"null")
            except (ValueError, UnicodeDecodeError):
                self._json(400, {"error": "JSON no válido."})
                return None

        def _mismo_origen(self) -> bool:
            """Protección extra contra peticiones de otras webs (además de SameSite=Strict)."""
            origen = self.headers.get("Origin")
            if not origen:
                return True
            return urlsplit(origen).netloc == (self.headers.get("Host") or "")

        # -- rutas
        def do_GET(self):
            ruta = urlsplit(self.path).path
            if ruta in ("/", "/index.html"):
                try:
                    return self._crudo(200, WEB.read_bytes(), "text/html; charset=utf-8")
                except OSError:
                    return self._crudo(500, b"Falta index.html", "text/plain; charset=utf-8")
            if ruta == "/api/yo":
                u = alm.usuario_de(self._token())
                return self._json(200, {"usuario": u[1]}) if u else self._json(401, {"error": "Sin sesión."})
            if ruta == "/api/datos":
                u = alm.usuario_de(self._token())
                if not u:
                    return self._json(401, {"error": "Sin sesión."})
                texto = alm.leer(u[0])
                return self._json(200, {"datos": json.loads(texto) if texto else None})
            return self._crudo(404, b"No encontrado", "text/plain; charset=utf-8")

        def do_POST(self):
            ruta = urlsplit(self.path).path
            if not self._mismo_origen():
                return self._json(403, {"error": "Origen no permitido."})
            ip = self.client_address[0]
            if ruta in ("/api/registro", "/api/entrar"):
                if lim.bloqueado(ip):
                    return self._json(429, {"error": "Demasiados intentos. Espera un minuto."})
                b = self._cuerpo(MAX_AUTH)
                if b is None:
                    return
                nombre = str((b or {}).get("usuario", "")).strip().lower()
                clave = str((b or {}).get("clave", ""))
                if ruta == "/api/registro":
                    if not NOMBRE_RE.match(nombre):
                        return self._json(400, {"error": "El usuario debe tener de 3 a 32 caracteres: letras sin "
                                                         "tilde, números, punto, guion o guion bajo."})
                    if len(clave) < MIN_CLAVE:
                        return self._json(400, {"error": f"La contraseña debe tener al menos {MIN_CLAVE} caracteres."})
                    uid = alm.crear_usuario(nombre, clave)
                    if uid is None:
                        lim.fallo(ip)
                        return self._json(409, {"error": "Ese usuario ya existe. Elige otro o entra con él."})
                else:
                    uid = alm.comprobar(nombre, clave)
                    if uid is None:
                        lim.fallo(ip)
                        return self._json(401, {"error": "Usuario o contraseña incorrectos."})
                lim.limpiar(ip)
                return self._json(200, {"usuario": nombre}, self._cookie(alm.abrir_sesion(uid)))
            if ruta == "/api/salir":
                t = self._token()
                if t:
                    alm.cerrar_sesion(t)
                return self._json(200, {"ok": True}, self._cookie("", borrar=True))
            if ruta == "/api/borrar-cuenta":
                u = alm.usuario_de(self._token())
                if not u:
                    return self._json(401, {"error": "Sin sesión."})
                b = self._cuerpo(MAX_AUTH)
                if b is None:
                    return
                if alm.comprobar(u[1], str((b or {}).get("clave", ""))) != u[0]:
                    lim.fallo(ip)
                    return self._json(401, {"error": "Contraseña incorrecta."})
                alm.borrar_usuario(u[0])
                return self._json(200, {"ok": True}, self._cookie("", borrar=True))
            return self._json(404, {"error": "No encontrado."})

        def do_PUT(self):
            if urlsplit(self.path).path != "/api/datos":
                return self._json(404, {"error": "No encontrado."})
            if not self._mismo_origen():
                return self._json(403, {"error": "Origen no permitido."})
            u = alm.usuario_de(self._token())
            if not u:
                return self._json(401, {"error": "Sin sesión."})
            b = self._cuerpo(MAX_DATOS)
            if b is None:
                return
            if not isinstance(b, dict):
                return self._json(400, {"error": "Se espera un objeto."})
            alm.guardar(u[0], json.dumps(b, ensure_ascii=False, separators=(",", ":")))
            return self._json(200, {"ok": True})

    return H


# ---------------------------------------------------------------- arranque
def ip_local() -> str | None:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return None


def certificado(carpeta: Path) -> tuple[Path, Path]:
    cert, clave = carpeta / "cert.pem", carpeta / "key.pem"
    if not (cert.exists() and clave.exists()):
        san = ["DNS:localhost", f"DNS:{socket.gethostname()}"]
        if (ip := ip_local()):
            san.append(f"IP:{ip}")
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "825",
                        "-keyout", str(clave), "-out", str(cert), "-subj", "/CN=Fokus local",
                        "-addext", "subjectAltName=" + ",".join(san)], check=True, capture_output=True)
        os.chmod(clave, 0o600)
    return cert, clave


def servir(alm: Almacen, host: str, puerto: int, tls_ctx: ssl.SSLContext | None) -> http.server.ThreadingHTTPServer:
    srv = http.server.ThreadingHTTPServer((host, puerto), manejador(alm, Limitador(), tls_ctx is not None))
    if tls_ctx is not None:
        srv.socket = tls_ctx.wrap_socket(srv.socket, server_side=True)
    return srv


def main() -> None:
    ap = argparse.ArgumentParser(description="Servidor de Fokus para la red local")
    ap.add_argument("--datos", type=Path, default=Path.home() / ".local/share/fokus-web",
                    help="carpeta para la base de datos y el certificado")
    ap.add_argument("--puerto-red", type=int, default=8443, help="puerto HTTPS para la red local (0 = no abrir)")
    ap.add_argument("--puerto-local", type=int, default=8765, help="puerto HTTP solo para este equipo (0 = no abrir)")
    a = ap.parse_args()
    a.datos.mkdir(parents=True, exist_ok=True)
    alm = Almacen(a.datos / "fokus.db")
    hilos = []
    if a.puerto_local:
        s = servir(alm, "127.0.0.1", a.puerto_local, None)
        hilos.append(threading.Thread(target=s.serve_forever, daemon=True))
        print(f"En este equipo: http://localhost:{a.puerto_local}")
    if a.puerto_red:
        cert, clave = certificado(a.datos)
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(cert, clave)
        s = servir(alm, "0.0.0.0", a.puerto_red, ctx)
        hilos.append(threading.Thread(target=s.serve_forever, daemon=True))
        print(f"En la red: https://{ip_local() or socket.gethostname()}:{a.puerto_red}")
    for h in hilos:
        h.start()
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
