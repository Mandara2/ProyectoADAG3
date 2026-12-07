"""Variante «etapas en paralelo» (enunciado §4.4, viñeta 3).

El flujo es un grafo acíclico dirigido (DAG): n etapas y m aristas de
precedencia (u, v) = «v empieza cuando termina u». La duración del flujo es
la de la ruta más larga. Acelerar la etapa i cuesta c_i y le quita d_i.

Cada función sigue docs/PSEUDOCODIGO.md:
  orden_topologico   sección 9  (Kahn),           T = 8n + 5m + 7
  ruta_mas_larga     sección 10 (DP en el orden),  T = 5n + 2m + 3 + w + y
  dag_exacto         sección 11, O(2^n·(n+m)), solo con n <= 18
  ruta_critica       sección 10, la lexicográficamente menor, Θ(n + m)
  dag_heuristica     sección 11, O(n·(n+m))

Las funciones contar_orden y contar_ruta son las mismas con un contador por
línea (separadas, para que medir el tiempo no pague los contadores).

Formato interno (lo arma lectura.validar_dag):
  {"id", "B", "etapas": [{"id","t","c","d"}], "aristas": [[u_id, v_id]]}
Internamente las etapas son 0..n-1 en el orden del archivo y suc[v] es la
lista de sucesores de v en el orden en que aparecen las aristas.
"""

from collections import deque
from fractions import Fraction

MAX_ETAPAS_EXACTO = 18


class HayCiclo(ValueError):
    """El grafo tiene un ciclo; .etapas son los índices que quedaron en él."""

    def __init__(self, etapas, nombres=None):
        self.etapas = etapas
        texto = ", ".join(nombres) if nombres else ", ".join(str(i + 1) for i in etapas)
        super().__init__(f"el grafo tiene un ciclo: no se pueden ordenar las etapas {texto}")


def sucesores(caso):
    """suc[v] = índices de los sucesores de v. Costo: O(n + m)."""
    indice = {e["id"]: i for i, e in enumerate(caso["etapas"])}
    suc = [[] for _ in caso["etapas"]]
    for u, v in caso["aristas"]:
        suc[indice[u]].append(indice[v])
    return suc


# ---------------------------------------------------------------------------
# Sección 9: orden topológico (Kahn)
# ---------------------------------------------------------------------------

def orden_topologico(n, suc):
    """Devuelve el orden L (lista de índices). Lanza HayCiclo si no existe."""
    grado = [0] * n                            # línea 1
    q = deque(); orden = []                    # línea 2
    for v in range(n):                         # línea 3
        for u in suc[v]:                       # línea 4
            grado[u] += 1                      # línea 5
    for v in range(n):                         # línea 6
        if grado[v] == 0:                      # línea 7
            q.append(v)                        # línea 8
    while q:                                   # línea 9
        v = q.popleft(); orden.append(v)       # línea 10
        for u in suc[v]:                       # línea 11
            grado[u] -= 1                      # línea 12
            if grado[u] == 0:                  # línea 13
                q.append(u)                    # línea 14
    if len(orden) < n:                         # línea 15
        raise HayCiclo([v for v in range(n) if grado[v] > 0])
    return orden                               # línea 16


LINEAS_ORDEN = [
    (1, "crear grado[1..n] en 0", "1", lambda n, m, q: 1),
    (2, "Q <- cola vacía; L <- lista vacía", "1", lambda n, m, q: 1),
    (3, "para v <- 1 hasta n", "n+1", lambda n, m, q: n + 1),
    (4, "para cada u en suc[v]", "m+n", lambda n, m, q: m + n),
    (5, "grado[u] <- grado[u] + 1", "m", lambda n, m, q: m),
    (6, "para v <- 1 hasta n", "n+1", lambda n, m, q: n + 1),
    (7, "si grado[v] = 0", "n", lambda n, m, q: n),
    (8, "agregar v al final de Q", "z", lambda n, m, q: q["z"]),
    (9, "mientras Q no esté vacía", "n+1", lambda n, m, q: n + 1),
    (10, "v <- sacar de Q; agregar v a L", "n", lambda n, m, q: n),
    (11, "para cada u en suc[v]", "m+n", lambda n, m, q: m + n),
    (12, "grado[u] <- grado[u] - 1", "m", lambda n, m, q: m),
    (13, "si grado[u] = 0", "m", lambda n, m, q: m),
    (14, "agregar u al final de Q", "n-z", lambda n, m, q: n - q["z"]),
    (15, "si |L| < n devolver «hay un ciclo»", "1", lambda n, m, q: 1),
    (16, "devolver L", "1", lambda n, m, q: 1),
]


