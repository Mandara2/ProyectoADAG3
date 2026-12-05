/* Depurador visual de los algoritmos del proyecto.
   No calcula ningún algoritmo: todo (tabla DP, reconstrucción, conteos,
   verificación) viene de src/servidor.py. Los pasos de aceleración solo leen
   traza.tabla, traza.reconstruccion y las etapas recibidas. */
"use strict";

// ===========================================================================
// Utilidades
// ===========================================================================

const $ = (sel) => document.querySelector(sel);
const NS = "http://www.w3.org/2000/svg";
const sinMovimiento = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

function el(etiqueta, atributos = {}, ...hijos) {
  const nodo = document.createElement(etiqueta);
  for (const [k, v] of Object.entries(atributos)) {
    if (v == null) continue;
    if (k === "class") nodo.className = v;
    else if (k === "text") nodo.textContent = v;
    else nodo.setAttribute(k, v);
  }
  for (const h of hijos) if (h != null) nodo.append(h);
  return nodo;
}

function svgEl(etiqueta, atributos = {}) {
  const nodo = document.createElementNS(NS, etiqueta);
  for (const [k, v] of Object.entries(atributos)) nodo.setAttribute(k, v);
  return nodo;
}

/** [1, 3]; con muchos elementos muestra los primeros y cuántos son. */
function lista(xs, max = 20) {
  xs = xs || [];
  if (xs.length <= max) return "[" + xs.join(", ") + "]";
  return "[" + xs.slice(0, max).join(", ") + `, … ${xs.length} en total]`;
}

const limitar = (x, a, b) => Math.max(a, Math.min(b, x));

