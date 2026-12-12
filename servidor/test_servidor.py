"""Pruebas del servidor de Fokus. Solo biblioteca estándar:  python3 -m unittest servidor/test_servidor.py"""
import http.client
import json
import sqlite3
import sys
import tempfile
import threading
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import servidor  # noqa: E402


class Cliente:
    def __init__(self, puerto):
        self.puerto, self.cookie = puerto, None

    def pedir(self, metodo, ruta, cuerpo=None, tipo="application/json", origen=None):
        c = http.client.HTTPConnection("127.0.0.1", self.puerto, timeout=5)
        h = {}
        if cuerpo is not None:
            h["Content-Type"] = tipo
        if self.cookie:
            h["Cookie"] = self.cookie
        if origen:
            h["Origin"] = origen
        c.request(metodo, ruta, body=None if cuerpo is None else json.dumps(cuerpo), headers=h)
        r = c.getresponse()
        datos = r.read()
        c.close()
        sc = r.getheader("Set-Cookie")
        if sc:
            par = sc.split(";")[0]
            self.cookie = None if par.endswith("=") else par
        try:
            return r.status, json.loads(datos)
        except ValueError:
            return r.status, datos


class PruebasServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = tempfile.TemporaryDirectory()
        cls.db = Path(cls.dir.name) / "fokus.db"
        cls.alm = servidor.Almacen(cls.db)
        cls.srv = servidor.servir(cls.alm, "127.0.0.1", 0, None)
        cls.puerto = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()
        cls.dir.cleanup()

    def cli(self):
        return Cliente(self.puerto)

    def test_sirve_solo_la_web(self):
        c = self.cli()
        self.assertEqual(c.pedir("GET", "/")[0], 200)
        for ruta in ("/.git/config", "/README.md", "/servidor/servidor.py", "/../index.html", "/desktop/pyproject.toml"):
            self.assertEqual(c.pedir("GET", ruta)[0], 404, ruta)

    def test_registro_entrar_y_datos_separados(self):
        ana, luis = self.cli(), self.cli()
        self.assertEqual(ana.pedir("POST", "/api/registro", {"usuario": "Ana", "clave": "clave-segura"})[0], 200)
        self.assertEqual(ana.pedir("GET", "/api/yo"), (200, {"usuario": "ana"}))
        self.assertEqual(ana.pedir("GET", "/api/datos"), (200, {"datos": None}))
        self.assertEqual(ana.pedir("PUT", "/api/datos", {"history": [1, 2]})[0], 200)
        self.assertEqual(luis.pedir("POST", "/api/registro", {"usuario": "luis", "clave": "otra-clave"})[0], 200)
        self.assertEqual(luis.pedir("GET", "/api/datos"), (200, {"datos": None}))
        self.assertEqual(ana.pedir("GET", "/api/datos"), (200, {"datos": {"history": [1, 2]}}))
        # entrar desde otro dispositivo
        otro = self.cli()
        self.assertEqual(otro.pedir("POST", "/api/entrar", {"usuario": "ana", "clave": "clave-segura"})[0], 200)
        self.assertEqual(otro.pedir("GET", "/api/datos"), (200, {"datos": {"history": [1, 2]}}))
        # salir invalida la sesión
        self.assertEqual(otro.pedir("POST", "/api/salir")[0], 200)
        self.assertEqual(otro.pedir("GET", "/api/datos")[0], 401)

    def test_sin_sesion_no_hay_datos(self):
        c = self.cli()
        self.assertEqual(c.pedir("GET", "/api/yo")[0], 401)
        self.assertEqual(c.pedir("GET", "/api/datos")[0], 401)
        self.assertEqual(c.pedir("PUT", "/api/datos", {"x": 1})[0], 401)
        c.cookie = "fokus_sesion=inventada"
        self.assertEqual(c.pedir("GET", "/api/datos")[0], 401)

    def test_validaciones(self):
        c = self.cli()
        self.assertEqual(c.pedir("POST", "/api/registro", {"usuario": "x", "clave": "clave-segura"})[0], 400)
        self.assertEqual(c.pedir("POST", "/api/registro", {"usuario": "pepe", "clave": "corta"})[0], 400)
        self.assertEqual(c.pedir("POST", "/api/registro", {"usuario": "pepe", "clave": "clave-segura"},
                                 tipo="text/plain")[0], 415)
        self.assertEqual(c.pedir("POST", "/api/registro", {"usuario": "pepe", "clave": "clave-segura"})[0], 200)
        self.assertEqual(self.cli().pedir("POST", "/api/registro", {"usuario": "pepe", "clave": "clave-segura"})[0], 409)
        self.assertEqual(c.pedir("PUT", "/api/datos", [1, 2])[0], 400)

    def test_contrasena_incorrecta_y_bloqueo(self):
        # servidor propio: el bloqueo es por IP y no debe afectar a las otras pruebas
        srv = servidor.servir(self.alm, "127.0.0.1", 0, None)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            Cliente(srv.server_address[1]).pedir("POST", "/api/registro", {"usuario": "marta", "clave": "clave-segura"})
            c = Cliente(srv.server_address[1])
            estados = [c.pedir("POST", "/api/entrar", {"usuario": "marta", "clave": "mala-clave"})[0] for _ in range(6)]
            self.assertEqual(estados[:5], [401] * 5)
            self.assertEqual(estados[5], 429)
            # aunque luego acierte, tiene que esperar al desbloqueo
            self.assertEqual(c.pedir("POST", "/api/entrar", {"usuario": "marta", "clave": "clave-segura"})[0], 429)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_otro_origen_rechazado(self):
        c = self.cli()
        st, _ = c.pedir("POST", "/api/entrar", {"usuario": "a", "clave": "b"}, origen="https://malo.example")
        self.assertEqual(st, 403)

    def test_contrasenas_no_en_claro_y_tokens_con_hash(self):
        c = self.cli()
        c.pedir("POST", "/api/registro", {"usuario": "eva", "clave": "mi-clave-secreta"})
        token = c.cookie.split("=", 1)[1]
        crudo = self.db.read_bytes()
        self.assertNotIn(b"mi-clave-secreta", crudo)
        con = sqlite3.connect(self.db)
        self.assertEqual(con.execute("SELECT COUNT(*) FROM sesiones WHERE token=?", (token,)).fetchone()[0], 0)
        con.close()

    def test_borrar_cuenta(self):
        c = self.cli()
        c.pedir("POST", "/api/registro", {"usuario": "temporal", "clave": "clave-segura"})
        c.pedir("PUT", "/api/datos", {"a": 1})
        self.assertEqual(c.pedir("POST", "/api/borrar-cuenta", {"clave": "mala"})[0], 401)
        self.assertEqual(c.pedir("POST", "/api/borrar-cuenta", {"clave": "clave-segura"})[0], 200)
        self.assertEqual(self.cli().pedir("POST", "/api/entrar", {"usuario": "temporal", "clave": "clave-segura"})[0], 401)


if __name__ == "__main__":
    unittest.main()
