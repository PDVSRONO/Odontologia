const porId = id => document.getElementById(id);
const filtros = porId("filtros");
const datosFicha = porId("datos-ficha");
const ficha = porId("ficha");
let busquedaActual = 0;
let fichaActual = 0;
let consultaActual = 0;

function nodo(etiqueta, texto) {
  const elemento = document.createElement(etiqueta);
  if (texto !== undefined) elemento.textContent = texto;
  return elemento;
}

async function api(ruta) {
  const respuesta = await fetch(ruta);
  const datos = await respuesta.json();
  if (!respuesta.ok) throw new Error(datos.error || "No se pudo completar la solicitud.");
  return datos;
}

function tabla(columnas, filas) {
  const contenedor = nodo("div");
  contenedor.className = "tabla";
  contenedor.tabIndex = 0;
  contenedor.setAttribute("aria-label", "Tabla de resultados");
  const elemento = nodo("table");
  const encabezado = elemento.createTHead().insertRow();
  for (const columna of columnas) {
    const celda = nodo("th", columna);
    celda.scope = "col";
    encabezado.append(celda);
  }
  const cuerpo = elemento.createTBody();
  for (const fila of filas) {
    const registro = cuerpo.insertRow();
    for (const valor of fila) registro.append(nodo("td", valor ?? "—"));
  }
  contenedor.append(elemento);
  return contenedor;
}

function codigo(texto) {
  const detalle = nodo("details");
  const bloque = nodo("pre");
  bloque.append(nodo("code", texto));
  detalle.append(nodo("summary", "Ver código SPARQL"), bloque);
  return detalle;
}

function enlace(url, etiqueta) {
  const elemento = nodo("a", etiqueta ?? url);
  elemento.href = url;
  elemento.target = "_blank";
  elemento.rel = "noopener noreferrer";
  return elemento;
}

async function buscar() {
  const solicitud = ++busquedaActual;
  const estado = porId("estado-juegos");
  const lista = porId("juegos");
  const parametros = new URLSearchParams(new FormData(filtros));
  lista.replaceChildren();
  estado.textContent = "Consultando el grafo…";
  try {
    const juegos = await api("/api/juegos?" + parametros);
    if (solicitud !== busquedaActual) return;
    estado.textContent = juegos.length === 1 ? "1 juego encontrado" : juegos.length + " juegos encontrados";
    for (const juego of juegos) {
      const item = nodo("li");
      const boton = nodo("button", juego.titulo);
      boton.type = "button";
      boton.className = "juego";
      boton.setAttribute("aria-pressed", "false");
      boton.addEventListener("click", () => abrirFicha(juego.id, boton));
      item.append(boton);
      lista.append(item);
    }
    if (lista.firstElementChild) {
      const primero = lista.firstElementChild.firstElementChild;
      await abrirFicha(juegos[0].id, primero);
    } else {
      ++fichaActual;
      ficha.setAttribute("aria-busy", "false");
      porId("titulo-ficha").textContent = "Ficha del juego";
      porId("estado-ficha").textContent = "Prueba con otros filtros.";
      datosFicha.replaceChildren();
    }
  } catch (error) {
    if (solicitud === busquedaActual) estado.textContent = error.message;
  }
}

