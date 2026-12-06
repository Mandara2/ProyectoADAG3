/* Proyecto Ruta — «Ingresar a mano».
   Un formulario por pestaña con tablas editables (agregar y quitar filas).
   Valida en vivo, con el mensaje al lado del campo; al enviar arma el JSON en
   formato propio (el mismo de «Formatos aceptados»), lo manda por POST
   /api/casos y lo abre en su pestaña. El servidor vuelve a validar todo con
   lectura.py: esta validación solo ayuda a escribirlo bien.
   Se carga antes de app.js y solo define funciones. */
"use strict";

/** Qué pide cada pestaña. Los nombres de campo son los del formato propio (lectura.py). */
const FORMULARIOS = {
  acelerar: { B: true, etapas: { conId: false }, tipo: null },
  auditar: { categorias: true, interacciones: { costo: false }, tipo: "auditoria" },
  ponderada: { categorias: true, interacciones: { costo: true }, tipo: "auditoria" },
  conjunto: { B: true, etapas: { conId: false }, categorias: true, interacciones: { costo: true }, tipo: "combinado" },
  paralelo: { B: true, etapas: { conId: true }, flechas: true, tipo: "dag", control: true },
};

const mano = { pestana: null, modelos: {}, nodos: null, verJson: false, controles: null };

function modeloVacio(pestana) {
  const f = FORMULARIOS[pestana];
  const m = { nombre: "mano_" + pestana };
  if (f.B) m.B = "";
  if (f.etapas) m.etapas = [{ id: "", t: "", c: "", d: "" }];
  if (f.categorias) m.categorias = "";
  if (f.interacciones) m.interacciones = [{ id: "", cubre: [], costo: "" }];
  if (f.flechas) m.flechas = [];
  return m;
}

const modeloDe = (pestana) => (mano.modelos[pestana] = mano.modelos[pestana] || modeloVacio(pestana));

/** Las categorías escritas: separadas por comas, sin espacios sobrantes. */
const listaCategorias = (m) => String(m.categorias || "").split(",").map((x) => x.trim()).filter(Boolean);
const idsEtapas = (m) => (m.etapas || []).map((e) => String(e.id).trim()).filter(Boolean);

// ---------------------------------------------------------------------------
// Validación
// ---------------------------------------------------------------------------

/** Mensaje si el texto no es un entero ≥ 0; null si está bien. */
function errorEntero(texto) {
  const t = String(texto).trim();
  if (t === "") return "Falta este dato.";
  if (/^-\s*\d+$/.test(t)) return "No puede ser negativo.";
  if (!/^\d+$/.test(t)) return "Debe ser un número entero (0, 1, 2, …).";
  return null;
}