def formula_orden(n, m):
    """T_orden(n, m) = 8n + 5m + 7 (grafo sin ciclos)."""
    return 8 * n + 5 * m + 7


def contar_orden(n, suc):
    """orden_topologico con un contador por línea.

    Devuelve (orden, veces, z) con z = fuentes (etapas sin predecesoras).
    Lanza HayCiclo igual que orden_topologico.
    """
    v_ = {linea: 0 for linea, *_ in LINEAS_ORDEN}
    grado = [0] * n; v_[1] += 1
    q = deque(); orden = []; v_[2] += 1
    for v in range(n):
        v_[3] += 1
        for u in suc[v]:
            v_[4] += 1
            grado[u] += 1; v_[5] += 1
        v_[4] += 1
    v_[3] += 1
    for v in range(n):
        v_[6] += 1
        v_[7] += 1
        if grado[v] == 0:
            q.append(v); v_[8] += 1
    v_[6] += 1
    z = v_[8]
    while True:
        v_[9] += 1
        if not q:
            break
        v = q.popleft(); orden.append(v); v_[10] += 1
        for u in suc[v]:
            v_[11] += 1
            grado[u] -= 1; v_[12] += 1
            v_[13] += 1
            if grado[u] == 0:
                q.append(u); v_[14] += 1
        v_[11] += 1
    v_[15] += 1
    if len(orden) < n:
        raise HayCiclo([v for v in range(n) if grado[v] > 0])
    v_[16] += 1
    return orden, v_, z


# ---------------------------------------------------------------------------
# Sección 10: ruta más larga (programación dinámica sobre el orden)
# ---------------------------------------------------------------------------

# ▸ Calcula cuánto dura el proceso (el camino más largo) recorriendo las etapas en orden. Es una PD.
def ruta_mas_larga(orden, suc, t):
    """ini[v] = momento más temprano en que v puede empezar.

    Devuelve (duracion, ultima, prev, fin): duracion = máximo fin[v], ultima =
    la primera etapa en el orden con fin = duracion, prev[v] = predecesora de
    # ▸ Termina = empieza + dura. ⟵ CAMBIO: Si una etapa tuviera un tiempo extra propio, se suma
    #   aquí.
    v en una ruta más larga hasta v (-1 si ninguna) y fin[v] = ini[v] + t[v].
    La ruta crítica que se reporta NO sale de prev (las comparaciones
    estrictas dejan «la primera en el orden», que no siempre es la
    lexicográficamente menor): la arma ruta_critica en una pasada aparte, así
    que esta función y su conteo por línea no cambian.
    """
    # ▸ Cuántas etapas hay.
    n = len(orden)
    # ▸ ini[v] = cuándo puede empezar v; fin[v] = cuándo termina; mejor = la duración total; prev y
    #   ultima sirven para reconstruir el camino.
    ini = [0] * n; prev = [-1] * n; fin = [0] * n; mejor = 0; ultima = -1   # línea 1
    # ▸ Recorre las etapas en orden topológico: cuando llega a una, todas sus anteriores ya están
    #   calculadas.
    for k in range(n):                                     # línea 2
        # ▸ La etapa de este paso.
        v = orden[k]                                       # línea 3
        fin[v] = ini[v] + t[v]                             # línea 4
        # ▸ Si esta etapa termina más tarde que todas las vistas…
        if fin[v] > mejor or ultima == -1:                 # línea 5
            # ▸ …su fin es la duración actual del proceso.
            mejor = fin[v]; ultima = v                     # línea 6
        # ▸ Para cada etapa u que va después de v…
        for u in suc[v]:                                   # línea 7
            # ▸ …si v termina después de lo que u tenía como inicio… ⟵ CAMBIO: Una espera entre
            #   etapas: fin[v] + 1 > ini[u].
            if fin[v] > ini[u]:                            # línea 8
                # ▸ …u no puede empezar antes de que termine v: se corre su inicio y se recuerda que
                #   viene de v. ⟵ CAMBIO: Con espera: ini[u] = fin[v] + 1.
                ini[u] = fin[v]; prev[u] = v               # línea 9
    # ▸ Devuelve la duración total (y lo necesario para armar el camino y los horarios).
    return mejor, ultima, prev, fin                        # línea 10


