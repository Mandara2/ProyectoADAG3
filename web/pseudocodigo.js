/* Proyecto Ruta — pseudocódigo del proyecto, copiado tal cual.
   - Los algoritmos que están en informe/informe.tex se copian como salen en el PDF
     (con su numeración de líneas; en la Parte 1 las líneas «fin» cuentan y se
     numeran, desde la Factibilidad ya no se escriben).
   - Los que solo están en docs/PSEUDOCODIGO.md (Auditoría-FB,
     Auditoría-Ponderada-FB, Pérdida, Orden-Topológico, Ruta-Más-Larga) se copian
     como salen allá.
   Formato de cada fila: [número, sangría, texto]. Número null = la misma línea
   sigue en la fila siguiente. En el texto, **x** = negrita (palabra clave) y
   _{x} = subíndice. Este archivo no calcula nada. */
"use strict";

(function () {
  const ALGORITMOS = {
    // ------------------------------------------------------------- Parte 1
    aceleracion_dp: {
      nombre: "Aceleración-DP(t, c, d, B, n)",
      fuente: "informe/informe.tex · Algoritmo 4",
      lineas: [
        [1, 0, "**para** b ← 0 **hasta** B **hacer**"],
        [2, 1, "DP[0][b] ← 0"],
        [3, 0, "**fin para**"],
        [4, 0, "**para** i ← 1 **hasta** n **hacer**"],
        [5, 1, "**para** b ← 0 **hasta** B **hacer**"],
        [6, 2, "DP[i][b] ← DP[i−1][b]"],
        [7, 2, "**si** c_{i} ≤ b **y** DP[i−1][b−c_{i}] + d_{i} > DP[i−1][b] **entonces**"],
        [8, 3, "DP[i][b] ← DP[i−1][b−c_{i}] + d_{i}"],
        [9, 2, "**fin si**"],
        [10, 1, "**fin para**"],
        [11, 0, "**fin para**"],
        [12, 0, "b ← B;  A* ← ∅"],
        [13, 0, "**para** i ← n **hasta** 1 **descendiendo hacer**"],
        [14, 1, "**si** DP[i][b] ≠ DP[i−1][b] **entonces**"],
        [15, 2, "A* ← A* ∪ {i};  b ← b − c_{i}"],
        [16, 1, "**fin si**"],
        [17, 0, "**fin para**"],
        [18, 0, "T ← 0"],
        [19, 0, "**para** i ← 1 **hasta** n **hacer**"],
        [20, 1, "T ← T + t_{i}"],
        [21, 0, "**fin para**"],
        [22, 0, "**devolver** (T − DP[n][B],  A*)"],
      ],
    },
    aceleracion_fb: {
      nombre: "Aceleración-FB(t, c, d, B, n)",
      fuente: "informe/informe.tex · Algoritmo 2",
      lineas: [
        [1, 0, "ahorro* ← 0;  A* ← ∅"],
        [2, 0, "**para** mascara ← 0 **hasta** 2ⁿ − 1 **hacer**"],
        [3, 1, "costo ← 0;  ahorro ← 0"],
        [4, 1, "**para** i ← 1 **hasta** n **hacer**"],
        [5, 2, "**si** el bit i de mascara vale 1 **entonces**"],
        [6, 3, "costo ← costo + c_{i};  ahorro ← ahorro + d_{i}"],
        [7, 2, "**fin si**"],
        [8, 1, "**fin para**"],
        [9, 1, "**si** costo ≤ B **y** ahorro > ahorro* **entonces**"],
        [10, 2, "ahorro* ← ahorro;  A* ← { i : el bit i de mascara vale 1 }"],
        [11, 1, "**fin si**"],
        [12, 0, "**fin para**"],
        [13, 0, "**devolver** (Σ_{i} t_{i} − ahorro*,  A*)"],
      ],
    },

    // ------------------------------------------------------------- Parte 2
    factibilidad: {
      nombre: "Factibilidad(cubre_{1}, …, cubre_{n}, r)",
      fuente: "informe/informe.tex · Algoritmo 5",
      lineas: [
        [1, 0, "**para** c ← 1 **hasta** r **hacer**"],
        [2, 1, "cubierta[c] ← falso"],
        [3, 0, "**para** j ← 1 **hasta** n **hacer**"],
        [4, 1, "**para cada** c ∈ cubre_{j} **hacer**"],
        [5, 2, "cubierta[c] ← verdadero"],
        [6, 0, "F ← lista vacía"],
        [7, 0, "**para** c ← 1 **hasta** r **hacer**"],
        [8, 1, "**si no** cubierta[c] **entonces**"],
        [9, 2, "agregar c a F"],
        [10, 0, "**devolver** F        ▷ vacía si el caso es factible"],
      ],
    },
    voraz: {
      nombre: "Voraz-Auditoría(cubre_{1}, …, cubre_{n}, r), con el caso ya factible",
      fuente: "informe/informe.tex · Algoritmo 6",
      lineas: [
        [1, 0, "faltan ← r;  E ← lista vacía"],
        [2, 0, "**para** c ← 1 **hasta** r **hacer**"],
        [3, 1, "falta[c] ← verdadero"],
        [4, 0, "**para** j ← 1 **hasta** n **hacer**"],
        [5, 1, "elegida[j] ← falso"],
        [6, 0, "**mientras** faltan > 0 **hacer**"],
        [7, 1, "mejor ← 0;  mejor_aporte ← 0"],
        [8, 1, "**para** j ← 1 **hasta** n **hacer**"],
        [9, 2, "**si no** elegida[j] **entonces**"],
        [10, 3, "aporte ← 0"],
        [11, 3, "**para cada** c ∈ cubre_{j} **hacer**"],
        [12, 4, "**si** falta[c] **entonces**"],
        [13, 5, "aporte ← aporte + 1"],
        [14, 3, "**si** aporte > mejor_aporte **entonces**"],
        [15, 4, "mejor ← j;  mejor_aporte ← aporte"],
        [16, 1, "elegida[mejor] ← verdadero;  agregar mejor a E"],
        [17, 1, "**para cada** c ∈ cubre_{mejor} **hacer**"],
        [18, 2, "**si** falta[c] **entonces**"],
        [19, 3, "falta[c] ← falso;  faltan ← faltan − 1"],
        [20, 0, "**devolver** E"],
      ],
    },
    auditoria_fb: {
      nombre: "Auditoría-FB(cubre[1..n], r)",
      fuente: "docs/PSEUDOCODIGO.md · sección 5",
      lineas: [
        [1, 0, "**para** t <- 0 **hasta** n"],
        [2, 1, "**para cada** subconjunto X de {1..n} con |X| = t"],
        [3, 2, "**si** la unión de cubre[j], j en X, tiene r categorías"],
        [4, 3, "**devolver** X"],
        [5, 0, "**devolver** \"no factible\""],
      ],
    },

    // ------------------------------------------------- Variante 1: ponderada
    voraz_ponderado: {
      nombre: "Voraz ponderado: la línea distinta del Voraz-Auditoría",
      fuente: "informe/informe.tex · Subsección «Variante: cobertura ponderada»",
      nota: "Es el Voraz-Auditoría con una sola línea distinta, la 14 (con aporte = nuevas y mejor_aporte = maxNuevas).",
      lineas: [
        [14, 0, "**si** nuevas > 0 **y** (mejor = 0 **o**"],
        [null, 1, "a_{j} · maxNuevas < a_{mejor} · nuevas) **entonces**"],
        [15, 1, "mejor ← j;  maxNuevas ← nuevas"],
      ],
    },
    auditoria_ponderada_fb: {
      nombre: "Auditoría-Ponderada-FB(cubre[1..n], a[1..n], r)",
      fuente: "docs/PSEUDOCODIGO.md · sección 7",
      nota: "donde costo(X) = Σ_{j∈X} a[j].",
      lineas: [
        [1, 0, "mejor <- ninguno"],
        [2, 0, "**para cada** subconjunto X de {1..n}, en orden de máscara"],
        [3, 1, "**si** la unión de cubre[j], j en X, tiene r categorías"],
        [4, 2, "**si** mejor = ninguno"],
        [null, 3, "**o** costo(X) < costo(mejor)"],
        [null, 3, "**o** (costo(X) = costo(mejor) **y** |X| < |mejor|)"],
        [5, 3, "mejor <- X"],
        [6, 0, "**devolver** mejor        (ninguno = no factible)"],
      ],
    },

    // ------------------------------------------- Variante 2: presupuesto conjunto
    combinada_exacta: {
      nombre: "Combinada-Exacta(t, c, d, B, n, cubre, a, r)",
      fuente: "informe/informe.tex · Algoritmo 7",
      nota: "Combinada-Voraz es el mismo algoritmo con la línea 1 cambiada por el voraz ponderado (precedido de la factibilidad para la línea 2). Su costo se llama aᵥ; si aᵥ > B devuelve «infactible con el voraz», y si no reconstruye desde la columna B − aᵥ de la misma tabla.",
      lineas: [
        [1, 0, "X* ← Auditoría-Ponderada-FB(cubre, a, r)"],
        [2, 0, "**si** X* = ninguno **entonces**"],
        [3, 1, "**devolver** “infactible: hay categorías sin cubrir”"],
        [4, 0, "a* ← Σ_{j∈X*} a_{j}"],
        [5, 0, "**si** a* > B **entonces**"],
        [6, 1, "**devolver** “infactible: la auditoría mínima no cabe en B”"],
        [7, 0, "llenar DP con las líneas 1–11 del Algoritmo 4, con presupuesto B"],
        [8, 0, "b ← B − a*;  A ← ∅"],
        [9, 0, "**para** i ← n **hasta** 1 **descendiendo hacer**"],
        [10, 1, "**si** DP[i][b] ≠ DP[i−1][b] **entonces**"],
        [11, 2, "A ← A ∪ {i};  b ← b − c_{i}"],
        [12, 0, "**devolver** (X*,  A,  Σ_{i} t_{i} − DP[n][B − a*])"],
      ],
    },
    perdida: {
      nombre: "Pérdida(DP, n, B, a*, a_v, d)",
      fuente: "docs/PSEUDOCODIGO.md · sección 8",
      lineas: [
        [1, 0, "real    <- DP[n][B − a*] − DP[n][B − a_v]"],
        [2, 0, "tope    <- mín(B, ⌊H(d)·a*⌋)"],
        [3, 0, "teórica <- DP[n][B − a*] − DP[n][B − tope]"],
        [4, 0, "**devolver** (real, teórica)"],
      ],
    },

    // ------------------------------------------------- Variante 3: en paralelo
    orden_topologico: {
      nombre: "Orden-Topológico(n, suc)",
      fuente: "docs/PSEUDOCODIGO.md · sección 9 (Kahn)",
      lineas: [
        [1, 0, "crear grado[1..n] en 0"],
        [2, 0, "Q <- cola vacía;  L <- lista vacía"],
        [3, 0, "**para** v <- 1 **hasta** n"],
        [4, 1, "**para cada** u en suc[v]"],
        [5, 2, "grado[u] <- grado[u] + 1"],
        [6, 0, "**para** v <- 1 **hasta** n"],
        [7, 1, "**si** grado[v] = 0"],
        [8, 2, "agregar v al final de Q"],
        [9, 0, "**mientras** Q no esté vacía"],
        [10, 1, "v <- sacar el primero de Q;  agregar v al final de L"],
        [11, 1, "**para cada** u en suc[v]"],
        [12, 2, "grado[u] <- grado[u] − 1"],
        [13, 2, "**si** grado[u] = 0"],
        [14, 3, "agregar u al final de Q"],
        [15, 0, "**si** |L| < n  **devolver** \"hay un ciclo\""],
        [16, 0, "**devolver** L"],
      ],
    },
    ruta_mas_larga: {
      nombre: "Ruta-Más-Larga(L, suc, t, n)",
      fuente: "docs/PSEUDOCODIGO.md · sección 10",
      lineas: [
        [1, 0, "crear ini[1..n], prev[1..n], fin[1..n] en 0;  mejor <- 0;  u* <- ninguna"],
        [2, 0, "**para** k <- 1 **hasta** n"],
        [3, 1, "v <- L[k]"],
        [4, 1, "fin[v] <- ini[v] + t[v]"],
        [5, 1, "**si** u* = ninguna **o** fin[v] > mejor"],
        [6, 2, "mejor <- fin[v];  u* <- v"],
        [7, 1, "**para cada** u en suc[v]"],
        [8, 2, "**si** fin[v] > ini[u]"],
        [9, 3, "ini[u] <- fin[v];  prev[u] <- v"],
        [10, 0, "**devolver** (mejor, u*, prev)"],
      ],
    },
    dag_heuristica: {
      nombre: "DAG-Heurística(t, c, d, B, suc, n)",
      fuente: "informe/informe.tex · Algoritmo 9",
      lineas: [
        [1, 0, "L ← Orden-Topológico(n, suc);  t′ ← t;  resto ← B;  S ← ∅"],
        [2, 0, "**repetir**"],
        [3, 1, "(D, R) ← duración de Ruta-Más-Larga(L, suc, t′) y ruta crítica lexicográficamente menor"],
        [4, 1, "C ← { i ∈ R :  i ∉ S,  d_{i} > 0,  c_{i} ≤ resto }"],
        [5, 1, "**si** C = ∅ **entonces**"],
        [6, 2, "**devolver** (S, D)"],
        [7, 1, "i ← la etapa de C con mayor d_{i}/c_{i} (empate: mayor d_{i}; luego menor índice)"],
        [8, 1, "S ← S ∪ {i};  resto ← resto − c_{i};  t′_{i} ← t_{i} − d_{i}"],
      ],
    },
    dag_exacto: {
      nombre: "DAG-Exacto(t, c, d, B, suc, n)",
      fuente: "informe/informe.tex · Algoritmo 8",
      lineas: [
        [1, 0, "L ← Orden-Topológico(n, suc);  S* ← ninguno"],
        [2, 0, "**para cada** subconjunto S ⊆ {1, …, n}, en orden de máscara **hacer**"],
        [3, 1, "**si** Σ_{i∈S} c_{i} ≤ B **entonces**"],
        [4, 2, "D ← Ruta-Más-Larga(L, suc, t′) con t′_{i} = t_{i} − d_{i} para i ∈ S"],
        [5, 2, "**si** S* = ninguno **o** D < D* **o** (D = D* **y** Σ_{S} c < Σ_{S*} c) **entonces**"],
        [6, 3, "S* ← S;  D* ← D"],
        [7, 0, "**devolver** (S*, D*)"],
      ],
    },
  };

  // Qué algoritmos se muestran en cada pestaña. «conteo» devuelve el objeto de
  // conteo del servidor ({lineas, contado, formula}) del que sale la columna «veces».
  const PESTANAS = {
    acelerar: [
      { alg: "aceleracion_dp", conteo: (r) => r.conteo },
      { alg: "aceleracion_fb", plegado: true },
    ],
    auditar: [
      { alg: "factibilidad" },
      { alg: "voraz", conteo: (r) => r.conteo },
      { alg: "auditoria_fb", plegado: true },
    ],
    ponderada: [
      { alg: "voraz_ponderado", conteo: (r) => r.conteo && r.conteo.ponderado },
      { alg: "auditoria_ponderada_fb" },
      { alg: "voraz", plegado: true, titulo: "Voraz-Auditoría completo (las demás líneas)",
        nota: "En el voraz ponderado la línea 14 se cambia por la de arriba; las veces son las del voraz ponderado.",
        conteo: (r) => r.conteo && r.conteo.ponderado },
    ],
    conjunto: [
      { alg: "combinada_exacta" },
      { alg: "perdida" },
      { alg: "aceleracion_dp", plegado: true, titulo: "Aceleración-DP (la tabla de la línea 7, llenada con B)",
        conteo: (r) => r.conteo },
      { alg: "voraz", plegado: true, titulo: "Voraz-Auditoría ponderado (Combinada-Voraz, línea 1)",
        nota: "Con la línea 14 del voraz ponderado: si nuevas > 0 y (mejor = 0 o a_j·maxNuevas < a_mejor·nuevas).",
        conteo: (r) => r.conteo && r.conteo.voraz_ponderado },
    ],
    paralelo: [
      { alg: "orden_topologico", conteo: (r) => r.conteo && r.conteo.orden },
      { alg: "ruta_mas_larga", conteo: (r) => r.conteo && r.conteo.ruta },
      { alg: "dag_heuristica" },
      { alg: "dag_exacto" },
    ],
  };

  window.PSEUDOCODIGO = { ALGORITMOS, PESTANAS };
})();