/** Devuelve {campos: Map(clave → mensaje), generales: [mensaje]}. */
function validarMano(pestana, m) {
  const f = FORMULARIOS[pestana];
  const campos = new Map();
  const generales = [];
  const poner = (clave, msg) => { if (msg && !campos.has(clave)) campos.set(clave, msg); };

  if (!String(m.nombre).trim()) poner("nombre", "Falta el nombre del caso.");
  if (f.B) poner("B", errorEntero(m.B));

  if (f.etapas) {
    if (!m.etapas.length) generales.push("Agrega al menos una etapa.");
    const vistos = new Map();
    m.etapas.forEach((e, k) => {
      if (f.etapas.conId) {
        const id = String(e.id).trim();
        if (!id) poner(`etapas.${k}.id`, "Falta el nombre.");
        else if (vistos.has(id)) poner(`etapas.${k}.id`, `Nombre repetido (igual a la fila ${vistos.get(id) + 1}).`);
        else vistos.set(id, k);
      }
      for (const campo of ["t", "c", "d"]) poner(`etapas.${k}.${campo}`, errorEntero(e[campo]));
      if (!errorEntero(e.t) && !errorEntero(e.d) && Number(e.d) > Number(e.t)) {
        poner(`etapas.${k}.d`, `d (${Number(e.d)}) no puede ser mayor que t (${Number(e.t)}).`);
      }
    });
  }

  if (f.categorias) {
    const cats = listaCategorias(m);
    const repetidas = cats.filter((c, i) => cats.indexOf(c) !== i);
    if (!cats.length) poner("categorias", "Escribe al menos una categoría (separadas por comas).");
    else if (repetidas.length) poner("categorias", `Categoría repetida: ${[...new Set(repetidas)].join(", ")}.`);
    const vistos = new Map();
    m.interacciones.forEach((it, k) => {
      const id = String(it.id).trim();
      if (!id) poner(`interacciones.${k}.id`, "Falta el nombre.");
      else if (vistos.has(id)) poner(`interacciones.${k}.id`, `Nombre repetido (igual a la fila ${vistos.get(id) + 1}).`);
      else vistos.set(id, k);
      const cubre = it.cubre.filter((c) => cats.includes(c));
      if (!cubre.length) poner(`interacciones.${k}.cubre`, "Marca al menos una categoría.");
      if (f.interacciones.costo) poner(`interacciones.${k}.costo`, errorEntero(it.costo));
    });
    if (!m.interacciones.length) generales.push("Agrega al menos una interacción.");
    const sinCubrir = cats.filter((c) => !m.interacciones.some((it) => it.cubre.includes(c)));
    if (cats.length && !repetidas.length && sinCubrir.length) {
      poner("categorias", `Ninguna interacción cubre: ${sinCubrir.join(", ")}. Marca quién la cubre o quítala de la lista.`);
    }
  }

  if (f.flechas) {
    const existentes = new Set(idsEtapas(m));
    const vistas = new Map();
    m.flechas.forEach((a, k) => {
      for (const lado of ["u", "v"]) {
        const x = String(a[lado]).trim();
        if (!x) poner(`flechas.${k}.${lado}`, "Elige la etapa.");
        else if (!existentes.has(x)) poner(`flechas.${k}.${lado}`, `La etapa «${x}» no existe.`);
      }
      if (a.u && a.u === a.v) poner(`flechas.${k}.v`, "Una etapa no puede esperarse a sí misma.");
      const par = `${a.u}→${a.v}`;
      if (a.u && a.v && vistas.has(par)) poner(`flechas.${k}.v`, `Flecha repetida (igual a la fila ${vistas.get(par) + 1}).`);
      else vistas.set(par, k);
    });
  }
  return { campos, generales };
}

/** El caso en formato propio, con los números como números (los que no lo son quedan como texto). */
function jsonMano(pestana, m) {
  const f = FORMULARIOS[pestana];
  const n = (x) => (/^\d+$/.test(String(x).trim()) ? Number(String(x).trim()) : String(x).trim());
  const caso = { id: String(m.nombre).trim() };
  if (f.tipo) caso.tipo = f.tipo;
  if (f.B) caso.B = n(m.B);
  if (f.etapas) {
    caso.etapas = m.etapas.map((e) => (f.etapas.conId ? { id: String(e.id).trim(), t: n(e.t), c: n(e.c), d: n(e.d) } : { t: n(e.t), c: n(e.c), d: n(e.d) }));
  }
  if (f.categorias) {
    const cats = listaCategorias(m);
    caso.categorias = cats;
    caso.interacciones = m.interacciones.map((it) => {
      const x = { id: String(it.id).trim(), cubre: cats.filter((c) => it.cubre.includes(c)) };
      if (f.interacciones.costo) x.costo = n(it.costo);
      return x;
    });
  }
  if (f.flechas) caso.aristas = m.flechas.map((a) => [String(a.u).trim(), String(a.v).trim()]);
  return caso;
}

// ---------------------------------------------------------------------------
// Dibujo
// ---------------------------------------------------------------------------

