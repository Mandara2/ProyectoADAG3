/* Proyecto Ruta — interfaz web.
   Esta página NO calcula ningún algoritmo: todo sale de /api/resolver
   (src/servidor.py). Aquí solo hay presentación: qué mostrar en cada paso,
   tablas, cajitas y tarjetas. Las comparaciones que aparecen (por ejemplo
   DP[i][b] contra DP[i−1][b] para dibujar ↑ o ↖) solo deciden el dibujo. */
"use strict";

// ===========================================================================
// Pestañas
// ===========================================================================

const PESTANAS = [
  { id: "acelerar", nombre: "Acelerar", porDefecto: "ejemplo_tres_etapas.json",
    es: (c) => c.tipo === "aceleracion",
    corta: "Elegir qué etapas de una cadena acelerar con un presupuesto B (mochila 0/1, programación dinámica).",
    intro: "Una solicitud pasa por etapas en fila. Con un presupuesto B se pueden pagar mejoras que acortan algunas etapas. ¿Cuáles pagar para que termine lo antes posible? Es una mochila 0/1: se resuelve exacto con programación dinámica (la tabla DP) y luego se reconstruye la decisión recorriendo la tabla hacia atrás." },
  { id: "auditar", nombre: "Auditar", porDefecto: "auditoria_ejemplo.json",
    es: (c) => c.tipo === "auditoria" && !c.con_costos,
    corta: "Cubrir todas las categorías de riesgo con la menor cantidad de interacciones (voraz).",
    intro: "Hay que revisar todas las categorías de riesgo usando la menor cantidad de interacciones (cobertura de conjuntos, un problema NP-difícil). Se usa un algoritmo voraz: en cada vuelta se elige la interacción que cubre más categorías que todavía faltan. Se compara con el mínimo real (fuerza bruta) y con la garantía teórica H(d)." },
  { id: "ponderada", nombre: "Ponderada", porDefecto: "ponderada_ejemplo.json",
    es: (c) => c.tipo === "auditoria" && !!c.con_costos,
    corta: "Cubrir todas las categorías gastando lo menos posible (voraz por costo ÷ nuevas).",
    intro: "Igual que Auditar, pero cada interacción tiene un costo y se quiere cubrir todo gastando lo menos posible. El voraz elige en cada vuelta la interacción con menor costo por categoría nueva (costo ÷ nuevas). Se compara con el costo mínimo real y con la garantía H(d)." },
  { id: "conjunto", nombre: "Presupuesto conjunto", porDefecto: "combinado_con_perdida.json",
    es: (c) => c.tipo === "combinado",
    corta: "Un solo presupuesto paga la auditoría y las mejoras: ¿cuánto se pierde auditando con el voraz?",
    intro: "Un solo presupuesto B paga primero la auditoría y, con lo que sobra, las mejoras de Acelerar. Se comparan dos caminos: auditar con la cobertura más barata (exacta) o con la del voraz. La tabla de la mochila se llena una sola vez y se lee en la columna de lo que sobra." },
  { id: "paralelo", nombre: "En paralelo", porDefecto: "dag_ramas.json",
    es: (c) => c.tipo === "dag",
    corta: "Etapas en un grafo: acelerar la ruta crítica (heurística) frente al exacto.",
    intro: "Las etapas forman un grafo: algunas van a la vez y otras esperan a otras. La duración es la de la ruta más larga (ruta crítica). La heurística acelera, vuelta a vuelta, la etapa de la ruta crítica con mayor ahorro por costo (d ÷ c); se compara con el exacto, que prueba todas las combinaciones." },
];

const estado = {
  casos: { subidos: [], ejemplos: [], demo: [] },
  activa: "acelerar",
  elegido: {},      // pestaña -> "origen|archivo"
  paneles: {},      // pestaña -> nodos del panel
  pedidos: {},      // pestaña -> número del último pedido (descarta respuestas viejas)
  modo: {},         // pestaña -> "paso" | "todo"
  vista: {},        // pestaña -> {r, archivo, pasos, indice, nodos}
  verMas: {},       // pestaña -> enunciado abierto en la columna izquierda
  panelAbierto: null, // "pseudo" | "claves" | "datos" | null
  pegar: null,      // nodos de la caja «Pegar JSON»
  logError: {},     // pestaña -> .log del último error del servidor (si lo hubo)
  historial: { filtro: "", elegidos: new Set() },
  reproduccion: null,
};

const pestanaDe = (caso) => PESTANAS.find((p) => p.es(caso));
const pestanaPorId = (id) => PESTANAS.find((p) => p.id === id);
const DESC = window.DESCRIPCIONES || {};
const clave = window.claveDescripcion || ((a) => a.replace(/\.json$/, ""));

// ===========================================================================
// Utilidades de presentación
// ===========================================================================

function el(etiqueta, atributos = {}, ...hijos) {
  const nodo = document.createElement(etiqueta);
  for (const [k, v] of Object.entries(atributos)) {
    if (v == null || v === false) continue;
    if (k === "class") nodo.className = v;
    else if (k === "text") nodo.textContent = v;
    else if (k.startsWith("on")) nodo.addEventListener(k.slice(2), v);
    else nodo.setAttribute(k, v === true ? "" : v);
  }
  for (const h of hijos.flat(Infinity)) {
    if (h == null || h === false) continue;
    nodo.append(h instanceof Node ? h : String(h));
  }
  return nodo;
}

const NS = "http://www.w3.org/2000/svg";
function svg(etiqueta, atributos = {}, ...hijos) {
  const nodo = document.createElementNS(NS, etiqueta);
  for (const [k, v] of Object.entries(atributos)) if (v != null) nodo.setAttribute(k, v);
  for (const h of hijos) if (h != null) nodo.append(h instanceof Node ? h : String(h));
  return nodo;
}

const mono = (texto) => el("span", { class: "mono" }, texto);
const negrita = (texto) => el("b", {}, texto);

/** Número con coma decimal (máx. 3 decimales). */
function num(x) {
  if (typeof x !== "number") return String(x);
  if (Number.isInteger(x)) return String(x);
  return x.toLocaleString("es-CO", { maximumFractionDigits: 3 });
}

/** {fraccion, valor} -> "25/12 ≈ 2,083" o "3/2 = 1,5". */
function frac(f) {
  if (f == null) return "—";
  if (typeof f === "number") return num(f);
  const [a, b] = f.fraccion.split("/");
  if (b === "1") return a;
  const exacto = Math.abs(f.valor * 1000 - Math.round(f.valor * 1000)) < 1e-9;
  return `${f.fraccion} ${exacto ? "=" : "≈"} ${num(f.valor)}`;
}

/** "44/4" -> "44 ÷ 4 = 11" (la razón ya viene calculada del servidor; esto solo la escribe). */
function razonTexto(texto) {
  const m = /^(\d+)\/(\d+)$/.exec(String(texto));
  if (!m) return String(texto);
  return `${m[1]} ÷ ${m[2]} = ${num(Number(m[1]) / Number(m[2]))}`;
}

const lista = (xs) => (xs && xs.length ? xs.join(", ") : "ninguna");
const corchetes = (xs) => "[" + (xs || []).join(", ") + "]";
const plural = (n, uno, varios) => `${n} ${n === 1 ? uno : varios}`;

function fecha(iso) {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  const dos = (n) => String(n).padStart(2, "0");
  return `${dos(d.getDate())}/${dos(d.getMonth() + 1)}/${d.getFullYear()} ${dos(d.getHours())}:${dos(d.getMinutes())}`;
}

function tarjeta(titulo, ...contenido) {
  return el("section", { class: "tarjeta aparece" }, titulo ? el("h2", {}, titulo) : null, ...contenido);
}

function tarjetaRoja(titulo, ...contenido) {
  return el("section", { class: "tarjeta tarjeta-roja aparece" }, el("h2", {}, titulo), ...contenido);
}

/**
 * Tabla simple. columnas: [{t, num?, clase?}]; filas: arreglos de celdas
 * (texto, nodo o {v, clase, th}). opciones: {alto, claseTabla, claseFila(i)}.
 */
function tabla(columnas, filas, opciones = {}) {
  const thead = el("thead", {}, el("tr", {},
    columnas.map((c) => el("th", { class: [c.num ? "num" : "", c.clase || ""].join(" ").trim() || null, scope: "col" }, c.t))));
  const tbody = el("tbody");
  filas.forEach((fila, i) => {
    const tr = el("tr", { class: opciones.claseFila ? opciones.claseFila(i) : null });
    fila.forEach((celda, j) => {
      const col = columnas[j] || {};
      const obj = celda !== null && typeof celda === "object" && !(celda instanceof Node) ? celda : { v: celda };
      const clases = [col.num ? "num" : "", obj.clase || ""].join(" ").trim() || null;
      tr.append(el(obj.th ? "th" : "td", { class: clases, scope: obj.th ? "row" : null }, obj.v));
    });
    tbody.append(tr);
  });
  return el("div", { class: "desplazable" + (opciones.alto ? " alto" : "") },
    el("table", { class: opciones.claseTabla || null }, thead, tbody));
}

const datoLinea = (...datos) => el("div", { class: "datos-linea" },
  datos.filter(Boolean).map(([rotulo, valor]) => el("span", { class: "dato" }, rotulo + " ", el("b", {}, valor))));

const marca = (ok) => ok === true ? el("span", { class: "ok" }, "✓")
  : ok === false ? el("span", { class: "mal" }, "✗") : el("span", { class: "na" }, "—");

// ===========================================================================
// Red
// ===========================================================================

async function pedir(url, opciones) {
  let respuesta;
  try {
    respuesta = await fetch(url, opciones);
  } catch {
    return { codigo: 0, cuerpo: { error: "no hay conexión con el servidor (¿está corriendo python src/servidor.py?)" } };
  }
  let cuerpo;
  try { cuerpo = await respuesta.json(); } catch { cuerpo = { error: `respuesta no válida (${respuesta.status})` }; }
  return { codigo: respuesta.status, cuerpo };
}

async function cargarCasos() {
  const { codigo, cuerpo } = await pedir("/api/casos");
  if (codigo === 200) estado.casos = { demo: [], ...cuerpo };
  for (const p of PESTANAS) llenarSelects(p.id);
  llenarDemo();
  return codigo === 200;
}

// ===========================================================================
// Estructura: cabecera (pestañas + acciones), franja y paneles
// ===========================================================================

function construir() {
  const nav = document.getElementById("pestanas");
  const contenedor = document.getElementById("paneles");
  for (const p of PESTANAS) {
    nav.append(el("button", {
      class: "pestana", role: "tab", id: "tab-" + p.id, "aria-controls": "panel-" + p.id,
      "aria-selected": "false", type: "button", onclick: () => activar(p.id),
    }, p.nombre));
    estado.modo[p.id] = "paso";
    contenedor.append(construirPanel(p));
  }
  construirAcciones();
  construirPegar();
  document.body.append(construirFormatos());
  document.body.append(construirMano());
  construirArrastre();
  document.addEventListener("keydown", teclas);
  window.addEventListener("resize", alCambiarTamano);
  alCambiarTamano();
}

/** Botones globales de la cabecera: Subir archivo, Pegar JSON, Formatos aceptados. */
function construirAcciones() {
  const acciones = document.getElementById("acciones");
  const entrada = el("input", { type: "file", id: "archivo", accept: ".json,application/json", class: "oculto-visual" });
  entrada.addEventListener("change", () => {
    const archivo = entrada.files[0];
    if (archivo) subirArchivo(archivo);
    entrada.value = "";
  });
  acciones.append(
    el("label", { class: "boton", for: "archivo", tabindex: "0",
      title: "Sube un .json (caso propio, monitor o lote). Se abre en la pestaña que le corresponde. También puedes arrastrarlo a la página.",
      onkeydown: (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); entrada.click(); } } }, "Subir archivo"),
    entrada,
    el("button", { class: "boton secundario", type: "button", id: "boton-pegar", "aria-expanded": "false", "aria-controls": "pegar",
      onclick: () => alternarPegar() }, "Pegar JSON"),
    el("button", { class: "boton secundario", type: "button", onclick: abrirFormatos }, "Formatos aceptados"),
    el("button", { class: "boton secundario", type: "button", id: "boton-mano",
      title: "Escribe un caso en tablas (filas que se agregan y se quitan) para la pestaña abierta. Se valida antes de enviarlo.",
      onclick: () => abrirMano(estado.activa) }, "Ingresar a mano"));
}

/** Caja flotante «Pegar JSON» (bajo la cabecera, a la derecha). También carga los casos de demostración. */
function construirPegar() {
  const caja = document.getElementById("pegar");
  const texto = el("textarea", { spellcheck: "false", placeholder: '{"id": "mi_caso", ...}', "aria-label": "JSON del caso" });
  const demo = el("select", { "aria-label": "Casos de demostración" });
  demo.addEventListener("change", () => {
    const archivo = demo.value;
    demo.value = "";
    if (archivo) subirDemo(archivo);
  });
  caja.append(
    el("div", { class: "flotante-cabeza" },
      el("h2", {}, "Pegar JSON"),
      el("button", { class: "cerrar", type: "button", "aria-label": "Cerrar", onclick: () => alternarPegar(false) }, "✕")),
    el("p", { class: "ayuda" }, "Pega un caso, un archivo del monitor o un lote y pulsa «Correr». Cada caso se abre en la pestaña que le corresponde."),
    texto,
    el("div", { class: "acciones" },
      el("button", { class: "boton", type: "button", onclick: () => enviar("pegado.json", texto.value) }, "Correr"),
      el("span", { class: "separador" }),
      el("label", { class: "ayuda" }, "o carga una demostración: ", demo)));
  estado.pegar = { caja, texto, demo };
}

function alternarPegar(abrir) {
  const { caja, texto } = estado.pegar;
  const ver = abrir == null ? caja.hidden : abrir;
  caja.hidden = !ver;
  document.getElementById("boton-pegar").setAttribute("aria-expanded", String(ver));
  if (ver) texto.focus();
}

function construirArrastre() {
  let profundidad = 0;
  const cuerpo = document.body;
  const conArchivos = (e) => e.dataTransfer && [...e.dataTransfer.types].includes("Files");
  cuerpo.addEventListener("dragenter", (e) => { if (!conArchivos(e)) return; e.preventDefault(); profundidad++; cuerpo.classList.add("arrastrando"); });
  cuerpo.addEventListener("dragover", (e) => { if (conArchivos(e)) e.preventDefault(); });
  cuerpo.addEventListener("dragleave", () => { if (--profundidad <= 0) { profundidad = 0; cuerpo.classList.remove("arrastrando"); } });
  cuerpo.addEventListener("drop", (e) => {
    if (!conArchivos(e)) return;
    e.preventDefault();
    profundidad = 0;
    cuerpo.classList.remove("arrastrando");
    const archivo = e.dataTransfer.files[0];
    if (archivo) subirArchivo(archivo);
  });
}

/** Cada pestaña: la franja (desplegable de ejemplos + resultado + modo) y la vista. */
function construirPanel(p) {
  const select = el("select", { id: "select-" + p.id, "aria-label": "Ejemplos y casos subidos de " + p.nombre });
  select.addEventListener("change", () => { if (select.value) elegir(p.id, select.value); });
  const info = el("div", { class: "franja-info" });
  const botonesModo = ["paso", "todo"].map((m) => el("button", {
    type: "button", class: "segmento", "data-modo": m, "aria-pressed": m === "paso" ? "true" : "false",
    onclick: () => cambiarModo(p.id, m),
  }, m === "paso" ? "Paso a paso" : "Ver todo"));
  const franja = el("div", { class: "franja" },
    el("div", { class: "franja-elegir" }, select),
    info,
    el("div", { class: "segmentos", role: "group", "aria-label": "Modo de vista" }, botonesModo));
  const vista = el("div", { class: "vista" });
  const panel = el("div", { class: "panel", id: "panel-" + p.id, role: "tabpanel", "aria-labelledby": "tab-" + p.id, hidden: true },
    franja, vista);
  estado.paneles[p.id] = { panel, select, info, vista, botonesModo };
  return panel;
}

function etiquetaEjemplo(archivo) {
  const d = DESC[clave(archivo)];
  const base = archivo.replace(/\.json$/, "");
  if (!d) return base;
  return `${d.titulo}${d.monitor ? " [monitor]" : ""} — ${base}`;
}

function llenarSelects(id) {
  const p = pestanaPorId(id);
  const { select } = estado.paneles[id];
  select.replaceChildren();
  const subidos = estado.casos.subidos.filter(p.es);
  const ejemplos = estado.casos.ejemplos.filter(p.es).sort((a, b) => a.archivo.localeCompare(b.archivo));
  select.append(el("option", { value: "" }, subidos.length + ejemplos.length ? "Ejemplos y casos subidos…" : "No hay casos de este tipo"));
  if (subidos.length) {
    select.append(el("optgroup", { label: "Casos subidos" },
      subidos.map((c) => el("option", { value: "subidos|" + c.archivo },
        `${DESC[clave(c.archivo)] ? DESC[clave(c.archivo)].titulo : c.id} · ${fecha(c.fecha)}`))));
  }
  if (ejemplos.length) {
    select.append(el("optgroup", { label: "Ejemplos" },
      ejemplos.map((c) => el("option", { value: "ejemplos|" + c.archivo }, etiquetaEjemplo(c.archivo)))));
  }
  if (estado.elegido[id]) select.value = estado.elegido[id];
}

