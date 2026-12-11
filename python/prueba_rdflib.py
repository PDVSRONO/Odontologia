"""
Catálogo semántico de videojuegos - Prueba con Python y RDFLib (avance semana 14)

1. Carga el archivo Turtle del catálogo (y el de alineación).
2. Recorre los triples del grafo.
3. Recupera información de recursos concretos.
4. Ejecuta consultas SPARQL.
5. Manipula el grafo (agrega, consulta y elimina triples) y lo serializa.

Uso:  python prueba_rdflib.py        (requiere: pip install rdflib)
"""
import sys
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parent.parent
ARCHIVO_DATOS = BASE / "datos" / "catalogo_videojuegos.ttl"
ARCHIVO_ALINEACION = BASE / "alineacion" / "alineacion_enlaces.ttl"
ARCHIVO_SALIDA = BASE / "datos" / "catalogo_con_cambios.ttl"

GG = Namespace("http://example.org/gamegraph#")
SCHEMA = Namespace("https://schema.org/")


def titulo(texto):
    print("\n" + "=" * 70)
    print(" " + texto)
    print("=" * 70)


def corto(nodo, g):
    """Muestra una URI de forma compacta (gg:Hades, xsd:date...)."""
    try:
        return nodo.n3(g.namespace_manager)
    except Exception:
        return str(nodo)


def consulta(g, sparql, encabezado):
    filas = list(g.query(sparql))
    print(" | ".join(encabezado))
    print("-" * 70)
    for fila in filas:
        print(" | ".join("" if v is None else (str(v) if isinstance(v, Literal) else corto(v, g)) for v in fila))
    print(f"({len(filas)} resultado(s))")
    return filas


# ---------------------------------------------------------------- 1. Carga
titulo("1. CARGA DEL ARCHIVO TURTLE")
g = Graph()
g.parse(ARCHIVO_DATOS, format="turtle")
g.bind("gg", GG)
g.bind("schema", SCHEMA)
print(f"Archivo cargado: {ARCHIVO_DATOS.name}")
print(f"Total de triples: {len(g)}")
print(f"Clases OWL:              {len(set(g.subjects(RDF.type, OWL.Class)))}")
print(f"Propiedades de objeto:   {len(set(g.subjects(RDF.type, OWL.ObjectProperty)))}")
print(f"Propiedades de datos:    {len(set(g.subjects(RDF.type, OWL.DatatypeProperty)))}")
print(f"Individuos:              {len(set(g.subjects(RDF.type, OWL.NamedIndividual)))}")

# ---------------------------------------------------------------- 2. Recorrido
titulo("2. RECORRIDO DE TRIPLES: individuos por clase")
for clase in sorted(g.subjects(RDF.type, OWL.Class)):
    individuos = sorted(corto(s, g) for s in g.subjects(RDF.type, clase))
    print(f"{corto(clase, g):16} ({len(individuos)}): {', '.join(individuos)}")

titulo("2b. Todos los triples cuyo sujeto es gg:Hades")
for p, o in sorted(g.predicate_objects(GG.Hades)):
    print(f"gg:Hades  {corto(p, g):28} {corto(o, g)}")

# ---------------------------------------------------------------- 3. Recuperación
titulo("3. RECUPERAR INFORMACIÓN DE UN RECURSO (ficha de un videojuego)")
juego = GG.HollowKnight
print("Título:      ", g.value(juego, GG.titulo))
print("Fecha:       ", g.value(juego, GG.fechaLanzamientoOriginal))
print("Desarrollador:", g.value(g.value(juego, GG.desarrolladoPor), GG.nombre))
print("País estudio:", g.value(g.value(juego, GG.desarrolladoPor), GG.pais))
print("Géneros:     ", ", ".join(str(g.value(x, GG.nombre)) for x in g.objects(juego, GG.tieneGenero)))
print("Franquicia:  ", g.value(g.value(juego, GG.perteneceAFranquicia), GG.nombre))
for lanz in g.objects(juego, GG.tieneLanzamiento):
    plat = g.value(lanz, GG.enPlataforma)
    print(f"Lanzamiento:  {g.value(plat, GG.nombre)} el {g.value(lanz, GG.fecha)} ({g.value(lanz, GG.region)})")

# ---------------------------------------------------------------- 4. SPARQL
def cargar_consulta(nombre):
    return (BASE / "consultas" / (nombre + ".rq")).read_text(encoding="utf-8")

titulo("4.1 SPARQL - Juegos de Acción o de cualquier subgénero de Acción (esSubgeneroDe*)")
consulta(g, cargar_consulta("accion"), ["Título", "Estudio", "Género(s)"])

titulo("4.2 SPARQL - Juegos disponibles en Nintendo Switch después de 2018-01-01")
consulta(g, cargar_consulta("switch"), ["Título", "Fecha en Switch"])

titulo("4.3 SPARQL - Recomendaciones: juegos que comparten franquicia o estudio")
consulta(g, cargar_consulta("recomendaciones"), ["Juego", "Relacionado con", "Motivo"])

titulo("4.4 SPARQL - Puntuación por juego y promedio del catálogo")
consulta(g, cargar_consulta("puntuaciones"), ["Título", "Puntuación", "Fuente"])
for fila in g.query(cargar_consulta("promedio")):
    print(f"Promedio de puntuación: {float(fila.prom):.2f}")

titulo("4.5 SPARQL ASK - ¿Hay algún juego de Team Cherry en PlayStation 5?")
r = g.query(cargar_consulta("team-cherry"))
print("Respuesta:", r.askAnswer)

# ---------------------------------------------------------------- 5. Alineación
titulo("5. CARGA DE LA ALINEACIÓN Y ENLACES (owl:equivalentClass / owl:sameAs)")
antes = len(g)
g.parse(ARCHIVO_ALINEACION, format="turtle")
print(f"Triples antes: {antes} | después de unir la alineación: {len(g)}")

print("\nInstancias de schema:VideoGame obtenidas gracias a owl:equivalentClass:")
consulta(g, cargar_consulta("correspondencias"), ["Título", "Recurso equivalente en Wikidata"])

# ---------------------------------------------------------------- 6. Manipulación
titulo("6. MANIPULACIÓN DEL GRAFO: agregar, consultar y eliminar triples")
nueva = GG.Resena_Hades_Usuarios
nuevos = [
    (nueva, RDF.type, OWL.NamedIndividual),
    (nueva, RDF.type, GG.Resena),
    (nueva, GG.valoraA, GG.Hades),
    (nueva, GG.puntuacion, Literal(90, datatype=XSD.integer)),
    (nueva, GG.fuente, Literal("Usuarios (dato de prueba)")),
]
for t in nuevos:
    g.add(t)
print(f"Se agregaron {len(nuevos)} triples -> total {len(g)}")
resenas_hades = [int(o) for r in g.subjects(GG.valoraA, GG.Hades) for o in g.objects(r, GG.puntuacion)]
print("Puntuaciones de Hades ahora:", resenas_hades)

g.set((GG.Hades, GG.modoJuego, Literal("Un jugador (sin multijugador)")))
print("Modo de juego actualizado con g.set():", g.value(GG.Hades, GG.modoJuego))

g.serialize(destination=ARCHIVO_SALIDA, format="turtle")
print(f"Grafo serializado en: {ARCHIVO_SALIDA.name}")

g.remove((nueva, None, None))
print(f"Reseña de prueba eliminada -> total {len(g)}")
print("\nPrueba finalizada correctamente.")
