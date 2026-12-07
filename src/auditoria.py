"""Cobertura mínima de auditoría (Parte 2, Definición 4.3.1).

Hay n interacciones candidatas y r categorías de riesgo. Cada interacción, si
se audita, cubre un subconjunto de categorías. Se busca el menor número de
interacciones que cubra todas las categorías (Set Cover, NP-difícil).

Cada función sigue el pseudocódigo de docs/PSEUDOCODIGO.md:
  factibilidad  sección 3, O(n·r)
  voraz         sección 4, O(n·r·mín(n, r)), usa a lo sumo H(d) veces el óptimo
  fuerza_bruta  sección 5, O(2^n·n·r), solo con n <= 20
  voraz_ponderado          sección 6, variante con costo a_j por interacción
  fuerza_bruta_ponderada   sección 7, O(2^n), solo con n <= 20

Formato interno (lo arma lectura.py):
  categorias    lista de nombres, por ejemplo ["S", "P", "F"]
  interacciones lista de {"id": "I1", "cubre": ["S", "P"]}, y en la variante
                ponderada cada una trae además "costo" (entero >= 0)
"""

from fractions import Fraction
from itertools import combinations

# Con más interacciones, 2^n subconjuntos ya son demasiados.
MAX_INTERACCIONES_FUERZA_BRUTA = 20


class NoFactible(ValueError):
    """Alguna categoría no la cubre ninguna interacción."""


# ---------------------------------------------------------------------------
# Factibilidad (sección 3)
# ---------------------------------------------------------------------------

# ▸ ¿Se puede cubrir todo? Devuelve las categorías que nadie cubre.
def factibilidad(categorias, interacciones):
    """Devuelve las categorías que ninguna interacción cubre. Costo: O(n·r).

    Más preciso: O(n + r + Σ|cubre_j|), y Σ|cubre_j| <= n·r.
    Lista vacía = el caso es factible.
    """
    # ▸ Para cada categoría, ¿alguien la cubre?
    cubierta = {}
    # ▸ Al inicio, ninguna está cubierta…
    for c in categorias:                       # líneas 1-2
        # ▸ …⟵ CAMBIO: Para «al menos 2 veces» sería un contador: cubierta[c] = 0.
        cubierta[c] = False
    # ▸ Recorre todas las interacciones…
    for inter in interacciones:                # líneas 3-5
        # ▸ …y las categorías que cubre cada una…
        for c in inter["cubre"]:
            # ▸ …y las marca como cubiertas. ⟵ CAMBIO: Con contador: cubierta[c] += 1.
            cubierta[c] = True
    # ▸ Aquí se juntan las que nadie cubre.
    faltantes = []                             # línea 6
    # ▸ Revisa cada categoría…
    for c in categorias:                       # líneas 7-9
        # ▸ …si quedó sin cubrir… ⟵ CAMBIO: Con contador: if cubierta[c] < 2.
        if not cubierta[c]:
            # ▸ …se anota.
            faltantes.append(c)
    # ▸ Lista vacía = el caso es factible.
    return faltantes                           # línea 10


# ---------------------------------------------------------------------------
# Voraz (sección 4)
# ---------------------------------------------------------------------------

def voraz(categorias, interacciones, con_traza=True):
    """Voraz de cobertura: en cada vuelta elige la interacción que cubre más
    categorías que todavía faltan; en un empate gana la de menor índice.

    Costo: O(n·r·mín(n, r)). Hay a lo sumo mín(n, r) vueltas y cada una revisa
    las n interacciones con O(r) por interacción.

    Devuelve {"elegidas": [ids], "indices": [j desde 1], "pasos": [...]}.
    Cada paso de la traza tiene: las categorías que faltan al empezar, el aporte
    de cada interacción no elegida, la elegida, su aporte y si hubo empate.
    Con con_traza=False no guarda los pasos (se usa para medir el tiempo).
    Lanza NoFactible si el caso no es factible.
    """
    return _voraz(categorias, interacciones, con_traza, ponderado=False)