function llenarDemo() {
  const { demo: select } = estado.pegar;
  select.replaceChildren(el("option", { value: "" }, "Casos de demostración…"));
  const demo = estado.casos.demo || [];
  const buenos = demo.filter((d) => !d.archivo.startsWith("mal_"));
  const malos = demo.filter((d) => d.archivo.startsWith("mal_"));
  const opcion = (d) => el("option", { value: d.archivo }, etiquetaEjemplo(d.archivo));
  if (buenos.length) select.append(el("optgroup", { label: "Se cargan (lotes y monitor)" }, buenos.map(opcion)));
  if (malos.length) select.append(el("optgroup", { label: "Deben fallar (alertas)" }, malos.map(opcion)));
}

function activar(id, { sinDefecto = false } = {}) {
  estado.activa = id;
  detenerReproduccion();
  for (const p of PESTANAS) {
    const activa = p.id === id;
    document.getElementById("tab-" + p.id).setAttribute("aria-selected", String(activa));
    estado.paneles[p.id].panel.hidden = !activa;
  }
  if (location.hash !== "#" + id) history.replaceState(null, "", "#" + id);
  actualizarPagina();
  if (estado.panelAbierto) dibujarDesplegable(true);
  const v = estado.vista[id];
  if (v && v.nodos && estado.modo[id] === "paso") requestAnimationFrame(() => ajustar(v.nodos.lienzo));
  if (!sinDefecto && !estado.elegido[id]) {
    const p = pestanaPorId(id);
    const candidatos = estado.casos.ejemplos.filter(p.es);
    const caso = candidatos.find((c) => c.archivo === p.porDefecto) || candidatos[0];
    if (caso) elegir(id, "ejemplos|" + caso.archivo);
  }
}

function elegir(id, valor) {
  estado.elegido[id] = valor;
  estado.paneles[id].select.value = valor;
  resolver(id, valor);
}

function cambiarModo(id, modo) {
  estado.modo[id] = modo;
  detenerReproduccion();
  for (const b of estado.paneles[id].botonesModo) b.setAttribute("aria-pressed", String(b.dataset.modo === modo));
  actualizarPagina();
  if (estado.vista[id]) dibujarVista(id);
  if (estado.panelAbierto) dibujarDesplegable();
}

/** En «Paso a paso» la página ocupa exactamente la ventana (sin scroll de página); en «Ver todo», scroll normal. */
function actualizarPagina() {
  document.body.classList.toggle("fija", estado.modo[estado.activa] === "paso");
}

function alCambiarTamano() {
  const cabecera = document.querySelector(".encabezado");
  if (cabecera) document.documentElement.style.setProperty("--alto-encabezado", cabecera.offsetHeight + "px");
  const v = estado.vista[estado.activa];
  if (v && v.nodos && estado.modo[estado.activa] === "paso") ajustar(v.nodos.lienzo);
}

// ===========================================================================
// Subida de casos y alertas (globales: lo subido se abre en su pestaña)
// ===========================================================================

function aviso(clase, ...contenido) {
  const avisos = document.getElementById("avisos");
  const nodo = el("div", { class: "aviso " + clase, role: clase === "aviso-error" ? "alert" : null },
    ...contenido,
    el("button", { class: "cerrar", type: "button", "aria-label": "Cerrar aviso", onclick: () => nodo.remove() }, "✕"));
  avisos.append(nodo);
  return nodo;
}

/** Tarjeta (alerta o lote) dentro de la zona de avisos, con su ✕. */
function avisoTarjeta(tarjeta) {
  tarjeta.prepend(el("button", { class: "cerrar cerrar-tarjeta", type: "button", "aria-label": "Cerrar", onclick: () => tarjeta.remove() }, "✕"));
  document.getElementById("avisos").append(tarjeta);
  return tarjeta;
}

const limpiarAvisos = () => document.getElementById("avisos").replaceChildren();

async function subirArchivo(archivo) {
  let texto;
  try { texto = await archivo.text(); } catch {
    limpiarAvisos();
    avisoTarjeta(alertaError(archivo.name, null, "no se pudo leer el archivo", "Prueba abrirlo con un editor de texto y guárdalo como .json (UTF-8)."));
    return;
  }
  enviar(archivo.name, texto);
}

async function subirDemo(archivo) {
  const { codigo, cuerpo } = await pedir("/api/demo?archivo=" + encodeURIComponent(archivo));
  if (codigo !== 200) {
    limpiarAvisos();
    avisoTarjeta(alertaError(archivo, null, cuerpo.error || `error ${codigo}`, ""));
    return;
  }
  enviar(archivo, cuerpo.texto);
}

async function enviar(nombre, texto) {
  limpiarAvisos();
  const { codigo, cuerpo } = await pedir("/api/casos", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ nombre, texto }),
  });
  if (codigo === 201) await cargarCasos();
  mostrarSubida(nombre, codigo, cuerpo);
}

const VARIANTES = ["auditoria_ponderada", "presupuesto_conjunto", "paralelo_sin_cruce", "paralelo_con_cruces"];

/** «Cómo arreglarlo» en español simple, según el mensaje de lectura.py. */
function comoArreglar(mensaje, cuerpo = {}) {
  const m = String(mensaje || "");
  let r;
  if (cuerpo.linea != null || /JSON está mal escrito|no es JSON/.test(m)) {
    const donde = cuerpo.linea != null ? `cerca de la línea ${cuerpo.linea}, columna ${cuerpo.columna}` : "";
    return `El archivo no es JSON válido ${donde}: revisa comas y llaves (falta o sobra una coma, una llave { } o un corchete [ ]). Las comillas deben ser dobles: "id".`;
  }
  if ((r = /a la etapa (\S+) le falta '(\w+)'/.exec(m))) {
    const dag = /^[A-Za-z]/.test(r[1]) && !/^\d/.test(r[1]);
    return `A la etapa ${r[1]} le falta "${r[2]}". Cada etapa necesita ${dag ? "id, t, c y d" : "t, c y d"} (t = cuánto dura, c = cuánto cuesta acelerarla, d = cuánto ahorra).`;
  }
  if ((r = /a la interacción (\S+) le falta '(\w+)'/.exec(m))) {
    return `A la interacción ${r[1]} le falta "${r[2]}". Cada interacción necesita id y cubre (la lista de categorías que revisa).`;
  }
  if ((r = /\(formato del monitor\) a la etapa (\S+) le falta '(\w+)'/.exec(m))) {
    return `A la etapa ${r[1]} le falta "${r[2]}". En el formato del monitor cada etapa necesita duracion_normal, costo_aceleracion y reduccion_tiempo_si_acelera (y, para auditar, costo_auditoria y riesgos_cubiertos_auditoria_completa).`;
  }
  if ((r = /falta el campo '(\w+)'/.exec(m))) {
    return `Al caso le falta "${r[1]}". Aceleración: id, B, etapas. Auditoría: id, tipo, categorias, interacciones. Combinado: además B y etapas. En paralelo: id, tipo, B, etapas y aristas.`;
  }
  if (/no se cumple d <= t/.test(m)) return "Una etapa no puede ahorrar más de lo que dura: d (lo que ahorra) debe ser menor o igual que t (lo que dura).";
  if (/ciclo/.test(m)) return "El flujo tiene un ciclo: ninguna de esas etapas podría empezar, porque cada una espera a otra del mismo ciclo. Quita la flecha que cierra el ciclo.";
  if (/variante desconocida/.test(m)) return `Las variantes que se aceptan en parametros.variante son: ${VARIANTES.join(", ")}. Si no pones variante, el archivo se toma como «monitor completo» y salen todos los casos.`;
  if (/no está en 'categorias'/.test(m)) return "Esa interacción cubre una categoría que no está en la lista «categorias»: agrégala a la lista o corrige el nombre (mayúsculas incluidas).";
  if (/el flujo no es la cadena/.test(m)) return "Acelerar y Presupuesto conjunto suponen etapas en fila (E01 → E02 → E03 …). Si el flujo tiene ramas, usa la variante paralelo_sin_cruce o paralelo_con_cruces (pestaña En paralelo).";
  if (/debe ser un entero >= 0/.test(m)) return "Los números deben ser enteros sin signo (0, 1, 2, …): sin decimales, sin negativos y sin comillas.";
  if (/repetid/.test(m)) return "Hay un nombre repetido: cada id (de etapa, interacción o categoría) debe ser distinto.";
  if (/'tipo' debe ser/.test(m)) return "El campo «tipo» puede ser auditoria, combinado o dag; sin «tipo», el caso es de aceleración.";
  if (/todas deben traer|deben traer 'costo'/.test(m)) return "Si una interacción trae «costo», todas deben traerlo (y en un caso combinado es obligatorio).";
  if ((r = /necesita parametros\.(\w+)/.exec(m))) return `Agrega parametros.${r[1]} al archivo (es el presupuesto de esa variante).`;
  if (/lote/.test(m)) return "Un lote es una lista de casos ([...] o {\"casos\": [...]}); cada elemento debe ser un caso, no otra lista.";
  if (/debe ser una lista/.test(m)) return "Ese campo debe ser una lista entre corchetes [ ].";
  if (/objeto/.test(m)) return "Cada caso debe ser un objeto entre llaves { } con sus campos.";
  return "Revisa el ejemplo de tu formato en «Formatos aceptados».";
}

function alertaError(nombre, formato, mensaje, arreglo) {
  return el("section", { class: "tarjeta tarjeta-roja alerta aparece", role: "alert" },
    el("h2", {}, `No se pudo cargar «${nombre}»`),
    formato ? el("p", {}, "Formato detectado: ", negrita(formato)) : null,
    el("p", {}, "Mensaje del servidor: ", el("span", { class: "mono" }, mensaje)),
    arreglo ? el("p", { class: "arreglo" }, el("b", {}, "Cómo arreglarlo: "), arreglo) : null);
}

function descripcionDeArchivo(nombre) {
  const d = DESC[clave(nombre)];
  if (!d) return null;
  return el("p", { class: "ayuda" }, el("b", {}, d.titulo + ": "), d.muestra, " ", el("b", {}, "Deberían ver: "), d.deberian);
}

function botonIr(g) {
  const valor = "subidos|" + g.archivo;
  return el("button", { class: "boton pequeno", type: "button", onclick: () => {
    activar(g.pestana, { sinDefecto: true });
    elegir(g.pestana, valor);
  } }, `Abrir en «${g.nombre_pestana}»`);
}

function mostrarSubida(nombre, codigo, cuerpo) {
  const guardados = cuerpo.guardados || [];
  const fallidos = cuerpo.fallidos || [];
  const formato = cuerpo.formato || null;
  const varios = formato === "lote" || formato === "monitor completo";

  if (!varios) {
    if (codigo !== 201) {
      const msg = cuerpo.error || `error ${codigo}`;
      const alerta = alertaError(nombre, formato, msg, comoArreglar(msg, cuerpo));
      const d = descripcionDeArchivo(nombre);
      if (d) alerta.append(d);
      avisoTarjeta(alerta);
      return;
    }
    // Un solo caso: se abre directamente en la pestaña que le corresponde.
    const g = guardados[0];
    alternarPegar(false);
    const nota = aviso("aviso-info", el("span", {}, negrita(nombre), ` se guardó (formato: ${formato}) y se abrió en «${g.nombre_pestana}».`));
    setTimeout(() => nota.remove(), 6000);
    activar(g.pestana, { sinDefecto: true });
    elegir(g.pestana, "subidos|" + g.archivo);
    return;
  }

  alternarPegar(false);
  const total = guardados.length + fallidos.length;
  const filas = [
    ...guardados.map((g) => ({ orden: g.indice || 0, g })),
    ...fallidos.map((f) => ({ orden: f.indice || 0, f })),
  ].sort((a, b) => a.orden - b.orden);
  const tarjetaLote = el("section", { class: "tarjeta aparece alerta" + (fallidos.length ? " tarjeta-roja" : " tarjeta-ok") },
    el("h2", {}, `${nombre}: ${guardados.length} de ${total} ${total === 1 ? "caso cargó" : "casos cargaron"}`),
    el("p", {}, "Formato detectado: ", negrita(formato), ". Cada caso va a su pestaña: usa «Abrir en …»."),
    descripcionDeArchivo(nombre),
    (cuerpo.notas || []).map((n) => el("p", { class: "ayuda" }, "Nota: ", n)),
    tabla([{ t: "Caso" }, { t: "Problema" }, { t: "" }, { t: "Pestaña" }, { t: "Detalle" }, { t: "" }],
      filas.map(({ g, f }) => g
        ? [g.indice ? `caso ${g.indice}` : "—", g.problema, { v: "✓", clase: "ok centro" }, g.nombre_pestana,
          el("span", { class: "mono" }, g.id), botonIr(g)]
        : [f.indice ? `caso ${f.indice}` : "—", f.problema || "—", { v: "✗", clase: "mal centro" }, "—",
          el("div", {}, el("span", { class: "mono" }, f.error), el("div", { class: "arreglo" }, el("b", {}, "Cómo arreglarlo: "), comoArreglar(f.error))), ""])));
  avisoTarjeta(tarjetaLote);
}

// ===========================================================================
// Panel «Formatos aceptados»
// ===========================================================================

const EJEMPLOS_FORMATO = [
  ["Propio · aceleración (pestaña Acelerar)", "Sin «tipo». t = duración, c = costo de acelerar, d = cuánto ahorra (d ≤ t).",
    { id: "mi_cadena", B: 10, etapas: [{ t: 8, c: 4, d: 3 }, { t: 5, c: 3, d: 2 }, { t: 9, c: 5, d: 4 }] }],
  ["Propio · auditoría (pestaña Auditar)", "Cada interacción dice qué categorías cubre.",
    { id: "mi_auditoria", tipo: "auditoria", categorias: ["S", "P", "F"], interacciones: [{ id: "I1", cubre: ["S", "P"] }, { id: "I2", cubre: ["F"] }] }],
  ["Propio · auditoría con costos (pestaña Ponderada)", "Igual, pero todas las interacciones traen «costo».",
    { id: "mi_ponderada", tipo: "auditoria", categorias: ["S", "P", "F"], interacciones: [{ id: "I1", cubre: ["S", "P", "F"], costo: 9 }, { id: "I2", cubre: ["S", "P"], costo: 4 }, { id: "I3", cubre: ["F"], costo: 3 }] }],
  ["Propio · presupuesto conjunto", "Etapas en fila + interacciones con costo + un único B.",
    { id: "mi_combinado", tipo: "combinado", B: 16, etapas: [{ t: 9, c: 4, d: 4 }, { t: 7, c: 3, d: 2 }], categorias: ["S", "P"], interacciones: [{ id: "I1", cubre: ["S", "P"], costo: 8 }, { id: "I2", cubre: ["S"], costo: 3 }, { id: "I3", cubre: ["P"], costo: 3 }] }],
  ["Propio · en paralelo (dag)", "Cada etapa con id; las aristas [desde, hasta] dicen quién espera a quién.",
    { id: "mi_grafo", tipo: "dag", B: 4, etapas: [{ id: "A", t: 3, c: 1, d: 2 }, { id: "B", t: 5, c: 2, d: 3 }, { id: "C", t: 2, c: 3, d: 1 }], aristas: [["A", "C"], ["B", "C"]] }],
  ["Monitor con variante", `parametros.variante puede ser: ${VARIANTES.join(", ")}. Sale un solo caso.`,
    { caso: "mi_variante", parametros: { variante: "paralelo_sin_cruce", presupuesto_aceleracion_B: 3 },
      flujo: [{ origen: "E01", destino: "E02" }],
      etapas: [{ id: "E01", duracion_normal: 4, costo_aceleracion: 1, reduccion_tiempo_si_acelera: 2 },
        { id: "E02", duracion_normal: 6, costo_aceleracion: 2, reduccion_tiempo_si_acelera: 3 }] }],
  ["Monitor completo (sin variante)", "Salen hasta 5 casos: aceleración, auditoría, ponderada, presupuesto conjunto y en paralelo. El costo de auditar es costo_auditoria o, si falta, el de la variación «completa»; las «parcial» se ignoran.",
    { caso: "mi_monitor", parametros: { presupuesto_aceleracion_B: 5, presupuesto_conjunto_aceleracion_y_auditoria: 12 },
      flujo: [{ origen: "E01", destino: "E02" }],
      categorias_riesgo: [{ id: "R1", categoria: "privacidad", importancia: 1 }, { id: "R2", categoria: "sesgo", importancia: 1 }],
      etapas: [
        { id: "E01", duracion_normal: 8, costo_aceleracion: 3, reduccion_tiempo_si_acelera: 3, riesgos_cubiertos_auditoria_completa: ["R1"],
          variaciones_auditoria: [{ id: "completa", costo: 2, riesgos_cubiertos: ["R1"] }] },
        { id: "E02", duracion_normal: 6, costo_aceleracion: 2, reduccion_tiempo_si_acelera: 2, riesgos_cubiertos_auditoria_completa: ["R1", "R2"],
          variaciones_auditoria: [{ id: "parcial", costo: 2, riesgos_cubiertos: ["R2"] }, { id: "completa", costo: 4, riesgos_cubiertos: ["R1", "R2"] }] }] }],
  ["Lote", "Una lista [caso, caso, …] o {\"casos\": [...]}. Cada elemento puede estar en cualquiera de los formatos de arriba. Se guardan los buenos y se reportan los malos.",
    { casos: [{ id: "lote_a", B: 3, etapas: [{ t: 5, c: 2, d: 2 }] },
      { id: "lote_b", tipo: "auditoria", categorias: ["S"], interacciones: [{ id: "I1", cubre: ["S"] }] }] }],
];

