"""Aceleración óptima de la cadena bajo presupuesto (Algoritmo 4.2.1).

DP[i][b] = máxima reducción de tiempo usando las primeras i etapas y gastando
como máximo b.
"""

# La tabla completa solo se copia a la traza si tiene menos casillas que esto.
MAX_CASILLAS_TRAZA = 500


# ▸ Recibe la lista de etapas y el presupuesto B; devuelve la tabla completa.
def llenar_tabla(etapas, presupuesto):
    """Llena la tabla DP de (n+1) x (B+1) casillas. Costo: O(n*B)."""
    # ▸ n = cuántas etapas hay. La tabla tendrá n + 1 filas (la fila 0 es «ninguna etapa»).
    n = len(etapas)
    # ▸ Crea la tabla llena de ceros: n + 1 filas y B + 1 columnas (una por cada peso, de 0 a B).
    #   Así la fila 0 ya queda en ceros: el caso base.
    dp = [[0] * (presupuesto + 1) for _ in range(n + 1)]

    # ▸ Recorre las etapas de la 1 a la n. Cada vuelta llena la fila i.
    for i in range(1, n + 1):
        # ▸ Costo de acelerar la etapa i. Se usa i − 1 porque en la lista la primera etapa es la
        #   posición 0.
        c = etapas[i - 1]["c"]
        # ▸ Ahorro de la etapa i. Si piden «la etapa cuesta distinto» o «ahorra distinto», es aquí
        #   (o mejor al inicio de resolver).
        d = etapas[i - 1]["d"]
        # ▸ Recorre cada cantidad de plata, de 0 a B. Cada vuelta llena la casilla (i, b).
        for b in range(presupuesto + 1):
            # ▸ Opción 1, NO acelerar: copia lo de arriba (lo mejor sin esta etapa, con la misma
            #   plata).
            dp[i][b] = dp[i - 1][b]
            # ▸ Opción 2, ¿acelerar? Se puede si cabe (c ≤ b) y conviene: lo mejor sin la etapa con
            #   b − c, más su ahorro d, supera lo que ya hay. ⟵ CAMBIO: aquí van las reglas de
            #   «quién se puede acelerar» (agregar condiciones con and).
            if c <= b and dp[i - 1][b - c] + d > dp[i][b]:
                # ▸ Guarda el valor de acelerar. ⟵ CAMBIO: aquí cambia «cuánto vale acelerar». Si se
                #   puede repetir la etapa, se lee de la misma fila: dp[i][b − c].
                dp[i][b] = dp[i - 1][b - c] + d

    # ▸ Devuelve la tabla. La respuesta (mejor ahorro) es dp[n][B], la última casilla.
    return dp


# ▸ Recibe la tabla llena y devuelve qué etapas se aceleraron.
def reconstruir(dp, etapas, presupuesto):
    """Recorre la tabla hacia atrás. Costo: O(n).

    Devuelve las etapas aceleradas (numeradas desde 1) y un paso de traza por
    etapa.
    """
    # ▸ Lista donde se van anotando las etapas elegidas.
    aceleradas = []
    pasos = []
    # ▸ Empieza con toda la plata: la última columna.
    b = presupuesto

    # ▸ Recorre las etapas de la última a la primera (de abajo hacia arriba en la tabla). ⟵ CAMBIO:
    #   Si una etapa se puede repetir, este for pasa a ser un while que no baja de fila cuando
    #   acelera.
    for i in range(len(etapas), 0, -1):
        # ▸ Lo mejor con las primeras i etapas y esta plata.
        con_i = dp[i][b]
        # ▸ Lo mejor SIN la etapa i (la casilla de arriba).
        sin_i = dp[i - 1][b]
        # ▸ Si son distintas, la etapa i sí se usó: se aceleró. Si son iguales, no. ⟵ CAMBIO: aquí
        #   se deciden los empates: para preferir acelerar, se pregunta si acelerar da ≥ con_i.
        acelerar = con_i != sin_i
        paso = {
            "etapa": i,
            "b": b,
            "DP[i][b]": con_i,
            "DP[i-1][b]": sin_i,
            "decision": "acelerar" if acelerar else "no acelerar",
        }
        # ▸ Si se aceleró la etapa i…
        if acelerar:
            # ▸ …se anota en la lista…
            aceleradas.append(i)
            # ▸ …y se descuenta su costo: la siguiente etapa se mira con la plata que queda.
            b -= etapas[i - 1]["c"]
        paso["presupuesto_restante"] = b
        pasos.append(paso)

    # ▸ Como se anotaron de la última a la primera, se da vuelta la lista para que quede en orden:
    #   [1, 3].
    aceleradas.reverse()
    # ▸ Devuelve las etapas elegidas (y la traza, que es solo para mostrar).
    return aceleradas, pasos