LINEAS_RUTA = [
    (1, "crear ini, prev, fin; mejor <- 0; u* <- ninguna", "1", lambda n, m, q: 1),
    (2, "para k <- 1 hasta n", "n+1", lambda n, m, q: n + 1),
    (3, "v <- L[k]", "n", lambda n, m, q: n),
    (4, "fin[v] <- ini[v] + t[v]", "n", lambda n, m, q: n),
    (5, "si u* = ninguna o fin[v] > mejor", "n", lambda n, m, q: n),
    (6, "mejor <- fin[v]; u* <- v", "y", lambda n, m, q: q["y"]),
    (7, "para cada u en suc[v]", "m+n", lambda n, m, q: m + n),
    (8, "si fin[v] > ini[u]", "m", lambda n, m, q: m),
    (9, "ini[u] <- fin[v]; prev[u] <- v", "w", lambda n, m, q: q["w"]),
    (10, "devolver (mejor, u*, prev)", "1", lambda n, m, q: 1),
]


def formula_ruta(n, m, w, y):
    """T_ruta(n, m) = 5n + 2m + 3 + w + y, con w <= m y 1 <= y <= n (si n >= 1)."""
    return 5 * n + 2 * m + 3 + w + y


def contar_ruta(orden, suc, t):
    """ruta_mas_larga con un contador por línea. Devuelve (resultado, veces, w, y)."""
    n = len(orden)
    v_ = {linea: 0 for linea, *_ in LINEAS_RUTA}
    ini = [0] * n; prev = [-1] * n; fin = [0] * n; mejor = 0; ultima = -1; v_[1] += 1
    for k in range(n):
        v_[2] += 1
        v = orden[k]; v_[3] += 1
        fin[v] = ini[v] + t[v]; v_[4] += 1
        v_[5] += 1
        if fin[v] > mejor or ultima == -1:
            mejor = fin[v]; ultima = v; v_[6] += 1
        for u in suc[v]:
            v_[7] += 1
            v_[8] += 1
            if fin[v] > ini[u]:
                ini[u] = fin[v]; prev[u] = v; v_[9] += 1
        v_[7] += 1
    v_[2] += 1
    v_[10] += 1
    return (mejor, ultima, prev, fin), v_, v_[9], v_[6]


def ruta_critica(orden, suc, t, ids):
    """La ruta crítica lexicográficamente menor, como lista de índices. Θ(n + m).

    Una ruta va de una etapa sin predecesoras a una sin sucesoras. Entre las
    de duración máxima (la que da ruta_mas_larga) devuelve la de menor
    secuencia de ids, comparada elemento por elemento (guía de la segunda
    entrega). Es una pasada aparte que no toca ruta_mas_larga ni su conteo.

    Se recorre el orden topológico al revés: cola[v] = t[v] + máx cola[u]
    sobre las sucesoras u de v es la ruta más larga que empieza en v, y sig[v]
    es la sucesora que la logra; si varias empatan, la de menor id. Dos
    sucesoras distintas tienen ids distintos, así que comparar sus colas
    lexicográficamente se decide en el primer id: por eso basta elegir la de
    menor id para quedarse con la cola lexicográficamente menor. La ruta
    empieza en la etapa sin predecesoras de mayor cola (empate: menor id).
    Cada arista se mira una vez y cada etapa dos: Θ(n + m).
    """
    n = len(orden)
    cola = [0] * n; sig = [-1] * n; tiene_pred = [False] * n

    def gana(u, v):            # u le gana a v: más larga o, si empatan, menor id
        return v == -1 or cola[u] > cola[v] or (cola[u] == cola[v] and ids[u] < ids[v])

    for v in reversed(orden):
        mejor = -1
        for u in suc[v]:
            tiene_pred[u] = True
            if gana(u, mejor):
                mejor = u
        sig[v] = mejor
        cola[v] = t[v] + (cola[mejor] if mejor != -1 else 0)
    inicio = -1
    for v in range(n):
        if not tiene_pred[v] and gana(v, inicio):
            inicio = v
    ruta = []
    v = inicio
    while v != -1:
        ruta.append(v)
        v = sig[v]
    return ruta


