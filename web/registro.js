/* Proyecto Ruta — paneles «Log» e «Historial».
   El log es el mismo archivo que escribe src/bitacora.py (resultados/logs/):
   se pide por /api/log y se muestra tal cual, con las secciones [1]–[6]
   plegables. El historial es resultados/historial.csv (/api/historial); desde
   ahí se arma una entrega (.zip) como la de main.py --entrega (/api/entrega).
   Nada de lo que se muestra está escrito aquí: columnas, tipos y textos salen
   de las respuestas del servidor. Se carga antes de app.js y solo define funciones. */
"use strict";

const cacheLogs = new Map();      // nombre del .log -> respuesta de /api/log

function descargarArchivo(nombre) {
  const a = el("a", { href: "/api/descargar?nombre=" + encodeURIComponent(nombre), download: nombre, hidden: true });
  document.body.append(a);
  a.click();
  a.remove();
}

function botonCopiar(texto, rotulo = "Copiar") {
  const boton = el("button", { class: "boton pequeno secundario", type: "button", onclick: async () => {
    try { await navigator.clipboard.writeText(texto); boton.textContent = "Copiado ✓"; }
    catch { boton.textContent = "No se pudo copiar"; }
    setTimeout(() => { boton.textContent = rotulo; }, 1800);
  } }, rotulo);
  return boton;
}

/** Parte el .log en cabecera y secciones «[k] TÍTULO»; cada sección va plegable y abierta. */
function logPlegable(texto) {
  const lineas = String(texto).replace(/\n$/, "").split("\n");
  const partes = [];
  let actual = { titulo: null, lineas: [] };
  for (const linea of lineas) {
    if (/^\[\d+\] /.test(linea)) {
      partes.push(actual);
      actual = { titulo: linea, lineas: [] };
    } else {
      actual.lineas.push(linea);
    }
  }
  partes.push(actual);
  return el("div", { class: "log" }, partes.map((p) => p.titulo == null
    ? el("pre", { class: "log-texto" }, p.lineas.join("\n"))
    : el("details", { class: "log-seccion", open: true },
      el("summary", { class: "mono" }, p.titulo),
      el("pre", { class: "log-texto" }, p.lineas.join("\n")))));
}

function panelLog(id, v, cuerpo) {
  const nombre = (v && v.crudo && v.crudo.log_nombre) || estado.logError[id];
  if (!nombre) {
    const motivo = v && v.crudo && v.crudo.log_error ? `No se pudo escribir el log: ${v.crudo.log_error}` : "Abre un caso para ver su log.";
    cuerpo.append(el("p", { class: "na" }, motivo));
    return;
  }
  cuerpo.append(el("p", { class: "ayuda" }, "El mismo archivo que queda en resultados/logs/ (formato de entrega, 80 columnas). ",
    "Se escribió al abrir el caso, con la misma respuesta que dibuja esta página."));
  const caja = el("div", {}, el("p", { class: "cargando" }, "Leyendo el log…"));
  cuerpo.append(caja);
  const dibujar = (r) => {
    if (!r.ok) { caja.replaceChildren(alertaError(nombre, null, r.error, "Vuelve a abrir el caso para que se escriba de nuevo.")); return; }
    const l = r.log;
    caja.replaceChildren(
      el("div", { class: "acciones-log" },
        el("span", { class: "mono ayuda" }, l.nombre),
        botonCopiar(l.texto),
        el("button", { class: "boton pequeno secundario", type: "button", onclick: () => descargarArchivo(l.nombre) }, "Descargar .log"),
        l.json_nombre ? el("button", { class: "boton pequeno secundario", type: "button", onclick: () => descargarArchivo(l.json_nombre) }, "Descargar .json") : null,
        el("button", { class: "boton pequeno secundario", type: "button", onclick: () => {
          for (const d of caja.querySelectorAll("details.log-seccion")) d.open = !d.open;
        } }, "Plegar / desplegar")),
      logPlegable(l.texto));
  };
  if (cacheLogs.has(nombre)) { dibujar(cacheLogs.get(nombre)); return; }
  pedir("/api/log?nombre=" + encodeURIComponent(nombre)).then(({ codigo, cuerpo: c }) => {
    const r = codigo === 200 ? { ok: true, log: c } : { ok: false, error: (c && c.error) || `error ${codigo}` };
    if (r.ok) cacheLogs.set(nombre, r);
    dibujar(r);
  });
}

// ---------------------------------------------------------------------------
// Historial y entrega
// ---------------------------------------------------------------------------

/** ✓ si nada dice «no» ni es un error; ✗ si algo falló; — si no se pudo comprobar. */
function marcaHistorial(f) {
  const valores = [f.coincide_formula, f.coincide_control];
  if (f.tipo === "inválido" || /^ERROR/.test(f.resultado || "") || valores.includes("no")) return false;
  if (valores.includes("sí")) return true;
  return null;
}

function panelHistorial(id, v, cuerpo) {
  const caja = el("div", {}, el("p", { class: "cargando" }, "Leyendo resultados/historial.csv…"));
  cuerpo.append(el("p", { class: "ayuda" }, "Cada corrida (terminal o página) deja una fila en resultados/historial.csv. ",
    "Marca filas y pulsa «Descargar entrega (.zip)»: se arma lo mismo que python src/main.py … --entrega, con sus .log, .json, un resumen y el historial."), caja);
  pedir("/api/historial").then(({ codigo, cuerpo: h }) => {
    if (codigo !== 200) { caja.replaceChildren(alertaServidor("historial.csv", codigo, h)); return; }
    dibujarHistorial(caja, h);
  });
}