/** JSON con sangría de 2 espacios, pero cada objeto o lista pequeña en una sola línea. */
function jsonCompacto(valor) {
  return JSON.stringify(valor, null, 2)
    .replace(/\{[^{}[\]]*\}|\[[^{}[\]]*\]/g, (m) => m.replace(/\s*\n\s*/g, " "));
}

function construirFormatos() {
  const dialogo = el("dialog", { class: "formatos", id: "formatos", "aria-labelledby": "titulo-formatos" });
  const cuerpo = el("div", { class: "formatos-cuerpo" },
    el("p", {}, "Se puede subir un archivo .json, arrastrarlo a la página o pegarlo. El servidor detecta el formato solo. Cada caso que sale se guarda en casos_web/ y se abre en su pestaña."),
    EJEMPLOS_FORMATO.map(([titulo, nota, ejemplo]) => {
      const texto = jsonCompacto(ejemplo);
      return el("section", { class: "formato" },
        el("h3", {}, titulo),
        el("p", { class: "ayuda" }, nota),
        el("pre", {}, texto),
        el("button", { class: "boton pequeno secundario", type: "button", onclick: () => {
          estado.pegar.texto.value = texto;
          dialogo.close();
          alternarPegar(true);
        } }, "Usar en «Pegar JSON»"));
    }));
  dialogo.append(
    el("div", { class: "formatos-cabeza" },
      el("h2", { id: "titulo-formatos" }, "Formatos aceptados"),
      el("button", { class: "cerrar", type: "button", "aria-label": "Cerrar", onclick: () => dialogo.close() }, "✕")),
    cuerpo);
  dialogo.addEventListener("click", (e) => { if (e.target === dialogo) dialogo.close(); });
  return dialogo;
}

function abrirFormatos() {
  const d = document.getElementById("formatos");
  if (typeof d.showModal === "function") d.showModal(); else d.setAttribute("open", "");
}

// ===========================================================================
// Resolver y dibujar
// ===========================================================================

async function resolver(id, valor) {
  const [origen, archivo] = valor.split("|");
  const { vista } = estado.paneles[id];
  const pedido = estado.pedidos[id] = (estado.pedidos[id] || 0) + 1;
  detenerReproduccion();
  vista.replaceChildren(el("p", { class: "cargando" }, "Calculando…"));
  const { codigo, cuerpo } = await pedir(`/api/resolver?origen=${encodeURIComponent(origen)}&archivo=${encodeURIComponent(archivo)}`);
  if (pedido !== estado.pedidos[id]) return;
  if (codigo !== 200) {
    estado.vista[id] = null;
    estado.logError[id] = cuerpo && cuerpo.log_nombre ? cuerpo.log_nombre : null;
    dibujarFranja(id);
    vista.replaceChildren(alertaServidor(archivo, codigo, cuerpo));
    if (estado.panelAbierto && estado.activa === id) dibujarDesplegable(true);
    return;
  }
  estado.logError[id] = null;
  const rastreo = vigilar(cuerpo);
  const r = rastreo.r;
  rastreoActual = rastreo;
  let pasos, fallo = null;
  try {
    pasos = CONSTRUCTORES[id](r);
  } catch (error) {
    console.error(error);
    fallo = error;
    pasos = pasosDesdeInforme(id, r, error);
  }
  // Se ensaya todo lo que la página puede leer de la respuesta, para saber qué campos no conoce.
  ensayar(() => INFORMES[id](r, el("div")));
  ensayar(() => DATOS_COMPACTOS[id](r));
  ensayar(() => DATOS_COMPLETOS[id](r));
  ensayar(() => COMPROBACIONES[id](r));
  ensayar(() => medicionFranja(r));
  ensayar(() => resumenAutomatico(r));
  ensayar(() => window.PSEUDOCODIGO.PESTANAS[id].forEach((b) => b.conteo && b.conteo(r)));
  ensayar(() => window.CLAVES[id].forEach((c) => c.caso && ensayar(() => c.caso(r))));
  ensayar(() => [r.veredicto, r.log, r.log_nombre, r.log_correcto, r.log_error, r.tipo]);
  const otros = otrosDatos(cuerpo, rastreo.usados);
  if (otros.length && !fallo) {
    pasos.push({ seccion: "Otros datos", titulo: "Otros datos",
      frase: `La respuesta del servidor trae ${plural(otros.length, "campo", "campos")} que esta página no conoce: ${otros.map(([k]) => k).join(", ")}. Se muestran tal cual, sin tocar el JavaScript.`,
      visual: () => el("div", {}, contenidoOtros(otros)),
      resumen: pasos.length ? pasos[pasos.length - 1].resumen : "" });
  }
  estado.vista[id] = { r, crudo: cuerpo, rastreo, otros, archivo, valor, pasos, indice: 0 };
  dibujarVista(id);
  if (estado.panelAbierto && estado.activa === id) dibujarDesplegable(true);
}

const preferirSinMovimiento = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function dibujarVista(id) {
  const v = estado.vista[id];
  const { vista } = estado.paneles[id];
  vista.replaceChildren();
  v.nodos = null;
  dibujarFranja(id);
  if (estado.modo[id] === "todo") {
    const chips = el("nav", { class: "chips", "aria-label": "Secciones" });
    const informe = el("div", { class: "informe" });
    const p = pestanaPorId(id);
    informe.append(el("p", { class: "intro-pestana" }, el("b", {}, p.nombre + ": "), p.intro));
    rastreoActual = v.rastreo;
    informe.append(seguro("Enunciado", () => tarjetaEnunciado(id, v.r, v.archivo)));
    try {
      INFORMES[id](v.r, informe);
    } catch (error) {     // falló antes de llegar a sus secciones (por ejemplo, al leer la entrada)
      console.error(error);
      informe.append(tarjetaCruda("Resultado", error, v.crudo && v.crudo.resultado));
    }
    if (v.otros && v.otros.length) {
      const numeradas = [...informe.querySelectorAll(".tarjeta > h2")].filter((h) => /^\d+\./.test(h.textContent)).length;
      informe.append(tarjeta(`${numeradas + 1}. Otros datos`, contenidoOtros(v.otros)));
    }
    vista.append(el("div", { class: "barra-todo" }, chips, botonesPaneles()), informe);
    const titulos = [...informe.querySelectorAll(".tarjeta > h2")].filter((h) => /^\d+\./.test(h.textContent));
    chips.append(...titulos.map((h) => el("button", { class: "chip-seccion", type: "button",
      onclick: () => h.parentElement.scrollIntoView({ block: "start", behavior: preferirSinMovimiento() ? "auto" : "smooth" }) },
      h.textContent.replace(/^(\d+)\.\s*/, "$1 "))));
    return;
  }
  // Paso a paso: dos columnas de alto fijo.
  const lado = el("div", { class: "lado" });
  const lienzo = el("div", { class: "lienzo", tabindex: "0", "aria-label": "Visualización del paso" });
  const tituloPaso = el("div", { class: "titulo-paso", "aria-live": "polite" });
  const derecha = el("div", { class: "derecha" },
    el("div", { class: "barra-lienzo" }, tituloPaso, botonesPaneles()),
    lienzo);
  vista.append(el("div", { class: "escenario" }, lado, derecha));
  v.nodos = { lado, lienzo, tituloPaso };
  mostrarPaso(id);
}

function secciones(pasos) {
  const vistas = [];
  pasos.forEach((p, k) => { if (!vistas.some((s) => s.nombre === p.seccion)) vistas.push({ nombre: p.seccion, primero: k }); });
  return vistas;
}

function mostrarPaso(id) {
  const v = estado.vista[id];
  const { lado, lienzo, tituloPaso } = v.nodos;
  const paso = v.pasos[v.indice];
  dibujarFranja(id);

  const secs = secciones(v.pasos);
  const chips = el("nav", { class: "chips", "aria-label": "Secciones" }, secs.map((s, k) => {
    const actual = s.nombre === paso.seccion;
    const hecha = s.primero < v.indice && !actual;
    return el("button", { class: "chip-seccion" + (actual ? " actual" : hecha ? " hecha" : ""), type: "button",
      "aria-current": actual ? "step" : null, onclick: () => irA(id, s.primero) }, `${k + 1} ${s.nombre}`);
  }));

  const reproduciendo = estado.reproduccion && estado.reproduccion.id === id;
  const controles = el("div", { class: "controles" },
    el("button", { class: "boton secundario", type: "button", disabled: v.indice === 0, onclick: () => irA(id, v.indice - 1),
      "aria-label": "Paso anterior" }, "← Anterior"),
    el("button", { class: "boton secundario", type: "button", onclick: () => alternarReproduccion(id),
      "aria-label": reproduciendo ? "Pausar" : "Reproducir" }, reproduciendo ? "❚❚ Pausa" : "▶ Reproducir"),
    el("button", { class: "boton", type: "button", disabled: v.indice === v.pasos.length - 1, onclick: () => irA(id, v.indice + 1),
      "aria-label": "Paso siguiente" }, "Siguiente →"));
  const progreso = el("div", { class: "progreso" },
    el("span", {}, `Paso ${v.indice + 1} de ${v.pasos.length}`),
    el("div", { class: "barra-progreso" }, el("div", { style: `width:${((v.indice + 1) / v.pasos.length) * 100}%` })),
    el("span", { class: "ayuda" }, "← → con el teclado"));
  const frase = el("div", { class: "frase aparece", "aria-live": "polite" },
    el("div", { class: "frase-titulo" }, paso.titulo),
    el("p", {}, paso.frase));

  const desplazamiento = lado.scrollTop;
  rastreoActual = v.rastreo;
  lado.replaceChildren(
    seguro("Enunciado", () => tarjetaEnunciado(id, v.r, v.archivo, true)),
    el("section", { class: "tarjeta compacta datos-compactos" }, el("h3", {}, "Datos"), seguro("", () => DATOS_COMPACTOS[id](v.r))),
    el("div", { class: "bloque-controles" }, chips, controles, progreso),
    frase);
  lado.scrollTop = desplazamiento;
  tituloPaso.replaceChildren(el("span", { class: "numero-paso" }, `Paso ${v.indice + 1}/${v.pasos.length}`), " ", paso.titulo);

  const visual = el("div", { class: "visual aparece" });
  visual.append(seguro(paso.titulo, () => paso.visual()));
  lienzo.replaceChildren(visual);
  ajustar(lienzo);
  requestAnimationFrame(() => {
    enfocar(lienzo);
    mostrarFrase(lado, frase);
  });
  if (estado.panelAbierto === "pseudo" && estado.activa === id) dibujarDesplegable();
}

/** Si la frase quedó fuera de la columna izquierda, desplaza solo esa columna (nunca la página). */
function mostrarFrase(lado, frase) {
  if (lado.scrollHeight <= lado.clientHeight + 1) return;
  const caja = lado.getBoundingClientRect(), f = frase.getBoundingClientRect();
  if (f.bottom > caja.bottom) lado.scrollTop += Math.min(f.bottom - caja.bottom + 8, f.top - caja.top - 8);
  else if (f.top < caja.top) lado.scrollTop -= caja.top - f.top + 8;
}

/**
 * Escala la visualización para que quepa en la columna derecha: prueba fuentes
 * cada vez más chicas; si aun así no cabe, queda el scroll interno de la tabla.
 */
const ESCALAS = [1, 0.92, 0.84, 0.76, 0.7];
function desborda(lienzo) {
  if (lienzo.scrollHeight > lienzo.clientHeight + 1 || lienzo.scrollWidth > lienzo.clientWidth + 1) return true;
  return [...lienzo.querySelectorAll(".desplazable, .grafo-caja")].some((d) => d.scrollWidth > d.clientWidth + 1);
}
function ajustar(lienzo) {
  if (!lienzo || !lienzo.isConnected || lienzo.clientHeight === 0) return;
  for (const s of ESCALAS) {
    lienzo.style.setProperty("--escala", s);
    if (!desborda(lienzo)) return;
  }
}

/** Lleva a la vista el elemento .foco del lienzo, sin mover la página. */
function enfocar(lienzo) {
  const foco = lienzo.querySelector(".foco");
  if (!foco) { lienzo.scrollTop = 0; return; }
  let nodo = foco.parentElement;
  while (nodo && nodo !== lienzo.parentElement) {
    const caja = nodo.getBoundingClientRect(), f = foco.getBoundingClientRect();
    if (nodo.scrollHeight > nodo.clientHeight) {
      if (f.top < caja.top) nodo.scrollTop -= caja.top - f.top + 40;
      else if (f.bottom > caja.bottom) nodo.scrollTop += f.bottom - caja.bottom + 40;
    }
    if (nodo.scrollWidth > nodo.clientWidth) {
      if (f.left < caja.left) nodo.scrollLeft -= caja.left - f.left + 60;
      else if (f.right > caja.right) nodo.scrollLeft += f.right - caja.right + 60;
    }
    nodo = nodo.parentElement;
  }
}

function irA(id, indice, { manual = true } = {}) {
  const v = estado.vista[id];
  if (!v || !v.nodos) return;
  if (manual) detenerReproduccion();
  v.indice = Math.max(0, Math.min(v.pasos.length - 1, indice));
  mostrarPaso(id);
}

function alternarReproduccion(id) {
  if (estado.reproduccion && estado.reproduccion.id === id) { detenerReproduccion(); mostrarPaso(id); return; }
  detenerReproduccion();
  const v = estado.vista[id];
  if (v.indice === v.pasos.length - 1) v.indice = 0;
  estado.reproduccion = { id, temporizador: setInterval(() => {
    const w = estado.vista[id];
    if (!w || w.indice >= w.pasos.length - 1) { detenerReproduccion(); if (w && w.nodos) mostrarPaso(id); return; }
    irA(id, w.indice + 1, { manual: false });
  }, 2400) };
  mostrarPaso(id);
}

function detenerReproduccion() {
  if (estado.reproduccion) clearInterval(estado.reproduccion.temporizador);
  estado.reproduccion = null;
}

function teclas(e) {
  if (e.key === "Escape") {
    if (document.querySelector("dialog[open]")) return;      // el diálogo se cierra solo
    if (estado.panelAbierto) { e.preventDefault(); cerrarPanel(); return; }
    if (estado.pegar && !estado.pegar.caja.hidden) { e.preventDefault(); alternarPegar(false); return; }
    return;
  }
  if (e.defaultPrevented || e.altKey || e.ctrlKey || e.metaKey) return;
  const destino = e.target;
  if (destino && (destino.closest("input, textarea, select, dialog[open]") || destino.isContentEditable)) return;
  const id = estado.activa;
  if (estado.modo[id] !== "paso" || !estado.vista[id] || !estado.vista[id].nodos) return;
  if (e.key === "ArrowRight") { e.preventDefault(); irA(id, estado.vista[id].indice + 1); }
  else if (e.key === "ArrowLeft") { e.preventDefault(); irA(id, estado.vista[id].indice - 1); }
}

// ----- Franja de resultado (bajo la cabecera) -----

function dibujarFranja(id) {
  const v = estado.vista[id];
  const { info } = estado.paneles[id];
  if (!v) { info.replaceChildren(); return; }
  const paso = estado.modo[id] === "todo" ? v.pasos[v.pasos.length - 1] : v.pasos[v.indice];
  const d = DESC[clave(v.archivo)];
  const sinRomper = (fn, siFalla) => { try { return fn(); } catch (error) { console.error(error); return siFalla; } };
  rastreoActual = v.rastreo;
  info.replaceChildren(
    el("div", { class: "franja-titulo" },
      el("b", {}, d ? d.titulo : sinRomper(() => String(v.r.entrada.id), v.archivo)),
      el("span", { class: "ayuda mono" }, v.archivo)),
    el("div", { class: "franja-resultado" }, paso.resumen),
    el("div", { class: "franja-checks" },
      sinRomper(() => COMPROBACIONES[id](v.r), [["Comprobaciones", null]]).map(([rotulo, ok]) => el("span", { class: "check " + (ok === true ? "si" : ok === false ? "no" : "na") },
        rotulo, " ", ok === true ? "✓" : ok === false ? "✗" : "—"))),
    sinRomper(() => medicionFranja(v.r), null));
}