# ▸ La función que llaman la terminal y la web. ⟵ CAMBIO: Para cambiar los datos ANTES de resolver
#   (descuento, reserva), se hace aquí, en la primera línea.
def resolver(etapas, presupuesto):
    """Resuelve el caso y devuelve el resultado con su traza."""
    # ▸ Llena la tabla con las etapas y el presupuesto.
    dp = llenar_tabla(etapas, presupuesto)
    # ▸ Saca de la tabla cuáles etapas se aceleran.
    aceleradas, pasos = reconstruir(dp, etapas, presupuesto)

    # ▸ Duración sin acelerar: la suma de todos los t (las etapas van en fila).
    duracion_original = sum(etapa["t"] for etapa in etapas)
    # ▸ El mayor ahorro: la última casilla de la tabla.
    reduccion = dp[len(etapas)][presupuesto]
    # ▸ Lo gastado: la suma de los costos de las etapas aceleradas.
    costo_usado = sum(etapas[i - 1]["c"] for i in aceleradas)

    casillas = (len(etapas) + 1) * (presupuesto + 1)
    traza = {"casillas_tabla": casillas, "reconstruccion": pasos}
    if casillas < MAX_CASILLAS_TRAZA:
        traza["tabla"] = dp

    # ▸ El resultado que se muestra. ⟵ CAMBIO: Un dato nuevo para reportar (sobrante, porcentaje…)
    #   es una línea más aquí.
    return {
        # ▸ Qué etapas se aceleran.
        "etapas_aceleradas": aceleradas,
        # ▸ Cuánto se gastó.
        "costo_usado": costo_usado,
        # ▸ Cuánto había.
        "presupuesto": presupuesto,
        # ▸ Cuánto tiempo se ahorra.
        "reduccion": reduccion,
        # ▸ Cuánto duraba sin acelerar.
        "duracion_original": duracion_original,
        # ▸ Cuánto dura al final: original − ahorro.
        "duracion_final": duracion_original - reduccion,
        "traza": traza,
    }


# ---------------------------------------------------------------------------
# Conteo de operaciones línea por línea (Algoritmo 4 del informe)
# ---------------------------------------------------------------------------
#
# Numeración del Algoritmo 4, Aceleración-DP(t, c, d, B, n), con 22 líneas:
#
#    1  para b <- 0 hasta B                     12  b <- B; A* <- {}
#    2      DP[0][b] <- 0                       13  para i <- n hasta 1 descendiendo
#    3  fin para                                14      si DP[i][b] != DP[i-1][b]
#    4  para i <- 1 hasta n                     15          A* <- A* U {i}; b <- b - c_i
#    5      para b <- 0 hasta B                 16      fin si
#    6          DP[i][b] <- DP[i-1][b]          17  fin para
#    7          si c_i <= b y DP[i-1][b-c_i]    18  T <- 0
#                  + d_i > DP[i-1][b]           19  para i <- 1 hasta n
#    8              DP[i][b] <- DP[i-1][b-c_i]  20      T <- T + t_i
#                              + d_i            21  fin para
#    9          fin si                          22  devolver (T - DP[n][B], A*)
#   10      fin para
#   11  fin para
#
# Cada línea ejecutada cuenta 1. La condición de un "para" de m vueltas se
# evalúa m + 1 veces (la última es la que sale del ciclo). Las líneas
# "fin para" y "fin si" no cuentan. Sumando:
#
#   T(n, B) = 3nB + 9n + 2B + 9 + s + k
#
# donde s = veces que se ejecuta la línea 8 y k = etapas aceleradas.

# (línea, instrucción, fórmula de veces, función que da las veces esperadas)
LINEAS_ALGORITMO_4 = [
    (1, "para b <- 0 hasta B", "B+2", lambda n, B, s, k: B + 2),
    (2, "DP[0][b] <- 0", "B+1", lambda n, B, s, k: B + 1),
    (4, "para i <- 1 hasta n", "n+1", lambda n, B, s, k: n + 1),
    (5, "para b <- 0 hasta B", "n(B+2)", lambda n, B, s, k: n * (B + 2)),
    (6, "DP[i][b] <- DP[i-1][b]", "n(B+1)", lambda n, B, s, k: n * (B + 1)),
    (7, "si c_i <= b y DP[i-1][b-c_i]+d_i > DP[i-1][b]", "n(B+1)", lambda n, B, s, k: n * (B + 1)),
    (8, "DP[i][b] <- DP[i-1][b-c_i] + d_i", "s", lambda n, B, s, k: s),
    (12, "b <- B; A* <- {}", "1", lambda n, B, s, k: 1),
    (13, "para i <- n hasta 1 descendiendo", "n+1", lambda n, B, s, k: n + 1),
    (14, "si DP[i][b] != DP[i-1][b]", "n", lambda n, B, s, k: n),
    (15, "A* <- A* U {i}; b <- b - c_i", "k", lambda n, B, s, k: k),
    (18, "T <- 0", "1", lambda n, B, s, k: 1),
    (19, "para i <- 1 hasta n", "n+1", lambda n, B, s, k: n + 1),
    (20, "T <- T + t_i", "n", lambda n, B, s, k: n),
    (22, "devolver (T - DP[n][B], A*)", "1", lambda n, B, s, k: 1),
]


