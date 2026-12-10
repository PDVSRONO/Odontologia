import argparse
from unittest.mock import patch

from rdflib import Graph, Literal
from rdflib.namespace import OWL, RDF

from catalogo import BASE, Catalogo, WikidataNoDisponible

parser = argparse.ArgumentParser()
parser.add_argument("--en-linea", action="store_true")
opciones = parser.parse_args()

catalogo = Catalogo()
turtle = Graph().parse(BASE / "datos/catalogo_videojuegos.ttl")
owl = Graph().parse(BASE / "ontologia/catalogo_videojuegos.owl", format="xml")
for grafo in (turtle, owl):
    assert len(set(grafo.subjects(RDF.type, OWL.Class))) == 7
    assert len(set(grafo.subjects(RDF.type, OWL.NamedIndividual))) == 35

assert len(catalogo.explorar(genero="Accion")) == 4
assert [j["id"] for j in catalogo.explorar(buscar="HaDeS", plataforma="NintendoSwitch")] == ["Hades"]
assert catalogo.explorar(buscar="zzz") == []
assert catalogo.ficha("Hades")["qid"] == "Q59756366"
assert catalogo.ficha("ZeldaTearsOfTheKingdom")["qid"] == "Q64577191"

for clave, cantidad in {
    "accion": 4, "switch": 3, "recomendaciones": 2, "puntuaciones": 4, "correspondencias": 4,
}.items():
    assert len(catalogo.ejecutar(clave)["filas"]) == cantidad, clave

assert float(catalogo.ejecutar("promedio")["filas"][0]["prom"]) == 93.25
assert catalogo.ejecutar("team-cherry")["respuesta"] is False
assert all(fila["externo"] for fila in catalogo.ejecutar("correspondencias")["filas"])

antes = len(catalogo.grafo)
with patch("catalogo.recuperar_wikidata", return_value=(Literal("Hades", lang="es"), Literal("Ejemplo", lang="es"), [])):
    ficha = catalogo.enriquecer("Hades")
    assert ficha["titulo"] == "Hades" and ficha["descripcion"] == "Ejemplo"
    assert ficha["qid"] == "Q59756366" and ficha["sitios"] == []
assert len(catalogo.grafo) == antes

with patch("catalogo.urlopen", side_effect=TimeoutError):
    try:
        catalogo.enriquecer("Hades")
    except WikidataNoDisponible:
        assert catalogo.ficha("Hades")["titulo"] == "Hades"
    else:
        raise AssertionError("El fallo externo debe llegar a la interfaz como error recuperable.")

print("Verificación local correcta.")
if opciones.en_linea:
    ficha = catalogo.enriquecer("Hades")
    assert ficha["qid"] == "Q59756366" and ficha["descripcion"]
    print(f"Wikidata OK: {ficha['descripcion']} | {ficha['solicitud']} | {ficha['consultado']}")
