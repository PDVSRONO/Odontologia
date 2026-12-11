import argparse
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, unquote, urlsplit

from catalogo import BASE, CONSULTAS, Catalogo, WikidataNoDisponible

ARCHIVOS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/estilos.css": ("estilos.css", "text/css; charset=utf-8"),
}


class Servidor(HTTPServer):
    def __init__(self, puerto):
        self.catalogo = Catalogo()
        super().__init__(("127.0.0.1", puerto), Aplicacion)


class Aplicacion(BaseHTTPRequestHandler):
    def enviar(self, estado, tipo, cuerpo):
        self.send_response(estado)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def json(self, datos, estado=200):
        self.enviar(estado, "application/json; charset=utf-8", json.dumps(datos, ensure_ascii=False).encode("utf-8"))

    def do_GET(self):
        direccion = urlsplit(self.path)
        ruta = unquote(direccion.path)
        if ruta in ARCHIVOS:
            nombre, tipo = ARCHIVOS[ruta]
            self.enviar(200, tipo, (BASE / "web" / nombre).read_bytes())
            return

        catalogo = self.server.catalogo
        try:
            if ruta == "/api/opciones":
                self.json(catalogo.opciones)
            elif ruta == "/api/consultas":
                self.json([{"id": clave, "titulo": datos[0]} for clave, datos in CONSULTAS.items()])
            elif ruta == "/api/juegos":
                parametros = parse_qs(direccion.query, max_num_fields=8)
                self.json(catalogo.explorar(*(parametros.get(param, [""])[0] for param in ("q", "genero", "plataforma"))))
            elif ruta.startswith("/api/consultas/"):
                self.json(catalogo.ejecutar(ruta.removeprefix("/api/consultas/")))
            elif ruta.startswith("/api/juegos/"):
                clave = ruta.removeprefix("/api/juegos/")
                if clave.endswith("/wikidata"):
                    self.json(catalogo.enriquecer(clave.removesuffix("/wikidata")))
                else:
                    self.json(catalogo.ficha(clave))
            else:
                raise KeyError(ruta)
        except KeyError:
            self.json({"error": "El recurso solicitado no existe."}, 404)
        except ValueError as error:
            self.json({"error": str(error)}, 400)
        except WikidataNoDisponible as error:
            self.json({"error": str(error)}, 502)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Inicia el catálogo en la computadora local.")
    parser.add_argument("--puerto", type=int, default=8000)
    with Servidor(parser.parse_args().puerto) as servidor:
        print(f"Catálogo disponible en http://127.0.0.1:{servidor.server_port}", flush=True)
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            pass