/** Hash corto (4 hex) del nombre del archivo: FNV-1a de 32 bits. */
function hash4(texto) {
  let h = 0x811c9dc5;
  for (let i = 0; i < texto.length; i++) {
    h ^= texto.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return (h >>> 0).toString(16).padStart(8, "0").slice(0, 4);
}

async function pedirJSON(url, opciones) {
  const r = await fetch(url, opciones);
  let cuerpo = null;
  try { cuerpo = await r.json(); } catch { /* cuerpo vacío o no JSON */ }
  if (!r.ok) throw new Error((cuerpo && cuerpo.error) || `el servidor respondió ${r.status}`);
  return cuerpo;
}

const TIPO_CORTO = { aceleracion: "mochila", auditoria: "auditoría", combinado: "combinado", dag: "dag" };

function archivoAlg(datos) {
  if (datos.tipo === "aceleracion") return "mochila.alg";
  if (datos.tipo === "auditoria") {
    const inters = datos.entrada.interacciones || [];
    return inters.length && inters.every((i) => "costo" in i) ? "ponderada.alg" : "auditoria.alg";
  }
  return `${datos.tipo}.alg`;
}

// Segmentos de texto con color: ["texto", ["123", "num"], ["acelerar", "ok"]]
const N = (x) => [String(x), "num"];
const OK = (x) => [String(x), "ok"];

function pintarSegmentos(destino, segmentos) {
  for (const s of segmentos) {
    if (Array.isArray(s)) {
      destino.append(el("span", { class: s[1] === "num" ? "tk-num" : s[1] === "ok" ? "tk-ok" : s[1], text: s[0] }));
    } else {
      destino.append(document.createTextNode(s));
    }
  }
}

// ===========================================================================
// Proyección isométrica: la misma que transform: rotateX(55deg) rotateZ(-45deg)
// aplicada al plano (x, y) con altura z, vista de frente (ortográfica).
//   X = (x + y)·cos45            Y = (y − x)·sin45·cos55 − z·sin55
// Se dibuja en SVG con esa geometría exacta: con miles de bloques el 3D real
// de CSS (preserve-3d) se vuelve lento, y así cada cara es un polígono plano.
// ===========================================================================

const S = 40;
const KX = Math.SQRT1_2;
const KY = Math.SQRT1_2 * Math.cos((55 * Math.PI) / 180);
const KZ = Math.sin((55 * Math.PI) / 180);
const HUECO = 0.08;

const proyectar = (x, y, z = 0) => [KX * (x + y) * S, KY * (y - x) * S - KZ * z];

class Limites {
  constructor() { this.x0 = Infinity; this.y0 = Infinity; this.x1 = -Infinity; this.y1 = -Infinity; }
  agregar([x, y]) {
    this.x0 = Math.min(this.x0, x); this.x1 = Math.max(this.x1, x);
    this.y0 = Math.min(this.y0, y); this.y1 = Math.max(this.y1, y);
  }
  viewBox(m) { return `${this.x0 - m} ${this.y0 - m} ${this.x1 - this.x0 + 2 * m} ${this.y1 - this.y0 + 2 * m}`; }
}

/** Bloque con base en [x, x+1]×[y, y+1]: caras izquierda (−x), frente (+y) y tapa. */
class Bloque {
  constructor(padre, x, y, conValor) {
    const a = x + HUECO, b = x + 1 - HUECO, c = y + HUECO, d = y + 1 - HUECO;
    this.g = svgEl("g", { class: "bloque" });
    this.lados = [];
    // Cada lado es un cuadrado unidad llevado a su borde por una matriz fija;
    // su altura es un scaleY de CSS, que es lo que se anima.
    for (const [clase, p, q] of [["izq", [a, c], [a, d]], ["frente", [a, d], [b, d]]]) {
      const [px, py] = proyectar(...p), [qx, qy] = proyectar(...q);
      const g = svgEl("g", { transform: `matrix(${qx - px} ${qy - py} 0 1 ${px} ${py})` });
      const r = svgEl("rect", { class: `cara lado ${clase}`, width: 1, height: 1 });
      g.append(r);
      this.g.append(g);
      this.lados.push(r);
    }
    this.tapaG = svgEl("g", { class: "tapa-g" });
    const esquinas = [[a, c], [b, c], [b, d], [a, d]].map((p) => proyectar(...p).join(",")).join(" ");
    this.tapaG.append(svgEl("polygon", { class: "cara tapa", points: esquinas }));
    if (conValor) {
      const [cx, cy] = proyectar(x + 0.5, y + 0.5);
      this.texto = svgEl("text", { class: "valor", x: cx, y: cy, "font-size": S * 0.36 });
      this.tapaG.append(this.texto);
    }
    this.g.append(this.tapaG);
    padre.append(this.g);
    this.h = null; this.clase = null; this.valor = null;
    this.altura(0);
  }
  altura(h) {
    if (h === this.h) return;
    this.h = h;
    const s = -KZ * h;
    for (const r of this.lados) r.style.transform = `scaleY(${s})`;
    this.tapaG.style.transform = `translateY(${s}px)`;
  }
  estado(clase) {
    if (clase === this.clase) return;
    this.clase = clase;
    this.g.setAttribute("class", "bloque " + clase);
  }
  poner(valor) {
    if (!this.texto || valor === this.valor) return;
    this.valor = valor;
    this.texto.textContent = valor;
  }
}

function rotulo(padre, [x, y], texto, opciones = {}) {
  const t = svgEl("text", {
    class: "rotulo" + (opciones.num ? " num" : ""),
    x, y, "font-size": opciones.tam || S * 0.3,
    "text-anchor": opciones.ancla || "middle",
    "dominant-baseline": "central",
  });
  t.textContent = texto;
  padre.append(t);
}

/** Líneas finas del plano técnico bajo una cuadrícula de filas × cols. */
function plano(svg, filas, cols) {
  let d = "";
  for (let b = 0; b <= cols; b++) {
    const [x0, y0] = proyectar(b, 0), [x1, y1] = proyectar(b, filas);
    d += `M${x0} ${y0}L${x1} ${y1}`;
  }
  for (let i = 0; i <= filas; i++) {
    const [x0, y0] = proyectar(0, i), [x1, y1] = proyectar(cols, i);
    d += `M${x0} ${y0}L${x1} ${y1}`;
  }
  svg.append(svgEl("path", { class: "plano", d }));
}

// ===========================================================================
// Estado
// ===========================================================================

const estado = {
  historial: { subidos: [], ejemplos: [] },
  actual: null,          // {origen, archivo}
  datos: null,           // respuesta de /api/resolver
  pasos: [],             // pasos de la animación (vacío = «de una»)
  paso: 0,
  vista: null,           // escena dibujada: {aplicar(paso)}
  temporizador: null,
  problemas: [],
  consolaHasta: -1,      // último paso escrito en la consola
  escribiendo: null,     // efecto máquina de escribir en curso
  variablesPrevias: {},
};

// ===========================================================================
// Explorador
// ===========================================================================

async function cargarHistorial() {
  try {
    estado.historial = await pedirJSON("/api/casos");
  } catch (e) {
    ponerProblemas([{ archivo: "/api/casos", error: e.message }]);
    return;
  }
  pintarExplorador();
}

function pintarExplorador() {
  for (const origen of ["subidos", "ejemplos"]) {
    const ul = $(`#lista-${origen}`);
    ul.replaceChildren();
    const casos = estado.historial[origen];
    if (!casos.length) ul.append(el("li", { class: "nada", text: origen === "subidos" ? "(vacío)" : "(sin ejemplos)" }));
    for (const c of casos) {
      const boton = el("button", {
        type: "button", "data-origen": origen, "data-archivo": c.archivo,
        title: `${c.archivo}\n${c.fecha}`,
      },
        origen === "subidos" ? el("span", { class: "hash", text: hash4(c.archivo) }) : null,
        el("span", { class: "id", text: String(c.id) }),
        el("span", { class: "tipo", text: TIPO_CORTO[c.tipo] || c.tipo }));
      boton.addEventListener("click", () => abrirCaso(origen, c.archivo));
      ul.append(el("li", {}, boton));
    }
  }
  marcarAbierto();
}

function marcarAbierto() {
  const a = estado.actual;
  document.querySelectorAll(".lista button").forEach((b) => {
    const es = a && b.dataset.origen === a.origen && b.dataset.archivo === a.archivo;
    b.setAttribute("aria-current", es ? "true" : "false");
  });
}

document.querySelectorAll(".carpeta").forEach((c) => {
  c.addEventListener("click", () => {
    const abierta = c.getAttribute("aria-expanded") === "true";
    c.setAttribute("aria-expanded", String(!abierta));
    c.querySelector(".flecha").textContent = abierta ? "▸" : "▾";
    document.getElementById(c.getAttribute("aria-controls")).hidden = abierta;
  });
});

// ===========================================================================
// Problemas (errores de validación del servidor)
// ===========================================================================

function ponerProblemas(lista) {
  estado.problemas = lista;
  const caja = $("#problemas");
  caja.replaceChildren();
  if (!lista.length) caja.append(el("div", { class: "problemas-vacio", text: "No hay problemas." }));
  for (const p of lista) {
    caja.append(el("div", { class: "problema" }, el("span", { class: "archivo", text: p.archivo }), `: ${p.error}`));
  }
  const n = $("#n-problemas");
  n.hidden = !lista.length;
  n.textContent = lista.length;
  if (lista.length) mostrarPestanaInferior("problemas");
}

function mostrarPestanaInferior(cual) {
  const consola = cual === "consola";
  $("#consola").hidden = !consola;
  $("#problemas").hidden = consola;
  $("#tab-consola").classList.toggle("activa", consola);
  $("#tab-problemas").classList.toggle("activa", !consola);
  $("#tab-consola").setAttribute("aria-selected", String(consola));
  $("#tab-problemas").setAttribute("aria-selected", String(!consola));
}
$("#tab-consola").addEventListener("click", () => mostrarPestanaInferior("consola"));
$("#tab-problemas").addEventListener("click", () => mostrarPestanaInferior("problemas"));

// ===========================================================================
// Abrir .json, arrastrar y soltar, editor nuevo.json
// ===========================================================================

async function enviarCaso(nombre, texto) {
  let contenido;
  try {
    contenido = JSON.parse(texto);
  } catch (e) {
    throw new Error(`no es JSON válido (${e.message})`);
  }
  return pedirJSON("/api/casos", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ nombre, contenido }),
  });
}

async function subirArchivos(archivos) {
  const todos = [...archivos];
  const lista = todos.filter((f) => f.name.toLowerCase().endsWith(".json") || f.type === "application/json");
  const problemas = todos.filter((f) => !lista.includes(f)).map((f) => ({ archivo: f.name, error: "no es un archivo .json" }));
  let ultimo = null;
  for (const f of lista) {
    try {
      ultimo = await enviarCaso(f.name, await f.text());
    } catch (e) {
      problemas.push({ archivo: f.name, error: e.message });
    }
  }
  ponerProblemas(problemas);
  await cargarHistorial();
  if (ultimo) abrirCaso("subidos", ultimo.archivo);
}

$("#archivo").addEventListener("change", (ev) => {
  if (ev.target.files.length) subirArchivos(ev.target.files);
  ev.target.value = "";
});
$("#btn-abrir").addEventListener("keydown", (ev) => {
  if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); $("#archivo").click(); }
});

