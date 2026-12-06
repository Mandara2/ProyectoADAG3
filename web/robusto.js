/* Proyecto Ruta — dibujo defensivo.
   La página dibuja lo que manda /api/resolver (servidor.respuesta_de). Si
   alguien cambia un resolver en vivo (quita un campo, cambia su forma o agrega
   uno nuevo), la página no debe quedar en blanco:
     · cada sección se dibuja con seccion(): si falla, muestra «No se pudo
       dibujar esta parte; se muestran los datos crudos» y el JSON de los
       campos que esa sección estaba leyendo; el resto sigue;
     · vigilar() anota qué campos de la respuesta lee la página; los que nadie
       leyó salen al final en «Otros datos» (clave → valor);
     · los errores del servidor (500 con "traza") se muestran en una alerta.
   Este archivo se carga antes de app.js y solo define funciones: usa las
   utilidades de app.js (el, tarjeta, tarjetaRoja, tabla…) cuando se llaman. */
"use strict";

/** JSON con sangría, que nunca falla (undefined, ciclos, BigInt…). */
function jsonSeguro(valor) {
  if (valor === undefined) return "(falta en la respuesta)";
  try {
    const visto = new WeakSet();
    return JSON.stringify(valor, (k, v) => {
      if (v && typeof v === "object") { if (visto.has(v)) return "(ciclo)"; visto.add(v); }
      return typeof v === "bigint" ? String(v) : v;
    }, 2);
  } catch (error) {
    return String(valor);
  }
}

// ---------------------------------------------------------------------------
// Rastreo de los campos que lee la página
// ---------------------------------------------------------------------------

/**
 * Envuelve la respuesta en un Proxy que anota cada campo que se lee: los del
 * primer nivel (resultado, conteo, …) y los del segundo (resultado.x, conteo.y).
 * Devuelve {r, crudo, usados, empezar, terminar, datos}.
 *   empezar() abre un registro nuevo (una sección) y lo devuelve;
 *   datos(registro) arma {campo: valor} con lo que leyó esa sección.
 */
function vigilar(crudo) {
  const usados = new Set();
  const pila = [];
  const anotar = (ruta) => { usados.add(ruta); for (const s of pila) s.add(ruta); };
  const envolver = (objeto, prefijo, nivel) => new Proxy(objeto, {
    get(destino, k, receptor) {
      const valor = Reflect.get(destino, k, receptor);
      if (typeof k !== "string") return valor;
      const ruta = prefijo ? prefijo + "." + k : k;
      anotar(ruta);
      if (nivel < 1 && valor && typeof valor === "object" && !Array.isArray(valor)) return envolver(valor, ruta, nivel + 1);
      return valor;
    },
    has(destino, k) {
      if (typeof k === "string") anotar(prefijo ? prefijo + "." + k : k);
      return Reflect.has(destino, k);
    },
  });
  const r = crudo && typeof crudo === "object" ? envolver(crudo, "", 0) : crudo;
  return {
    r, crudo, usados,
    empezar() { const s = new Set(); pila.push(s); return s; },
    terminar(s) { const i = pila.lastIndexOf(s); if (i >= 0) pila.splice(i, 1); },
    datos(registro) {
      // Solo las rutas más profundas: si se leyó "resultado" y "resultado.x", basta "resultado.x".
      const rutas = [...registro].filter((ruta) => ![...registro].some((otra) => otra.startsWith(ruta + ".")));
      const salida = {};
      for (const ruta of rutas.sort()) {
        const v = valorEn(crudo, ruta);
        salida[ruta] = v === undefined ? "(falta en la respuesta)" : v;
      }
      return salida;
    },
  };
}

function valorEn(objeto, ruta) {
  let v = objeto;
  for (const parte of ruta.split(".")) {
    if (v == null || typeof v !== "object") return undefined;
    v = v[parte];
  }
  return v;
}