/** Paso a paso de reserva: si el constructor falló, una vuelta por sección del informe (cada una protegida). */
function pasosDesdeInforme(id, r, error) {
  const cont = el("div");
  try { INFORMES[id](r, cont); } catch (e) { cont.append(tarjetaCruda("Resultado", e, valorEn(r, "resultado"))); }
  const tarjetas = [...cont.children];
  const aviso = `No se pudo armar el paso a paso (${error.name}: ${error.message}). Se muestran las secciones del informe una por una; las que no se pudieron dibujar traen los datos crudos.`;
  return tarjetas.map((t, k) => {
    const h = t.querySelector("h2");
    const titulo = h ? h.textContent.replace(/^\d+\.\s*/, "") : `Parte ${k + 1}`;
    return { seccion: titulo, titulo, frase: aviso, visual: () => t.cloneNode(true), resumen: "paso a paso no disponible: se muestran las secciones" };
  });
}

// ----- Enunciado -----

function resumenAutomatico(r) {
  const e = r.entrada;
  const sumaT = (etapas) => etapas.reduce((s, x) => s + x.t, 0);
  if (r.tipo === "aceleracion") return `Caso subido: ${plural(e.etapas.length, "etapa", "etapas")} en fila que suman ${sumaT(e.etapas)} de duración, con presupuesto B = ${e.B}.`;
  if (r.tipo === "auditoria") return `Caso subido: ${plural(e.categorias.length, "categoría", "categorías")} de riesgo (${e.categorias.join(", ")}) y ${plural(e.interacciones.length, "interacción", "interacciones")}${e.interacciones.some((i) => "costo" in i) ? " con costo" : ""}.`;
  if (r.tipo === "combinado") return `Caso subido: ${plural(e.etapas.length, "etapa", "etapas")} en fila (${sumaT(e.etapas)} de duración), ${plural(e.categorias.length, "categoría", "categorías")}, ${plural(e.interacciones.length, "interacción", "interacciones")} con costo y un presupuesto único B = ${e.B}.`;
  return `Caso subido: ${plural(e.etapas.length, "etapa", "etapas")} y ${plural(e.aristas.length, "flecha", "flechas")}, con presupuesto B = ${e.B}.`;
}

/** Tarjeta del enunciado. compacta = resumida, con «ver más» (columna izquierda del paso a paso). */
function tarjetaEnunciado(id, r, archivo, compacta = false) {
  const d = DESC[clave(archivo)];
  const cabeza = el("div", { class: "enunciado-cabeza" },
    el(compacta ? "h3" : "h2", {}, d ? d.titulo : `Caso ${r.entrada.id}`),
    d && d.monitor ? el("span", { class: "etiqueta-monitor" }, "monitor") : null);
  const texto = d ? d.enunciado : resumenAutomatico(r);
  const extra = d
    ? [el("p", {}, el("b", {}, "Qué muestra: "), d.muestra), el("p", {}, el("b", {}, "Qué deberían ver: "), d.deberian)]
    : [el("p", { class: "ayuda" }, "Este caso no tiene descripción escrita: el resumen se arma con sus datos.")];
  if (!compacta) {
    return el("section", { class: "tarjeta enunciado aparece" }, cabeza, el("p", {}, texto), extra);
  }
  const abierto = !!estado.verMas[id];
  const tarjetaNodo = el("section", { class: "tarjeta enunciado compacta" + (abierto ? " abierto" : "") }, cabeza,
    el("p", { class: "enunciado-texto" }, texto),
    abierto ? extra : null,
    el("button", { class: "ver-mas", type: "button", "aria-expanded": String(abierto), onclick: () => {
      estado.verMas[id] = !abierto;
      tarjetaNodo.replaceWith(tarjetaEnunciado(id, r, archivo, true));
    } }, abierto ? "ver menos" : "ver más"));
  return tarjetaNodo;
}

// ===========================================================================
// Paneles desplegables: Pseudocódigo, Claves y Datos completos
// ===========================================================================

const PANELES = [["pseudo", "Pseudocódigo"], ["claves", "Claves"], ["datos", "Datos completos"], ["log", "Log"], ["historial", "Historial"], ["comparar", "Comparar"]];

function botonesPaneles() {
  return el("div", { class: "botones-paneles" }, PANELES.map(([tipo, nombre]) => el("button", {
    class: "boton secundario pequeno", type: "button", "data-panel": tipo, "aria-controls": "desplegable",
    "aria-expanded": String(estado.panelAbierto === tipo), onclick: () => alternarPanel(tipo),
  }, nombre)));
}

function actualizarBotonesPanel() {
  for (const b of document.querySelectorAll("[data-panel]")) b.setAttribute("aria-expanded", String(b.dataset.panel === estado.panelAbierto));
}

function alternarPanel(tipo) {
  if (estado.panelAbierto === tipo) { cerrarPanel(); return; }
  estado.panelAbierto = tipo;
  dibujarDesplegable(true);
}

function cerrarPanel() {
  const d = document.getElementById("desplegable");
  estado.panelAbierto = null;
  d.hidden = true;
  d.replaceChildren();
  actualizarBotonesPanel();
}

/** Dibuja el panel abierto para la pestaña activa. nuevo = recién abierto (arriba del todo). */
function dibujarDesplegable(nuevo = false) {
  const tipo = estado.panelAbierto;
  if (!tipo) return;
  const d = document.getElementById("desplegable");
  const id = estado.activa;
  const v = estado.vista[id];
  const previo = d.querySelector(".desplegable-cuerpo");
  const desplazamiento = !nuevo && previo ? previo.scrollTop : 0;
  const cuerpo = el("div", { class: "desplegable-cuerpo", tabindex: "-1" });
  if (v) rastreoActual = v.rastreo;
  try {
    CONTENIDO_PANEL[tipo](id, v, cuerpo);
  } catch (error) {
    console.error(error);
    cuerpo.append(tarjetaRoja("Error al dibujar el panel", el("p", {}, String(error))));
  }
  const nombre = PANELES.find(([t]) => t === tipo)[1];
  d.replaceChildren(
    el("div", { class: "desplegable-cabeza" },
      el("h2", { id: "titulo-desplegable" }, nombre, el("span", { class: "ayuda" }, " · " + pestanaPorId(id).nombre)),
      el("div", { class: "segmentos", role: "group", "aria-label": "Cambiar de panel" }, PANELES.map(([t, n]) => el("button", {
        type: "button", class: "segmento", "aria-pressed": String(t === tipo),
        onclick: () => { if (t !== tipo) { estado.panelAbierto = t; dibujarDesplegable(true); } },
      }, n))),
      el("button", { class: "cerrar", type: "button", "aria-label": "Cerrar panel (Esc)", title: "Cerrar (Esc)", onclick: cerrarPanel }, "✕")),
    cuerpo);
  d.hidden = false;
  cuerpo.scrollTop = desplazamiento;
  actualizarBotonesPanel();
  if (tipo === "pseudo") {
    const marcada = cuerpo.querySelector("tr.linea-actual");
    if (marcada) {
      const caja = cuerpo.getBoundingClientRect(), f = marcada.getBoundingClientRect();
      if (nuevo || f.top < caja.top || f.bottom > caja.bottom) cuerpo.scrollTop += f.top - caja.top - 80;
    }
  }
}

/** **x** = negrita, _{x} = subíndice. Devuelve nodos (nunca HTML crudo). */
function marcado(texto) {
  const partes = String(texto).split(/(\*\*[^*]+\*\*|_\{[^}]+\})/);
  return partes.filter((s) => s !== "").map((s) => {
    if (s.startsWith("**") && s.endsWith("**")) return el("b", {}, s.slice(2, -2));
    if (s.startsWith("_{")) return el("sub", {}, s.slice(2, -1));
    return document.createTextNode(s);
  });
}

function bloquePseudocodigo(b, r, resaltadas) {
  const alg = window.PSEUDOCODIGO.ALGORITMOS[b.alg];
  const conteo = r && b.conteo ? b.conteo(r) : null;
  const veces = new Map(((conteo && conteo.lineas) || []).map((l) => [l.linea, l]));
  const conVeces = veces.size > 0;
  const columnas = [el("th", { scope: "col", class: "num" }, "#"), el("th", { scope: "col" }, "Línea")];
  if (conVeces) columnas.push(el("th", { scope: "col", class: "num" }, "veces"), el("th", { scope: "col" }, "fórmula"));
  const cuerpo = el("tbody");
  for (const [numero, sangria, texto] of alg.lineas) {
    const marcada = numero != null && resaltadas.has(numero);
    const l = numero != null ? veces.get(numero) : null;
    const fila = el("tr", { class: (marcada ? "linea-actual" : "") + (numero == null ? " continua" : "") || null },
      el("td", { class: "num numero-linea" }, numero == null ? "" : String(numero)),
      el("td", { class: "codigo", style: `padding-left:${0.6 + sangria * 1.3}em` }, marcado(texto)));
    if (conVeces) {
      fila.append(
        el("td", { class: "num veces" + (l && l.contado !== l.esperado ? " mal" : "") }, l ? String(l.contado) : ""),
        el("td", { class: "formula" }, l ? l.formula : ""));
    }
    cuerpo.append(fila);
  }
  const tablaCodigo = el("div", { class: "desplazable" },
    el("table", { class: "pseudocodigo" }, el("thead", {}, el("tr", {}, columnas)), cuerpo));
  const pie = [];
  if (alg.nota) pie.push(el("p", { class: "ayuda" }, alg.nota));
  if (b.nota) pie.push(el("p", { class: "ayuda" }, b.nota));
  if (conteo && conteo.contado != null) {
    pie.push(el("p", { class: "ayuda total-conteo" }, `Total contado ${conteo.contado} · fórmula ${conteo.formula} `,
      conteo.coincide != null ? marca(conteo.coincide) : (conteo.contado === conteo.formula ? marca(true) : marca(false))));
  }
  const titulo = b.titulo || alg.nombre;
  const cabeza = [el("span", { class: "nombre-algoritmo" }, marcado(titulo)), " ", el("span", { class: "fuente" }, alg.fuente)];
  if (b.plegado) {
    return el("details", { class: "algoritmo", open: resaltadas.size > 0 ? true : null },
      el("summary", {}, cabeza), tablaCodigo, pie);
  }
  return el("section", { class: "algoritmo" }, el("h3", {}, cabeza), tablaCodigo, pie);
}

function panelPseudo(id, v, cuerpo) {
  const r = v ? v.r : null;
  const paso = v && estado.modo[id] === "paso" ? v.pasos[v.indice] : null;
  const marcas = (paso && paso.codigo) || [];
  cuerpo.append(el("p", { class: "ayuda" },
    "Copiado tal cual de informe/informe.tex y docs/PSEUDOCODIGO.md, con su numeración. ",
    r ? "«veces» = cuántas veces corrió cada línea en el caso abierto (lo cuenta el servidor) y su fórmula." : ""));
  if (paso) {
    cuerpo.append(el("p", { class: "paso-codigo" }, marcas.length
      ? [el("b", {}, "Paso actual: "), paso.titulo, " → ",
        marcas.map((m) => `${window.PSEUDOCODIGO.ALGORITMOS[m.alg].nombre.split("(")[0]}, ${rangos(m.lineas)}`).join("; ")]
      : [el("b", {}, "Paso actual: "), paso.titulo, " (no corresponde a líneas concretas)"]));
  }
  for (const b of window.PSEUDOCODIGO.PESTANAS[id]) {
    const resaltadas = new Set(marcas.filter((m) => m.alg === b.alg).flatMap((m) => m.lineas));
    cuerpo.append(seguro(b.titulo || b.alg, () => bloquePseudocodigo(b, r, resaltadas)));
  }
}

/** [6,7,8,14] -> "líneas 6–8 y 14". */
function rangos(lineas) {
  const xs = [...new Set(lineas)].sort((a, b) => a - b);
  const tramos = [];
  for (const x of xs) {
    const ultimo = tramos[tramos.length - 1];
    if (ultimo && x === ultimo[1] + 1) ultimo[1] = x; else tramos.push([x, x]);
  }
  const textos = tramos.map(([a, b]) => (a === b ? String(a) : `${a}–${b}`));
  const unidos = textos.length > 1 ? textos.slice(0, -1).join(", ") + " y " + textos[textos.length - 1] : textos[0];
  return (xs.length > 1 ? "líneas " : "línea ") + unidos;
}

function panelClaves(id, v, cuerpo) {
  const p = pestanaPorId(id);
  cuerpo.append(el("p", { class: "intro-pestana" }, el("b", {}, p.nombre + ": "), p.intro));
  for (const c of window.CLAVES[id]) {
    let caso = null;
    if (v && c.caso) { try { caso = c.caso(v.r); } catch (error) { caso = null; } }
    cuerpo.append(el("section", { class: "clave" },
      el("h3", {}, c.titulo),
      el("p", {}, marcado(c.texto)),
      caso ? el("p", { class: "clave-caso" }, caso) : null));
  }
}

function panelDatos(id, v, cuerpo) {
  if (!v) { cuerpo.append(el("p", { class: "na" }, "Abre un caso para ver sus datos.")); return; }
  const texto = jsonCompacto(v.crudo ? v.crudo.entrada : v.r.entrada);
  const boton = el("button", { class: "boton pequeno secundario", type: "button", onclick: async () => {
    try { await navigator.clipboard.writeText(texto); boton.textContent = "Copiado ✓"; }
    catch { boton.textContent = "No se pudo copiar"; }
    setTimeout(() => { boton.textContent = "Copiar JSON"; }, 1800);
  } }, "Copiar JSON");
  cuerpo.append(
    el("section", { class: "algoritmo" },
      el("h3", {}, "JSON del caso"),
      el("p", { class: "ayuda" }, `Como lo leyó el servidor · ${v.archivo}`),
      boton,
      el("pre", { class: "json" }, texto)),
    el("section", { class: "algoritmo" }, el("h3", {}, "Tablas completas"), seguro("Tablas completas", () => DATOS_COMPLETOS[id](v.r))));
}

const CONTENIDO_PANEL = { pseudo: panelPseudo, claves: panelClaves, datos: panelDatos, log: panelLog, historial: panelHistorial, comparar: panelComparar };

function lineaConteo(conteo, titulo = "Conteo de líneas") {
  if (!conteo) return el("div", { class: "comprobacion" }, el("b", {}, titulo + ":"), el("span", { class: "na" }, "no aplica"));
  const cant = conteo.cantidades ? Object.entries(conteo.cantidades).map(([k, v]) => `${k} = ${v}`).join(", ") : "";
  return el("div", { class: "comprobacion" },
    el("b", {}, titulo + ":"),
    el("span", {}, "contado ", mono(conteo.contado), " = fórmula ", mono(conteo.formula), " "),
    marca(conteo.coincide),
    el("span", { class: "ayuda" }, `fórmula: ${conteo.expresion}${cant ? "  (" + cant + ")" : ""}`));
}

function fraseConteo(conteo) {
  if (!conteo) return "El conteo de líneas no aplica.";
  return `Se contó cuántas veces corre cada línea del algoritmo: ${conteo.contado} en total. La fórmula ${conteo.expresion} da ${conteo.formula}: ${conteo.coincide ? "coinciden ✓" : "no coinciden ✗"}.`;
}

// ===========================================================================
// Piezas visuales compartidas
// ===========================================================================

function cadena(etapas, aceleradas) {
  const set = new Set(aceleradas || []);
  const fila = el("div", { class: "cadena" });
  etapas.forEach((e, k) => {
    const i = k + 1;
    if (k > 0) fila.append(el("span", { class: "flecha-cadena", "aria-hidden": "true" }, "→"));
    const acel = set.has(i);
    fila.append(el("div", { class: "cajita" + (acel ? " acelerada" : "") },
      el("span", { class: "nombre" }, "Etapa " + i),
      el("span", { class: "dura" }, acel ? `dura ${e.t} → ${e.t - e.d}` : `dura ${e.t}`)));
  });
  return fila;
}

function tablaEtapas(etapas, aceleradas, opciones = {}) {
  const set = new Set(aceleradas || []);
  return tabla(
    [{ t: "Etapa i" }, { t: "t (dura)", num: true }, { t: "c (costo)", num: true }, { t: "d (ahorra)", num: true }],
    etapas.map((e, k) => [{ v: String(k + 1), th: true, clase: "fila" }, e.t, e.c, e.d]),
    { alto: opciones.alto !== false, claseFila: (k) => (set.has(k + 1) ? "elegida" : null) });
}

/**
 * Tabla DP. opciones: hasta (última fila con valores; las demás vacías),
 * filaFoco, caminoHasta (cuántos pasos de la reconstrucción marcar; -1 ninguno),
 * celdaFoco [i, b], alto.
 */