let arrastres = 0;
const zona = $("#zona-soltar");
const traeArchivos = (ev) => ev.dataTransfer && [...ev.dataTransfer.types].includes("Files");
window.addEventListener("dragenter", (ev) => { if (traeArchivos(ev)) { arrastres++; zona.hidden = false; } });
window.addEventListener("dragleave", (ev) => { if (traeArchivos(ev) && --arrastres <= 0) { arrastres = 0; zona.hidden = true; } });
window.addEventListener("dragover", (ev) => { if (traeArchivos(ev)) ev.preventDefault(); });
window.addEventListener("drop", (ev) => {
  if (!traeArchivos(ev)) return;
  ev.preventDefault();
  arrastres = 0; zona.hidden = true;
  subirArchivos(ev.dataTransfer.files);
});

function mostrarVisor(cual) {
  const editor = cual === "editor";
  $("#escena").hidden = editor;
  $("#editor").hidden = !editor;
  $("#tab-escena").classList.toggle("activa", !editor);
  $("#btn-tab-editor").classList.toggle("activa", editor);
  $("#tab-escena").setAttribute("aria-selected", String(!editor));
  $("#btn-tab-editor").setAttribute("aria-selected", String(editor));
}

const textoPegado = $("#texto-pegado");
function numerarLineas() {
  const n = Math.max(1, textoPegado.value.split("\n").length);
  let s = "";
  for (let i = 1; i <= n; i++) s += i + "\n";
  $("#numeros-linea").textContent = s;
  $("#numeros-linea").scrollTop = textoPegado.scrollTop;
}
textoPegado.addEventListener("input", numerarLineas);
textoPegado.addEventListener("scroll", () => { $("#numeros-linea").scrollTop = textoPegado.scrollTop; });
textoPegado.addEventListener("keydown", (ev) => {
  if (ev.key === "Enter" && (ev.ctrlKey || ev.metaKey)) { ev.preventDefault(); guardarPegado(); }
});

$("#btn-pegar").addEventListener("click", () => {
  pausar();
  $("#tab-editor").hidden = false;
  mostrarVisor("editor");
  numerarLineas();
  textoPegado.focus();
});
$("#btn-tab-editor").addEventListener("click", () => mostrarVisor("editor"));
$("#tab-escena").addEventListener("click", () => mostrarVisor("escena"));
$("#cerrar-editor").addEventListener("click", () => { $("#tab-editor").hidden = true; mostrarVisor("escena"); });
$("#btn-guardar-pegado").addEventListener("click", guardarPegado);

async function guardarPegado() {
  const texto = textoPegado.value.trim();
  if (!texto) { ponerProblemas([{ archivo: "nuevo.json", error: "el editor está vacío" }]); return; }
  try {
    const entrada = await enviarCaso("nuevo.json", texto);
    ponerProblemas([]);
    textoPegado.value = "";
    numerarLineas();
    $("#tab-editor").hidden = true;
    mostrarVisor("escena");
    mostrarPestanaInferior("consola");
    await cargarHistorial();
    abrirCaso("subidos", entrada.archivo);
  } catch (e) {
    ponerProblemas([{ archivo: "nuevo.json", error: e.message }]);
  }
}

// ===========================================================================
// Abrir un caso
// ===========================================================================

async function abrirCaso(origen, archivo) {
  pausar();
  estado.actual = { origen, archivo };
  marcarAbierto();
  history.replaceState(null, "", `#${origen}/${encodeURIComponent(archivo)}`);
  mostrarVisor("escena");
  $("#nombre-caso").textContent = archivo;
  $("#escena").replaceChildren(el("p", { class: "vacio", text: "// calculando en el servidor…" }));
  let datos;
  try {
    datos = await pedirJSON(`/api/resolver?origen=${encodeURIComponent(origen)}&archivo=${encodeURIComponent(archivo)}`);
  } catch (e) {
    if (!estado.actual || estado.actual.archivo !== archivo) return;
    $("#escena").replaceChildren(el("p", { class: "aviso" }, el("b", { text: "no se pudo resolver el caso" }), e.message));
    ponerProblemas([{ archivo, error: e.message }]);
    estado.datos = null; estado.pasos = []; estado.vista = null;
    actualizarControles();
    return;
  }
  if (estado.actual.origen !== origen || estado.actual.archivo !== archivo) return; // llegó otro clic
  estado.datos = datos;
  $("#nombre-caso").textContent = String(datos.entrada.id);
  $("#pestana-archivo").textContent = archivoAlg(datos);
  pintarBarraEstado(datos);
  pintarPseudocodigo(datos);
  prepararEscena(datos);
}

function prepararEscena(datos) {
  const escena = $("#escena");
  escena.replaceChildren();
  estado.pasos = [];
  estado.vista = null;
  estado.consolaHasta = -1;
  estado.variablesPrevias = {};
  $("#consola").replaceChildren();
  if (datos.tipo === "aceleracion" && datos.resultado.traza.tabla_completa) {
    estado.pasos = pasosAceleracion(datos);
    estado.vista = escenaAceleracion(escena, datos);
    estado.paso = 0;
    mostrarPaso(false);
    return;
  }
  // «De una»: escena estática (o aviso), consola con el veredicto y el resultado.
  if (datos.tipo === "aceleracion") {
    escenaSkyline(escena, datos);
  } else {
    escena.append(el("p", { class: "aviso" }, el("b", { text: "escena en W3" }),
      "// este tipo de caso todavía se muestra «de una»: pseudocódigo, consola y barra de estado"));
  }
  const consola = $("#consola");
  if (datos.tipo === "aceleracion") {
    consola.append(lineaInfo(`tabla de ${datos.resultado.traza.casillas_tabla} casillas: muy grande para ir paso a paso; el visor muestra la última fila DP[n][b]`));
  }
  for (const t of datos.veredicto.lineas) consola.append(lineaInfo(t));
  const final = el("div", { class: "linea-consola final" });
  pintarSegmentos(final, resumenFinal(datos));
  final.append(el("span", { class: "cursor", text: "▌" }));
  consola.append(final);
  marcarOk(final, true);
  consola.scrollTop = consola.scrollHeight;
  pintarVariables(datos.conteo ? datos.conteo.cantidades : {}, false);
  activarLinea(null);
  actualizarControles();
}

function lineaInfo(texto) { return el("div", { class: "linea-consola info", text: texto }); }

// ===========================================================================
// Aceleración: pasos derivados de la traza
// ===========================================================================