function construirMano() {
  const dialogo = el("dialog", { class: "formatos mano", id: "mano", "aria-labelledby": "titulo-mano" });
  const titulo = el("h2", { id: "titulo-mano" }, "Ingresar a mano");
  const selector = el("select", { "aria-label": "Tipo de caso" });
  selector.addEventListener("change", () => { mano.pestana = selector.value; dibujarMano(); });
  const cuerpo = el("div", { class: "formatos-cuerpo mano-cuerpo" });
  dialogo.append(
    el("div", { class: "formatos-cabeza" }, titulo,
      el("label", { class: "ayuda" }, "Tipo: ", selector),
      el("button", { class: "cerrar", type: "button", "aria-label": "Cerrar", onclick: () => dialogo.close() }, "✕")),
    cuerpo);
  dialogo.addEventListener("click", (e) => { if (e.target === dialogo) dialogo.close(); });
  mano.nodos = { dialogo, titulo, selector, cuerpo };
  return dialogo;
}

function abrirMano(pestana) {
  const { dialogo, selector } = mano.nodos;
  mano.pestana = FORMULARIOS[pestana] ? pestana : "acelerar";
  selector.replaceChildren(...Object.keys(FORMULARIOS).map((id) => el("option", { value: id }, pestanaPorId(id).nombre)));
  selector.value = mano.pestana;
  dibujarMano();
  if (typeof dialogo.showModal === "function") dialogo.showModal(); else dialogo.setAttribute("open", "");
}

/** Un campo de texto con su mensaje de error al lado. */
function campoMano(clave, valor, { etiqueta, ancho = "6em", tipo = "texto", alCambiar } = {}) {
  const entrada = el("input", { type: "text", inputmode: tipo === "entero" ? "numeric" : null, value: valor == null ? "" : String(valor),
    "data-clave": clave, "aria-label": etiqueta || clave, style: `width:${ancho}`, autocomplete: "off", spellcheck: "false" });
  entrada.addEventListener("input", () => { ponerValor(clave, entrada.value); revisarMano(); });
  if (alCambiar) entrada.addEventListener("change", alCambiar);
  return el("span", { class: "campo" }, entrada, el("span", { class: "error-campo", "data-error-de": clave, role: "alert" }));
}

function ponerValor(clave, valor) {
  const m = modeloDe(mano.pestana);
  const partes = clave.split(".");
  let o = m;
  for (const p of partes.slice(0, -1)) o = o[p];
  o[partes[partes.length - 1]] = valor;
}

function botonQuitar(lista, k, que) {
  return el("button", { class: "cerrar quitar-fila", type: "button", "aria-label": `Quitar ${que} ${k + 1}`, title: `Quitar ${que}`,
    onclick: () => { lista.splice(k, 1); dibujarMano(); } }, "✕");
}

function tablaMano(columnas, filas) {
  return el("div", { class: "desplazable" }, el("table", { class: "tabla-mano" },
    el("thead", {}, el("tr", {}, columnas.map((c) => el("th", { scope: "col" }, c)))),
    el("tbody", {}, filas.map((celdas) => el("tr", {}, celdas.map((c) => el("td", {}, c)))))));
}