def contar_por_linea(caso):
    """Cuenta las líneas de las secciones 9 y 10 con las duraciones originales.

    Devuelve {"veces_orden", "veces_ruta", "n", "m", "z", "w", "y",
    "total_orden", "total_ruta", "formula_orden", "formula_ruta", "total",
    "cota_inferior" (13n+7m+10), "cota_superior" (14n+8m+10), "coincide"}.
    """
    n, m = len(caso["etapas"]), len(caso["aristas"])
    suc = sucesores(caso)
    orden, veces_o, z = contar_orden(n, suc)
    _, veces_r, w, y = contar_ruta(orden, suc, [e["t"] for e in caso["etapas"]])
    q_o, q_r = {"z": z}, {"w": w, "y": y}
    por_linea = (all(f(n, m, q_o) == veces_o[l] for l, _, _, f in LINEAS_ORDEN)
                 and all(f(n, m, q_r) == veces_r[l] for l, _, _, f in LINEAS_RUTA))
    total_o, total_r = sum(veces_o.values()), sum(veces_r.values())
    total = total_o + total_r
    inferior, superior = 13 * n + 7 * m + 10, 14 * n + 8 * m + 10
    coincide = (por_linea and total_o == formula_orden(n, m) and total_r == formula_ruta(n, m, w, y)
                and inferior <= total <= superior)
    return {"veces_orden": veces_o, "veces_ruta": veces_r, "n": n, "m": m, "z": z, "w": w, "y": y,
            "total_orden": total_o, "total_ruta": total_r,
            "formula_orden": formula_orden(n, m), "formula_ruta": formula_ruta(n, m, w, y),
            "total": total, "cota_inferior": inferior, "cota_superior": superior, "coincide": coincide}


# ---------------------------------------------------------------------------
# Sección 11: exacto por enumeración y heurística de la ruta crítica
# ---------------------------------------------------------------------------

def _duraciones(etapas, aceleradas):
    return [e["t"] - e["d"] if i in aceleradas else e["t"] for i, e in enumerate(etapas)]


def duracion(caso, aceleradas, orden=None, suc=None):
    """Duración del flujo acelerando el conjunto de índices dado. O(n + m)."""
    if suc is None:
        suc = sucesores(caso)
    if orden is None:
        orden = orden_topologico(len(caso["etapas"]), suc)
    return ruta_mas_larga(orden, suc, _duraciones(caso["etapas"], set(aceleradas)))[0]


def _ids(caso, indices):
    return [caso["etapas"][i]["id"] for i in indices]


def dag_exacto(caso):
    """Revisa los 2^n subconjuntos de etapas; entre los que caben en B se queda
    con el de menor duración (empate: menor costo; luego el primero en orden de
    máscara). Costo: O(2^n·(n+m)). Solo con n <= 18.

    Devuelve {"aceleradas" (ids), "indices", "costo", "duracion",
    "duracion_original", "ruta_critica" (ids), "revisados", "caben"}.
    """
    etapas, B = caso["etapas"], caso["B"]
    n = len(etapas)
    if n > MAX_ETAPAS_EXACTO:
        raise ValueError(f"exacto con n = {n} > {MAX_ETAPAS_EXACTO}")
    suc = sucesores(caso)
    orden = orden_topologico(n, suc)                       # línea 1
    t = [e["t"] for e in etapas]
    rapido = [e["t"] - e["d"] for e in etapas]
    costo_de = [0] * (1 << n)
    mejor = None; mejor_dur = mejor_costo = None           # línea 2
    caben = 0
    for s in range(1 << n):                                # línea 3
        if s:
            j = (s & -s).bit_length() - 1
            costo_de[s] = costo_de[s & (s - 1)] + etapas[j]["c"]
        if costo_de[s] <= B:                               # línea 4
            caben += 1
            tt = [rapido[i] if s >> i & 1 else t[i] for i in range(n)]
            dur = ruta_mas_larga(orden, suc, tt)[0]        # línea 5
            if (mejor is None or dur < mejor_dur
                    or (dur == mejor_dur and costo_de[s] < mejor_costo)):   # línea 6
                mejor, mejor_dur, mejor_costo = s, dur, costo_de[s]         # línea 7
    indices = [i for i in range(n) if mejor >> i & 1]
    tt = _duraciones(etapas, set(indices))
    ids = [e["id"] for e in etapas]
    return {                                               # línea 8
        "aceleradas": _ids(caso, indices),
        "indices": [i + 1 for i in indices],
        "costo": mejor_costo,
        "duracion": mejor_dur,
        "duracion_original": ruta_mas_larga(orden, suc, t)[0],
        "ruta_critica": _ids(caso, ruta_critica(orden, suc, tt, ids)),
        "revisados": 1 << n,
        "caben": caben,
    }