function pasosAceleracion(datos) {
  const { etapas, B } = datos.entrada;
  const pasos = [{ fase: "inicio" }];
  for (let i = 1; i <= etapas.length; i++) {
    for (let b = 0; b <= B; b++) pasos.push({ fase: "llenar", i, b, orden: (i - 1) * (B + 1) + b });
  }
  datos.resultado.traza.reconstruccion.forEach((r, k) => pasos.push({ fase: "reconstruir", k, r }));
  pasos.push({ fase: "fin" });
  return pasos;
}

/** Lee de la tabla lo que pasa en la casilla (i, b): no, si, decisión. */
function leerCasilla(datos, i, b) {
  const T = datos.resultado.traza.tabla;
  const { c, d } = datos.entrada.etapas[i - 1];
  const no = T[i - 1][b];
  const cabe = c <= b;
  const y = cabe ? T[i - 1][b - c] : null;
  const acelera = T[i][b] !== no;          // la tabla dice quién ganó
  return { c, d, no, cabe, y, si: cabe ? d + y : null, valor: T[i][b], acelera, empate: cabe && !acelera && d + y === no };
}

function lineaPaso(datos, p) {
  const { B } = datos.entrada;
  if (p.fase === "inicio") return ["fila 0: DP[0][b] = ", N(0), " para b = ", N(0), "..", N(B)];
  if (p.fase === "llenar") {
    const k = leerCasilla(datos, p.i, p.b);
    const seg = ["etapa ", N(p.i), ", b=", N(p.b), ": no=", N(k.no), ", si="];
    if (!k.cabe) seg.push("no cabe (c=", N(k.c), " > b)");
    else seg.push(N(k.d), "+", N(k.y), "=", N(k.si));
    seg.push(" → ", k.acelera ? "acelerar" : k.empate ? "no acelerar (empate)" : "no acelerar");
    return seg;
  }
  if (p.fase === "reconstruir") {
    const r = p.r;
    const distintas = r.decision === "acelerar";
    const seg = ["reconstruir etapa ", N(r.etapa), ", b=", N(r.b), ": DP=", N(r["DP[i][b]"]),
      distintas ? " ≠ " : " = ", "arriba=", N(r["DP[i-1][b]"]), " → "];
    if (distintas) seg.push(OK("acelerar"), ", b=", N(r.b), "−", N(datos.entrada.etapas[r.etapa - 1].c), "=", N(r.presupuesto_restante));
    else seg.push("no acelerar");
    return seg;
  }
  return resumenFinal(datos);
}

/** Explicación larga en español simple (tooltip de cada línea de la consola). */
function explicacion(datos, p) {
  const { etapas, B } = datos.entrada;
  if (p.fase === "inicio") return `La tabla tiene una fila por etapa (más la fila 0) y una columna por presupuesto b = 0..${B}. Cada casilla es lo máximo que se puede ahorrar. Sin etapas no se ahorra nada: la fila 0 es 0.`;
  if (p.fase === "llenar") {
    const k = leerCasilla(datos, p.i, p.b);
    let t = `Etapa ${p.i} (cuesta ${k.c}, ahorra ${k.d}) con presupuesto ${p.b}. No acelerar da ${k.no} (casilla de arriba). `;
    if (!k.cabe) return t + `Acelerar no cabe: cuesta ${k.c} y solo hay ${p.b}. Queda ${k.valor}.`;
    t += `Acelerar da ${k.d} + ${k.y} = ${k.si} (casilla de arriba, ${k.c} columnas a la izquierda). `;
    return t + (k.acelera ? `Gana acelerar: ${k.valor}.` : k.empate ? `Empatan; se queda no acelerar: ${k.no}.` : `Gana no acelerar: ${k.no}.`);
  }
  if (p.fase === "reconstruir") {
    const r = p.r, e = etapas[r.etapa - 1];
    return r.decision === "acelerar"
      ? `La casilla (${r.etapa}, ${r.b}) vale ${r["DP[i][b]"]} y la de arriba ${r["DP[i-1][b]"]}: son distintas, así que la etapa ${r.etapa} se aceleró (baja de ${e.t} a ${e.t - e.d}) y quedan ${r.presupuesto_restante}.`
      : `La casilla (${r.etapa}, ${r.b}) y la de arriba valen ${r["DP[i][b]"]}: son iguales, la etapa ${r.etapa} no se aceleró.`;
  }
  return "Resultado final.";
}

function resumenFinal(d) {
  const r = d.resultado;
  if (d.tipo === "aceleracion") {
    return ["duración ", N(r.duracion_original), " → ", N(r.duracion_final), ", aceleradas ", OK(lista(r.etapas_aceleradas)),
      ", costo ", N(r.costo_usado), "/", N(r.presupuesto)];
  }
  if (d.tipo === "auditoria") {
    if (!r.factible) return ["no factible: nadie cubre ", [lista(r.faltantes), "tk-error"]];
    const seg = ["auditar ", OK(lista(r.elegidas)), " (", N(r.tamano), " de ", N(d.entrada.interacciones.length), ")"];
    if (r.ponderado) seg.push("; ponderado ", OK(lista(r.ponderado.elegidas)), ", costo ", N(r.ponderado.costo_total));
    return seg;
  }
  if (d.tipo === "combinado") {
    const parte = (nombre, x, simbolo) => x.estado === "ok"
      ? [`${nombre} ${simbolo}=`, N(x.a), " acelera ", OK(lista(x.etapas_aceleradas)), ", duración ", N(x.duracion_original), " → ", N(x.duracion_final)]
      : [`${nombre}: ${x.estado}`];
    return [...parte("exacta", r.exacta, "a*"), "; ", ...parte("voraz", r.voraz, "a_v"), "; pérdida ", N(r.perdida ?? "—")];
  }
  if (d.tipo === "dag") {
    const h = r.heuristica, e = r.exacto;
    const seg = ["heurística ", OK(lista(h.aceleradas)), ", duración ", N(h.duracion_original), " → ", N(h.duracion)];
    if (e) seg.push("; exacto ", OK(lista(e.aceleradas)), ", duración ", N(e.duracion));
    return seg;
  }
  return [];
}