function tablaDP(traza, opciones = {}) {
  if (!traza.tabla_completa) {
    const fila = traza.ultima_fila || [];
    return el("div", {},
      el("div", { class: "aviso aviso-ambar" },
        `La tabla completa tiene ${traza.casillas_tabla} casillas y es muy grande para mostrarla: solo se muestra la última fila (DP[n][b]).`),
      el("div", { style: "height:10px" }),
      tabla([{ t: "" }, ...fila.map((_, b) => ({ t: String(b), clase: "centro" }))],
        [[{ v: "DP[n][b]", th: true, clase: "fila" }, ...fila.map((v, b) => ({ v: String(v), clase: "centro mono" + (b === fila.length - 1 ? " foco" : "") }))]],
        { claseTabla: "dp" }));
  }
  const T = traza.tabla;
  const rec = traza.reconstruccion || [];
  const hasta = opciones.hasta == null ? T.length - 1 : opciones.hasta;
  const caminoHasta = opciones.caminoHasta == null ? rec.length - 1 : opciones.caminoHasta;
  const camino = new Set();
  for (let k = 0; k <= caminoHasta && k < rec.length; k++) camino.add(`${rec[k].etapa},${rec[k].b}`);
  if (rec.length && caminoHasta >= rec.length - 1) camino.add(`0,${rec[rec.length - 1].presupuesto_restante}`);
  const [fi, fb] = opciones.celdaFoco || [-1, -1];

  const thead = el("thead", {}, el("tr", {}, el("th", { scope: "col" }, "i \\ b"),
    T[0].map((_, b) => el("th", { scope: "col" }, String(b)))));
  const tbody = el("tbody");
  T.forEach((fila, i) => {
    const tr = el("tr", { class: i === opciones.filaFoco ? "fila-foco" : null }, el("th", { class: "fila", scope: "row" }, String(i)));
    fila.forEach((v, b) => {
      if (i > hasta) { tr.append(el("td", { class: "vacia" }, el("span", { class: "valor" }, "·"), el("span", { class: "flecha" }, " "))); return; }
      let flecha = "", clase = "";
      if (i > 0) {
        const acel = v !== T[i - 1][b];
        flecha = acel ? "↖" : "↑";
        clase = acel ? "flecha-acel" : "";
      }
      if (camino.has(`${i},${b}`)) clase += " camino";
      if (i === fi && b === fb) clase += " foco";
      tr.append(el("td", { class: clase.trim() || null, title: `DP[${i}][${b}] = ${v}` },
        el("span", { class: "valor" }, String(v)),
        el("span", { class: "flecha", "aria-hidden": "true" }, flecha || " ")));
    });
    if (i === opciones.filaFoco) tr.lastChild.classList.add("foco");
    tbody.append(tr);
  });
  return el("div", {},
    el("div", { class: "desplazable" + (opciones.alto ? " alto" : "") }, el("table", { class: "dp" }, thead, tbody)),
    el("div", { class: "leyenda" },
      el("span", { style: "--c:#9aa4b2" }, "↑ igual que la fila de arriba (no acelerar)"),
      el("span", { style: "--c:#1f9d55" }, "↖ distinta (acelerar)"),
      el("span", { style: "--c:#2457ff;--f:#e8eeff" }, "camino de la reconstrucción")));
}

function tablaReconstruccion(pasos, hasta = null, alto = true) {
  const visibles = hasta == null ? pasos : pasos.slice(0, hasta + 1);
  return tabla(
    [{ t: "Etapa" }, { t: "b", num: true }, { t: "DP[i][b]", num: true }, { t: "DP[i−1][b]", num: true }, { t: "Decisión" }, { t: "Queda", num: true }],
    visibles.map((p) => {
      const acel = p.decision === "acelerar";
      return [{ v: String(p.etapa), th: true, clase: "fila" }, p.b, p["DP[i][b]"], p["DP[i-1][b]"],
        { v: (acel ? "↖ " : "↑ ") + p.decision, clase: acel ? "celda-elegida" : "" }, p.presupuesto_restante];
    }),
    { alto, claseFila: (k) => (hasta != null && k === hasta ? "fila-foco" : null) });
}

/**
 * Matriz interacciones × categorías. opciones: elegidas (en orden), conCosto,
 * faltantes (columnas en rojo), cubiertas (columnas en verde), focoFila, alto.
 */
function matrizCobertura(categorias, interacciones, opciones = {}) {
  const orden = new Map((opciones.elegidas || []).map((id, k) => [id, k + 1]));
  const falt = new Set(opciones.faltantes || []);
  const cub = new Set(opciones.cubiertas || []);
  const claseCol = (c) => (falt.has(c) ? " col-falta" : cub.has(c) ? " col-cubierta" : "");
  const columnas = [{ t: "Interacción" }, ...categorias.map((c) => ({ t: c, clase: "centro" + claseCol(c) }))];
  if (opciones.conCosto) columnas.push({ t: "Costo", num: true });
  const filas = interacciones.map((inter) => {
    const cubre = new Set(inter.cubre);
    const n = orden.get(inter.id);
    const fila = [{ v: n ? `${inter.id}  (elegida ${n}.ª)` : inter.id, th: true, clase: "fila" },
      ...categorias.map((c) => ({ v: cubre.has(c) ? "●" : "", clase: "punto" + (cub.has(c) && cubre.has(c) ? " punto-cubierto" : "") }))];
    if (opciones.conCosto) fila.push(inter.costo);
    return fila;
  });
  return tabla(columnas, filas, {
    alto: opciones.alto !== false,
    claseFila: (k) => {
      const id = interacciones[k].id;
      return [orden.has(id) ? "elegida" : "", id === opciones.focoFila ? "fila-foco foco" : ""].join(" ").trim() || null;
    },
  });
}

function tablaVueltas(pasos, interacciones, conRazon, opciones = {}) {
  const ids = interacciones.map((i) => i.id);
  const visibles = opciones.hasta == null ? pasos : pasos.slice(0, opciones.hasta + 1);
  const columnas = [{ t: "Vuelta" }, { t: "Faltan" }, ...ids.map((id) => ({ t: id, clase: "centro" })), { t: "Elegida" }, { t: "Empate" }];
  const filas = visibles.map((p) => [
    { v: String(p.paso), th: true, clase: "fila" },
    el("span", {}, p.faltan.map((c) => el("span", { class: "chip" }, c))),
    ...ids.map((id) => {
      if (!(id in p.aportes)) return { v: "—", clase: "centro vacia" };
      const nuevas = p.aportes[id];
      const contenido = conRazon && p.razones && id in p.razones
        ? el("span", {}, `${nuevas} ${nuevas === 1 ? "nueva" : "nuevas"}`, el("br"), el("span", { class: "mono" }, razonTexto(p.razones[id])))
        : el("span", { class: "mono" }, String(nuevas));
      return { v: contenido, clase: "centro" + (id === p.elegida ? " celda-elegida" : "") };
    }),
    el("b", {}, p.elegida),
    p.empate ? `empate con ${p.empatadas.join(", ")} (se toma la primera)` : "no",
  ]);
  return tabla(columnas, filas, { alto: opciones.alto !== false,
    claseFila: (k) => (opciones.hasta != null && k === opciones.hasta ? "fila-foco" : null) });
}

function garantia(cota, simbolo) {
  if (!cota) return null;
  return el("div", { class: "garantia" },
    `razón = ${simbolo} = ${frac(cota.razon)}  ≤  H(${cota.d}) = ${frac(cota.H_d)}  `,
    marca(cota.cumple),
    el("div", { class: "ayuda", style: "font-family:inherit;margin-top:4px;color:inherit" },
      `d = ${cota.d} es lo máximo que cubre una sola interacción; H(d) = 1 + 1/2 + … + 1/d.`));
}

function barraPresupuesto(rotulo, a, B, claseSobra) {
  const pa = B > 0 ? (a / B) * 100 : 0;
  const sobra = B - a;
  return el("div", { class: "barra-presupuesto" },
    el("div", { class: "rotulo" }, el("b", {}, rotulo + ": "), mono(a), "  |  sobra ", mono(`${B} − ${a} = ${sobra}`)),
    el("div", { class: "pista", role: "img", "aria-label": `${rotulo}: ${a} de ${B}, sobra ${sobra}` },
      el("div", { class: "parte auditoria", style: `width:${pa}%` }, a > 0 ? `auditar ${a}` : ""),
      el("div", { class: "parte " + claseSobra, style: `width:${100 - pa}%` }, sobra > 0 ? `sobra ${sobra}` : "")),
    el("div", { class: "escala" }, el("span", {}, "0"), el("span", {}, "B = " + B)));
}

function tablaUltimaFila(fila, colEx, colVz) {
  const claseCol = (b) => (b === colEx && b === colVz ? "col-ambas" : b === colEx ? "col-exacta" : b === colVz ? "col-voraz" : "");
  const foco = (b) => (b === colEx || b === colVz ? " foco" : "");
  return el("div", {},
    tabla([{ t: "b" }, ...fila.map((_, b) => ({ t: String(b), clase: "centro " + claseCol(b) }))],
      [[{ v: "DP[n][b]", th: true, clase: "fila" }, ...fila.map((v, b) => ({ v: String(v), clase: "centro mono " + claseCol(b) + foco(b) }))]]),
    el("div", { class: "leyenda" },
      colEx >= 0 ? el("span", { style: "--c:#1f9d55;--f:#e3f5ea" }, `b = B − a* = ${colEx} → ahorro ${fila[colEx]}`) : null,
      colVz >= 0 ? el("span", { style: "--c:#f59e0b;--f:#fff4dc" }, `b = B − aᵥ = ${colVz} → ahorro ${fila[colVz]}`) : null));
}

function tarjetaCombinada(titulo, x, clase) {
  if (x.estado !== "ok") {
    return el("div", { class: "subtarjeta tarjeta-roja" }, el("h3", {}, titulo), el("p", {}, x.motivo || x.estado));
  }
  return el("div", { class: "subtarjeta " + clase },
    el("h3", {}, titulo),
    el("ul", { class: "lista-simple" },
      el("li", {}, "Auditoría: ", negrita(lista(x.auditar)), " · costo ", mono(x.a)),
      el("li", {}, "Para acelerar quedan ", mono(x.presupuesto_aceleracion)),
      el("li", {}, "Etapas aceleradas: ", negrita(x.etapas_aceleradas.length ? corchetes(x.etapas_aceleradas) : "ninguna"),
        " · costo ", mono(x.costo_aceleracion)),
      el("li", {}, "Gasto total: ", mono(x.gasto_total))),
    el("div", { class: "grande", style: "margin-top:8px" }, `duración ${x.duracion_original} → ${x.duracion_final}`));
}

/** Columnas por nivel para dibujar el grafo (las que no esperan a nadie, en la columna 0). */
function niveles(ids, aristas, orden) {
  const pred = new Map(ids.map((id) => [id, []]));
  for (const [u, v] of aristas) pred.get(v).push(u);
  const nivel = new Map();
  for (const id of orden) nivel.set(id, Math.max(-1, ...pred.get(id).map((u) => nivel.get(u))) + 1);
  return nivel;
}

function pares(ruta) {
  const s = new Set();
  for (let k = 0; k + 1 < (ruta || []).length; k++) s.add(ruta[k] + "→" + ruta[k + 1]);
  return s;
}

/** Grafo en SVG. opciones: ruta (borde ámbar), aceleradas (verde), foco (id), numeros (orden topológico). */
function grafo(etapas, aristas, orden, opciones = {}) {
  const ids = etapas.map((e) => e.id);
  const porId = new Map(etapas.map((e) => [e.id, e]));
  const nivel = niveles(ids, aristas, orden);
  const columnas = [];
  for (const id of orden) (columnas[nivel.get(id)] ||= []).push(id);
  const W = 132, H = 50, DX = 190, DY = 76, M = 16;
  const alto = Math.max(...columnas.map((c) => c.length));
  const pos = new Map();
  columnas.forEach((col, x) => col.forEach((id, y) => {
    const desplaz = ((alto - col.length) * DY) / 2;
    pos.set(id, { x: M + x * DX, y: M + desplaz + y * DY });
  }));
  const ancho = M * 2 + (columnas.length - 1) * DX + W;
  const altura = M * 2 + (alto - 1) * DY + H;
  const critica = new Set(opciones.ruta || []);
  const aristasCriticas = pares(opciones.ruta);
  const acel = new Set(opciones.aceleradas || []);
  const numero = new Map((opciones.numeros ? orden : []).map((id, k) => [id, k + 1]));

  const dibujo = svg("svg", { class: "grafo", width: ancho, height: altura, viewBox: `0 0 ${ancho} ${altura}`,
    role: "img", "aria-label": "Grafo de etapas con sus precedencias" });
  dibujo.append(svg("defs", {},
    svg("marker", { id: "punta", viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 7, markerHeight: 7, orient: "auto-start-reverse" },
      svg("path", { d: "M0,0 L10,5 L0,10 z", fill: "#9aa4b2" })),
    svg("marker", { id: "punta-critica", viewBox: "0 0 10 10", refX: 9, refY: 5, markerWidth: 6, markerHeight: 6, orient: "auto-start-reverse" },
      svg("path", { d: "M0,0 L10,5 L0,10 z", fill: "#f59e0b" }))));
  for (const [u, v] of aristas) {
    const a = pos.get(u), b = pos.get(v);
    const x1 = a.x + W, y1 = a.y + H / 2, x2 = b.x - 2, y2 = b.y + H / 2;
    const cx = (x1 + x2) / 2;
    const esCritica = aristasCriticas.has(u + "→" + v);
    dibujo.append(svg("path", { class: "arista" + (esCritica ? " critica" : ""),
      d: `M${x1},${y1} C${cx},${y1} ${cx},${y2} ${x2},${y2}`,
      "marker-end": `url(#${esCritica ? "punta-critica" : "punta"})` }));
  }
  for (const id of ids) {
    const p = pos.get(id), e = porId.get(id);
    const clases = ["nodo", critica.has(id) ? "critica" : "", acel.has(id) ? "acelerada" : "", id === opciones.foco ? "foco" : ""].join(" ");
    const dura = acel.has(id) ? `dura ${e.t}→${e.t - e.d}` : `dura ${e.t}`;
    dibujo.append(svg("g", { class: clases, transform: `translate(${p.x},${p.y})` },
      svg("title", {}, `${id}: t=${e.t}, c=${e.c}, d=${e.d}`),
      svg("rect", { width: W, height: H, rx: 8 }),
      numero.has(id) ? svg("text", { x: 8, y: 15, class: "numero" }, String(numero.get(id))) : null,
      svg("text", { x: W / 2, y: H / 2 + 5, "text-anchor": "middle" },
        svg("tspan", { class: "id", "font-weight": "700" }, id), ` · ${dura}`)));
  }
  return el("div", { class: "grafo-caja" }, dibujo);
}

function gantt(crono, ruta, modo) {
  const critica = new Set(ruta || []);
  const fin = Math.max(1, ...crono.map((e) => e.fin));
  const caja = el("div", { class: "gantt" });
  for (const e of crono) {
    const izq = (e.inicio / fin) * 100, ancho = ((e.fin - e.inicio) / fin) * 100;
    let clase = "tramo";
    if (modo === "original") { if (critica.has(e.id)) clase += " relleno-critica"; }
    else {
      if (e.acelerada) clase += " acelerada";
      if (critica.has(e.id)) clase += " critica";
    }
    caja.append(el("div", { class: "nombre-fila" }, e.id),
      el("div", { class: "pista" },
        el("div", { class: clase, style: `left:${izq}%;width:${ancho}%`, title: `${e.id}: de ${e.inicio} a ${e.fin} (dura ${e.duracion})` },
          `${e.inicio}–${e.fin}`)));
  }
  const paso = fin <= 12 ? 1 : Math.ceil(fin / 10);
  const eje = el("div", { class: "eje" });
  for (let x = 0; x <= fin; x += paso) eje.append(el("span", { style: `left:${(x / fin) * 100}%` }, String(x)));
  caja.append(el("div"), eje);
  return caja;
}

const bloque = (...hijos) => el("div", { class: "bloque-visual" }, ...hijos);
const subtitulo = (texto) => el("h3", { class: "subtitulo-visual" }, texto);

// ===========================================================================
// ACELERAR
// ===========================================================================

function comprobacionesAcelerar(r) {
  const v = r.verificacion;
  return el("div", {},
    lineaConteo(r.conteo),
    el("div", { class: "comprobacion" }, el("b", {}, "Fuerza bruta:"),
      v ? el("span", {}, v.coincide ? "coincide " : "no coincide ", marca(v.coincide),
        el("span", { class: "ayuda" }, `  (revisó ${v.combinaciones} combinaciones; mejor ahorro ${v.reduccion_optima})`))
        : el("span", { class: "na" }, "no aplica (demasiadas etapas para probar todas las combinaciones)")));
}

function resultadoGrandeAcelerar(res) {
  const acel = res.etapas_aceleradas.length ? "Acelerar " + corchetes(res.etapas_aceleradas) : "No acelerar ninguna";
  return el("div", {},
    el("div", { class: "resultado-grande" },
      el("span", { class: "verde" }, acel), el("span", { class: "sep" }, "·"),
      el("span", {}, "costo ", mono(res.costo_usado), " de ", mono(res.presupuesto)), el("span", { class: "sep" }, "·"),
      el("span", {}, "duración ", mono(res.duracion_original), " → ", el("span", { class: "verde mono" }, res.duracion_final))),
    el("p", { class: "ayuda" }, `Se ahorran ${res.reduccion} unidades de tiempo.`));
}