def formula_operaciones(n, presupuesto, s, k):
    """Valor de T(n, B) = 3nB + 9n + 2B + 9 + s + k."""
    B = presupuesto
    return 3 * n * B + 9 * n + 2 * B + 9 + s + k


def contar_por_linea(etapas, presupuesto):
    """Ejecuta el Algoritmo 4 contando cuántas veces corre cada línea.

    Es el mismo algoritmo que llenar_tabla + reconstruir + el cálculo de la
    duración, con un contador por línea. Devuelve un diccionario
    {número de línea: veces}.
    """
    n = len(etapas)
    B = presupuesto
    veces = {linea: 0 for linea, *_ in LINEAS_ALGORITMO_4}
    dp = [[0] * (B + 1) for _ in range(n + 1)]

    # Líneas 1-3: fila 0.
    for b in range(B + 1):
        veces[1] += 1
        dp[0][b] = 0
        veces[2] += 1
    veces[1] += 1  # la evaluación que sale del ciclo

    # Líneas 4-11: llenado.
    for i in range(1, n + 1):
        veces[4] += 1
        c = etapas[i - 1]["c"]
        d = etapas[i - 1]["d"]
        for b in range(B + 1):
            veces[5] += 1
            dp[i][b] = dp[i - 1][b]
            veces[6] += 1
            veces[7] += 1
            if c <= b and dp[i - 1][b - c] + d > dp[i - 1][b]:
                dp[i][b] = dp[i - 1][b - c] + d
                veces[8] += 1
        veces[5] += 1
    veces[4] += 1

    # Líneas 12-17: reconstrucción.
    b = B
    aceleradas = []
    veces[12] += 1
    for i in range(n, 0, -1):
        veces[13] += 1
        veces[14] += 1
        if dp[i][b] != dp[i - 1][b]:
            aceleradas.append(i)
            b -= etapas[i - 1]["c"]
            veces[15] += 1
    veces[13] += 1

    # Líneas 18-22: duración final.
    total = 0
    veces[18] += 1
    for i in range(1, n + 1):
        veces[19] += 1
        total += etapas[i - 1]["t"]
        veces[20] += 1
    veces[19] += 1
    _ = (total - dp[n][B], aceleradas)
    veces[22] += 1

    return veces


def contar_operaciones(etapas, presupuesto):
    """Cuenta las líneas ejecutadas del Algoritmo 4.

    Devuelve (ops, s, k): ops = total de líneas ejecutadas, s = veces que se
    ejecutó la línea 8 y k = número de etapas aceleradas (veces de la línea 15).
    """
    veces = contar_por_linea(etapas, presupuesto)
    return sum(veces.values()), veces[8], veces[15]


# ---------------------------------------------------------------------------
# Variante de memoria: dos filas de enteros + 1 bit de decisión por casilla
# ---------------------------------------------------------------------------

def resolver_dos_filas(etapas, presupuesto):
    """Misma solución que resolver, guardando solo dos filas de la tabla.

    Para reconstruir no hace falta la tabla completa: basta saber en qué
    casillas se ejecutó la línea 8 (se aceleró la etapa). Ese dato se guarda
    como 1 bit por casilla en un bytearray de n*(B+1) bits. La memoria baja de
    (n+1)(B+1) enteros a 2(B+1) enteros + n(B+1)/8 bytes. El tiempo sigue
    siendo O(n*B).
    """
    n = len(etapas)
    B = presupuesto
    ancho = B + 1
    decisiones = bytearray((n * ancho + 7) // 8)
    anterior = [0] * ancho
    actual = [0] * ancho

    for i in range(1, n + 1):
        c = etapas[i - 1]["c"]
        d = etapas[i - 1]["d"]
        base = (i - 1) * ancho
        for b in range(ancho):
            mejor = anterior[b]
            if c <= b and anterior[b - c] + d > mejor:
                mejor = anterior[b - c] + d
                pos = base + b
                decisiones[pos >> 3] |= 1 << (pos & 7)
            actual[b] = mejor
        anterior, actual = actual, anterior

    reduccion = anterior[B] if n else 0
    aceleradas = []
    b = B
    for i in range(n, 0, -1):
        pos = (i - 1) * ancho + b
        if decisiones[pos >> 3] >> (pos & 7) & 1:
            aceleradas.append(i)
            b -= etapas[i - 1]["c"]
    aceleradas.reverse()

    duracion_original = sum(etapa["t"] for etapa in etapas)
    return {
        "etapas_aceleradas": aceleradas,
        "costo_usado": sum(etapas[i - 1]["c"] for i in aceleradas),
        "presupuesto": presupuesto,
        "reduccion": reduccion,
        "duracion_original": duracion_original,
        "duracion_final": duracion_original - reduccion,
    }