# ▸ Responde: ¿la etapa i le gana a la etapa j como candidata? ⟵ CAMBIO: Todo cambio de criterio o
#   desempate de la heurística va en esta función.
def _mejor_razon(etapas, i, j):
    """True si la etapa i le gana a la j como candidata de la heurística.

    Orden de desempate (guía de la segunda entrega, variantes 3 y 4):
      1. mayor razón d_i/c_i (sin decimales: productos cruzados; c = 0 cuenta
         como razón infinita, y dos razones infinitas empatan);
      2. si empatan, mayor d_i;
      3. si empatan, menor índice de etapa (orden del archivo).
    """
    # ▸ Costos y ahorros de las dos etapas que se comparan.
    ci, cj, di, dj = etapas[i]["c"], etapas[j]["c"], etapas[i]["d"], etapas[j]["d"]
    # ▸ Caso especial: alguna cuesta 0 (su razón d/c sería infinita).
    if ci == 0 or cj == 0:
        # ▸ Si solo una cuesta 0…
        if ci != cj:
            # ▸ …gana la que cuesta 0 (razón infinita).
            return ci == 0                     # solo una es infinita
        # ▸ Si las dos cuestan 0, empatan en la razón.
        izquierda = derecha = 0                # las dos infinitas: empatan
    # ▸ Si ninguna cuesta 0…
    else:
        # ▸ …se compara d_i/c_i contra d_j/c_j multiplicando en cruz (d_i·c_j contra d_j·c_i), sin
        #   decimales.
        izquierda, derecha = di * cj, dj * ci
    # ▸ 1.º criterio: si las razones son distintas…
    if izquierda != derecha:
        # ▸ …gana la de mayor ahorro por peso (d/c). ⟵ CAMBIO: Para usar otro criterio (por ejemplo,
        #   solo mayor d), se cambia desde aquí.
        return izquierda > derecha
    # ▸ 2.º criterio, si empatan en d/c…
    if di != dj:
        # ▸ …gana la que ahorra más.
        return di > dj
    # ▸ 3.º, si también empatan en d: gana la de menor índice (la que aparece antes en el archivo).
    #   ⟵ CAMBIO: Con i > j ganaría la de mayor índice.
    return i < j


def _texto_razon(e):
    if e["c"] == 0:
        return f"{e['d']}/0 = inf"
    r = Fraction(e["d"], e["c"])
    return f"{e['d']}/{e['c']} = {float(r):.3f}"