function resumenAcelerar(res) {
  const acel = res.etapas_aceleradas;
  const texto = !acel.length ? "no acelerar ninguna" : acel.length <= 12 ? "acelerar " + corchetes(acel) : `acelerar ${acel.length} etapas`;
  return `duración ${res.duracion_original} → ${res.duracion_final} · ${texto} · costo ${res.costo_usado} de ${res.presupuesto}`;
}

function pasosAcelerar(r) {
  const { B, etapas } = r.entrada;
  const res = r.resultado, traza = res.traza;
  const n = etapas.length, D0 = res.duracion_original;
  const rec = traza.reconstruccion || [];
  const pasos = [];

  pasos.push({ seccion: "Datos", titulo: "Los datos",
    frase: `Hay ${plural(n, "etapa", "etapas")} en fila que suman ${D0} de duración y ${B} de presupuesto. De cada etapa se sabe cuánto dura (t), cuánto cuesta acelerarla (c) y cuánto ahorra (d). Hay que elegir qué etapas acelerar sin gastar más de ${B}.`,
    visual: () => bloque(subtitulo("Etapas"), tablaEtapas(etapas, [], { alto: false }), subtitulo("La cadena"), cadena(etapas, [])),
    resumen: `duración ${D0} · presupuesto B = ${B}` });

  if (traza.tabla_completa && n <= 30) {
    const T = traza.tabla;
    pasos.push({ seccion: "Tabla", titulo: "Tabla DP: fila 0",
      frase: `DP[i][b] es lo máximo que se puede ahorrar usando solo las primeras i etapas y gastando como mucho b. La fila 0 (sin etapas) vale 0 en las ${B + 1} columnas: sin etapas no se ahorra nada.`,
      visual: () => tablaDP(traza, { hasta: 0, filaFoco: 0, caminoHasta: -1 }),
      codigo: [{ alg: "aceleracion_dp", lineas: [1, 2, 3] }],
      resumen: "llenando la tabla: fila 0" });
    for (let i = 1; i <= n; i++) {
      const e = etapas[i - 1], fila = T[i], ant = T[i - 1];
      const gana = fila.map((v, b) => (v !== ant[b] ? b : -1)).filter((b) => b >= 0);
      let detalle;
      if (e.c > B) detalle = `Como c = ${e.c} es mayor que B = ${B}, no cabe en ninguna columna: se copia la fila de arriba (↑).`;
      else if (gana.length) detalle = `${e.c > 0 ? `Con b < ${e.c} no alcanza y se copia la fila de arriba. ` : ""}Acelerar gana en ${plural(gana.length, "columna", "columnas")}, desde b = ${gana[0]} (↖).`;
      else detalle = "Acelerar nunca gana: toda la fila es igual a la de arriba (↑).";
      pasos.push({ seccion: "Tabla", titulo: `Tabla DP: etapa ${i} de ${n}`,
        frase: `Etapa ${i} (dura ${e.t}, cuesta ${e.c}, ahorra ${e.d}): en las columnas b ≥ ${e.c} se compara no acelerar, DP[${i - 1}][b], con acelerar, DP[${i - 1}][b − ${e.c}] + ${e.d}, y se queda el mayor. ${detalle} En la última columna: DP[${i}][${B}] = ${fila[B]}.`,
        visual: () => tablaDP(traza, { hasta: i, filaFoco: i, caminoHasta: -1 }),
        codigo: [{ alg: "aceleracion_dp", lineas: [6, 7, 8] }],
        resumen: `llenando la tabla: fila ${i} de ${n} · mejor ahorro con ${i === 1 ? "la primera etapa" : `las primeras ${i}`}: ${fila[B]}` });
    }
  } else {
    pasos.push({ seccion: "Tabla", titulo: "La tabla DP",
      frase: traza.tabla_completa
        ? `La tabla tiene ${n + 1} filas y ${B + 1} columnas: se muestra entera. DP[i][b] es lo máximo que se ahorra con las primeras i etapas y presupuesto b; la respuesta es DP[${n}][${B}] = ${res.reduccion}.`
        : `La tabla tiene ${traza.casillas_tabla} casillas, demasiadas para mostrarla: solo se ve la última fila. La respuesta es DP[${n}][${B}] = ${res.reduccion}.`,
      visual: () => tablaDP(traza, {}),
      codigo: [{ alg: "aceleracion_dp", lineas: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11] }],
      resumen: `ahorro máximo DP[${n}][${B}] = ${res.reduccion}` });
  }

  if (rec.length <= 30) {
    rec.forEach((p, k) => {
      const acel = p.decision === "acelerar";
      const c = etapas[p.etapa - 1].c;
      const hechas = rec.slice(0, k + 1).filter((x) => x.decision === "acelerar").map((x) => x.etapa).sort((a, b) => a - b);
      pasos.push({ seccion: "Reconstrucción", titulo: `Reconstrucción: etapa ${p.etapa}`,
        frase: `Etapa ${p.etapa} con b = ${p.b}: DP[${p.etapa}][${p.b}] = ${p["DP[i][b]"]} ${acel ? "≠" : "="} DP[${p.etapa - 1}][${p.b}] = ${p["DP[i-1][b]"]}. ` +
          (acel ? `Como cambió respecto a la fila de arriba, la etapa ${p.etapa} se aceleró (↖). Se descuenta su costo: queda b = ${p.b} − ${c} = ${p.presupuesto_restante}.`
            : `Como no cambió, la etapa ${p.etapa} no se aceleró (↑). Se sube a la fila de arriba con el mismo b = ${p.b}.`),
        visual: () => bloque(
          traza.tabla_completa ? tablaDP(traza, { caminoHasta: k, celdaFoco: [p.etapa, p.b] }) : null,
          subtitulo("Reconstrucción"), tablaReconstruccion(rec, k, false)),
        codigo: [{ alg: "aceleracion_dp", lineas: acel ? [14, 15] : [14] }],
        resumen: `reconstruyendo: acelerar ${corchetes(hechas)} hasta ahora` });
    });
  } else {
    pasos.push({ seccion: "Reconstrucción", titulo: "La reconstrucción",
      frase: `Se recorre la tabla desde la etapa ${n} hasta la 1: si DP[i][b] cambió respecto a la fila de arriba, la etapa i se aceleró y se descuenta su costo. Son ${rec.length} filas.`,
      visual: () => tablaReconstruccion(rec, null, false),
      codigo: [{ alg: "aceleracion_dp", lineas: [12, 13, 14, 15, 16, 17] }],
      resumen: resumenAcelerar(res) });
  }

  const acel = res.etapas_aceleradas;
  pasos.push({ seccion: "Cadena", titulo: "La cadena acelerada",
    frase: acel.length
      ? `Se aceleran ${acel.length <= 12 ? "las etapas " + lista(acel) : plural(acel.length, "etapa", "etapas")}${acel.length <= 6 ? ": " + acel.map((i) => `la ${i} pasa de ${etapas[i - 1].t} a ${etapas[i - 1].t - etapas[i - 1].d}`).join(", ") : ""}. En verde en la cadena.`
      : "No se acelera ninguna etapa: ninguna mejora cabe o ninguna ahorra.",
    visual: () => cadena(etapas, acel),
    resumen: resumenAcelerar(res) });

  pasos.push({ seccion: "Resultado", titulo: "Resultado",
    frase: `Con costo ${res.costo_usado} de ${B} la duración baja de ${D0} a ${res.duracion_final} (ahorro ${res.reduccion}). Es lo máximo posible: es el valor de la última casilla, DP[${n}][${B}].`,
    visual: () => resultadoGrandeAcelerar(res),
    codigo: [{ alg: "aceleracion_dp", lineas: [18, 19, 20, 21, 22] }],
    resumen: resumenAcelerar(res) });

  const v = r.verificacion;
  pasos.push({ seccion: "Comprobación", titulo: "Comprobaciones",
    frase: fraseConteo(r.conteo) + " " + (v ? `La fuerza bruta probó las ${v.combinaciones} combinaciones y su mejor ahorro es ${v.reduccion_optima}: ${v.coincide ? "coincide ✓" : "no coincide ✗"}.` : "La fuerza bruta no aplica: hay demasiadas etapas."),
    visual: () => comprobacionesAcelerar(r),
    resumen: resumenAcelerar(res) });
  return pasos;
}

function datosAcelerar(r) {
  const { B, etapas } = r.entrada;
  return el("div", {}, datoLinea(["B =", B], ["Duración:", r.resultado.duracion_original], ["Etapas:", etapas.length]),
    el("div", { style: "height:8px" }), tablaEtapas(etapas, [], { alto: false }));
}

function informeAcelerar(r, cont) {
  const { B, etapas } = r.entrada;
  const res = r.resultado;
  seccion(cont, "1. Datos", () => [tablaEtapas(etapas, res.etapas_aceleradas),
    datoLinea(["Presupuesto B =", B], ["Duración sin acelerar:", res.duracion_original], ["Etapas:", etapas.length])]);
  seccion(cont, "2. La cadena", () => [el("p", { class: "ayuda" }, "Las etapas van una detrás de otra. En verde, las que se aceleran."),
    cadena(etapas, res.etapas_aceleradas)]);
  seccion(cont, "3. Tabla DP", () => [el("p", { class: "ayuda" }, "DP[i][b] = lo máximo que se puede ahorrar con las primeras i etapas y presupuesto b."),
    tablaDP(res.traza, { alto: true })]);
  seccion(cont, "4. Reconstrucción", () => [el("p", { class: "ayuda" }, "Se recorre la tabla desde la última etapa: si DP[i][b] cambió respecto a la fila de arriba, la etapa i se aceleró."),
    tablaReconstruccion(res.traza.reconstruccion)]);
  seccion(cont, "5. Resultado", () => [resultadoGrandeAcelerar(res)]);
  seccion(cont, "6. Comprobaciones", () => [comprobacionesAcelerar(r)]);
}

// ===========================================================================
// AUDITAR y PONDERADA
// ===========================================================================

function cubiertasTras(categorias, interacciones, paso) {
  const cubre = new Set((interacciones.find((i) => i.id === paso.elegida) || { cubre: [] }).cubre);
  const faltanDespues = new Set(paso.faltan.filter((c) => !cubre.has(c)));
  return categorias.filter((c) => !faltanDespues.has(c));
}

function resultadoAuditoria(r, ponderada) {
  const res = r.resultado, v = r.verificacion;
  if (!ponderada) {
    return el("div", {},
      el("div", { class: "dos-columnas" },
        el("div", { class: "subtarjeta verde" }, el("h3", {}, "Voraz"), el("div", { class: "grande" }, `${lista(res.elegidas)} (${res.tamano})`)),
        el("div", { class: "subtarjeta" }, el("h3", {}, "Mínimo real (fuerza bruta)"),
          v ? el("div", { class: "grande" }, `${lista(v.elegidas)} (${v.optimo})`) : el("p", { class: "na" }, "no aplica: demasiadas interacciones para probar todas"))),
      v ? garantia(v.cota, "voraz/mínimo") : null);
  }
  const voraz = res.ponderado, vp = v && v.ponderado;
  return el("div", {},
    el("div", { class: "dos-columnas" },
      el("div", { class: "subtarjeta verde" }, el("h3", {}, "Voraz con costos"),
        el("div", { class: "grande" }, `costo ${voraz.costo_total}`), el("p", {}, "Elige: ", negrita(lista(voraz.elegidas)))),
      el("div", { class: "subtarjeta" }, el("h3", {}, "Costo mínimo real (fuerza bruta)"),
        vp ? [el("div", { class: "grande" }, `costo ${vp.costo_optimo}`), el("p", {}, "Elige: ", negrita(lista(vp.elegidas)))]
          : el("p", { class: "na" }, "no aplica: demasiadas interacciones para probar todas"))),
    vp ? garantia(vp.cota, "costo voraz/costo mínimo") : null,
    el("p", { class: "ayuda" }, "Nota: sin costos el voraz elegía: ", negrita(lista(res.elegidas)), ` (${res.tamano}).`));
}

function resumenFinalAuditoria(r, ponderada) {
  const res = r.resultado, v = r.verificacion;
  if (!res.factible) return `no hay cobertura: nadie cubre ${res.faltantes.join(", ")}`;
  if (!ponderada) return v ? `voraz ${res.tamano} vs mínimo ${v.optimo} · ${lista(res.elegidas)}` : `voraz ${res.tamano} · ${lista(res.elegidas)}`;
  const vp = v && v.ponderado;
  return vp ? `voraz cuesta ${res.ponderado.costo_total} vs mínimo ${vp.costo_optimo} · ${lista(res.ponderado.elegidas)}`
    : `voraz cuesta ${res.ponderado.costo_total} · ${lista(res.ponderado.elegidas)}`;
}

function pasosAuditoria(r, ponderada) {
  const { categorias, interacciones } = r.entrada;
  const res = r.resultado;
  const pasos = [];
  pasos.push({ seccion: "Datos", titulo: "Los datos",
    frase: `Hay ${plural(categorias.length, "categoría", "categorías")} de riesgo (${categorias.join(", ")}) y ${plural(interacciones.length, "interacción", "interacciones")}. ● quiere decir que la interacción cubre esa categoría. Hay que cubrirlas todas ${ponderada ? "gastando lo menos posible" : "con la menor cantidad de interacciones"}.`,
    visual: () => matrizCobertura(categorias, interacciones, { conCosto: ponderada, alto: false }),
    codigo: ponderada ? [] : [{ alg: "factibilidad", lineas: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10] }],
    resumen: `${categorias.length} categorías · ${interacciones.length} interacciones` });

  if (!res.factible) {
    pasos.push({ seccion: "Resultado", titulo: "No hay cobertura",
      frase: `Ninguna interacción cubre ${res.faltantes.join(", ")} (columna en rojo), así que no hay forma de cubrir todas las categorías. No se corre el voraz.`,
      visual: () => bloque(matrizCobertura(categorias, interacciones, { conCosto: ponderada, faltantes: res.faltantes, alto: false }),
        tarjetaRoja("Nadie cubre: " + res.faltantes.join(", "))),
      codigo: ponderada ? [] : [{ alg: "factibilidad", lineas: [7, 8, 9, 10] }],
      resumen: resumenFinalAuditoria(r, ponderada) });
    return pasos;
  }

  const voraz = ponderada ? res.ponderado : res;
  let gastado = 0;
  voraz.pasos.forEach((p, k) => {
    const elegidas = voraz.pasos.slice(0, k + 1).map((x) => x.elegida);
    const cubiertas = cubiertasTras(categorias, interacciones, p);
    const restantes = categorias.filter((c) => !cubiertas.includes(c));
    if (ponderada) gastado += p.costo;
    const empate = p.empate ? ` Empata con ${p.empatadas.join(", ")}; se toma la primera de la lista.` : "";
    const frase = ponderada
      ? `Vuelta ${p.paso}: faltan ${p.faltan.join(", ")}. Razón costo ÷ nuevas de cada interacción: ${Object.entries(p.razones).map(([id, t]) => `${id} ${razonTexto(t)}`).join("; ")}. Gana ${p.elegida} porque tiene la razón más baja: paga ${p.costo} por ${plural(p.aporte, "categoría nueva", "categorías nuevas")}.${empate} ${restantes.length ? `Todavía faltan ${restantes.join(", ")}.` : "Ya está todo cubierto."}`
      : `Vuelta ${p.paso}: faltan ${p.faltan.join(", ")}. Categorías nuevas que cubre cada una: ${Object.entries(p.aportes).map(([id, a]) => `${id} ${a}`).join(", ")}. Gana ${p.elegida} porque cubre ${p.aporte}, la que más.${empate} ${restantes.length ? `Todavía faltan ${restantes.join(", ")}.` : "Ya está todo cubierto."}`;
    const costoHasta = gastado;
    pasos.push({ seccion: "Vueltas", titulo: `Vuelta ${p.paso} de ${voraz.pasos.length}`, frase,
      visual: () => bloque(
        subtitulo("Cobertura (en verde, lo ya cubierto)"),
        matrizCobertura(categorias, interacciones, { conCosto: ponderada, elegidas, cubiertas, focoFila: p.elegida, alto: false }),
        subtitulo("Vueltas del voraz"),
        tablaVueltas(voraz.pasos, interacciones, ponderada, { hasta: k, alto: false })),
      codigo: ponderada
        ? [{ alg: "voraz_ponderado", lineas: [14, 15] }, { alg: "voraz", lineas: [8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19] }]
        : [{ alg: "voraz", lineas: [8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19] }],
      resumen: ponderada ? `voraz: ${lista(elegidas)} · costo ${costoHasta} hasta ahora` : `voraz: ${lista(elegidas)} (${elegidas.length}) hasta ahora` });
  });

  const v = r.verificacion;
  let fraseComp;
  if (!ponderada) {
    fraseComp = v ? `El voraz usó ${res.tamano}; el mínimo real (fuerza bruta, ${v.revisados} subconjuntos revisados) es ${v.optimo}: ${lista(v.elegidas)}. ${res.tamano === v.optimo ? "Aquí el voraz es óptimo." : "Aquí el voraz no es óptimo."} La razón ${res.tamano}/${v.optimo} = ${frac(v.cota.razon)} no pasa de H(${v.cota.d}) = ${frac(v.cota.H_d)}, como promete la teoría.`
      : `El voraz usó ${res.tamano}. Hay demasiadas interacciones para la fuerza bruta.`;
  } else {
    const vp = v && v.ponderado;
    fraseComp = vp ? `El voraz gasta ${res.ponderado.costo_total}; el costo mínimo real es ${vp.costo_optimo} (${lista(vp.elegidas)}). ${res.ponderado.costo_total === vp.costo_optimo ? "Aquí el voraz es óptimo." : `El voraz paga ${res.ponderado.costo_total - vp.costo_optimo} de más.`} La razón ${frac(vp.cota.razon)} no pasa de H(${vp.cota.d}) = ${frac(vp.cota.H_d)}.`
      : `El voraz gasta ${res.ponderado.costo_total}. Hay demasiadas interacciones para la fuerza bruta.`;
  }
  pasos.push({ seccion: "Comparación", titulo: "Voraz contra el mínimo real", frase: fraseComp,
    visual: () => resultadoAuditoria(r, ponderada), resumen: resumenFinalAuditoria(r, ponderada),
    codigo: ponderada ? [{ alg: "auditoria_ponderada_fb", lineas: [1, 2, 3, 4, 5, 6] }] : [{ alg: "auditoria_fb", lineas: [1, 2, 3, 4, 5] }] });
  const conteo = ponderada ? r.conteo && r.conteo.ponderado : r.conteo;
  pasos.push({ seccion: "Comprobación", titulo: "Comprobaciones", frase: fraseConteo(conteo),
    visual: () => lineaConteo(conteo, ponderada ? "Conteo de líneas (voraz con costos)" : "Conteo de líneas"),
    resumen: resumenFinalAuditoria(r, ponderada) });
  return pasos;
}