def voraz_ponderado(categorias, interacciones, con_traza=True):
    """Voraz de cobertura ponderada (variante 1, sección 6 de PSEUDOCODIGO.md):
    en cada vuelta elige la interacción de menor costo por categoría nueva,
    a_j / nuevas_j, sin decimales (productos cruzados); ignora las que no
    aportan nada y en un empate gana la de menor índice.

    Es el mismo algoritmo que voraz; solo cambia la línea 14 por
      si nuevas > 0 y (mejor = 0 o a[j]·maxNuevas < a[mejor]·nuevas)
    Costo: O(n·r·mín(n, r)), igual que voraz (la línea 14 sigue siendo O(1)).
    Usa a lo sumo H(d) veces el costo óptimo (Chvátal, 1979).

    Cada interacción debe traer "costo". Devuelve lo mismo que voraz más
    "costo_total"; cada paso de la traza trae además "razones" (costo/nuevas
    de cada candidata) y "costo" de la elegida.
    """
    if any("costo" not in inter for inter in interacciones):
        raise ValueError("voraz_ponderado: todas las interacciones deben traer 'costo'")
    resultado = _voraz(categorias, interacciones, con_traza, ponderado=True)
    resultado["costo_total"] = sum(interacciones[j - 1]["costo"] for j in resultado["indices"])
    return resultado


# ▸ Responde: ¿la interacción j le quita el puesto a la campeona actual (mejor)? ⟵ CAMBIO: Casi todo
#   cambio del voraz va en esta función.
def _mejora(ponderado, interacciones, j, aporte, mejor, mejor_aporte):
    """Línea 14 del pseudocódigo. mejor = -1 significa «ninguna todavía»."""
    # ▸ Rama de Auditar (sin costos).
    if not ponderado:
        # ▸ Gana j si cubre MÁS categorías nuevas que la campeona. Con > estricto, en un empate se
        #   queda la campeona (la de menor índice). ⟵ CAMBIO: Con >= ganaría la de mayor índice.
        return aporte > mejor_aporte
    # ▸ Rama de Ponderada (con costos). j tiene que aportar algo nuevo…
    return aporte > 0 and (
        # ▸ …y gana si todavía no hay campeona (−1 = ninguna)…
        mejor == -1
        # ▸ …o si su costo ÷ nuevas es menor que el de la campeona. Se multiplica en cruz para no
        #   dividir: costo_j · aporte_mejor < costo_mejor · aporte_j. ⟵ CAMBIO: Otro criterio con
        #   costos se cambia aquí; con <= el empate lo gana la de mayor índice.
        or interacciones[j]["costo"] * mejor_aporte < interacciones[mejor]["costo"] * aporte
    )


def _empata(ponderado, interacciones, j, aporte, mejor, mejor_aporte):
    """Solo para la traza: j empata con la mejor y pierde por índice mayor."""
    if aporte == 0 or mejor == -1:
        return False
    if not ponderado:
        return aporte == mejor_aporte
    return interacciones[j]["costo"] * mejor_aporte == interacciones[mejor]["costo"] * aporte