/** Variables del paso actual. */
function variablesPaso(datos, p) {
  const r = datos.resultado;
  if (p.fase === "inicio") return { i: 0, b: `0..${datos.entrada.B}`, "DP[0][b]": 0 };
  if (p.fase === "llenar") {
    const k = leerCasilla(datos, p.i, p.b);
    return {
      i: p.i, b: p.b, c_i: k.c, d_i: k.d, no: k.no,
      si: k.cabe ? `${k.d}+${k.y}=${k.si}` : "no cabe",
      "decisión": { texto: k.acelera ? "acelerar" : "no acelerar", clase: "activo" },
      "DP[i][b]": k.valor,
    };
  }
  if (p.fase === "reconstruir") {
    const rec = r.traza.reconstruccion.slice(0, p.k + 1);
    const elegidas = rec.filter((x) => x.decision === "acelerar").map((x) => x.etapa).reverse();
    return {
      i: p.r.etapa, b: p.r.b, "DP[i][b]": p.r["DP[i][b]"], "DP[i-1][b]": p.r["DP[i-1][b]"],
      "decisión": { texto: p.r.decision, clase: p.r.decision === "acelerar" ? "ok" : "texto" },
      "b restante": p.r.presupuesto_restante,
      "A*": { texto: lista(elegidas), clase: "ok" },
    };
  }
  return {
    "duración": `${r.duracion_original} → ${r.duracion_final}`, "reducción": r.reduccion,
    "A*": { texto: lista(r.etapas_aceleradas), clase: "ok" }, costo: `${r.costo_usado}/${r.presupuesto}`,
  };
}

/** Texto a buscar en conteo.lineas[].instruccion para la línea activa. */
function textoLineaActiva(p) {
  if (p.fase === "inicio") return "DP[0][b]";
  if (p.fase === "llenar") return "si c_i <= b";
  if (p.fase === "reconstruir") return p.r.decision === "acelerar" ? "A* <- A* U" : "si DP[i][b] != DP[i-1][b]";
  return "devolver";
}

// ===========================================================================
// Pseudocódigo y variables
// ===========================================================================

const PALABRAS = /(\b(?:sino|si|para|hasta|mientras|devolver)\b|←)|(\b\d+\b)/g;

function resaltar(instruccion) {
  const texto = instruccion.replace(/<-/g, "←");
  const frag = document.createDocumentFragment();
  let ultimo = 0;
  for (const m of texto.matchAll(PALABRAS)) {
    if (m.index > ultimo) frag.append(texto.slice(ultimo, m.index));
    frag.append(el("span", { class: m[1] ? "tk-clave" : "tk-num", text: m[0] }));
    ultimo = m.index + m[0].length;
  }
  frag.append(texto.slice(ultimo));
  return frag;
}

function bloquesPseudocodigo(d) {
  const c = d.conteo;
  if (!c) return [];
  if (d.tipo === "dag") return [["orden topológico (sección 9)", c.orden.lineas], ["ruta más larga (sección 10)", c.ruta.lineas]];
  if (d.tipo === "aceleracion") return [["Aceleración-DP (Algoritmo 4)", c.lineas]];
  if (d.tipo === "combinado") {
    const b = [["Aceleración-DP con presupuesto B", c.lineas]];
    if (c.voraz_ponderado) b.push(["voraz ponderado (auditoría)", c.voraz_ponderado.lineas]);
    return b;
  }
  const b = [["voraz de cobertura (sección 4)", c.lineas]];
  if (c.ponderado) b.push(["voraz ponderado (sección 6)", c.ponderado.lineas]);
  return b;
}

function pintarPseudocodigo(d) {
  const caja = $("#pseudocodigo");
  caja.replaceChildren();
  $("#pseudo-titulo").textContent = d.conteo ? `T = ${d.conteo.expresion}` : "";
  const bloques = bloquesPseudocodigo(d);
  if (!bloques.length) {
    caja.append(el("div", { class: "nada-codigo", text: "// sin conteo: el caso no es factible, no se corre el voraz" }));
    return;
  }
  bloques.forEach(([titulo, lineas], k) => {
    const bloque = el("div", { class: "bloque-codigo" });
    bloque.append(el("div", { class: "titulo-bloque", text: `// ${titulo}` }));
    bloque.append(el("div", { class: "fila-codigo cabecera" },
      el("span"), el("span", { class: "nlinea", text: "#" }), el("span", { class: "veces", text: "veces" }),
      el("span", { text: "fórmula" }), el("span", { text: "instrucción" })));
    for (const l of lineas) {
      const fila = el("div", { class: "fila-codigo", "data-bloque": k, "data-instr": l.instruccion },
        el("span", { class: "margen" }),
        el("span", { class: "nlinea", text: String(l.linea) }),
        el("span", { class: "veces" + (l.contado !== l.esperado ? " mal" : ""), text: String(l.contado),
          title: l.contado !== l.esperado ? `esperado ${l.esperado}` : null }),
        el("span", { class: "formula", text: l.formula, title: `esperado = ${l.esperado}` }),
        el("span", { class: "instr", title: l.instruccion }, resaltar(l.instruccion)));
      bloque.append(fila);
    }
    caja.append(bloque);
  });
}

let filaActiva = null;
/** Resalta la primera línea (del primer bloque) cuya instrucción contiene el texto. */
function activarLinea(texto) {
  if (filaActiva) {
    filaActiva.classList.remove("activa", "parpadea");
    filaActiva.querySelector(".margen").textContent = "";
    filaActiva = null;
  }
  if (!texto) return null;
  const fila = [...document.querySelectorAll('#pseudocodigo .fila-codigo[data-bloque="0"]')]
    .find((f) => f.dataset.instr.includes(texto));
  if (!fila) return null;
  fila.classList.add("activa");
  fila.querySelector(".margen").textContent = "▶";
  filaActiva = fila;
  const caja = $("#pseudocodigo");
  const arriba = fila.offsetTop - caja.offsetTop;
  if (arriba < caja.scrollTop || arriba > caja.scrollTop + caja.clientHeight - fila.offsetHeight) {
    caja.scrollTop = arriba - caja.clientHeight / 2;
  }
  return fila;
}

/** Pinta las variables; devuelve los valores que cambiaron (para parpadear). */
function pintarVariables(vars, marcarCambios = true) {
  const caja = $("#variables");
  caja.replaceChildren();
  const cambiados = [];
  const previas = estado.variablesPrevias;
  const entradas = Object.entries(vars || {});
  if (!entradas.length) caja.append(el("div", { class: "nada-codigo", text: "// sin variables" }));
  for (const [nombre, v] of entradas) {
    const texto = typeof v === "object" && v !== null ? v.texto : String(v);
    const clase = typeof v === "object" && v !== null ? v.clase : typeof v === "number" ? "" : "texto";
    const valor = el("span", { class: `valor-var ${clase}`, text: texto });
    caja.append(el("div", { class: "var" },
      el("span", { class: "nombre", text: nombre }), el("span", { class: "igual", text: "=" }), valor));
    if (marcarCambios && previas[nombre] !== undefined && previas[nombre] !== texto) cambiados.push(valor);
    previas[nombre] = texto;
  }
  estado.variablesPrevias = Object.fromEntries(entradas.map(([k, v]) => [k, typeof v === "object" && v ? v.texto : String(v)]));
  return cambiados;
}