async function abrirFicha(clave, boton) {
  const solicitud = ++fichaActual;
  const estado = porId("estado-ficha");
  for (const juego of document.querySelectorAll(".juego")) juego.setAttribute("aria-pressed", String(juego === boton));
  ficha.setAttribute("aria-busy", "true");
  porId("titulo-ficha").textContent = boton.textContent;
  estado.textContent = "Cargando ficha…";
  datosFicha.replaceChildren();
  const ruta = "/api/juegos/" + encodeURIComponent(clave);
  try {
    const juego = await api(ruta);
    if (solicitud !== fichaActual) return;
    estado.textContent = "";
    const atributos = nodo("dl");
    for (const [titulo, valor] of Object.entries({
      "Lanzamiento original": juego.fecha,
      "Desarrollo": juego.estudios,
      "Edición": juego.editores,
      "Géneros": juego.generos,
      "Franquicia": juego.franquicias,
      "Clasificación": juego.clasificacion,
      "Modo": juego.modo,
      "Reseñas": juego.resenas.map(resena => resena.puntuacion + "/100 · " + resena.fuente),
    })) {
      const bloque = nodo("div");
      bloque.append(nodo("dt", titulo), nodo("dd", (Array.isArray(valor) ? valor.join(", ") : valor) || "—"));
      atributos.append(bloque);
    }
    datosFicha.append(nodo("p", juego.descripcion), atributos, nodo("h4", "Lanzamientos por plataforma"),
      tabla(["Plataforma", "Fecha", "Región"], juego.lanzamientos.map(l => [l.plataforma, l.fecha, l.region])));
    const fuente = nodo("section");
    fuente.className = "fuente";
    fuente.append(nodo("h4", "Datos de Wikidata"));
    if (juego.qid) {
      const consultar = nodo("button", "Consultar Wikidata");
      const estadoWikidata = nodo("p");
      estadoWikidata.setAttribute("role", "status");
      const detalle = nodo("div");
      consultar.type = "button";
      consultar.addEventListener("click", () => enriquecer(ruta, consultar, estadoWikidata, detalle));
      fuente.append(consultar, estadoWikidata, detalle);
    } else {
      fuente.append(nodo("p", "Esta ficha no tiene un identificador de Wikidata verificado."));
    }
    datosFicha.append(fuente);
  } catch (error) {
    if (solicitud === fichaActual) estado.textContent = error.message;
  } finally {
    if (solicitud === fichaActual) ficha.setAttribute("aria-busy", "false");
  }
}

async function enriquecer(ruta, boton, estado, detalle) {
  boton.disabled = true;
  detalle.replaceChildren();
  estado.textContent = "Consultando Wikidata…";
  try {
    const datos = await api(ruta + "/wikidata");
    estado.textContent = "Consulta completada · " + datos.qid;
    const origen = nodo("p", "Fuente ");
    origen.append(enlace(datos.fuente, "Wikidata · " + datos.qid));
    detalle.append(nodo("p", datos.etiqueta),
      nodo("p", datos.descripcion ? datos.descripcion + " [" + datos.idioma + "]" : "Wikidata no proporciona una descripción en español o inglés."),
      origen);
    if (datos.sitios.length) {
      const sitios = nodo("ul");
      for (const url of datos.sitios) {
        const item = nodo("li");
        item.append(enlace(url));
        sitios.append(item);
      }
      detalle.append(nodo("p", "Sitios oficiales"), sitios);
    }
    const consulta = new Date(datos.consultado);
    detalle.append(nodo("p", "Consultado " + consulta.toLocaleString("es-PE")),
      nodo("p", datos.juego.split("#").at(-1) + " owl:sameAs wd:" + datos.qid), codigo(datos.codigo));
  } catch (error) {
    estado.textContent = error.message;
  } finally {
    boton.disabled = false;
  }
}

async function ejecutarConsulta() {
  const solicitud = ++consultaActual;
  const id = porId("consulta-id").value;
  const estado = porId("estado-consulta");
  const resultado = porId("resultado");
  resultado.replaceChildren();
  estado.textContent = "Ejecutando consulta…";
  try {
    const datos = await api("/api/consultas/" + encodeURIComponent(id));
    if (solicitud !== consultaActual) return;
    estado.textContent = "Consulta ejecutada";
    resultado.append(nodo("h3", datos.titulo), nodo("p", datos.proposito));
    if ("respuesta" in datos) {
      resultado.append(nodo("p", datos.respuesta ? "ASK → true (sí)" : "ASK → false (sin coincidencias en el catálogo)"));
    } else if (datos.filas.length) {
      resultado.append(tabla(datos.columnas, datos.filas.map(fila => datos.columnas.map(c => fila[c]))));
    } else {
      resultado.append(nodo("p", "La consulta no devolvió filas."));
    }
    resultado.append(codigo(datos.codigo));
  } catch (error) {
    if (solicitud === consultaActual) estado.textContent = error.message;
  }
}

filtros.addEventListener("submit", evento => {
  evento.preventDefault();
  buscar();
});
porId("consulta").addEventListener("submit", evento => {
  evento.preventDefault();
  ejecutarConsulta();
});

api("/api/opciones").then(opciones => {
  for (const campo in opciones) {
    for (const opcion of opciones[campo]) filtros.elements[campo].add(new Option(opcion.nombre, opcion.id));
  }
}).catch(error => { porId("estado-juegos").textContent = error.message; });
api("/api/consultas").then(consultas => {
  for (const consulta of consultas) porId("consulta-id").add(new Option(consulta.titulo, consulta.id));
}).catch(error => { porId("estado-consulta").textContent = error.message; });
buscar();