# ▸ El voraz completo. ponderado=False es Auditar, True es Ponderada.
def _voraz(categorias, interacciones, con_traza, ponderado):
    # ▸ Primero revisa que cada categoría la cubra alguien.
    faltantes = factibilidad(categorias, interacciones)
    # ▸ Si alguna no la cubre nadie…
    if faltantes:
        # ▸ …no hay solución: se detiene con «nadie cubre: …».
        raise NoFactible(f"nadie cubre: {', '.join(faltantes)}")

    # ▸ Cuántas interacciones hay.
    n = len(interacciones)
    # ▸ Contador de categorías que faltan por cubrir. ⟵ CAMBIO: Para «cubrir 2 veces» sería 2 ·
    #   len(categorias).
    faltan = len(categorias)                   # línea 1
    # ▸ Las interacciones elegidas, en orden.
    elegidas = []
    # ▸ Diccionario: para cada categoría, ¿todavía falta?
    falta = {}
    # ▸ Al inicio, todas faltan…
    for c in categorias:                       # líneas 2-3
        # ▸ …⟵ CAMBIO: Para «cubrir 2 veces» sería falta[c] = 2.
        falta[c] = True
    # ▸ Para cada interacción, ¿ya fue elegida? Al inicio, ninguna.
    elegida = [False] * n                      # líneas 4-5
    pasos = []

    # ▸ Mientras falten categorías, hay otra vuelta: en cada vuelta se elige una interacción.
    while faltan > 0:                          # línea 6
        # ▸ Empieza la vuelta sin campeona (−1) y con aporte 0.
        mejor, mejor_aporte = -1, 0            # línea 7 (índice -1 = ninguna)
        aportes = {} if con_traza else None
        razones = {} if con_traza and ponderado else None
        empatadas = []
        # ▸ Revisa todas las interacciones, de la primera a la última (este orden decide los
        #   empates).
        for j in range(n):                     # línea 8
            # ▸ Solo las que no se han elegido.
            if not elegida[j]:                 # línea 9
                # ▸ Cuenta cuántas categorías nuevas cubre j…
                aporte = 0                     # línea 10
                # ▸ …recorriendo las categorías que cubre…
                for c in interacciones[j]["cubre"]:  # línea 11
                    # ▸ …y sumando solo las que todavía faltan.
                    if falta[c]:               # línea 12
                        # ▸ Una categoría nueva más.
                        aporte += 1            # línea 13
                if con_traza:
                    aportes[interacciones[j]["id"]] = aporte
                    if ponderado:
                        razones[interacciones[j]["id"]] = (
                            f"{interacciones[j]['costo']}/{aporte}" if aporte else "-")
                # ▸ ¿j le gana a la campeona? Lo decide _mejora. ⟵ CAMBIO: Los criterios y
                #   desempates se cambian en _mejora, no aquí.
                if _mejora(ponderado, interacciones, j, aporte, mejor, mejor_aporte):  # línea 14
                    # ▸ Si gana, j pasa a ser la campeona.
                    mejor, mejor_aporte = j, aporte  # línea 15
                    empatadas = []
                elif con_traza and _empata(ponderado, interacciones, j, aporte, mejor, mejor_aporte):
                    empatadas.append(interacciones[j]["id"])

        if con_traza:
            paso = {
                "paso": len(elegidas) + 1,
                "faltan": [c for c in categorias if falta[c]],
                "aportes": aportes,
                "elegida": interacciones[mejor]["id"],
                "aporte": mejor_aporte,
                "empate": bool(empatadas),
                "empatadas": empatadas,
            }
            if ponderado:
                paso["razones"] = razones
                paso["costo"] = interacciones[mejor]["costo"]
            pasos.append(paso)

        # ▸ Terminada la vuelta, la campeona queda elegida…
        elegida[mejor] = True                  # línea 16
        # ▸ …se anota en la lista… ⟵ CAMBIO: Para guardar algo de cada elegida (su aporte, su
        #   costo), se agrega junto a esta línea.
        elegidas.append(mejor)
        # ▸ …y se recorren sus categorías…
        for c in interacciones[mejor]["cubre"]:  # línea 17
            # ▸ …las que faltaban…
            if falta[c]:                       # línea 18
                # ▸ …pasan a cubiertas. ⟵ CAMBIO: Para «cubrir 2 veces» sería falta[c] -= 1.
                falta[c] = False               # línea 19
                # ▸ Una categoría menos por cubrir.
                faltan -= 1

    # ▸ Devuelve el resultado.
    return {                                   # línea 20
        # ▸ Los nombres de las elegidas, en el orden en que se eligieron.
        "elegidas": [interacciones[j]["id"] for j in elegidas],
        "indices": [j + 1 for j in elegidas],
        "pasos": pasos,
    }


