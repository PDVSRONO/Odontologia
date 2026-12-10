import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS

BASE = Path(__file__).resolve().parent.parent
GG = Namespace("http://example.org/gamegraph#")
SCHEMA = Namespace("https://schema.org/")
WIKIDATA = "https://www.wikidata.org/w/rest.php/wikibase/v1/entities/items/"
QID = re.compile(r"https?://www\.wikidata\.org/entity/(Q[1-9][0-9]*)")

CONSULTAS = {
    "accion": ("Géneros y subgéneros", "Encuentra juegos de Acción, incluidos los que solo tienen un subgénero asignado."),
    "switch": ("Lanzamientos en Switch", "Busca juegos lanzados en Nintendo Switch después del 1 de enero de 2018."),
    "recomendaciones": ("Juegos relacionados", "Encuentra pares que comparten estudio o franquicia y muestra el motivo."),
    "puntuaciones": ("Puntuaciones", "Ordena las reseñas por puntuación y muestra su fuente."),
    "promedio": ("Promedio del catálogo", "Calcula la media de las puntuaciones registradas."),
    "team-cherry": ("Team Cherry en PS5", "Comprueba si el grafo contiene un lanzamiento de Team Cherry en PlayStation 5."),
    "correspondencias": ("Equivalencias externas", "Relaciona la clase local con Schema.org y recupera los identificadores Wikidata."),
}


class WikidataNoDisponible(Exception):
    pass


def consulta(nombre):
    return (BASE / "consultas" / f"{nombre}.rq").read_text(encoding="utf-8")


def filas(resultado):
    return [{str(k): str(v) for k, v in fila.asdict().items()} for fila in resultado]


def texto(grafo, sujeto, propiedad):
    valor = grafo.value(sujeto, propiedad)
    return str(valor) if valor is not None else ""


def etiqueta_local(iri):
    return str(iri).removeprefix(str(GG))


def campos_de_idioma(valores):
    for idioma in ("es", "en", "mul"):
        valor = valores.get(idioma)
        if isinstance(valor, str) and valor:
            return Literal(valor, lang=None if idioma == "mul" else idioma)
    return None


def recuperar_wikidata(qid):
    solicitud = Request(WIKIDATA + qid, headers={
        "Accept": "application/json",
        "User-Agent": "GameGraph/1.0 (https://github.com/PDVSRONO/Odontologia)",
    })
    try:
        with urlopen(solicitud, timeout=8) as respuesta:
            cuerpo = respuesta.read(4_000_001)
        if len(cuerpo) > 4_000_000:
            raise ValueError("Respuesta demasiado grande")
        datos = json.loads(cuerpo)
        if datos.get("id") != qid or datos.get("type") != "item":
            raise ValueError("La entidad devuelta no coincide")
        etiqueta = campos_de_idioma(datos["labels"])
        descripcion = campos_de_idioma(datos.get("descriptions", {}))
        if etiqueta is None:
            raise ValueError("Falta una etiqueta utilizable")
        sitios = set()
        for declaracion in datos.get("statements", {}).get("P856", []):
            valor = declaracion.get("value", {})
            sitio = valor.get("content")
            if declaracion.get("rank") == "deprecated" or valor.get("type") != "value" or not isinstance(sitio, str):
                continue
            url = urlsplit(sitio)
            if url.scheme in ("https", "http") and url.hostname and not url.username and not url.password:
                sitios.add(sitio)
    except (URLError, OSError, ValueError, KeyError, AttributeError, TypeError) as error:
        raise WikidataNoDisponible("Wikidata no respondió con datos utilizables. Puedes volver a intentar la consulta.") from error
    return etiqueta, descripcion, sorted(sitios)