const datosAuditoria = (ponderada) => (r) => {
  const { categorias, interacciones } = r.entrada;
  return el("div", {}, datoLinea(["Categorías:", categorias.length], ["Interacciones:", interacciones.length]),
    el("div", { style: "height:8px" }),
    tabla([{ t: "Interacción" }, { t: "Cubre" }, ...(ponderada ? [{ t: "Costo", num: true }] : [])],
      interacciones.map((i) => [{ v: i.id, th: true, clase: "fila" }, i.cubre.join(", "), ...(ponderada ? [i.costo] : [])])));
};

function informeAuditoria(r, cont, ponderada) {
  const { categorias, interacciones } = r.entrada;
  const res = r.resultado;
  if (!res.factible) {
    seccion(cont, "1. Datos", () => [matrizCobertura(categorias, interacciones, { conCosto: ponderada, faltantes: res.faltantes }),
      datoLinea(["Categorías:", categorias.length], ["Interacciones:", interacciones.length])]);
    seccion(cont, "Nadie cubre: " + res.faltantes.join(", "), () => [el("p", {}, "Ninguna interacción cubre " + (res.faltantes.length > 1 ? "estas categorías" : "esta categoría") +
        ", así que no hay forma de auditarlas todas. No se corre el voraz.")], { roja: true });
    return;
  }
  const voraz = ponderada ? res.ponderado : res;
  seccion(cont, "1. Datos", () => [el("p", { class: "ayuda" }, "● = la interacción cubre esa categoría. En verde, las que elige el voraz" + (ponderada ? " con costos." : ".")),
    matrizCobertura(categorias, interacciones, { elegidas: voraz.elegidas, conCosto: ponderada }),
    datoLinea(["Categorías:", categorias.length], ["Interacciones:", interacciones.length])]);
  seccion(cont, "2. Vueltas del voraz", () => [el("p", { class: "ayuda" }, ponderada
      ? "En cada vuelta se calcula, para cada interacción, cuántas categorías nuevas cubre y la razón costo/nuevas. Se elige la de menor razón."
      : "En cada vuelta se cuenta cuántas categorías que faltan cubre cada interacción. Se elige la que más cubre."),
    tablaVueltas(voraz.pasos, interacciones, ponderada)]);
  seccion(cont, "3. Resultado", () => [resultadoAuditoria(r, ponderada)]);
  seccion(cont, "4. Comprobaciones", () => [ponderada
    ? lineaConteo(r.conteo && r.conteo.ponderado, "Conteo de líneas (voraz con costos)") : lineaConteo(r.conteo)]);
}

// ===========================================================================
// PRESUPUESTO CONJUNTO
// ===========================================================================

function resumenConjunto(r) {
  const res = r.resultado, ex = res.exacta || {}, vz = res.voraz || {};
  if (ex.estado !== "ok" && vz.estado !== "ok") return "no alcanza el presupuesto para auditar";
  const partes = [];
  if (res.perdida != null) partes.push(`pérdida ${res.perdida}`);
  if (ex.estado === "ok") partes.push(`exacta ${ex.duracion_original} → ${ex.duracion_final}`);
  if (vz.estado === "ok") partes.push(`voraz ${vz.duracion_original} → ${vz.duracion_final}`);
  else partes.push("voraz: no alcanza");
  return partes.join(" · ");
}

function resultadoConjunto(r) {
  const res = r.resultado;
  return el("div", {},
    el("div", { class: "dos-columnas" },
      tarjetaCombinada("Exacta (auditoría más barata)", res.exacta, "verde"),
      tarjetaCombinada("Voraz", res.voraz, "ambar")),
    res.perdida != null ? el("div", { class: "datos-linea", style: "margin-top:14px" },
      el("span", { class: "dato" }, "Pérdida: ", negrita(res.perdida)),
      el("span", { class: "dato" }, "Tope teórico: ", negrita(res.perdida_teorica_max))) : null,
    res.perdida != null ? el("p", { class: "ayuda" },
      `Pérdida = cuánto ahorro menos logra el voraz. Tope teórico = la pérdida más grande posible, porque el voraz gasta como mucho mín(B, ⌊H(${res.d})·a*⌋) = ${res.tope} en auditar (H(${res.d}) = ${frac(res.H_d)}).`) : null);
}

function comprobacionesConjunto(r) {
  const v = r.verificacion, fb = v && v.fuerza_bruta_conjunta;
  return el("div", {}, lineaConteo(r.conteo),
    el("div", { class: "comprobacion" }, el("b", {}, "Fuerza bruta conjunta:"),
      fb ? el("span", {}, (v.coincide ? "coincide " : "no coincide "), marca(v.coincide),
        el("span", { class: "ayuda" }, `  (revisó ${fb.pares_revisados} pares; mejor ahorro ${fb.reduccion})`))
        : el("span", { class: "na" }, "no aplica")));
}

function pasosConjunto(r) {
  const { B, etapas, categorias, interacciones } = r.entrada;
  const res = r.resultado, ex = res.exacta || {}, vz = res.voraz || {};
  const okEx = ex.estado === "ok", okVz = vz.estado === "ok";
  const D0 = etapas.reduce((s, e) => s + e.t, 0);
  const pasos = [];
  pasos.push({ seccion: "Datos", titulo: "Los datos",
    frase: `Hay ${plural(etapas.length, "etapa", "etapas")} en fila (${D0} de duración) y ${plural(categorias.length, "categoría", "categorías")} de riesgo para auditar con ${plural(interacciones.length, "interacción", "interacciones")}. Un solo presupuesto B = ${B} paga primero la auditoría y, con lo que sobra, las mejoras.`,
    visual: () => bloque(subtitulo("Etapas"), tablaEtapas(etapas, [], { alto: false }),
      subtitulo("Interacciones para auditar"), matrizCobertura(categorias, interacciones, { conCosto: true, alto: false })),
    resumen: `presupuesto único B = ${B} · duración ${D0}` });

  pasos.push({ seccion: "Auditoría exacta", titulo: "La auditoría más barata",
    frase: `Probando todos los subconjuntos (${ex.subconjuntos_revisados != null ? ex.subconjuntos_revisados : "—"}), la auditoría que cubre todo y cuesta menos es ${lista(ex.auditar)}: a* = ${ex.a}.` + (okEx ? "" : ` Pero ${ex.motivo}.`),
    visual: () => bloque(matrizCobertura(categorias, interacciones, { conCosto: true, elegidas: ex.auditar || [], alto: false }),
      okEx ? null : tarjetaRoja("No alcanza", el("p", {}, ex.motivo))),
    codigo: [{ alg: "combinada_exacta", lineas: okEx ? [1, 2, 3, 4] : [1, 2, 3, 4, 5, 6] }],
    resumen: `a* = ${ex.a}` + (okEx ? "" : " > B") });

  const traza = res.traza_voraz || [];
  pasos.push({ seccion: "Auditoría voraz", titulo: "La auditoría del voraz",
    frase: (traza.length ? `El voraz elige por razón costo ÷ nuevas: ${traza.map((p) => `vuelta ${p.paso}, ${p.elegida} (${razonTexto(p.razones[p.elegida])})`).join("; ")}. ` : "") +
      `Total aᵥ = ${vz.a}` + (vz.a > ex.a ? `, ${vz.a - ex.a} más que a*.` : vz.a === ex.a ? ", igual que a*." : ".") + (okVz ? "" : ` ${vz.motivo}.`),
    visual: () => bloque(
      traza.length ? [subtitulo("Vueltas del voraz"), tablaVueltas(traza, interacciones, true, { alto: false })] : null,
      subtitulo("Lo que audita el voraz"), matrizCobertura(categorias, interacciones, { conCosto: true, elegidas: vz.auditar || [], alto: false }),
      okVz ? null : tarjetaRoja("No alcanza", el("p", {}, vz.motivo))),
    codigo: [{ alg: "combinada_exacta", lineas: [1] }, { alg: "voraz", lineas: [6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20] }],
    resumen: `a* = ${ex.a} · aᵥ = ${vz.a}` });

  if (okEx || okVz) {
    pasos.push({ seccion: "Lo que sobra", titulo: "Lo que sobra para acelerar",
      frase: [okEx ? `Con a* = ${ex.a} sobran ${B} − ${ex.a} = ${B - ex.a} para acelerar.` : "", okVz ? `Con aᵥ = ${vz.a} sobran ${B - vz.a}.` : "Con la auditoría del voraz no alcanza."].join(" "),
      visual: () => bloque(okEx ? barraPresupuesto("Auditoría más barata a*", ex.a, B, "sobra-exacta") : null,
        okVz ? barraPresupuesto("Auditoría del voraz aᵥ", vz.a, B, "sobra-voraz") : null),
      codigo: [{ alg: "combinada_exacta", lineas: [5, 8] }],
      resumen: [okEx ? `sobran ${B - ex.a} (exacta)` : "", okVz ? `sobran ${B - vz.a} (voraz)` : ""].filter(Boolean).join(" · ") });
  }
  if (res.ultima_fila) {
    const fila = res.ultima_fila;
    const colEx = okEx ? B - ex.a : -1, colVz = okVz ? B - vz.a : -1;
    pasos.push({ seccion: "Lectura", titulo: "Leer las dos columnas",
      frase: `La tabla de Acelerar se llena una sola vez con presupuesto ${B}. Basta leer su última fila en la columna de lo que sobra: ` +
        [colEx >= 0 ? `DP[n][${colEx}] = ${fila[colEx]} con a*` : "", colVz >= 0 ? `DP[n][${colVz}] = ${fila[colVz]} con aᵥ` : ""].filter(Boolean).join(" y ") + ".",
      visual: () => tablaUltimaFila(fila, colEx, colVz),
      codigo: [{ alg: "combinada_exacta", lineas: [7, 8] }, { alg: "aceleracion_dp", lineas: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11] }],
      resumen: [colEx >= 0 ? `ahorro ${fila[colEx]} (exacta)` : "", colVz >= 0 ? `ahorro ${fila[colVz]} (voraz)` : ""].filter(Boolean).join(" · ") });
  }
  if (okEx || okVz) {
    const texto = (x, nombre) => x.estado === "ok"
      ? `${nombre}: acelera ${x.etapas_aceleradas.length ? corchetes(x.etapas_aceleradas) : "ninguna"} y queda ${x.duracion_original} → ${x.duracion_final}.`
      : `${nombre}: no alcanza.`;
    pasos.push({ seccion: "Resultado", titulo: "Resultado y pérdida",
      frase: `${texto(ex, "Exacta")} ${texto(vz, "Voraz")}` + (res.perdida != null ? ` La pérdida es ${res.perdida}; la teoría asegura que no pasa de ${res.perdida_teorica_max}.` : ""),
      visual: () => resultadoConjunto(r), resumen: resumenConjunto(r),
      codigo: [{ alg: "combinada_exacta", lineas: [9, 10, 11, 12] }, { alg: "perdida", lineas: [1, 2, 3, 4] }] });
  }
  pasos.push({ seccion: "Comprobación", titulo: "Comprobaciones",
    frase: fraseConteo(r.conteo) + (r.verificacion && r.verificacion.fuerza_bruta_conjunta ? ` La fuerza bruta conjunta da el mismo ahorro que la exacta: ${r.verificacion.coincide ? "coincide ✓" : "no coincide ✗"}.` : ""),
    visual: () => comprobacionesConjunto(r), resumen: resumenConjunto(r) });
  return pasos;
}

function datosConjunto(r) {
  const { B, etapas, interacciones } = r.entrada;
  return el("div", {}, datoLinea(["B =", B], ["Etapas:", etapas.length], ["Interacciones:", interacciones.length]),
    el("div", { style: "height:8px" }), tablaEtapas(etapas, [], { alto: false }),
    el("div", { style: "height:8px" }),
    tabla([{ t: "Interacción" }, { t: "Cubre" }, { t: "Costo", num: true }],
      interacciones.map((i) => [{ v: i.id, th: true, clase: "fila" }, i.cubre.join(", "), i.costo])));
}

function informeConjunto(r, cont) {
  const { B, etapas, categorias, interacciones } = r.entrada;
  const res = r.resultado, ex = res.exacta || {}, vz = res.voraz || {};
  const okEx = ex.estado === "ok", okVz = vz.estado === "ok";
  let n = 0;
  const sec = (titulo) => `${++n}. ${titulo}`;
  seccion(cont, sec("Datos"), () => [datoLinea(["Presupuesto único B =", B], ["Etapas:", etapas.length], ["Interacciones:", interacciones.length]),
    el("h3", {}, "Etapas (cadena)"), tablaEtapas(etapas, []),
    el("h3", {}, "Interacciones para auditar"), matrizCobertura(categorias, interacciones, { conCosto: true })]);
  if (!okEx || !okVz) {
    seccion(cont, "No alcanza el presupuesto", () => [!okEx ? el("p", {}, el("b", {}, "Auditoría más barata: "), ex.motivo) : null,
      !okVz ? el("p", {}, el("b", {}, "Auditoría del voraz: "), vz.motivo) : null], { roja: true });
  }
  if (okEx || okVz) {
    seccion(cont, sec("Cómo se reparte B"), () => [el("p", { class: "ayuda" }, "Primero se paga la auditoría; lo que sobra se usa para acelerar etapas."),
      okEx ? barraPresupuesto("Auditoría más barata a*", ex.a, B, "sobra-exacta") : null,
      okVz ? barraPresupuesto("Auditoría del voraz aᵥ", vz.a, B, "sobra-voraz") : null]);
  }
  if (res.ultima_fila) {
    seccion(cont, sec("Última fila de la tabla"), () => [el("p", { class: "ayuda" }, "DP[n][b] = cuánto se ahorra acelerando con presupuesto b. La tabla se llena una sola vez y se lee en la columna que sobra.",
        res.casillas_tabla != null ? ` La tabla completa tiene ${res.casillas_tabla} casillas.` : ""),
      tablaUltimaFila(res.ultima_fila, okEx ? B - ex.a : -1, okVz ? B - vz.a : -1)]);
  }
  if (okEx || okVz) seccion(cont, sec("Resultado"), () => [resultadoConjunto(r)]);
  seccion(cont, sec("Comprobaciones"), () => [comprobacionesConjunto(r)]);
}

// ===========================================================================
// EN PARALELO
// ===========================================================================

function rutaOriginal(h) {
  return (h.pasos && h.pasos[0] && h.pasos[0].ruta_critica) || h.ruta_critica;
}

function resumenParalelo(r) {
  const h = r.resultado.heuristica, ex = r.resultado.exacto;
  return ex ? `heurística ${h.duracion} vs exacto ${ex.duracion} · sin acelerar ${h.duracion_original}` : `heurística ${h.duracion_original} → ${h.duracion}`;
}