# ---------------------------------------------------------------------------
# Conteo de operaciones línea por línea (sección 4 de PSEUDOCODIGO.md)
# ---------------------------------------------------------------------------
#
#   T(n, r) = 3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S
#
#   k = interacciones elegidas (línea 16)     N = veces de la línea 10
#   P = veces de la línea 12                  Q = veces de la línea 13
#   U = veces de la línea 15                  S = veces de la línea 18
#   y además N = kn - k(k-1)/2.

# (línea, instrucción, fórmula de veces, función que da las veces esperadas)
LINEAS_VORAZ = [
    (1, "faltan <- r; E <- lista vacía", "1", lambda n, r, q: 1),
    (2, "para c <- 1 hasta r", "r+1", lambda n, r, q: r + 1),
    (3, "falta[c] <- verdadero", "r", lambda n, r, q: r),
    (4, "para j <- 1 hasta n", "n+1", lambda n, r, q: n + 1),
    (5, "elegida[j] <- falso", "n", lambda n, r, q: n),
    (6, "mientras faltan > 0", "k+1", lambda n, r, q: q["k"] + 1),
    (7, "mejor <- 0; mejor_aporte <- 0", "k", lambda n, r, q: q["k"]),
    (8, "para j <- 1 hasta n", "k(n+1)", lambda n, r, q: q["k"] * (n + 1)),
    (9, "si no elegida[j]", "kn", lambda n, r, q: q["k"] * n),
    (10, "aporte <- 0", "N", lambda n, r, q: q["N"]),
    (11, "para cada c en cubre[j]", "P+N", lambda n, r, q: q["P"] + q["N"]),
    (12, "si falta[c]", "P", lambda n, r, q: q["P"]),
    (13, "aporte <- aporte + 1", "Q", lambda n, r, q: q["Q"]),
    (14, "si aporte > mejor_aporte", "N", lambda n, r, q: q["N"]),
    (15, "mejor <- j; mejor_aporte <- aporte", "U", lambda n, r, q: q["U"]),
    (16, "elegida[mejor] <- verdadero; agregar a E", "k", lambda n, r, q: q["k"]),
    (17, "para cada c en cubre[mejor]", "S+k", lambda n, r, q: q["S"] + q["k"]),
    (18, "si falta[c]", "S", lambda n, r, q: q["S"]),
    (19, "falta[c] <- falso; faltan <- faltan - 1", "r", lambda n, r, q: r),
    (20, "devolver E", "1", lambda n, r, q: 1),
]


def formula_voraz(n, r, k, N, P, Q, U, S):
    """Valor de T(n, r) = 3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S."""
    return 3 * r + 2 * n + 5 + 2 * k * n + 5 * k + 3 * N + 2 * P + Q + U + 2 * S


def contar_voraz_por_linea(categorias, interacciones):
    """Ejecuta el voraz contando cuántas veces corre cada línea (1-20).

    Es el mismo algoritmo que voraz, con un contador por línea.
    Devuelve {"veces": {línea: veces}, "cantidades": {k, N, P, Q, U, S},
    "total", "formula", "N_formula", "coincide"}; "coincide" es True si el
    total es la fórmula, N = kn - k(k-1)/2 y cada línea da lo esperado.
    Lanza NoFactible si el caso no es factible.
    """
    return _contar(categorias, interacciones, ponderado=False)


def contar_ponderado_por_linea(categorias, interacciones):
    """Lo mismo que contar_voraz_por_linea para voraz_ponderado.

    Solo cambia qué hace la línea 14, no cuántas veces corre cada línea, así
    que la fórmula es la misma: 3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S.
    """
    if any("costo" not in inter for inter in interacciones):
        raise ValueError("contar_ponderado_por_linea: todas las interacciones deben traer 'costo'")
    return _contar(categorias, interacciones, ponderado=True)