function dibujarMano() {
  const pestana = mano.pestana;
  const f = FORMULARIOS[pestana];
  const m = modeloDe(pestana);
  const { cuerpo, titulo } = mano.nodos;
  titulo.textContent = `Ingresar a mano · ${pestanaPorId(pestana).nombre}`;
  const desplazamiento = cuerpo.scrollTop;
  const partes = [];

  partes.push(el("p", { class: "ayuda" }, pestanaPorId(pestana).corta,
    " Escribe los datos en las tablas; los errores aparecen al lado de cada campo. Al enviar, el servidor lo valida otra vez y lo abre en su pestaña."));
  partes.push(el("div", { class: "fila-campos" },
    el("label", {}, "Nombre del caso ", campoMano("nombre", m.nombre, { etiqueta: "Nombre del caso", ancho: "16em" })),
    f.B ? el("label", {}, "Presupuesto B ", campoMano("B", m.B, { etiqueta: "Presupuesto B", tipo: "entero" })) : null));

  if (f.control) partes.push(controlGuia(m));

  if (f.etapas) {
    const columnas = ["#", ...(f.etapas.conId ? ["id"] : []), "t (dura)", "c (costo)", "d (ahorra)", ""];
    const filas = m.etapas.map((e, k) => [
      el("span", { class: "mono" }, String(k + 1)),
      ...(f.etapas.conId ? [campoMano(`etapas.${k}.id`, e.id, { etiqueta: `Nombre de la etapa ${k + 1}`, alCambiar: dibujarMano })] : []),
      ...["t", "c", "d"].map((c) => campoMano(`etapas.${k}.${c}`, e[c], { etiqueta: `${c} de la etapa ${k + 1}`, tipo: "entero", ancho: "4.5em" })),
      botonQuitar(m.etapas, k, "etapa"),
    ]);
    partes.push(el("section", { class: "bloque-mano" },
      el("h3", {}, f.etapas.conId ? "Etapas" : "Etapas (en fila: la 1 va primero)"),
      tablaMano(columnas, filas),
      el("button", { class: "boton pequeno secundario", type: "button",
        onclick: () => { m.etapas.push({ id: "", t: "", c: "", d: "" }); dibujarMano(); } }, "+ Agregar etapa")));
  }

  if (f.categorias) {
    const cats = listaCategorias(m);
    partes.push(el("section", { class: "bloque-mano" },
      el("h3", {}, "Categorías de riesgo"),
      el("label", {}, "Separadas por comas ", campoMano("categorias", m.categorias, { etiqueta: "Categorías", ancho: "22em", alCambiar: dibujarMano }))));
    const columnas = ["#", "id", ...(cats.length ? cats : ["cubre"]), ...(f.interacciones.costo ? ["costo"] : []), ""];
    const filas = m.interacciones.map((it, k) => [
      el("span", { class: "mono" }, String(k + 1)),
      campoMano(`interacciones.${k}.id`, it.id, { etiqueta: `Nombre de la interacción ${k + 1}` }),
      ...(cats.length ? cats.map((c, j) => {
        const casilla = el("input", { type: "checkbox", "aria-label": `${it.id || "interacción " + (k + 1)} cubre ${c}` });
        casilla.checked = it.cubre.includes(c);
        casilla.addEventListener("change", () => {
          it.cubre = casilla.checked ? [...it.cubre, c] : it.cubre.filter((x) => x !== c);
          revisarMano();
        });
        return j === cats.length - 1
          ? el("span", { class: "campo" }, casilla, el("span", { class: "error-campo", "data-error-de": `interacciones.${k}.cubre`, role: "alert" }))
          : casilla;
      }) : [el("span", { class: "campo" }, el("span", { class: "na" }, "escribe las categorías"),
        el("span", { class: "error-campo", "data-error-de": `interacciones.${k}.cubre`, role: "alert" }))]),
      ...(f.interacciones.costo ? [campoMano(`interacciones.${k}.costo`, it.costo, { etiqueta: `Costo de la interacción ${k + 1}`, tipo: "entero", ancho: "4.5em" })] : []),
      botonQuitar(m.interacciones, k, "interacción"),
    ]);
    partes.push(el("section", { class: "bloque-mano" },
      el("h3", {}, "Interacciones (marca qué categorías cubre cada una)"),
      tablaMano(columnas, filas),
      el("button", { class: "boton pequeno secundario", type: "button",
        onclick: () => { m.interacciones.push({ id: "", cubre: [], costo: "" }); dibujarMano(); } }, "+ Agregar interacción")));
  }

  if (f.flechas) {
    const ids = idsEtapas(m);
    const lista = (k, lado, valor) => {
      const opciones = [el("option", { value: "" }, "—"), ...ids.map((id) => el("option", { value: id }, id))];
      if (valor && !ids.includes(valor)) opciones.push(el("option", { value: valor }, `${valor} (no existe)`));
      const s = el("select", { "data-clave": `flechas.${k}.${lado}`, "aria-label": `${lado === "u" ? "Origen" : "Destino"} de la flecha ${k + 1}` }, opciones);
      s.value = valor || "";
      s.addEventListener("change", () => { m.flechas[k][lado] = s.value; revisarMano(); });
      return el("span", { class: "campo" }, s, el("span", { class: "error-campo", "data-error-de": `flechas.${k}.${lado}`, role: "alert" }));
    };
    const filas = m.flechas.map((a, k) => [el("span", { class: "mono" }, String(k + 1)), lista(k, "u", a.u), "→", lista(k, "v", a.v), botonQuitar(m.flechas, k, "flecha")]);
    partes.push(el("section", { class: "bloque-mano" },
      el("h3", {}, "Flechas (origen → destino: el destino empieza cuando termina el origen)"),
      m.flechas.length ? tablaMano(["#", "origen", "", "destino", ""], filas) : el("p", { class: "na" }, "Sin flechas: todas las etapas van a la vez."),
      el("button", { class: "boton pequeno secundario", type: "button",
        onclick: () => { m.flechas.push({ u: "", v: "" }); dibujarMano(); } }, "+ Agregar flecha")));
  }

  const resumen = el("div", { class: "resumen-errores", "aria-live": "polite" });
  const enviarBoton = el("button", { class: "boton", type: "button", onclick: enviarMano }, "Enviar y abrir");
  const json = el("pre", { class: "json json-mano", hidden: !mano.verJson });
  const copiar = el("button", { class: "boton pequeno secundario", type: "button", hidden: !mano.verJson, onclick: async () => {
    try { await navigator.clipboard.writeText(json.textContent); copiar.textContent = "Copiado ✓"; }
    catch { copiar.textContent = "No se pudo copiar"; }
    setTimeout(() => { copiar.textContent = "Copiar JSON"; }, 1800);
  } }, "Copiar JSON");
  const verJson = el("button", { class: "boton secundario", type: "button", "aria-expanded": String(mano.verJson), onclick: () => {
    mano.verJson = !mano.verJson;
    json.hidden = copiar.hidden = !mano.verJson;
    verJson.setAttribute("aria-expanded", String(mano.verJson));
    verJson.textContent = mano.verJson ? "Ocultar JSON" : "Ver JSON";
  } }, mano.verJson ? "Ocultar JSON" : "Ver JSON");
  const respuesta = el("div", { class: "respuesta-mano" });
  partes.push(resumen,
    el("div", { class: "acciones-mano" }, enviarBoton, verJson, copiar,
      el("span", { class: "separador" }),
      el("button", { class: "boton pequeno secundario", type: "button", onclick: () => {
        mano.modelos[pestana] = modeloVacio(pestana); dibujarMano();
      } }, "Vaciar")),
    json, respuesta);
  mano.nodos.resumen = resumen;
  mano.nodos.enviar = enviarBoton;
  mano.nodos.json = json;
  mano.nodos.respuesta = respuesta;
  cuerpo.replaceChildren(...partes);
  cuerpo.scrollTop = desplazamiento;
  revisarMano();
}