/**
 * Campos que la página no dibuja a propósito, con el motivo. No dependen de un
 * caso: son copias internas de algo que ya se muestra de otra forma. Todo lo
 * demás que la página no lea sale en «Otros datos».
 */
const OMITIDOS_A_PROPOSITO = {
  "resultado.indices": "posiciones internas (desde 0) de lo elegido; la página muestra los nombres",
  "resultado.aristas": "copia de entrada.aristas, que es la que se dibuja",
  "resultado.pasos": "en Ponderada son las vueltas del voraz sin costos, que se ven en la pestaña Auditar",
  "resultado.cubre_todo": "en Ponderada es la del voraz sin costos (pestaña Auditar); el veredicto ya lo comprueba",
};

/** Campos de la respuesta que la página no leyó: los del primer nivel y los de «resultado». */
function otrosDatos(crudo, usados) {
  if (!crudo || typeof crudo !== "object") return [];
  const otros = [];
  const agregar = (ruta, v) => { if (!usados.has(ruta) && !(ruta in OMITIDOS_A_PROPOSITO)) otros.push([ruta, v]); };
  for (const [k, v] of Object.entries(crudo)) {
    if (!usados.has(k)) agregar(k, v);
    else if (k === "resultado" && v && typeof v === "object" && !Array.isArray(v)) {
      for (const [k2, v2] of Object.entries(v)) agregar(k + "." + k2, v2);
    }
  }
  return otros;
}

// ---------------------------------------------------------------------------
// Secciones que no rompen la página
// ---------------------------------------------------------------------------

const AVISO_CRUDO = "No se pudo dibujar esta parte; se muestran los datos crudos.";

/** Tarjeta de reemplazo: el aviso, el motivo y el JSON de los datos de esa parte. */
function tarjetaCruda(titulo, error, datos) {
  const vacio = datos == null || (typeof datos === "object" && !Array.isArray(datos) && !Object.keys(datos).length);
  return el("section", { class: "tarjeta tarjeta-cruda aparece", role: "status" },
    titulo ? el("h2", {}, titulo) : null,
    el("p", { class: "aviso aviso-ambar aviso-crudo" }, AVISO_CRUDO),
    el("p", { class: "ayuda mono" }, "Motivo: " + (error && error.message ? `${error.name}: ${error.message}` : String(error))),
    vacio ? el("p", { class: "na" }, "Esta parte no alcanzó a leer ningún campo de la respuesta.")
      : el("pre", { class: "json crudo" }, jsonSeguro(datos)));
}

/** Rastreo de la vista activa (lo pone app.js al abrir un caso). */
let rastreoActual = null;

/**
 * Dibuja una sección del informe. construir() devuelve el contenido; si lanza
 * un error, en su lugar va tarjetaCruda con los campos que estaba leyendo.
 */
function seccion(cont, titulo, construir, { roja = false } = {}) {
  const rastreo = rastreoActual;
  const registro = rastreo ? rastreo.empezar() : null;
  try {
    const contenido = construir();
    cont.append((roja ? tarjetaRoja : tarjeta)(titulo, contenido));
  } catch (error) {
    console.error(error);
    cont.append(tarjetaCruda(titulo, error, rastreo ? rastreo.datos(registro) : null));
  } finally {
    if (rastreo) rastreo.terminar(registro);
  }
}

/** Igual que seccion(), pero devuelve el nodo (para la franja, la columna izquierda y los paneles). */
function seguro(titulo, construir) {
  const rastreo = rastreoActual;
  const registro = rastreo ? rastreo.empezar() : null;
  try {
    return construir();
  } catch (error) {
    console.error(error);
    return tarjetaCruda(titulo, error, rastreo ? rastreo.datos(registro) : null);
  } finally {
    if (rastreo) rastreo.terminar(registro);
  }
}

/** Corre fn() solo para anotar qué campos lee; los errores se ignoran (se verán al dibujar). */
function ensayar(fn) {
  try { fn(); } catch (error) { /* se mostrará en su sección */ }
}