// ===========================================================================
// Consola
// ===========================================================================

function lineaConsola(k) {
  const p = estado.pasos[k];
  const linea = el("button", { type: "button", class: "linea-consola" + (p.fase === "fin" ? " final" : ""),
    title: explicacion(estado.datos, p), "data-paso": k });
  linea.append(el("span", { class: "pk", text: `[paso ${k}] ` }));
  pintarSegmentos(linea, lineaPaso(estado.datos, p));
  linea.addEventListener("click", () => { pausar(); irA(k); });
  return linea;
}

/** Pasa a verde los tokens "ok" con la transición común (o de golpe). */
function marcarOk(linea, deGolpe) {
  const tokens = linea.querySelectorAll(".tk-ok");
  if (deGolpe) { tokens.forEach((t) => t.classList.add("marcado")); return; }
  requestAnimationFrame(() => requestAnimationFrame(() => tokens.forEach((t) => t.classList.add("marcado"))));
}

function terminarEscritura() {
  const e = estado.escribiendo;
  if (!e) return;
  clearInterval(e.reloj);
  for (const s of e.segmentos) s.nodo.textContent = s.texto;
  marcarOk(e.linea, false);
  estado.escribiendo = null;
}

/** Efecto máquina de escribir sobre una línea ya armada. */
function escribir(linea, duracion) {
  const segmentos = [];
  const recorrer = (n) => {
    for (const h of n.childNodes) {
      if (h.nodeType === Node.TEXT_NODE) { segmentos.push({ nodo: h, texto: h.textContent }); h.textContent = ""; }
      else if (!h.classList.contains("cursor")) recorrer(h);
    }
  };
  recorrer(linea);
  const total = segmentos.reduce((a, s) => a + s.texto.length, 0);
  const inicio = performance.now();
  const reloj = setInterval(() => {
    const visibles = Math.ceil((total * (performance.now() - inicio)) / duracion);
    let resto = visibles;
    for (const s of segmentos) {
      const n = Math.max(0, Math.min(s.texto.length, resto));
      s.nodo.textContent = s.texto.slice(0, n);
      resto -= s.texto.length;
    }
    if (visibles >= total) terminarEscritura();
  }, 16);
  estado.escribiendo = { linea, segmentos, reloj };
}

function actualizarConsola(k, animar) {
  terminarEscritura();
  const consola = $("#consola");
  const hasta = estado.consolaHasta;
  consola.querySelectorAll(".cursor").forEach((c) => c.remove());
  consola.querySelectorAll(".linea-consola.actual").forEach((l) => l.classList.remove("actual"));
  let nueva = null;
  if (k === hasta + 1 && hasta >= 0) {
    nueva = lineaConsola(k);
    consola.append(nueva);
  } else if (k < hasta && hasta - k <= 50) {
    while (consola.lastElementChild && Number(consola.lastElementChild.dataset.paso) > k) consola.lastElementChild.remove();
  } else if (k !== hasta) {
    const frag = document.createDocumentFragment();
    for (let j = 0; j <= k; j++) {
      const l = lineaConsola(j);
      marcarOk(l, true);
      frag.append(l);
    }
    consola.replaceChildren(frag);
  }
  estado.consolaHasta = k;
  const ultima = consola.lastElementChild;
  if (!ultima) return;
  ultima.classList.add("actual");
  ultima.append(el("span", { class: "cursor", text: "▌" }));
  if (nueva && animar && !sinMovimiento()) escribir(nueva, Math.min(220, 600 / velocidad()));
  else if (nueva) marcarOk(nueva, false);
  consola.scrollTop = consola.scrollHeight;
}

// ===========================================================================
// Escena de aceleración (cadena de etapas + cuadrícula de la tabla DP)
// ===========================================================================

function dibujarCadena(contenedor, etapas) {
  const n = etapas.length;
  const sep = 1.35;
  const maxT = Math.max(1, ...etapas.map((e) => e.t));
  const alto = S * 3.2;
  const svg = svgEl("svg", { class: "svg-cadena", role: "img", "aria-label": "Cadena de etapas; la altura es t" });
  const lim = new Limites();
  const bloques = new Array(n);
  for (let k = n - 1; k >= 0; k--) {
    bloques[k] = new Bloque(svg, k * sep, 0, n <= 40);
    for (const [x, y] of [[0, 0], [1, 0], [0, 1], [1, 1]]) {
      lim.agregar(proyectar(k * sep + x, y, 0));
      lim.agregar(proyectar(k * sep + x, y, alto));
    }
  }
  if (n <= 40) {
    etapas.forEach((e, k) => {
      const [x, y] = proyectar(k * sep, 1);
      rotulo(svg, [x + 6, y + S * 0.42], `e${k + 1}`, { ancla: "start" });
      lim.agregar([x + S, y + S * 0.7]);
    });
  }
  svg.setAttribute("viewBox", lim.viewBox(10));
  svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
  contenedor.append(el("p", { class: "rotulo-svg", text: "// etapas: altura = t; acelerada baja a t − d" }), svg);
  return { bloques, zPorUnidad: alto / maxT };
}

function dibujarTabla(contenedor, T) {
  const filas = T.length, cols = T[0].length;
  const maxV = Math.max(1, ...T.map((f) => Math.max(...f)));
  const alto = S * Math.max(2.5, (filas + cols) * 0.2);
  const conValor = filas + cols <= 30;
  const svg = svgEl("svg", { class: "svg-tabla" + (filas * cols > 600 ? " denso" : ""), role: "img",
    "aria-label": "Tabla DP; altura del bloque = valor de la casilla" });
  const lim = new Limites();
  plano(svg, filas, cols);
  const cadaCol = Math.max(1, Math.ceil(cols / 20));
  for (let b = 0; b < cols; b += cadaCol) {
    const p = proyectar(b + 0.5, -0.45);
    rotulo(svg, p, String(b), { num: true });
    lim.agregar(p);
  }
  rotulo(svg, proyectar(cols + 0.5, -0.5), "b", { ancla: "start" });
  lim.agregar(proyectar(cols + 0.4, -0.9));
  const celdas = [];
  for (let i = 0; i < filas; i++) for (let b = 0; b < cols; b++) celdas.push([i, b]);
  celdas.sort((p, q) => (p[0] - p[1]) - (q[0] - q[1]));       // de atrás hacia adelante
  const bloques = T.map((f) => new Array(f.length));
  for (const [i, b] of celdas) bloques[i][b] = new Bloque(svg, b, i, conValor);
  for (const [x, y] of [[0, 0], [cols, 0], [0, filas], [cols, filas]]) {
    lim.agregar(proyectar(x, y, 0));
    lim.agregar(proyectar(x, y, alto));
  }
  const cadaFila = Math.max(1, Math.ceil(filas / 25));
  for (let i = 0; i < filas; i += cadaFila) {
    const p = proyectar(-0.35, i + 0.5);
    rotulo(svg, p, `i=${i}`, { ancla: "end" });
    lim.agregar([p[0] - S * 1.3, p[1]]);
  }
  svg.setAttribute("viewBox", lim.viewBox(12));
  svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
  contenedor.append(el("p", { class: "rotulo-svg", text: "// DP[i][b]: fila i = etapas 1..i, columna b = presupuesto; altura = valor" }), svg);
  return { bloques, zPorUnidad: alto / maxV };
}

