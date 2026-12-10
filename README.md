# Catálogo semántico de videojuegos

Proyecto final de Web Semántica y Ontologías, Universidad La Salle.
Integrantes: Piero Adrian Delgado Chipana, Frederick Dicarlo Mares Graos y Abimael Ernesto Frontado Fajardo.

La aplicación explora las relaciones entre videojuegos, estudios, géneros, franquicias y lanzamientos. Ejecuta consultas sobre el grafo local y enriquece las fichas con información de Wikidata.

## Ejecutar localmente

Necesitas Python 3.10 o posterior. Desde la carpeta raíz del repositorio:

```sh
python -m venv .venv
```

Activa el entorno:

- Windows PowerShell: `.\.venv\Scripts\Activate.ps1`
- macOS o Linux: `source .venv/bin/activate`

```sh
python -m pip install -r requirements.txt
python python/app.py
```

Abre [http://127.0.0.1:8000](http://127.0.0.1:8000). Si el puerto está ocupado, usa `python python/app.py --puerto 8001` y abre el puerto correspondiente. El servicio se ejecuta en la interfaz local.

1. En **Explorar juegos**, combina título, género y plataforma. El filtro de género recorre `gg:esSubgeneroDe*`.
2. Abre una ficha y pulsa **Consultar Wikidata**. Se requiere conexión a Internet. La lectura de entidades públicas no requiere una clave. La ficha conserva los datos locales si falla el servicio externo.
3. En **Consultas SPARQL**, elige una consulta, ejecútala y abre **Ver código SPARQL** para inspeccionarla.

## Archivos

| Ruta | Contenido |
|---|---|
| `ontologia/catalogo_videojuegos.owl` | Ontología OWL en RDF/XML para abrir en Protégé |
| `datos/catalogo_videojuegos.ttl` | Ontología y datos locales en Turtle |
| `alineacion/alineacion_enlaces.ttl` | Correspondencias con Schema.org y enlaces de identidad con Wikidata |
| `consultas/` | Filtros, consultas demostrables y unión con los datos de Wikidata |
| `python/catalogo.py` | Consultas RDFLib, ficha local, cliente REST y conversión de JSON a RDF |
| `python/app.py` y `web/` | Servidor HTTP local e interfaz |
| `python/prueba_rdflib.py` | Demostración del avance que ahora comparte los archivos SPARQL con la aplicación |
| `python/verificar.py` | Comprobaciones automatizadas del grafo, la ficha y la integración |

## Consultas demostrables

| Consulta | Resultado con el catálogo incluido |
|---|---|
| Géneros y subgéneros | 4 juegos de Acción o de sus subgéneros |
| Lanzamientos en Switch | 3 lanzamientos posteriores al 1 de enero de 2018 |
| Juegos relacionados | Los dos Zelda comparten franquicia y estudio |
| Puntuaciones | 4 reseñas ordenadas por puntuación |
| Promedio del catálogo | 93.25 |
| Team Cherry en PS5 | `false` en el conjunto local |
| Equivalencias externas | 4 videojuegos locales con identificador de Wikidata |

## Integración con Wikidata

El servidor extrae el QID de la relación `owl:sameAs` de la ficha y consulta `GET /w/rest.php/wikibase/v1/entities/items/{QID}` en `www.wikidata.org`. Valida el identificador, prioriza texto en español y selecciona los sitios oficiales de P856. Convierte la respuesta en triples con `rdfs:label`, `schema:description` y `schema:url`. `enriquecimiento.rq` une el título local y los datos externos mediante el recurso enlazado. El grafo temporal de la ficha se descarta tras la consulta y el Turtle local se conserva.

[Documentación de la API REST de Wikidata](https://www.wikidata.org/wiki/Wikidata:REST_API).

## Verificar

```sh
python python/verificar.py
python python/verificar.py --en-linea
```

El segundo comando incluye una consulta real a Wikidata. La demostración histórica se puede ejecutar con `python python/prueba_rdflib.py` y vuelve a generar `datos/catalogo_con_cambios.ttl`.