/** Recalcula errores y JSON sin redibujar (para no perder el foco mientras se escribe). */
function revisarMano() {
  const pestana = mano.pestana;
  const m = modeloDe(pestana);
  const { campos, generales } = validarMano(pestana, m);
  const { cuerpo, resumen, enviar, json } = mano.nodos;
  for (const span of cuerpo.querySelectorAll("[data-error-de]")) {
    const msg = campos.get(span.dataset.errorDe) || "";
    span.textContent = msg;
    const control = span.parentElement.querySelector("[data-clave], input[type=checkbox]");
    if (control) control.setAttribute("aria-invalid", msg ? "true" : "false");
  }
  // Un error cuyo campo no está a la vista (no debería pasar) va al resumen.
  const visibles = new Set([...cuerpo.querySelectorAll("[data-error-de]")].map((s) => s.dataset.errorDe));
  const sueltos = [...campos].filter(([k]) => !visibles.has(k)).map(([k, v]) => `${k}: ${v}`);
  const total = campos.size + generales.length;
  resumen.replaceChildren(total
    ? el("p", { class: "aviso aviso-ambar" }, `Falta corregir ${plural(total, "cosa", "cosas")} antes de enviar.`, ...[...generales, ...sueltos].map((g) => el("span", { class: "bloque" }, " " + g)))
    : el("p", { class: "aviso aviso-info" }, "Todo listo: se puede enviar."));
  enviar.disabled = total > 0;
  json.textContent = jsonCompacto(jsonMano(pestana, m));
}