function escenaAceleracion(contenedor, datos) {
  const { etapas, B } = datos.entrada;
  const T = datos.resultado.traza.tabla;
  const rec = datos.resultado.traza.reconstruccion;
  const cadena = dibujarCadena(contenedor, etapas);
  const tabla = dibujarTabla(contenedor, T);
  const n = etapas.length;

  return {
    aplicar(p) {
      const decision = new Array(n + 1).fill(null);
      let hastaRec = -1;
      if (p.fase === "reconstruir") hastaRec = p.k;
      if (p.fase === "fin") hastaRec = rec.length - 1;
      for (let k = 0; k <= hastaRec; k++) decision[rec[k].etapa] = rec[k].decision;

      for (let i = 1; i <= n; i++) {
        const e = etapas[i - 1];
        const blq = cadena.bloques[i - 1];
        const acel = decision[i] === "acelerar";
        blq.altura((acel ? e.t - e.d : e.t) * cadena.zPorUnidad);
        blq.poner(acel ? e.t - e.d : e.t);
        let clase = "";
        if (acel) clase = "elegido";
        else if (decision[i] === "no acelerar") clase = "descartado";
        else if (p.fase === "llenar" && p.i === i) clase = "actual";
        blq.estado(clase);
      }

      const ruta = new Set();
      for (let k = 0; k <= hastaRec; k++) ruta.add(`${rec[k].etapa},${rec[k].b}`);
      if (p.fase === "fin" && rec.length) ruta.add(`0,${rec[rec.length - 1].presupuesto_restante}`);
      const fuentes = new Map();      // "i,b" -> "gana" | "pierde"
      let actual = null;
      if (p.fase === "llenar") {
        actual = `${p.i},${p.b}`;
        const k = leerCasilla(datos, p.i, p.b);
        fuentes.set(`${p.i - 1},${p.b}`, k.acelera ? "pierde" : "gana");
        if (k.cabe) fuentes.set(`${p.i - 1},${p.b - k.c}`, k.acelera ? "gana" : "pierde");
      } else if (p.fase === "reconstruir") {
        actual = `${p.r.etapa},${p.r.b}`;
        fuentes.set(`${p.r.etapa - 1},${p.r.b}`, "gana");
      }
      for (let i = 0; i <= n; i++) {
        for (let b = 0; b <= B; b++) {
          const blq = tabla.bloques[i][b];
          const llena = i === 0 || p.fase === "reconstruir" || p.fase === "fin"
            || (p.fase === "llenar" && (i - 1) * (B + 1) + b <= p.orden);
          const clave = `${i},${b}`;
          let clase = !llena ? "vacia" : clave === actual ? "actual" : ruta.has(clave) ? "elegido" : "";
          const f = fuentes.get(clave);
          if (f && clase !== "actual") clase += f === "gana" ? " fuente" : " descartado";
          blq.estado(clase.trim());
          blq.altura(llena ? T[i][b] * tabla.zPorUnidad : 0);
          blq.poner(T[i][b]);
        }
      }
    },
  };
}

function escenaSkyline(contenedor, datos) {
  const r = datos.resultado;
  const fila = r.traza.ultima_fila;
  const cols = fila.length;
  const maxV = Math.max(1, ...fila);
  // Bloque b en la casilla (b, b): en pantalla la fila queda horizontal.
  const ancho = cols * 2 * KX * S;
  const alto = Math.max(S * 4, ancho * 0.3);
  const tam = Math.max(S * 0.3, ancho / 70);
  const svg = svgEl("svg", { class: "svg-tabla" + (cols > 120 ? " denso" : ""), role: "img",
    "aria-label": "Última fila DP[n][b]; altura = reducción máxima con presupuesto b" });
  const lim = new Limites();
  for (let b = 0; b < cols; b++) {
    const blq = new Bloque(svg, b, b, false);
    blq.altura(fila[b] * (alto / maxV));
    blq.estado(b === cols - 1 ? "elegido" : "");
  }
  lim.agregar(proyectar(0, 0)); lim.agregar(proyectar(0, 1));
  lim.agregar(proyectar(cols, cols)); lim.agregar(proyectar(cols - 1, cols, alto));
  const cada = Math.max(1, Math.ceil(cols / 12));
  for (let b = 0; b < cols; b += cada) {
    const [x, y] = proyectar(b + 0.5, b + 0.5);
    rotulo(svg, [x, y + tam * 1.6], String(b), { num: true, tam });
  }
  const [xB, yB] = proyectar(cols - 0.5, cols - 0.5);
  rotulo(svg, [xB, yB + tam * 3], `B = ${cols - 1}`, { tam, ancla: "end" });
  lim.agregar([xB, yB + tam * 4]);
  svg.setAttribute("viewBox", lim.viewBox(tam));
  svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
  contenedor.append(el("p", { class: "rotulo-svg",
    text: `// ${r.traza.casillas_tabla} casillas: solo la última fila DP[n][b] (verde: b = B)` }), svg);
}

// ===========================================================================
// Paso actual, controles y parpadeo sincronizado
// ===========================================================================

/** El mismo parpadeo ámbar, a la vez, en todos los elementos dados. */
function parpadear(elementos) {
  const lista = elementos.filter(Boolean);
  document.querySelectorAll(".parpadea").forEach((e) => e.classList.remove("parpadea"));
  if (!lista.length || sinMovimiento()) return;
  void document.body.offsetWidth;            // reinicia la animación
  lista.forEach((e) => e.classList.add("parpadea"));
}

