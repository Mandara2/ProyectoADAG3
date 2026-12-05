/* Proyecto Ruta — panel «Claves»: lo esencial para la sustentación, por pestaña.
   Cada clave es {titulo, texto, caso?}. «caso(r)» arma una línea con el ejemplo
   del caso abierto, leyendo lo que ya calculó el servidor (aquí no se calcula
   ningún algoritmo). **x** = negrita. */
"use strict";

(function () {
  const lista = (xs) => (xs && xs.length ? xs.join(", ") : "ninguna");
  const frac = (f) => (f == null ? "—" : typeof f === "number" ? String(f)
    : f.fraccion.endsWith("/1") ? f.fraccion.slice(0, -2) : `${f.fraccion} ≈ ${f.valor.toLocaleString("es-CO", { maximumFractionDigits: 3 })}`);
  const potencia = (n) => (n <= 40 ? (2 ** n).toLocaleString("es-CO") : `2^${n}`);

  const CLAVES = {
    acelerar: [
      { titulo: "Qué resuelve",
        texto: "Qué etapas acelerar con presupuesto B para que la cadena termine antes. Es la **mochila**: costo = peso, ahorro = valor, B = capacidad.",
        caso: (r) => `En este caso: ${r.entrada.etapas.length} etapas, B = ${r.entrada.B}; se aceleran ${r.resultado.etapas_aceleradas.length ? "las etapas " + lista(r.resultado.etapas_aceleradas) : "ninguna"} y la duración pasa de ${r.resultado.duracion_original} a ${r.resultado.duracion_final}.` },
      { titulo: "Modelo recursivo",
        texto: "DP(i, b) = lo máximo que ahorro con las etapas 1..i y b de plata. DP(0, b) = 0. Si la etapa i no cabe (cᵢ > b): DP(i, b) = DP(i−1, b). Si cabe: DP(i, b) = máx( DP(i−1, b) [no acelerarla] , dᵢ + DP(i−1, b−cᵢ) [acelerarla] ). Respuesta: **DP(n, B)**.",
        caso: (r) => `En este caso: DP(${r.entrada.etapas.length}, ${r.entrada.B}) = ${r.resultado.reduccion}.` },
      { titulo: "Por qué una tabla",
        texto: "Probar todo son 2ⁿ combinaciones; la tabla solo tiene (n+1)(B+1) casillas y cada una se calcula una vez.",
        caso: (r) => { const n = r.entrada.etapas.length, B = r.entrada.B; return `En este caso: 2^${n} = ${potencia(n)} combinaciones contra (${n}+1)(${B}+1) = ${((n + 1) * (B + 1)).toLocaleString("es-CO")} casillas.`; } },
      { titulo: "Reconstrucción",
        texto: "Desde DP(n, B) hacia arriba; si la casilla es distinta a la de arriba (↖), esa etapa se aceleró y se resta su costo; si es igual (↑), no." },
      { titulo: "Tiempo y memoria",
        texto: "T = 3nB + 9n + 2B + 9 + s + k (contando líneas) ⇒ tiempo **Θ(n·B)**. Memoria **Θ(n·B)** por la tabla.",
        caso: (r) => { const c = r.conteo; if (!c) return null; const q = c.cantidades; return `En este caso: n = ${q.n}, B = ${q.B}, s = ${q.s}, k = ${q.k} ⇒ T = ${c.formula}; se contaron ${c.contado} ${c.coincide ? "✓" : "✗"}.`; } },
      { titulo: "Pseudo-polinomial",
        texto: "Depende del VALOR de B, no de cuántos dígitos tiene; por eso la mochila sigue siendo NP-difícil." },
    ],

    auditar: [
      { titulo: "Qué resuelve",
        texto: "El menor número de interacciones que, juntas, cubren todas las categorías de riesgo.",
        caso: (r) => `En este caso: ${r.entrada.interacciones.length} interacciones y ${r.entrada.categorias.length} categorías (${r.entrada.categorias.join(", ")}).` },
      { titulo: "Por qué es difícil",
        texto: "Es **Set Cover**. Reducción desde **Cobertura de Vértices**: cada vértice es una interacción y cada arista una categoría; k vértices que tocan todas las aristas = k interacciones que cubren todo." },
      { titulo: "El voraz",
        texto: "En cada vuelta elige la que cubre más categorías que todavía faltan (empate: la primera). Antes revisa que todo se pueda cubrir (tiempo O(n·r)).",
        caso: (r) => (!r.resultado.factible ? `En este caso no se puede cubrir todo: nadie cubre ${lista(r.resultado.faltantes)}.`
          : `En este caso el voraz elige, en orden: ${lista(r.resultado.elegidas)}.`) },
      { titulo: "Tiempo",
        texto: "Como mucho mín(n, r) vueltas (cada vuelta elige una distinta y tacha al menos una), cada una revisa n listas de hasta r ⇒ tiempo **O(n·r·mín(n, r))**.",
        caso: (r) => { const c = r.conteo; if (!c) return null; return `En este caso: ${c.cantidades.k} vueltas (≤ mín(${r.entrada.interacciones.length}, ${r.entrada.categorias.length})); el conteo da ${c.contado} ${c.coincide ? "✓" : "✗"}.`; } },
      { titulo: "Garantía",
        texto: "Nunca usa más de H(d) = 1 + 1/2 + … + 1/d veces el mínimo (d = lo más que cubre una interacción). Idea: cada elección «paga 1» y lo reparte entre las categorías nuevas que tacha; dentro de un grupo del óptimo, cuando le faltan m, cada una paga a lo sumo 1/m; sumando 1/d + … + 1 = H(d).",
        caso: (r) => { const v = r.verificacion; if (!v) return null; return `En este caso: voraz ${r.resultado.tamano}, mínimo ${v.optimo}; d = ${v.cota.d}, H(${v.cota.d}) = ${frac(v.cota.H_d)} y ${r.resultado.tamano}/${v.optimo} = ${frac(v.cota.razon)} ≤ H(d) ${v.cota.cumple ? "✓" : "✗"}.`; } },
      { titulo: "No siempre es óptimo",
        texto: "Ana {S,P,F}, Beto {A,T,L}, Caro {S,P,A,T}: el voraz usa 3, el mínimo es 2." },
    ],

    ponderada: [
      { titulo: "Qué cambia",
        texto: "Cada interacción cuesta distinto; se minimiza el costo total.",
        caso: (r) => `En este caso los costos son: ${r.entrada.interacciones.map((i) => `${i.id} = ${i.costo}`).join(", ")}.` },
      { titulo: "El voraz",
        texto: "Elige la de menor costo ÷ categorías nuevas (se compara en cruz, sin dividir: aⱼ·maxNuevas < a_mejor·nuevas).",
        caso: (r) => (r.resultado.ponderado ? `En este caso elige ${lista(r.resultado.ponderado.elegidas)} y gasta ${r.resultado.ponderado.costo_total}.` : null) },
      { titulo: "Tiempo",
        texto: "Igual que el voraz normal, **O(n·r·mín(n, r))**: solo cambia una comparación (la línea 14)." },
      { titulo: "Garantía (Chvátal)",
        texto: "Costo del voraz ≤ H(d) × costo mínimo. Es un techo, no lo que siempre pasa.",
        caso: (r) => { const vp = r.verificacion && r.verificacion.ponderado; if (!vp) return null; return `En este caso: voraz ${r.resultado.ponderado.costo_total}, mínimo ${vp.costo_optimo}; razón ${frac(vp.cota.razon)} ≤ H(${vp.cota.d}) = ${frac(vp.cota.H_d)} ${vp.cota.cumple ? "✓" : "✗"}.`; } },
      { titulo: "El mínimo real",
        texto: "Para el mínimo real hay que revisar todos los grupos: uno más grande puede salir más barato.",
        caso: (r) => { const vp = r.verificacion && r.verificacion.ponderado; return vp ? `En este caso el más barato es ${lista(vp.elegidas)} (costo ${vp.costo_optimo}).` : null; } },
    ],

    conjunto: [
      { titulo: "Qué resuelve",
        texto: "Una sola bolsa B para auditar (obligatorio) y acelerar con lo que sobre.",
        caso: (r) => `En este caso B = ${r.entrada.B}, con ${r.entrada.etapas.length} etapas y ${r.entrada.interacciones.length} interacciones.` },
      { titulo: "Idea",
        texto: "Pagar la auditoría más barata deja la mayor sobra, y con más sobra nunca se acelera menos (la última fila de la tabla nunca baja). Por eso es lo óptimo.",
        caso: (r) => { const ex = r.resultado.exacta; return ex.a != null ? `En este caso la auditoría más barata es ${lista(ex.auditar)} con a* = ${ex.a}.` : null; } },
      { titulo: "Una sola tabla",
        texto: "Una sola tabla, llenada hasta B: se lee la columna «B − costo de la auditoría».",
        caso: (r) => { const B = r.entrada.B, ex = r.resultado.exacta, vz = r.resultado.voraz, f = r.resultado.ultima_fila;
          const partes = [];
          if (ex.estado === "ok") partes.push(`exacta: columna ${B} − ${ex.a} = ${B - ex.a}${f ? ` → ahorro ${f[B - ex.a]}` : ""}`);
          if (vz.estado === "ok") partes.push(`voraz: columna ${B} − ${vz.a} = ${B - vz.a}${f ? ` → ahorro ${f[B - vz.a]}` : ""}`);
          return partes.length ? "En este caso: " + partes.join("; ") + "." : null; } },
      { titulo: "Exacta contra voraz",
        texto: "Exacta (fuerza bruta) vs voraz: la **pérdida** es la diferencia entre las dos columnas.",
        caso: (r) => (r.resultado.perdida != null ? `En este caso la pérdida es ${r.resultado.perdida} (tope teórico ${r.resultado.perdida_teorica_max}).` : null) },
      { titulo: "Tiempo",
        texto: "Exacta **O(2ᵐ + m·r + n·B)**; con voraz **O(m·r·mín(m, r) + n·B)**." },
    ],

    paralelo: [
      { titulo: "Qué cambia",
        texto: "Algunas etapas van al mismo tiempo; una etapa empieza cuando terminan TODAS sus predecesoras (las que tienen flecha hacia ella).",
        caso: (r) => `En este caso: ${r.entrada.etapas.length} etapas y ${r.entrada.aristas.length} flechas, B = ${r.entrada.B}.` },
      { titulo: "Duración (modelo recursivo)",
        texto: "ini(v) = 0 si no tiene predecesoras; si no, ini(v) = máx(fin de sus predecesoras); fin(v) = ini(v) + duración(v). El flujo dura el mayor fin. El camino que lo decide es la **ruta crítica**.",
        caso: (r) => { const h = r.resultado.heuristica; const ruta = (h.pasos && h.pasos[0] && h.pasos[0].ruta_critica) || h.ruta_critica; return `En este caso dura ${h.duracion_original} sin acelerar; ruta crítica ${ruta.join(" → ")}.`; } },
      { titulo: "Orden topológico",
        texto: "Calcular cada etapa después de sus predecesoras (Kahn: empezar por las que no esperan a nadie e ir descontando). Si hay ciclo, se detecta.",
        caso: (r) => `En este caso: ${r.resultado.orden_topologico.join(" → ")}.` },
      { titulo: "Tiempo de la duración",
        texto: "Cada etapa y cada flecha se mira una vez ⇒ tiempo **Θ(n + m)**.",
        caso: (r) => { const c = r.conteo; if (!c) return null; return `En este caso: n = ${c.cantidades.n}, m = ${c.cantidades.m}; contado ${c.contado}, entre ${c.cota_inferior} y ${c.cota_superior} ${c.coincide ? "✓" : "✗"}.`; } },
      { titulo: "Ya no es mochila",
        texto: "Los ahorros no se suman, porque al acelerar puede cambiar la ruta crítica. Es **fuertemente NP-difícil**." },
      { titulo: "Heurística y exacto",
        texto: "Heurística: en la ruta crítica, acelerar la de mayor ahorro ÷ costo que quepa; cada etapa una sola vez; repetir ⇒ tiempo **O(n·(n + m))**. Exacto: probar todo ⇒ **O(2ⁿ·(n + m))**.",
        caso: (r) => { const h = r.resultado.heuristica, ex = r.resultado.exacto; return ex ? `En este caso: heurística ${h.duracion} (acelera ${lista(h.aceleradas)}) contra exacto ${ex.duracion} (acelera ${lista(ex.aceleradas)}).` : `En este caso la heurística llega a ${h.duracion}; el exacto no se corre (más de 18 etapas).`; } },
    ],
  };

  window.CLAVES = CLAVES;
})();