async function enviarMano() {
  const pestana = mano.pestana;
  const m = modeloDe(pestana);
  const { campos, generales } = validarMano(pestana, m);
  if (campos.size || generales.length) { revisarMano(); return; }
  const caso = jsonMano(pestana, m);
  const nombre = (caso.id || "mano") + ".json";
  const { respuesta, enviar } = mano.nodos;
  enviar.disabled = true;
  respuesta.replaceChildren(el("p", { class: "cargando" }, "Enviando…"));
  const { codigo, cuerpo } = await pedir("/api/casos", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ nombre, contenido: caso }),
  });
  enviar.disabled = false;
  if (codigo !== 201) {
    const msg = (cuerpo && cuerpo.error) || `error ${codigo}`;
    respuesta.replaceChildren(alertaError(nombre, cuerpo && cuerpo.formato, msg, comoArreglar(msg, cuerpo || {})));
    return;
  }
  respuesta.replaceChildren();
  mano.nodos.dialogo.close();
  limpiarAvisos();
  await cargarCasos();
  mostrarSubida(nombre, codigo, cuerpo);
}

// ---------------------------------------------------------------------------
// Control de la guía (pestaña En paralelo)
// ---------------------------------------------------------------------------

function controlGuia(m) {
  const lista = el("select", { "aria-label": "Caso de control de la guía" }, el("option", { value: "" }, "Cargando controles…"));
  const llenar = (controles) => {
    lista.replaceChildren(...controles.map((c, k) => el("option", { value: String(k) }, `${c.nombre} · B = ${c.B}`)));
    if (!controles.length) lista.replaceChildren(el("option", { value: "" }, "no hay controles"));
  };
  const cargar = () => {
    const c = (mano.controles || [])[Number(lista.value)];
    if (!c) return;
    const ids = [];
    for (const [u, v] of c.aristas) for (const x of [u, v]) if (!ids.includes(x)) ids.push(x);
    const previas = new Map(m.etapas.map((e) => [String(e.id).trim(), e]));
    m.nombre = c.clave;
    m.B = String(c.B);
    m.etapas = ids.map((id) => previas.get(id) || { id, t: "", c: "", d: "" });
    m.flechas = c.aristas.map(([u, v]) => ({ u, v }));
    dibujarMano();
    mano.nodos.cuerpo.querySelector(".nota-control").textContent =
      `Se cargaron B = ${c.B} y las flechas ${c.aristas.map(([u, v]) => `${u}→${v}`).join(", ")} (src/controles.py). ` +
      "La guía no trae t, c y d de cada etapa: complétalos en la tabla.";
  };
  if (mano.controles) llenar(mano.controles);
  else {
    pedir("/api/controles").then(({ codigo, cuerpo }) => {
      mano.controles = codigo === 200 && Array.isArray(cuerpo.controles) ? cuerpo.controles : [];
      llenar(mano.controles);
    });
  }
  return el("section", { class: "bloque-mano control-guia" },
    el("div", { class: "fila-campos" },
      el("button", { class: "boton pequeno", type: "button", onclick: cargar }, "Cargar control de la guía"), lista),
    el("p", { class: "ayuda nota-control" }));
}