function mostrarPaso(animar) {
  const p = estado.pasos[estado.paso];
  if (!p || !estado.vista) return;
  estado.vista.aplicar(p);
  const fila = activarLinea(textoLineaActiva(p));
  const cambios = pintarVariables(variablesPaso(estado.datos, p));
  actualizarConsola(estado.paso, animar);
  parpadear([...document.querySelectorAll("#escena .bloque.actual"), fila, ...cambios]);
  actualizarControles();
}

function irA(k, animar = false) {
  if (!estado.pasos.length) return;
  const nuevo = limitar(k, 0, estado.pasos.length - 1);
  if (nuevo === estado.paso && estado.consolaHasta === nuevo) return;
  estado.paso = nuevo;
  mostrarPaso(animar);
}

function velocidad() { return Number($("#velocidad").value) || 4; }

function ajustarDuracion() {
  const ms = Math.round(Math.min(240, 800 / velocidad()));
  document.documentElement.style.setProperty("--dur-altura", `${ms}ms`);
}

const reproduciendo = () => estado.temporizador !== null;

function continuar() {
  if (!estado.pasos.length || reproduciendo()) return;
  if (estado.paso >= estado.pasos.length - 1) irA(0);
  const avanzar = () => {
    if (estado.paso >= estado.pasos.length - 1) { pausar(); return; }
    irA(estado.paso + 1, true);
    estado.temporizador = setTimeout(avanzar, 1000 / velocidad());
  };
  estado.temporizador = setTimeout(avanzar, 1000 / velocidad());
  actualizarControles();
}

function pausar() {
  clearTimeout(estado.temporizador);
  estado.temporizador = null;
  actualizarControles();
}

function alternar() { reproduciendo() ? pausar() : continuar(); }

function actualizarControles() {
  const hay = estado.pasos.length > 0;
  const total = estado.pasos.length;
  const rep = reproduciendo();
  $("#btn-continuar").disabled = !hay || rep;
  $("#btn-continuar").classList.toggle("activo", rep);
  $("#btn-pausa").disabled = !rep;
  $("#btn-paso").disabled = !hay || estado.paso >= total - 1;
  $("#btn-atras").disabled = !hay || estado.paso === 0;
  $("#btn-reiniciar").disabled = !hay;
  $("#btn-todo").disabled = !hay;
  $("#velocidad").disabled = !hay;
  document.body.classList.toggle("reproduciendo", rep);
  $("#contador").textContent = hay ? `paso ${estado.paso + 1}/${total}` : estado.datos ? "de una" : "paso —/—";
}

$("#btn-continuar").addEventListener("click", continuar);
$("#btn-pausa").addEventListener("click", pausar);
$("#btn-paso").addEventListener("click", () => { pausar(); irA(estado.paso + 1, true); });
$("#btn-atras").addEventListener("click", () => { pausar(); irA(estado.paso - 1); });
$("#btn-reiniciar").addEventListener("click", () => { pausar(); irA(0); });
$("#btn-todo").addEventListener("click", () => { pausar(); irA(estado.pasos.length - 1); });
$("#velocidad").addEventListener("change", ajustarDuracion);

document.addEventListener("keydown", (ev) => {
  if (ev.altKey || ev.ctrlKey || ev.metaKey) return;
  const destino = ev.target;
  const escribiendo = destino.closest && destino.closest("input, textarea, select, [contenteditable]");
  if (escribiendo) return;
  const hay = estado.pasos.length > 0;
  switch (ev.key) {
    case "F10": case "ArrowRight":
      if (!hay) return;
      ev.preventDefault(); pausar(); irA(estado.paso + 1, true); break;
    case "ArrowLeft":
      if (!hay) return;
      ev.preventDefault(); pausar(); irA(estado.paso - 1); break;
    case "F5":
      if (!hay) return;
      ev.preventDefault(); alternar(); break;
    case " ":
      if (!hay || (destino.closest && destino.closest("button, label[role=button]"))) return;
      ev.preventDefault(); alternar(); break;
    case "Home":
      if (!hay) return;
      ev.preventDefault(); pausar(); irA(0); break;
    default:
  }
});

// ===========================================================================
// Barra de estado y tema
// ===========================================================================

function pintarBarraEstado(d) {
  const c = d.conteo;
  const conteo = $("#est-conteo");
  conteo.replaceChildren();
  conteo.removeAttribute("title");
  if (!c) {
    conteo.textContent = "T no aplica";
  } else {
    conteo.title = `T = ${c.expresion}`;
    conteo.append(`T contado ${c.contado} ${c.contado === c.formula ? "=" : "≠"} fórmula ${c.formula} `,
      el("span", { class: c.coincide ? "si" : "no", text: c.coincide ? "✓" : "✗" }));
  }
  const fuerza = $("#est-fuerza");
  fuerza.replaceChildren("fuerza bruta ");
  const v = d.verificacion;
  if (!v) fuerza.append(el("span", { class: "apagado", text: "no aplica" }));
  else {
    const ok = d.tipo === "aceleracion" ? v.coincide : d.veredicto.ok;
    fuerza.append(el("span", { class: ok ? "si" : ok === false ? "no" : "apagado", text: ok ? "✓" : ok === false ? "✗" : "—" }));
  }
  $("#est-tiempo").textContent = `${d.tiempo_ms.toFixed(3)} ms`;
  $("#est-tiempo").title = `algoritmo (promedio de 5 corridas); respuesta completa ${d.tiempo_total_ms.toFixed(1)} ms`;
}

function aplicarTema(tema) {
  document.documentElement.dataset.tema = tema;
  const boton = $("#btn-tema");
  boton.textContent = tema === "claro" ? "☾" : "☀";
  boton.title = tema === "claro" ? "Tema oscuro" : "Tema claro (proyector)";
  try { localStorage.setItem("tema", tema); } catch { /* sin almacenamiento */ }
}
$("#btn-tema").addEventListener("click", () => aplicarTema(document.documentElement.dataset.tema === "claro" ? "oscuro" : "claro"));

// ===========================================================================
// Inicio
// ===========================================================================

function abrirDesdeEnlace() {
  const h = decodeURIComponent(location.hash.slice(1));
  const i = h.indexOf("/");
  if (i <= 0) return;
  const origen = h.slice(0, i), archivo = h.slice(i + 1);
  const a = estado.actual;
  if (!a || a.origen !== origen || a.archivo !== archivo) abrirCaso(origen, archivo);
}

$("#est-servidor").textContent = `python · ${location.host || "sin servidor"}`;
aplicarTema(document.documentElement.dataset.tema === "claro" ? "claro" : "oscuro");
ponerProblemas([]);
ajustarDuracion();
actualizarControles();
window.addEventListener("hashchange", abrirDesdeEnlace);
cargarHistorial().then(abrirDesdeEnlace);