def _contar(categorias, interacciones, ponderado):
    faltantes = factibilidad(categorias, interacciones)
    if faltantes:
        raise NoFactible(f"nadie cubre: {', '.join(faltantes)}")

    n, r = len(interacciones), len(categorias)
    v = {linea: 0 for linea, *_ in LINEAS_VORAZ}

    faltan = r; elegidas = []
    v[1] += 1
    falta = {}
    for c in categorias:
        v[2] += 1
        falta[c] = True
        v[3] += 1
    v[2] += 1
    elegida = [False] * n
    for j in range(n):
        v[4] += 1
        elegida[j] = False
        v[5] += 1
    v[4] += 1

    while True:
        v[6] += 1
        if not faltan > 0:
            break
        mejor, mejor_aporte = -1, 0
        v[7] += 1
        for j in range(n):
            v[8] += 1
            v[9] += 1
            if not elegida[j]:
                aporte = 0
                v[10] += 1
                for c in interacciones[j]["cubre"]:
                    v[11] += 1
                    v[12] += 1
                    if falta[c]:
                        aporte += 1
                        v[13] += 1
                v[11] += 1
                v[14] += 1
                if _mejora(ponderado, interacciones, j, aporte, mejor, mejor_aporte):
                    mejor, mejor_aporte = j, aporte
                    v[15] += 1
        v[8] += 1
        elegida[mejor] = True; elegidas.append(mejor)
        v[16] += 1
        for c in interacciones[mejor]["cubre"]:
            v[17] += 1
            v[18] += 1
            if falta[c]:
                falta[c] = False; faltan -= 1
                v[19] += 1
        v[17] += 1
    v[20] += 1

    q = {"k": v[16], "N": v[10], "P": v[12], "Q": v[13], "U": v[15], "S": v[18]}
    total = sum(v.values())
    formula = formula_voraz(n, r, **q)
    k = q["k"]
    n_formula = k * n - k * (k - 1) // 2
    por_linea = all(funcion(n, r, q) == v[linea] for linea, _, _, funcion in LINEAS_VORAZ)
    return {
        "veces": v,
        "cantidades": q,
        "total": total,
        "formula": formula,
        "N_formula": n_formula,
        "coincide": por_linea and total == formula and q["N"] == n_formula,
    }


# ---------------------------------------------------------------------------
# Fuerza bruta (sección 5)
# ---------------------------------------------------------------------------

def fuerza_bruta(categorias, interacciones):
    """Óptimo real: revisa los subconjuntos por tamaño creciente y devuelve el
    primero que cubre todo, que por eso es mínimo. Costo: O(2^n·n·r).

    Cada interacción se guarda como una máscara de bits de categorías, así la
    unión de un subconjunto es un OR de enteros.
    Devuelve {"optimo": tamaño, "elegidas": [ids], "revisados": subconjuntos
    revisados}, o None si el caso no es factible. Solo con n <= 20.
    """
    n = len(interacciones)
    if n > MAX_INTERACCIONES_FUERZA_BRUTA:
        raise ValueError(f"fuerza bruta con n = {n} > {MAX_INTERACCIONES_FUERZA_BRUTA}")

    bit = {c: 1 << i for i, c in enumerate(categorias)}
    todas = (1 << len(categorias)) - 1
    mascaras = []
    for inter in interacciones:
        m = 0
        for c in inter["cubre"]:
            m |= bit[c]
        mascaras.append(m)

    revisados = 0
    for t in range(n + 1):
        for grupo in combinations(range(n), t):
            revisados += 1
            union = 0
            for j in grupo:
                union |= mascaras[j]
            if union == todas:
                return {
                    "optimo": t,
                    "elegidas": [interacciones[j]["id"] for j in grupo],
                    "revisados": revisados,
                }
    return None


# ---------------------------------------------------------------------------
# Cota del Teorema 4.3.1 (Johnson 1974; Chvátal 1979)
# ---------------------------------------------------------------------------

def armonico(d):
    """H(d) = 1 + 1/2 + ... + 1/d, exacto como fracción. H(0) = 0. Costo: O(d)."""
    return sum((Fraction(1, i) for i in range(1, d + 1)), Fraction(0))


