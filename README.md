# Catálogo semántico de videojuegos

Avance de la semana 14 del curso **Web Semántica y Ontologías** (Universidad La Salle, Arequipa).

Integrantes: Abimael Frontado Fajardo, Frederick Mares Graos, Piero Delgado Chipana.

| Carpeta | Archivo | Contenido |
|---|---|---|
| `ontologia/` | `catalogo_videojuegos.owl` | Ontología OWL (RDF/XML) abierta en Protégé: 7 clases, 9 propiedades de objeto, 17 de datos e individuos |
| `datos/` | `catalogo_videojuegos.ttl` | Ontología + datos RDF en Turtle |
| `python/` | `prueba_rdflib.py` | Carga, recorrido, consultas SPARQL y manipulación del grafo con RDFLib |
| `alineacion/` | `alineacion_enlaces.ttl` | Correspondencias con Schema.org y enlaces `owl:sameAs` a Wikidata |

## Ejecutar la prueba

```bash
pip install rdflib
python python/prueba_rdflib.py
```

Espacio de nombres del proyecto: `http://example.org/gamegraph#` (prefijo `gg:`).