# ▸ La heurística voraz del grafo: acelerar, vuelta por vuelta, la mejor etapa de la ruta crítica.
def dag_heuristica(caso, con_traza=True, regla=None, opcion=1, mitad=None):
    """En cada paso recalcula la ruta crítica (la lexicográficamente menor si
    hay varias de duración máxima; ver ruta_critica) y acelera, entre sus
    etapas aún no aceleradas con d > 0 que caben en el presupuesto restante,
    la de mayor d/c; si empatan, la de mayor d, y si también empatan, la de
    menor índice de etapa (ver _mejor_razon). Para cuando ninguna cabe.

    Cada paso cuesta O(n + m) (ruta más larga, ruta crítica y candidatas) y
    hay a lo sumo n + 1 pasos (cada uno acelera una etapa distinta):
    O(n·(n+m)). El orden topológico se calcula una vez.

    Devuelve {"aceleradas" (ids, en el orden en que se eligieron), "indices",
    "costo", "duracion", "duracion_original", "ruta_critica", "pasos"}. Cada
    paso: "paso", "ruta_critica" (ids), "duracion", "candidatas"
    ({id: "d/c"}), "elegida" (id o None), "presupuesto_restante".
    """
    # Sustentación
    if regla is None:
        # Regla 1: la heurística normal y después intento cambiar etapas.
        r1 = dag_heuristica(caso, con_traza, regla=1)

        # Regla 2: un plan con la mejor etapa y otro con la segunda mejor.
        plan_a = dag_heuristica(caso, con_traza, regla=0, opcion=1)
        plan_b = dag_heuristica(caso, con_traza, regla=0, opcion=2)
        r2 = plan_a if plan_a["duracion"] <= plan_b["duracion"] else plan_b

        # Regla 3: parto las etapas en dos mitades y corro la heurística en cada una.
        n = len(caso["etapas"])
        mitad_1 = dag_heuristica(caso, con_traza, regla=0, mitad=range(0, n // 2))
        mitad_2 = dag_heuristica(caso, con_traza, regla=0, mitad=range(n // 2, n))
        r3 = mitad_1 if mitad_1["duracion"] <= mitad_2["duracion"] else mitad_2

        # Me quedo con la de menor duración.
        mejor_plan = r1
        if r2["duracion"] < mejor_plan["duracion"]:
            mejor_plan = r2
        if r3["duracion"] < mejor_plan["duracion"]:
            mejor_plan = r3

        # Guardo lo que dio cada regla para poder mostrarlo.
        mejor_plan["reglas"] = {
            "regla 1": {"aceleradas": r1["aceleradas"], "duracion": r1["duracion"]},
            "regla 2": {"aceleradas": r2["aceleradas"], "duracion": r2["duracion"]},
            "regla 3": {"aceleradas": r3["aceleradas"], "duracion": r3["duracion"]},
        }
        return mejor_plan

    # ▸ Las etapas y el presupuesto.
    etapas, B = caso["etapas"], caso["B"]
    # ▸ Cuántas etapas hay.
    n = len(etapas)
    # ▸ Para cada etapa, la lista de las que van después de ella (sale de las flechas).
    suc = sucesores(caso)
    # ▸ Ordena las etapas para que ninguna aparezca antes que una de la que depende (Kahn).
    orden = orden_topologico(n, suc)
    # ▸ La duración actual de cada etapa; se va acortando al acelerar.
    tt = [e["t"] for e in etapas]
    # ▸ La plata que queda.
    resto = B
    # ▸ Las etapas aceleradas, en el orden en que se eligieron.
    aceleradas = []
    # ▸ Para saber rápido si una etapa ya se aceleró.
    elegida_set = set()
    pasos = []
    duracion_original = None
    ids = [e["id"] for e in etapas]
    # ▸ Cada vuelta acelera una etapa, hasta que no quepa ninguna.
    while True:
        # ▸ La duración actual del proceso (el camino más largo).
        dur = ruta_mas_larga(orden, suc, tt)[0]
        if duracion_original is None:
            duracion_original = dur
        # ▸ Las etapas de ese camino más largo (si hay empate, el alfabéticamente menor).
        ruta = ruta_critica(orden, suc, tt, ids)
        # ▸ Las candidatas salen SOLO de la ruta crítica… ⟵ CAMBIO: Para dejar elegir cualquier
        #   etapa: for i in range(n).
        candidatas = [i for i in ruta
                      # ▸ …que no estén aceleradas, que ahorren algo (d > 0) y que quepan en la
                      #   plata que queda. ⟵ CAMBIO: Reglas nuevas de quién puede ser candidata van
                      #   aquí.
                      if (mitad is None or i in mitad)   # regla 3: solo etapas de mi mitad
                      and i not in elegida_set and etapas[i]["d"] > 0 and etapas[i]["c"] <= resto]
        # ▸ Empieza sin ganadora.
        mejor = None
        segundo = None   # regla 2: también guardo la segunda mejor
        # ▸ Revisa cada candidata…
        for i in candidatas:
            # ▸ …y se queda con la que gane según _mejor_razon (mayor d/c, luego mayor d, luego
            #   menor índice).
            if mejor is None or _mejor_razon(etapas, i, mejor):
                # ▸ Nueva ganadora.
                segundo = mejor   # la que era la mejor pasa a ser la segunda
                mejor = i
            elif segundo is None or _mejor_razon(etapas, i, segundo):
                segundo = i
        # Regla 2: en el plan B acelero la segunda mejor.
        if opcion == 2 and segundo is not None:
            mejor = segundo
        if con_traza:
            pasos.append({
                "paso": len(pasos) + 1,
                "ruta_critica": _ids(caso, ruta),
                # ▸ La duración final.
                "duracion": dur,
                "candidatas": {etapas[i]["id"]: _texto_razon(etapas[i]) for i in candidatas},
                "elegida": etapas[mejor]["id"] if mejor is not None else None,
                "presupuesto_restante": resto - etapas[mejor]["c"] if mejor is not None else resto,
            })
        # ▸ Si no hubo ninguna candidata…
        if mejor is None:
            # ▸ …se termina: ya no cabe nada.
            break
        # ▸ Se anota la ganadora…
        aceleradas.append(mejor)
        # ▸ …se marca como acelerada…
        elegida_set.add(mejor)
        # ▸ …se paga su costo…
        resto -= etapas[mejor]["c"]
        # ▸ …y su duración baja a t − d. En la siguiente vuelta se recalcula el camino más largo con
        #   esta duración nueva.
        tt[mejor] = etapas[mejor]["t"] - etapas[mejor]["d"]
    # Regla 1: cambio una etapa acelerada por otra de la ruta crítica.
    # Si cabe en B y la duración baja, me quedo con el cambio y vuelvo a intentar.
    if regla == 1:
        hubo_cambio = True
        while hubo_cambio:
            hubo_cambio = False
            for sale in aceleradas:
                for entra in ruta:
                    if entra in aceleradas or etapas[entra]["d"] == 0:
                        continue
                    nuevas = [entra if x == sale else x for x in aceleradas]
                    costo_nuevo = sum(etapas[x]["c"] for x in nuevas)
                    if costo_nuevo <= B and duracion(caso, nuevas) < dur:
                        aceleradas = nuevas
                        resto = B - costo_nuevo
                        tt = _duraciones(etapas, set(aceleradas))
                        dur = ruta_mas_larga(orden, suc, tt)[0]
                        ruta = ruta_critica(orden, suc, tt, ids)
                        hubo_cambio = True
                        break
                if hubo_cambio:
                    break
    # ▸ El resultado.
    return {
        # ▸ Los nombres de las etapas aceleradas.
        "aceleradas": _ids(caso, aceleradas),
        "indices": [i + 1 for i in aceleradas],
        # ▸ Lo gastado: lo que había menos lo que quedó.
        "costo": B - resto,
        "duracion": dur,
        "duracion_original": duracion_original,
        "ruta_critica": _ids(caso, ruta),
        "pasos": pasos,
    }


# ---------------------------------------------------------------------------
# Comprobaciones independientes (no usan el orden topológico)
# ---------------------------------------------------------------------------

def ruta_exhaustiva(caso, aceleradas=()):
    """Duración del flujo probando todos los caminos desde cada etapa (búsqueda
    en profundidad sin memoria). Exponencial en el peor caso: solo para grafos
    pequeños. Sirve para comprobar ruta_mas_larga."""
    suc = sucesores(caso)
    tt = _duraciones(caso["etapas"], set(aceleradas))
    mejor = 0

    def recorrer(v, acumulado):
        nonlocal mejor
        acumulado += tt[v]
        mejor = max(mejor, acumulado)
        for u in suc[v]:
            recorrer(u, acumulado)

    for v in range(len(tt)):
        recorrer(v, 0)
    return mejor


def es_cadena(caso):
    """True si las aristas forman una sola cadena e1 -> e2 -> ... -> en en el
    orden del archivo (así el caso equivale a uno de la Parte 1)."""
    ids = [e["id"] for e in caso["etapas"]]
    return [tuple(a) for a in caso["aristas"]] == list(zip(ids, ids[1:]))
