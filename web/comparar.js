/* Proyecto Ruta — panel «Comparar».
   Pide /api/comparar (src/comparar.py) para el caso abierto y dibuja lo que
   llega: una tabla con cada algoritmo (el del proyecto y la fuerza bruta o la
   voraz), dos barras (tiempo y memoria) y una frase de conclusión. No calcula
   nada: los números son del servidor, medidos igual que en el log (mediana de
   7 corridas y pico de tracemalloc). Este archivo se carga antes de app.js y
   solo define funciones. */
"use strict";

const cacheComparar = new Map();

/** Panel «Comparar» de la pestaña id. v = estado.vista[id]. */
function panelComparar(id, v, cuerpo) {
  if (!v || !v.valor) { cuerpo.append(el("p", { class: "na" }, "Abre un caso para compararlo.")); return; }
  const [origen, archivo] = v.valor.split("|");
  cuerpo.append(el("p", { class: "ayuda" },
    "El algoritmo del proyecto contra la fuerza bruta (y la voraz) en este mismo caso. Tiempo: mediana de 7 corridas ",
    "(1 si la fuerza bruta es grande). Memoria: pico de tracemalloc en una corrida aparte. Igual que en el log."));
  const caja = el("div", {}, el("p", { class: "cargando" }, "Corriendo los algoritmos…"));
  cuerpo.append(caja);
  const clave = `${id}|${v.valor}`;
  const dibujar = ({ codigo, cuerpo: c }) => {
    if (codigo !== 200) { caja.replaceChildren(alertaServidor(archivo, codigo, c)); return; }
    caja.replaceChildren(seguro("Comparar", () => contenidoComparar(c)));
  };
  if (cacheComparar.has(clave)) { dibujar(cacheComparar.get(clave)); return; }
  pedir(`/api/comparar?origen=${encodeURIComponent(origen)}&archivo=${encodeURIComponent(archivo)}&pestana=${encodeURIComponent(id)}`)
    .then((r) => { if (r.codigo === 200) cacheComparar.set(clave, r); dibujar(r); });
}

function contenidoComparar(c) {
  const filas = Array.isArray(c.filas) ? c.filas : [];
  const partes = [el("p", { class: "conclusion-comparar" }, el("b", {}, "Conclusión: "), c.conclusion || "—")];
  if (!filas.length) return el("div", {}, partes);
  partes.push(tabla(
    [{ t: "Algoritmo" }, { t: "Resultado" }, { t: "Operaciones o combinaciones" }, { t: "Tiempo (ms)", num: true },
      { t: "Memoria (KB)", num: true }, { t: "Cota de TIEMPO" }, { t: "Cota de MEMORIA" }],
    filas.map((f, k) => [
      { v: f.algoritmo, th: true, clase: "fila" + (k === 0 ? " propio" : "") },
      { v: recortar(f.resultado, 90), clase: "mono" },
      f.corre ? f.operaciones_o_combinaciones : el("span", { class: "na" }, f.nota || f.operaciones_o_combinaciones),
      f.corre ? num(redondear(f.tiempo_ms)) : "—",
      f.corre ? num(redondear(f.memoria_kb)) : "—",
      { v: f.cota_tiempo, clase: "mono" },
      { v: f.cota_memoria, clase: "mono" },
    ])));
  partes.push(el("div", { class: "barras-comparar" },
    barrasComparar("Tiempo", filas, "tiempo_ms", "ms"),
    barrasComparar("Memoria pico", filas, "memoria_kb", "KB")));
  return el("div", {}, partes);
}

function redondear(x) {
  if (typeof x !== "number") return x;
  return x >= 100 ? Math.round(x) : Math.round(x * 1000) / 1000;
}

function recortar(texto, largo) {
  texto = String(texto ?? "—");
  return texto.length <= largo ? texto : texto.slice(0, largo - 1) + "…";
}

/** Barras horizontales, una por algoritmo, en proporción al mayor valor. */
function barrasComparar(titulo, filas, campo, unidad) {
  const valores = filas.map((f) => (f.corre && typeof f[campo] === "number" ? f[campo] : null));
  const mayor = Math.max(...valores.filter((x) => x != null), 0);
  return el("div", { class: "grupo-barras" },
    el("h3", {}, titulo),
    filas.map((f, k) => {
      const x = valores[k];
      const ancho = x == null || mayor <= 0 ? 0 : Math.max(1, (x / mayor) * 100);
      return el("div", { class: "fila-barra" },
        el("span", { class: "nombre-barra", title: f.algoritmo }, recortar(f.algoritmo, 34)),
        el("div", { class: "pista-barra", role: "img", "aria-label": `${f.algoritmo}: ${x == null ? "no se corre" : num(redondear(x)) + " " + unidad}` },
          x == null ? el("span", { class: "na" }, "no se corre")
            : el("div", { class: "relleno-barra" + (k === 0 ? " propio" : ""), style: `width:${ancho}%` })),
        el("span", { class: "valor-barra mono" }, x == null ? "—" : `${num(redondear(x))} ${unidad}`));
    }));
}