function dibujarHistorial(caja, h) {
  const filas = Array.isArray(h.filas) ? h.filas : [];
  const st = estado.historial;
  const tipos = [...new Set(filas.map((f) => f.tipo).filter(Boolean))].sort();
  const filtro = el("select", { "aria-label": "Filtrar por tipo" },
    el("option", { value: "" }, `Todos los tipos (${filas.length})`),
    tipos.map((t) => el("option", { value: t }, `${t} (${filas.filter((f) => f.tipo === t).length})`)));
  filtro.value = tipos.includes(st.filtro) ? st.filtro : "";
  const zona = el("div");
  const resultado = el("div", { class: "resultado-entrega", "aria-live": "polite" });
  const boton = el("button", { class: "boton pequeno", type: "button" }, "Descargar entrega (.zip)");
  const contador = el("span", { class: "ayuda" });
  const actualizarContador = () => {
    contador.textContent = `${st.elegidos.size} elegid${st.elegidos.size === 1 ? "a" : "as"}`;
    boton.disabled = st.elegidos.size === 0;
  };

  const dibujarTabla = () => {
    st.filtro = filtro.value;
    const visibles = filas.filter((f) => !st.filtro || f.tipo === st.filtro);
    const todas = el("input", { type: "checkbox", "aria-label": "Elegir todas las visibles con log" });
    const conLog = visibles.filter((f) => f.log_nombre);
    todas.checked = conLog.length > 0 && conLog.every((f) => st.elegidos.has(f.indice));
    todas.addEventListener("change", () => {
      for (const f of conLog) { if (todas.checked) st.elegidos.add(f.indice); else st.elegidos.delete(f.indice); }
      dibujarTabla();
    });
    const filasTabla = visibles.map((f) => {
      const casilla = el("input", { type: "checkbox", disabled: !f.log_nombre, "aria-label": "Elegir " + (f.id || f.archivo),
        title: f.log_nombre ? f.log_nombre : "sin .log (caso inválido o log borrado)" });
      casilla.checked = st.elegidos.has(f.indice);
      casilla.addEventListener("change", () => {
        if (casilla.checked) st.elegidos.add(f.indice); else st.elegidos.delete(f.indice);
        todas.checked = conLog.length > 0 && conLog.every((x) => st.elegidos.has(x.indice));
        actualizarContador();
      });
      const ok = marcaHistorial(f);
      const res = String(f.resultado || "");
      return [casilla, el("span", { class: "mono" }, f.fecha || ""), el("span", { title: f.archivo || "" }, f.id || f.archivo || "—"), f.tipo || "—",
        el("span", { class: "resultado-corto", title: res }, res.length > 90 ? res.slice(0, 89) + "…" : res),
        f.tiempo_ms ? f.tiempo_ms + " ms" : "—",
        { v: marca(ok), clase: "centro", title: `fórmula: ${f.coincide_formula || "—"} · control: ${f.coincide_control || "—"}` }];
    });
    zona.replaceChildren(visibles.length
      ? tabla([{ t: todas }, { t: "Fecha" }, { t: "Caso" }, { t: "Tipo" }, { t: "Resultado" }, { t: "Tiempo", num: true }, { t: "✓", clase: "centro" }],
        filasTabla, { claseTabla: "historial" })
      : el("p", { class: "na" }, filas.length ? "Ninguna fila de ese tipo." : "Todavía no hay corridas en el historial."));
    actualizarContador();
  };
  filtro.addEventListener("change", dibujarTabla);

  boton.addEventListener("click", async () => {
    boton.disabled = true;
    resultado.replaceChildren(el("p", { class: "cargando" }, "Armando la entrega…"));
    const { codigo, cuerpo: r } = await pedir("/api/entrega", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ indices: [...st.elegidos].sort((a, b) => a - b) }),
    });
    boton.disabled = false;
    if (codigo !== 200) { resultado.replaceChildren(alertaServidor("entrega", codigo, r)); return; }
    resultado.replaceChildren(el("section", { class: "tarjeta tarjeta-ok compacta" },
      el("h3", {}, `${r.zip} · ${num(r.tamano)} bytes · ${plural(r.casos, "caso", "casos")}`),
      el("p", { class: "ayuda" }, "Carpeta resultados/", el("span", { class: "mono" }, r.carpeta), "/ y su .zip. Dentro:"),
      el("ul", { class: "lista-simple mono" }, (r.archivos || []).map((a) => el("li", {}, a))),
      (r.faltan || []).length ? el("p", { class: "aviso aviso-ambar" }, `Sin .log (no entran): ${r.faltan.map((x) => x.id || "fila " + x.indice).join(", ")}`) : null,
      el("button", { class: "boton pequeno secundario", type: "button", onclick: () => descargarArchivo(r.zip) }, "Descargar otra vez")));
    descargarArchivo(r.zip);
  });

  caja.replaceChildren(
    el("div", { class: "acciones-log" }, filtro, contador, boton,
      el("button", { class: "boton pequeno secundario", type: "button", onclick: () => { st.elegidos.clear(); dibujarTabla(); } }, "Quitar marcas")),
    resultado, zona);
  dibujarTabla();
}