/** Valor de una celda de «Otros datos»: texto corto o JSON plegable. */
function valorOtro(v) {
  if (v === null || ["string", "number", "boolean"].includes(typeof v)) return el("span", { class: "mono" }, String(v));
  const texto = jsonSeguro(v);
  if (texto.length <= 120) return el("span", { class: "mono" }, texto.replace(/\s+/g, " "));
  return el("details", {}, el("summary", {}, Array.isArray(v) ? `lista de ${v.length}` : "objeto"), el("pre", { class: "json crudo" }, texto));
}

function contenidoOtros(otros) {
  return [
    el("p", { class: "ayuda" }, "Campos de la respuesta del servidor que esta página no conoce (por ejemplo, uno nuevo en un resolver). Se muestran tal cual."),
    tabla([{ t: "Clave" }, { t: "Valor" }], otros.map(([k, v]) => [{ v: k, th: true, clase: "fila mono" }, valorOtro(v)])),
  ];
}

// ---------------------------------------------------------------------------
// Errores del servidor y mediciones del log
// ---------------------------------------------------------------------------

/** Alerta legible para una respuesta de error de /api/resolver (con la traza si es un 500). */
function alertaServidor(archivo, codigo, cuerpo) {
  cuerpo = cuerpo || {};
  const mensaje = cuerpo.error || `error ${codigo}`;
  const alerta = alertaError(archivo, null, mensaje, codigo >= 500
    ? "El servidor sigue funcionando: falló el código de un resolver. Lee la última línea de la traza (archivo, línea y error), corrige ese código y vuelve a abrir el caso. Para revisar todo de una vez: python src/verificar.py."
    : comoArreglar(mensaje, cuerpo));
  if (Array.isArray(cuerpo.traza) && cuerpo.traza.length) {
    alerta.append(el("p", {}, el("b", {}, "Traza del servidor (últimas líneas):")), el("pre", { class: "json traza" }, cuerpo.traza.join("\n")));
  }
  if (cuerpo.log_nombre) alerta.append(el("p", { class: "ayuda" }, "El error quedó en el log ", el("span", { class: "mono" }, cuerpo.log_nombre), " (botón «Log»)."));
  return alerta;
}

/** «tiempo medido · memoria pico · contado = fórmula ✓», tal como quedó en el .json del log. */
function medicionFranja(r) {
  const m = r.medicion;
  if (!m) {
    return r.log_error ? el("div", { class: "franja-medicion" }, el("span", { class: "check no" }, "log no escrito ✗"))
      : null;
  }
  const partes = [];
  const titulo = [];
  if (typeof m.tiempo_ms_mediana === "number") {
    partes.push(el("span", { class: "medida" }, "tiempo ", el("b", {}, num(m.tiempo_ms_mediana) + " ms")));
    titulo.push(`Tiempo: mediana de ${m.repeticiones || "?"} corridas de ${m.que_se_mide || "el algoritmo"}.`);
  }
  if (typeof m.memoria_pico_kb === "number") {
    partes.push(el("span", { class: "medida" }, "memoria pico ", el("b", {}, num(m.memoria_pico_kb) + " KB")));
    titulo.push("Memoria: pico de tracemalloc en una corrida aparte.");
  }
  if (m.coincide_formula != null) {
    partes.push(el("span", { class: "check " + (m.coincide_formula ? "si" : "no") }, "contado = fórmula ", m.coincide_formula ? "✓" : "✗"));
  }
  if (typeof r.tiempo_ms === "number") titulo.push(`Esta corrida del resolver: ${num(r.tiempo_ms)} ms por repetición.`);
  if (typeof r.tiempo_total_ms === "number") titulo.push(`Respuesta completa del servidor: ${num(r.tiempo_total_ms)} ms.`);
  return el("div", { class: "franja-medicion", title: titulo.join(" ") }, partes);
}