def cota(interacciones, tamano_voraz, optimo):
    """Compara la razón |voraz| / |óptimo| con H(d).

    d = máximo |cubre| de una interacción. Con óptimo 0 (r = 0) la razón es 1.
    Devuelve {"d", "H_d", "razon", "cumple"} con H_d y razon como fracciones.
    """
    d = max((len(inter["cubre"]) for inter in interacciones), default=0)
    h = armonico(d)
    razon = Fraction(tamano_voraz, optimo) if optimo else Fraction(1)
    return {"d": d, "H_d": h, "razon": razon, "cumple": razon <= max(h, Fraction(1))}


# ---------------------------------------------------------------------------
# Variante ponderada: fuerza bruta (sección 7) y cota
# ---------------------------------------------------------------------------

def fuerza_bruta_ponderada(categorias, interacciones):
    """Costo mínimo real: revisa los 2^n subconjuntos y se queda con el más
    barato que cubre todo. Costo: O(2^n) pasos más O(n·r) para las máscaras.

    La unión y el costo de cada subconjunto se calculan a partir del mismo
    subconjunto sin su interacción de menor índice (una sola operación OR y
    una suma por subconjunto). Con varios de costo mínimo se queda con el de
    menos interacciones y, si empatan, el primero en orden de máscara.
    Devuelve {"costo_optimo", "elegidas": [ids], "revisados": 2^n}, o None si
    el caso no es factible. Solo con n <= 20.
    """
    n = len(interacciones)
    if n > MAX_INTERACCIONES_FUERZA_BRUTA:
        raise ValueError(f"fuerza bruta con n = {n} > {MAX_INTERACCIONES_FUERZA_BRUTA}")
    if any("costo" not in inter for inter in interacciones):
        raise ValueError("fuerza_bruta_ponderada: todas las interacciones deben traer 'costo'")

    bit = {c: 1 << i for i, c in enumerate(categorias)}
    todas = (1 << len(categorias)) - 1
    mascaras = []
    for inter in interacciones:
        m = 0
        for c in inter["cubre"]:
            m |= bit[c]
        mascaras.append(m)

    total = 1 << n
    union = [0] * total
    costo = [0] * total
    tamano = [0] * total
    mejor = None
    for s in range(total):
        if s:
            j = (s & -s).bit_length() - 1      # interacción de menor índice en s
            resto = s & (s - 1)
            union[s] = union[resto] | mascaras[j]
            costo[s] = costo[resto] + interacciones[j]["costo"]
            tamano[s] = tamano[resto] + 1
        if union[s] == todas and (
            mejor is None or (costo[s], tamano[s]) < (costo[mejor], tamano[mejor])
        ):
            mejor = s
    if mejor is None:
        return None
    return {
        "costo_optimo": costo[mejor],
        "elegidas": [interacciones[j]["id"] for j in range(n) if mejor >> j & 1],
        "revisados": total,
    }


def cota_ponderada(interacciones, costo_voraz, costo_optimo):
    """Compara costo(voraz) / costo(óptimo) con H(d) (Chvátal, 1979).

    d = máximo |cubre|. Si el óptimo cuesta 0, el voraz también debe costar 0
    (siempre hay una candidata de costo 0 con categorías nuevas) y la razón se
    toma como 1. Devuelve {"d", "H_d", "razon", "cumple"} con fracciones.
    """
    d = max((len(inter["cubre"]) for inter in interacciones), default=0)
    h = armonico(d)
    if costo_optimo:
        razon = Fraction(costo_voraz, costo_optimo)
        cumple = razon <= max(h, Fraction(1))
    else:
        razon = Fraction(1)
        cumple = costo_voraz == 0
    return {"d": d, "H_d": h, "razon": razon, "cumple": cumple}


def es_cobertura(categorias, interacciones, ids):
    """True si las interacciones con esos ids cubren todas las categorías."""
    por_id = {inter["id"]: inter for inter in interacciones}
    cubiertas = set()
    for i in ids:
        cubiertas.update(por_id[i]["cubre"])
    return cubiertas >= set(categorias)