function resultadoParalelo(r) {
  const { B } = r.entrada;
  const res = r.resultado, h = res.heuristica, ex = res.exacto;
  const tarjetaRes = (titulo, x, crono, clase) => el("div", { class: "subtarjeta " + clase },
    el("h3", {}, titulo),
    el("p", {}, "Acelera: ", negrita(lista(x.aceleradas)), " · costo ", mono(x.costo), " de ", mono(B)),
    el("div", { class: "grande" }, `duración ${x.duracion_original} → ${x.duracion}`),
    el("div", { style: "margin-top:10px" }, gantt(crono, x.ruta_critica, "resultado")));
  return el("div", {},
    el("div", { class: "dos-columnas" },
      tarjetaRes("Heurística", h, res.etapas.heuristica, ""),
      ex ? tarjetaRes("Exacto (prueba todas las combinaciones)", ex, res.etapas.exacto, "verde")
        : el("div", { class: "subtarjeta" }, el("h3", {}, "Exacto"), el("p", { class: "na" }, "no aplica: demasiadas etapas para probar todas las combinaciones"))),
    typeof res.tiempo_exacto_ms === "number" ? el("p", { class: "ayuda" }, `El exacto tardó ${num(res.tiempo_exacto_ms)} ms (una corrida).`) : null,
    el("div", { class: "leyenda" },
      el("span", { style: "--c:#1f9d55;--f:#bfe8cf" }, "acelerada"),
      el("span", { style: "--c:#f59e0b;--f:#fff4dc" }, "en la ruta crítica final")));
}

function comprobacionesParalelo(r) {
  return el("div", {}, lineaConteo(r.conteo),
    r.verificacion ? el("div", { class: "comprobacion" }, el("b", {}, "Heurística frente al exacto:"),
      r.verificacion.heuristica_optima
        ? el("span", {}, "la heurística llegó al óptimo ", marca(true))
        : el("span", {}, `la heurística da ${r.verificacion.duracion_heuristica} y el óptimo es ${r.verificacion.duracion_exacta}`)) : null);
}

function pasosParalelo(r) {
  const { B, etapas, aristas } = r.entrada;
  const res = r.resultado, h = res.heuristica, ex = res.exacto;
  const porId = new Map(etapas.map((e) => [e.id, e]));
  const orden = res.orden_topologico;
  const ruta0 = rutaOriginal(h);
  const D0 = h.duracion_original;
  const pasos = [];

  pasos.push({ seccion: "Datos y grafo", titulo: "Los datos y el grafo",
    frase: `Hay ${plural(etapas.length, "etapa", "etapas")} y ${plural(aristas.length, "flecha", "flechas")}. Una flecha X → Y quiere decir que Y espera a que X termine; las que no esperan a nadie están a la izquierda. Presupuesto B = ${B}.`,
    visual: () => grafo(etapas, aristas, orden),
    resumen: `presupuesto B = ${B} · ${etapas.length} etapas` });

  pasos.push({ seccion: "Orden", titulo: "Orden topológico",
    frase: `Primero se ordenan las etapas para que cada una aparezca después de todas las que espera: ${orden.join(" → ")}. Con ese orden se calcula cuándo empieza y termina cada una (el número arriba a la izquierda de cada cajita).`,
    visual: () => bloque(grafo(etapas, aristas, orden, { numeros: true }), el("div", { class: "texto-orden" }, orden.join(" → "))),
    codigo: [{ alg: "orden_topologico", lineas: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16] }],
    resumen: `orden: ${orden.join(" → ")}` });

  pasos.push({ seccion: "Ruta crítica", titulo: "Diagrama de tiempo y ruta crítica",
    frase: `Sin acelerar el flujo dura ${D0}. La ruta crítica, la cadena más larga, es ${ruta0.join(" → ")}: ${ruta0.map((id) => porId.get(id).t).join(" + ")} = ${D0}. Solo acortando etapas de esa ruta puede bajar la duración.`,
    visual: () => bloque(grafo(etapas, aristas, orden, { ruta: ruta0 }), subtitulo("Diagrama de tiempo (sin acelerar)"), gantt(res.etapas.original, ruta0, "original")),
    codigo: [{ alg: "ruta_mas_larga", lineas: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10] }],
    resumen: `sin acelerar: ${D0} · ruta crítica ${ruta0.join(" → ")}` });

  (h.pasos || []).forEach((p, k) => {
    const presupuesto = k === 0 ? B : h.pasos[k - 1].presupuesto_restante;
    const antes = h.pasos.slice(0, k).map((x) => x.elegida).filter(Boolean);
    const despues = p.elegida ? [...antes, p.elegida] : antes;
    const duracionDespues = k + 1 < h.pasos.length ? h.pasos[k + 1].duracion : h.duracion;
    const candidatas = Object.entries(p.candidatas);
    const valor = (txt) => { const m = /=\s*([\d.]+)/.exec(txt); return m ? num(Number(m[1])) : txt; };
    const textoCand = ([id, txt]) => { const e = porId.get(id); return `${id}: ahorra ${e.d} y cuesta ${e.c} → ${e.d} ÷ ${e.c} = ${valor(txt)}`; };
    const filas = p.ruta_critica.map((id) => {
      const e = porId.get(id);
      if (antes.includes(id)) return [{ v: id, th: true, clase: "fila" }, "ya acelerada", "—"];
      if (id in p.candidatas) return [{ v: id, th: true, clase: "fila" + (id === p.elegida ? " foco" : "") },
        id === p.elegida ? el("b", { class: "ok" }, "elegida") : "candidata",
        { v: `ahorra ${e.d} y cuesta ${e.c} → ${e.d} ÷ ${e.c} = ${valor(p.candidatas[id])}`, clase: id === p.elegida ? "celda-elegida" : "" }];
      return [{ v: id, th: true, clase: "fila" }, e.c > presupuesto ? "no alcanza" : "no es candidata",
        e.c > presupuesto ? `cuesta ${e.c} y quedan ${presupuesto}` : (e.d === 0 ? "no ahorra nada" : "—")];
    });
    const frase = p.elegida
      ? `Vuelta ${p.paso}: la ruta crítica es ${p.ruta_critica.join(" → ")} y dura ${p.duracion}. Quedan ${presupuesto} de presupuesto. Candidatas: ${candidatas.map(textoCand).join("; ")}. Gana ${p.elegida} por tener la mayor razón; quedan ${p.presupuesto_restante} y la duración pasa a ${duracionDespues}.`
      : `Vuelta ${p.paso}: la ruta crítica ${p.ruta_critica.join(" → ")} dura ${p.duracion}. Ninguna de sus etapas sin acelerar cabe en lo que queda (${presupuesto}): la heurística se detiene con duración ${p.duracion}.`;
    pasos.push({ seccion: "Heurística", titulo: `Heurística: vuelta ${p.paso} de ${h.pasos.length}`, frase,
      visual: () => bloque(grafo(etapas, aristas, orden, { ruta: p.ruta_critica, aceleradas: despues, foco: p.elegida }),
        subtitulo(`Etapas de la ruta crítica (quedan ${presupuesto})`),
        tabla([{ t: "Etapa" }, { t: "Estado" }, { t: "Ahorro por costo" }], filas)),
      codigo: [{ alg: "dag_heuristica", lineas: p.elegida ? [3, 4, 5, 7, 8] : [3, 4, 5, 6] }],
      resumen: `heurística: acelera ${lista(despues)} · duración ${D0} → ${duracionDespues}` });
  });

  pasos.push({ seccion: "Exacto", titulo: "Exacto contra heurística",
    frase: ex
      ? `El exacto prueba los ${ex.revisados} subconjuntos (caben en el presupuesto ${ex.caben}) y se queda con el de menor duración: acelera ${lista(ex.aceleradas)} y llega a ${ex.duracion}. La heurística llegó a ${h.duracion}${h.duracion === ex.duracion ? ": aquí es óptima." : `: queda ${h.duracion - ex.duracion} por encima.`}`
      : `Con más de 18 etapas el exacto no se corre. La heurística llega a ${h.duracion}.`,
    visual: () => resultadoParalelo(r), resumen: resumenParalelo(r),
    codigo: ex ? [{ alg: "dag_exacto", lineas: [1, 2, 3, 4, 5, 6, 7] }] : [] });
  pasos.push({ seccion: "Comprobación", titulo: "Comprobaciones", frase: fraseConteo(r.conteo),
    visual: () => comprobacionesParalelo(r), resumen: resumenParalelo(r) });
  return pasos;
}

function datosParalelo(r) {
  const { B, etapas, aristas } = r.entrada;
  return el("div", {}, datoLinea(["B =", B], ["Etapas:", etapas.length], ["Flechas:", aristas.length]),
    el("div", { style: "height:8px" }),
    tabla([{ t: "Etapa" }, { t: "t", num: true }, { t: "c", num: true }, { t: "d", num: true }],
      etapas.map((e) => [{ v: e.id, th: true, clase: "fila" }, e.t, e.c, e.d])),
    el("div", { style: "margin-top:8px" }, aristas.map(([u, v]) => el("span", { class: "chip" }, `${u} → ${v}`))));
}

function informeParalelo(r, cont) {
  const { B, etapas, aristas } = r.entrada;
  const res = r.resultado, h = res.heuristica || {};
  const ruta0 = () => rutaOriginal(h);   // se calcula dentro de cada sección: si falla, solo esa sección lo muestra
  seccion(cont, "1. Datos", () => [tabla([{ t: "Etapa" }, { t: "t (dura)", num: true }, { t: "c (costo)", num: true }, { t: "d (ahorra)", num: true }],
      etapas.map((e) => [{ v: e.id, th: true, clase: "fila" }, e.t, e.c, e.d]), { alto: true }),
    el("h3", {}, "Flechas (la de la izquierda va antes)"),
    el("div", {}, aristas.length ? aristas.map(([u, v]) => el("span", { class: "chip" }, `${u} → ${v}`))
      : el("span", { class: "na" }, "no hay flechas: todas las etapas son independientes")),
    datoLinea(["Presupuesto B =", B], ["Duración sin acelerar:", h.duracion_original])]);
  seccion(cont, "2. El grafo", () => [el("p", { class: "ayuda" }, "Cada columna es un nivel: a la izquierda, las etapas que no esperan a nadie. Borde ámbar = ruta crítica."),
    grafo(etapas, aristas, res.orden_topologico, { ruta: ruta0() })]);
  seccion(cont, "3. Orden topológico", () => [el("p", { class: "ayuda" }, "Un orden en el que cada etapa aparece después de todas las que debe esperar."),
    el("div", { class: "texto-orden" }, res.orden_topologico.join(" → "))]);
  seccion(cont, "4. Diagrama de tiempo (sin acelerar)", () => [el("p", { class: "ayuda" }, `En ámbar, la ruta crítica: ${ruta0().join(" → ")}.`),
    gantt(res.etapas.original, ruta0(), "original")]);
  seccion(cont, "5. Heurística, vuelta por vuelta", () => [el("p", { class: "ayuda" }, "En cada vuelta se busca la ruta crítica y, entre sus etapas que caben en el presupuesto, se acelera la de mayor razón d/c."),
    tabla([{ t: "Vuelta" }, { t: "Ruta crítica" }, { t: "Duración", num: true }, { t: "Candidatas (d/c)" }, { t: "Elegida" }, { t: "Presupuesto restante", num: true }],
      h.pasos.map((p) => [
        { v: String(p.paso), th: true, clase: "fila" },
        el("span", { class: "mono" }, p.ruta_critica.join(" → ")),
        p.duracion,
        Object.keys(p.candidatas).length
          ? el("span", {}, Object.entries(p.candidatas).map(([id, txt]) => el("span", { class: "chip" + (id === p.elegida ? " verde" : "") }, `${id}: ${txt}`)))
          : el("span", { class: "na" }, "ninguna cabe"),
        p.elegida ? negrita(p.elegida) : el("span", { class: "na" }, "se detiene"),
        p.presupuesto_restante,
      ]), { alto: true })]);
  seccion(cont, "6. Resultado", () => [resultadoParalelo(r)]);
  seccion(cont, "7. Comprobaciones", () => [comprobacionesParalelo(r)]);
}

// ===========================================================================
// Registro por pestaña
// ===========================================================================

const CONSTRUCTORES = {
  acelerar: pasosAcelerar,
  auditar: (r) => pasosAuditoria(r, false),
  ponderada: (r) => pasosAuditoria(r, true),
  conjunto: pasosConjunto,
  paralelo: pasosParalelo,
};

const INFORMES = {
  acelerar: informeAcelerar,
  auditar: (r, c) => informeAuditoria(r, c, false),
  ponderada: (r, c) => informeAuditoria(r, c, true),
  conjunto: informeConjunto,
  paralelo: informeParalelo,
};

const DATOS_COMPACTOS = {
  acelerar: datosAcelerar,
  auditar: datosAuditoria(false),
  ponderada: datosAuditoria(true),
  conjunto: datosConjunto,
  paralelo: datosParalelo,
};

/** Panel «Datos completos»: las tablas enteras (la columna izquierda solo muestra un resumen). */
const DATOS_COMPLETOS = {
  acelerar: (r) => {
    const { etapas } = r.entrada, res = r.resultado;
    return bloque(subtitulo("Etapas (en verde, las aceleradas)"), tablaEtapas(etapas, res.etapas_aceleradas, { alto: false }),
      subtitulo("Tabla DP completa"), tablaDP(res.traza, {}),
      subtitulo("Reconstrucción"), tablaReconstruccion(res.traza.reconstruccion || [], null, false));
  },
  auditar: (r) => datosCompletosAuditoria(r, false),
  ponderada: (r) => datosCompletosAuditoria(r, true),
  conjunto: (r) => {
    const { B, etapas, categorias, interacciones } = r.entrada, res = r.resultado;
    return bloque(subtitulo("Etapas"), tablaEtapas(etapas, [], { alto: false }),
      subtitulo("Interacciones (con costo)"), matrizCobertura(categorias, interacciones, { conCosto: true, alto: false }),
      res.ultima_fila ? [subtitulo("Última fila de la tabla DP"),
        tablaUltimaFila(res.ultima_fila, res.exacta.estado === "ok" ? B - res.exacta.a : -1, res.voraz.estado === "ok" ? B - res.voraz.a : -1)] : null);
  },
  paralelo: (r) => {
    const { etapas, aristas } = r.entrada, res = r.resultado;
    const crono = new Map(res.etapas.original.map((e) => [e.id, e]));
    return bloque(subtitulo("Etapas (sin acelerar)"),
      tabla([{ t: "Etapa" }, { t: "t", num: true }, { t: "c", num: true }, { t: "d", num: true }, { t: "inicio", num: true }, { t: "fin", num: true }],
        etapas.map((e) => [{ v: e.id, th: true, clase: "fila" }, e.t, e.c, e.d, crono.get(e.id).inicio, crono.get(e.id).fin])),
      subtitulo("Flechas"),
      el("div", {}, aristas.length ? aristas.map(([u, v]) => el("span", { class: "chip" }, `${u} → ${v}`)) : el("span", { class: "na" }, "no hay flechas")),
      subtitulo("Orden topológico"), el("div", { class: "texto-orden" }, res.orden_topologico.join(" → ")));
  },
};

function datosCompletosAuditoria(r, ponderada) {
  const { categorias, interacciones } = r.entrada, res = r.resultado;
  const voraz = res.factible ? (ponderada ? res.ponderado : res) : null;
  return bloque(subtitulo("Matriz de cobertura" + (voraz ? " (en verde, lo que elige el voraz)" : "")),
    matrizCobertura(categorias, interacciones, { conCosto: ponderada, elegidas: voraz ? voraz.elegidas : [], faltantes: res.faltantes, alto: false }),
    voraz ? [subtitulo("Vueltas del voraz"), tablaVueltas(voraz.pasos, interacciones, ponderada, { alto: false })] : null);
}

const COMPROBACIONES = {
  acelerar: (r) => [["Conteo", r.conteo && r.conteo.coincide], ["Fuerza bruta", r.verificacion ? r.verificacion.coincide : null]],
  auditar: (r) => (r.resultado.factible
    ? [["Conteo", r.conteo && r.conteo.coincide], ["Cota H(d)", r.verificacion ? r.verificacion.cota.cumple : null]] : []),
  ponderada: (r) => (r.resultado.factible
    ? [["Conteo", r.conteo && r.conteo.ponderado && r.conteo.ponderado.coincide],
      ["Cota H(d)", r.verificacion && r.verificacion.ponderado ? r.verificacion.ponderado.cota.cumple : null]] : []),
  conjunto: (r) => [["Conteo", r.conteo && r.conteo.coincide],
    ["Fuerza bruta", r.verificacion && r.verificacion.fuerza_bruta_conjunta ? r.verificacion.coincide : null]],
  paralelo: (r) => [["Conteo", r.conteo && r.conteo.coincide], ["Veredicto", r.veredicto ? r.veredicto.ok : null]],
};

// ===========================================================================
// Inicio
// ===========================================================================

async function iniciar() {
  construir();
  const inicial = PESTANAS.some((p) => "#" + p.id === location.hash) ? location.hash.slice(1) : "acelerar";
  const ok = await cargarCasos();
  activar(inicial);
  if (!ok) aviso("aviso-error", "No se pudo cargar la lista de casos. ¿Está corriendo python src/servidor.py?");
  window.addEventListener("hashchange", () => {
    const id = location.hash.slice(1);
    if (PESTANAS.some((p) => p.id === id) && id !== estado.activa) activar(id);
  });
}

iniciar();