class Catalogo:
    def __init__(self):
        self.grafo = Graph()
        self.grafo.parse(BASE / "datos/catalogo_videojuegos.ttl", format="turtle")
        self.grafo.parse(BASE / "alineacion/alineacion_enlaces.ttl", format="turtle")
        self.opciones = {
            campo: sorted(
                ({"id": etiqueta_local(s), "nombre": texto(self.grafo, s, GG.nombre)}
                 for s in self.grafo.subjects(RDF.type, clase)),
                key=lambda entrada: entrada["nombre"],
            )
            for campo, clase in (("genero", GG.Genero), ("plataforma", GG.Plataforma))
        }

    def explorar(self, buscar="", genero="", plataforma=""):
        filtros = {}
        for campo, elegido in (("genero", genero), ("plataforma", plataforma)):
            if elegido and elegido not in {opcion["id"] for opcion in self.opciones[campo]}:
                raise ValueError(f"Filtro de {campo} desconocido.")
            filtros[campo] = GG[elegido] if elegido else GG.Todos
        resultado = self.grafo.query(consulta("explorar"), initBindings={"texto": Literal(buscar), **filtros})
        return [{"id": etiqueta_local(fila.juego), "titulo": str(fila.titulo)} for fila in resultado]

    def ejecutar(self, nombre):
        titulo, proposito = CONSULTAS[nombre]
        codigo = consulta(nombre)
        resultado = self.grafo.query(codigo)
        base = {"titulo": titulo, "proposito": proposito, "codigo": codigo}
        if resultado.type == "ASK":
            return {**base, "respuesta": bool(resultado.askAnswer)}
        return {**base, "columnas": [str(var) for var in resultado.vars], "filas": filas(resultado)}

    def ficha(self, clave):
        juego = GG[clave]
        grafo = self.grafo
        if (juego, RDF.type, GG.Videojuego) not in grafo:
            raise KeyError(clave)

        def relacionados(propiedad):
            return sorted(texto(grafo, objeto, GG.nombre) for objeto in grafo.objects(juego, propiedad))

        lanzamientos = [
            {"plataforma": texto(grafo, grafo.value(lanzamiento, GG.enPlataforma), GG.nombre),
             "fecha": texto(grafo, lanzamiento, GG.fecha), "region": texto(grafo, lanzamiento, GG.region)}
            for lanzamiento in grafo.objects(juego, GG.tieneLanzamiento)
        ]
        resenas = [
            {"fuente": texto(grafo, resena, GG.fuente), "puntuacion": texto(grafo, resena, GG.puntuacion)}
            for resena in grafo.subjects(GG.valoraA, juego)
        ]
        enlaces = {
            match[1]: enlace for enlace in grafo.objects(juego, OWL.sameAs)
            if (match := QID.fullmatch(str(enlace)))
        }
        return {
            "titulo": texto(grafo, juego, GG.titulo),
            "descripcion": texto(grafo, juego, GG.descripcion),
            "fecha": texto(grafo, juego, GG.fechaLanzamientoOriginal),
            "clasificacion": texto(grafo, juego, GG.clasificacionEdad),
            "modo": texto(grafo, juego, GG.modoJuego),
            "estudios": relacionados(GG.desarrolladoPor),
            "editores": relacionados(GG.publicadoPor),
            "generos": relacionados(GG.tieneGenero),
            "franquicias": relacionados(GG.perteneceAFranquicia),
            "lanzamientos": sorted(lanzamientos, key=lambda fila: (fila["fecha"], fila["plataforma"])),
            "resenas": resenas,
            "qid": next(iter(enlaces)) if len(enlaces) == 1 else "",
        }

    def enriquecer(self, clave):
        qid = self.ficha(clave)["qid"]
        if not qid:
            raise ValueError("El juego no tiene una única identidad de Wikidata verificada.")
        juego = GG[clave]
        entidad = next(e for e in self.grafo.objects(juego, OWL.sameAs) if (m := QID.fullmatch(str(e))) and m[1] == qid)
        etiqueta, descripcion, sitios = recuperar_wikidata(qid)

        # Solo la vista de esta ficha recibe los datos externos.
        combinado = Graph()
        combinado.add((juego, GG.titulo, self.grafo.value(juego, GG.titulo)))
        combinado.add((juego, OWL.sameAs, entidad))
        combinado.add((entidad, RDFS.label, etiqueta))
        if descripcion is not None:
            combinado.add((entidad, SCHEMA.description, descripcion))
        for sitio in sitios:
            combinado.add((entidad, SCHEMA.url, URIRef(sitio)))

        codigo = consulta("enriquecimiento")
        resultado = list(combinado.query(codigo, initBindings={"juego": juego}))
        fila = resultado[0]
        return {
            "juego": str(juego), "titulo": str(fila.titulo), "qid": qid,
            "fuente": f"https://www.wikidata.org/wiki/{qid}", "solicitud": WIKIDATA + qid,
            "etiqueta": str(fila.etiqueta), "descripcion": str(fila.descripcion or ""),
            "idioma": fila.descripcion.language if fila.descripcion is not None else "",
            "sitios": [str(fila.sitio) for fila in resultado if fila.sitio is not None],
            "consultado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "codigo": codigo,
        }
