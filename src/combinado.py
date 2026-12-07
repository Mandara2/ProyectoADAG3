"""Variante «presupuesto conjunto» (enunciado §4.4, viñeta 2).

Hay un único presupuesto B para auditar interacciones y acelerar etapas. La
auditoría debe cubrir todas las categorías; lo que sobra se usa para acelerar.

Cada función sigue la sección 8 de docs/PSEUDOCODIGO.md:
  combinada_exacta   a* = costo mínimo de cobertura (fuerza_bruta_ponderada) y
                     luego la DP con presupuesto B - a*.
                     Costo: O(2^m + m·r + n·B), solo con m <= 20.
  combinada_voraz    a_v = costo del voraz ponderado (a_v <= H(d)·a*) y luego
                     la DP con B - a_v. Costo: O(m·r·mín(m, r) + n·B).
  comparar           las dos sobre la MISMA tabla, más la pérdida real y la
                     pérdida máxima teórica.
  fuerza_bruta_conjunta  prueba todas las coberturas y todos los subconjuntos
                     de etapas que caben juntos; no usa la DP.

Notación: n etapas, m interacciones, r categorías, d = máximo |cubre|.

Por qué basta llenar la tabla una vez: DP[i][b] es la mejor reducción con las
primeras i etapas gastando COMO MÁXIMO b, y la casilla (i, b) solo depende de
las casillas (i-1, b') con b' <= b. Así, la tabla llenada con presupuesto B
contiene la respuesta para todo presupuesto b <= B, y reconstruir desde la
columna b da la solución para ese presupuesto.

Formato del caso (lo arma lectura.validar_combinado):
  {"id", "B", "etapas": [{"t","c","d"}], "categorias": [...],
   "interacciones": [{"id", "cubre": [...], "costo"}]}
"""

import math

from aceleracion import llenar_tabla, reconstruir
from auditoria import (
    MAX_INTERACCIONES_FUERZA_BRUTA,
    armonico,
    factibilidad,
    fuerza_bruta_ponderada,
    voraz_ponderado,
)

INFACTIBLE = "infactible"
INFACTIBLE_VORAZ = "infactible con el voraz"


# ▸ Acelera con la plata que queda después de auditar, usando la tabla ya llena.
def _aceleracion(caso, dp, gasto_auditoria):
    """Líneas 6-10 de la sección 8: reconstruye desde la columna B - gasto."""
    # ▸ Las etapas del caso.
    etapas = caso["etapas"]
    # ▸ Cuántas hay (para leer la última fila).
    n = len(etapas)
    # ▸ Lo que queda para acelerar: B menos lo que costó auditar. ⟵ CAMBIO: Reservas o topes de lo
    #   que sobra se ponen aquí.
    sobra = caso["B"] - gasto_auditoria
    # ▸ Reconstruye desde la columna «sobra» (la misma reconstrucción de Acelerar).
    # ▸ Regla 3: se parten las etapas en dos mitades y se queda la que más ahorra.
    mitad = n // 2
    reduccion = -1
    for inicio, parte in [(0, etapas[:mitad]), (mitad, etapas[mitad:])]:
        dp_parte = llenar_tabla(parte, sobra)
        ahorro = dp_parte[len(parte)][sobra]
        if ahorro > reduccion:
            reduccion = ahorro
            elegidas, pasos = reconstruir(dp_parte, parte, sobra)
            aceleradas = [i + inicio for i in elegidas]
    # ▸ Duración sin acelerar.
    duracion_original = sum(e["t"] for e in etapas)
    # ▸ Lo que costó acelerar.
    costo_aceleracion = sum(etapas[i - 1]["c"] for i in aceleradas)
    # ▸ El resultado de esta parte.
    return {
        # ▸ Cuánto había para acelerar.
        "presupuesto_aceleracion": sobra,
        # ▸ Qué etapas se aceleran.
        "etapas_aceleradas": aceleradas,
        # ▸ Cuánto costó acelerar.
        "costo_aceleracion": costo_aceleracion,
        # ▸ Auditoría + aceleración (debe ser ≤ B).
        "gasto_total": gasto_auditoria + costo_aceleracion,
        # ▸ Cuánto se ahorra.
        "reduccion": reduccion,
        # ▸ Duración sin acelerar.
        "duracion_original": duracion_original,
        # ▸ Duración al final.
        "duracion_final": duracion_original - reduccion,
        "reconstruccion": pasos,
    }


def _infactible(estado, motivo, **extra):
    return {"estado": estado, "motivo": motivo, **extra}


# ▸ Camino exacto del presupuesto conjunto: auditar lo más barato posible y acelerar con lo que
#   sobra.
def _exacta(caso, dp=None):
    """Devuelve (resultado, dp). dp queda en None si no hizo falta llenarla."""
    m = len(caso["interacciones"])
    if m > MAX_INTERACCIONES_FUERZA_BRUTA:
        return _infactible("sin exacta", f"m = {m} > {MAX_INTERACCIONES_FUERZA_BRUTA}: solo se usa el voraz"), dp
    # ▸ Prueba todos los grupos de interacciones y encuentra la auditoría más barata (a*). ⟵ CAMBIO:
    #   Cambiar con qué se audita es esta línea (en _voraz es la de voraz_ponderado).
    fb = fuerza_bruta_ponderada(caso["categorias"], caso["interacciones"])   # línea 1
    # ▸ Si no hay ninguna auditoría posible…
    if fb is None:                                                           # línea 2
        faltan = factibilidad(caso["categorias"], caso["interacciones"])
        # ▸ …el caso es infactible: alguna categoría no la cubre nadie.
        return _infactible(INFACTIBLE, f"ninguna interacción cubre {', '.join(faltan)}"), dp
    # ▸ a* = lo que cuesta la auditoría más barata.
    a = fb["costo_optimo"]                                                   # línea 3
    base = {"a": a, "auditar": fb["elegidas"], "subconjuntos_revisados": fb["revisados"]}
    # ▸ Si ni la más barata cabe en B… ⟵ CAMBIO: Una reserva o un tope se agrega aquí: a + RESERVA >
    #   B.
    if a > caso["B"]:                                                        # línea 4
        # ▸ …infactible: no alcanza ni para auditar.
        return _infactible(INFACTIBLE, f"la auditoría mínima cuesta a* = {a} > B = {caso['B']}",
                           **base), dp
    # ▸ Si la tabla de la mochila no está llena todavía…
    if dp is None:
        # ▸ …se llena UNA vez, con todo el presupuesto B (la misma función de Acelerar).
        dp = llenar_tabla(caso["etapas"], caso["B"])                         # línea 5
    # ▸ Devuelve la auditoría y la aceleración con lo que sobra (eso lo calcula _aceleracion).
    return {"estado": "ok", **base, **_aceleracion(caso, dp, a)}, dp         # líneas 6-10


def _voraz(caso, dp=None):
    """Devuelve (resultado, dp). Mismo esquema que _exacta con el voraz ponderado."""
    faltan = factibilidad(caso["categorias"], caso["interacciones"])
    if faltan:
        return _infactible(INFACTIBLE, f"ninguna interacción cubre {', '.join(faltan)}"), dp
    v = voraz_ponderado(caso["categorias"], caso["interacciones"], con_traza=False)
    inters = caso["interacciones"]
    elegidas = list(v["elegidas"])
    hubo_cambio = True
    while hubo_cambio:
        hubo_cambio = False
        costo_actual = 0
        for inter in inters:
            if inter["id"] in elegidas:
                costo_actual += inter["costo"]
        for sale in elegidas:
            for inter in inters:
                entra = inter["id"]
                if entra in elegidas:
                    continue
                nueva_inter = []
                for x in elegidas:
                    if x != sale:
                        nueva_inter.append(x)
                nueva_inter.append(entra)
                categorias_cubiertas = set()
                costo_nuevo = 0
                for otra in inters:
                    if otra["id"] in nueva_inter:
                        categorias_cubiertas.update(otra["cubre"])
                        costo_nuevo += otra["costo"]
                if len(categorias_cubiertas) == len(caso["categorias"]) and costo_nuevo < costo_actual:
                    elegidas = nueva_inter
                    hubo_cambio = True
                    break
            if hubo_cambio:
                break
    v["elegidas"] = elegidas
    a = 0
    for inter in inters:
        if inter["id"] in elegidas:
            a += inter["costo"]
    base = {"a": a, "auditar": v["elegidas"]}
    if a > caso["B"]:
        return _infactible(INFACTIBLE_VORAZ, f"el voraz audita con a_v = {a} > B = {caso['B']}",
                           **base), dp
    if dp is None:
        dp = llenar_tabla(caso["etapas"], caso["B"])
    return {"estado": "ok", **base, **_aceleracion(caso, dp, a)}, dp


def combinada_exacta(caso, dp=None):
    """Solución exacta del presupuesto conjunto.

    a* = costo mínimo de una auditoría que cubre todo (fuerza bruta ponderada).
    Si a* > B el caso es "infactible". Si no, llena la tabla UNA vez con
    presupuesto B y reconstruye desde la columna B - a*. Con dp ya llenada
    (con presupuesto B) la reutiliza.

    Devuelve {"estado": "ok", "a", "auditar", "presupuesto_aceleracion",
    "etapas_aceleradas", "costo_aceleracion", "gasto_total", "reduccion",
    "duracion_original", "duracion_final", "reconstruccion", ...} o
    {"estado": "infactible", "motivo", ...}. Solo con m <= 20 interacciones.
    """
    return _exacta(caso, dp)[0]


def combinada_voraz(caso, dp=None):
    """Lo mismo con la auditoría del voraz ponderado (a_v <= H(d)·a*).

    Si a_v > B devuelve el estado "infactible con el voraz" (puede pasar
    aunque a* <= B). Reconstruye desde B - a_v en la misma tabla.
    Sirve con cualquier m: no usa fuerza bruta.
    """
    return _voraz(caso, dp)[0]


def tope_teorico(B, a_exacta, d):
    """mín(B, ⌊H(d)·a*⌋): lo máximo que puede costar la auditoría del voraz
    según Chvátal (a_v <= H(d)·a* y a_v es entero), recortado a B."""
    h = armonico(d)
    return min(B, math.floor(h * a_exacta))


def comparar(caso):
    """Exacta y voraz sobre la misma tabla, con la pérdida de reducción.

    perdida            = DP[n][B - a*] - DP[n][B - a_v]
    perdida_teorica_max = DP[n][B - a*] - DP[n][B - mín(B, ⌊H(d)·a*⌋)]

    perdida es None si el voraz no alcanza a auditar con B (estado
    "infactible con el voraz"); las dos son None si el caso es infactible.
    Devuelve {"exacta", "voraz", "d", "H_d", "tope", "perdida",
    "perdida_teorica_max", "ultima_fila", "casillas_tabla"}; ultima_fila es
    DP[n][0..B] (la lista completa).
    """
    exacta, dp = _exacta(caso)
    voraz, dp = _voraz(caso, dp)
    n = len(caso["etapas"])
    d = max((len(i["cubre"]) for i in caso["interacciones"]), default=0)
    salida = {"exacta": exacta, "voraz": voraz, "d": d, "H_d": armonico(d),
              "tope": None, "perdida": None, "perdida_teorica_max": None,
              "ultima_fila": None, "casillas_tabla": 0}
    if exacta["estado"] != "ok":
        if dp is not None:
            salida.update(ultima_fila=dp[n], casillas_tabla=(n + 1) * (caso["B"] + 1))
        return salida
    B, a = caso["B"], exacta["a"]
    tope = tope_teorico(B, a, d)
    fila = dp[n]
    salida.update(tope=tope, ultima_fila=fila, casillas_tabla=(n + 1) * (B + 1),
                  perdida_teorica_max=fila[B - a] - fila[B - tope])
    if voraz["estado"] == "ok":
        salida["perdida"] = fila[B - a] - fila[B - voraz["a"]]
        if exacta["duracion_final"] <= voraz["duracion_final"]:
            salida["elegido"] = "exacta"
        else:
            salida["elegido"] = "voraz"
    return salida


def no_decrece(fila):
    """True si DP[n][b] <= DP[n][b+1] para todo b."""
    return all(x <= y for x, y in zip(fila, fila[1:]))


# ---------------------------------------------------------------------------
# Fuerza bruta conjunta (independiente de la DP y de la cobertura mínima)
# ---------------------------------------------------------------------------

MAX_FUERZA_BRUTA_CONJUNTA = 22   # m + n; revisa 2^m + 2^n subconjuntos y 2^m·2^n pares


def fuerza_bruta_conjunta(caso):
    """Prueba todas las auditorías que cubren todo (no solo la más barata) y,
    para cada una, todos los subconjuntos de etapas que caben con ella en B.

    Devuelve {"reduccion", "auditar": [ids], "etapas_aceleradas": [i desde 1],
    "gasto_total", "pares_revisados"} con la mejor reducción (en un empate, la
    primera encontrada), o None si ninguna auditoría cabe en B o no hay
    cobertura. Costo: O(2^m·(m + 2^n) + 2^n·n). Solo con m + n <= 22.
    """
    etapas, inters, B = caso["etapas"], caso["interacciones"], caso["B"]
    n, m = len(etapas), len(inters)
    if n + m > MAX_FUERZA_BRUTA_CONJUNTA:
        raise ValueError(f"fuerza bruta conjunta con m + n = {m + n} > {MAX_FUERZA_BRUTA_CONJUNTA}")
    todas = set(caso["categorias"])

    subconjuntos_etapas = []
    for mascara in range(1 << n):
        costo = sum(etapas[i]["c"] for i in range(n) if mascara >> i & 1)
        reduccion = sum(etapas[i]["d"] for i in range(n) if mascara >> i & 1)
        subconjuntos_etapas.append((mascara, costo, reduccion))

    mejor = None
    pares = 0
    for x in range(1 << m):
        elegidas = [j for j in range(m) if x >> j & 1]
        cubiertas = set()
        for j in elegidas:
            cubiertas.update(inters[j]["cubre"])
        if cubiertas < todas:
            continue
        a = sum(inters[j]["costo"] for j in elegidas)
        for mascara, costo, reduccion in subconjuntos_etapas:
            pares += 1
            if a + costo <= B and (mejor is None or reduccion > mejor[0]):
                mejor = (reduccion, x, mascara, a + costo)
    if mejor is None:
        return None
    reduccion, x, mascara, gasto = mejor
    return {
        "reduccion": reduccion,
        "auditar": [inters[j]["id"] for j in range(m) if x >> j & 1],
        "etapas_aceleradas": [i + 1 for i in range(n) if mascara >> i & 1],
        "gasto_total": gasto,
        "pares_revisados": pares,
    }


def es_valida(caso, resultado):
    """True si una solución "ok" cubre todo, cabe en B y su reducción es la
    suma de los d de sus etapas."""
    por_id = {i["id"]: i for i in caso["interacciones"]}
    cubiertas = set()
    for i in resultado["auditar"]:
        cubiertas.update(por_id[i]["cubre"])
    a = sum(por_id[i]["costo"] for i in resultado["auditar"])
    etapas = caso["etapas"]
    costo = sum(etapas[i - 1]["c"] for i in resultado["etapas_aceleradas"])
    reduccion = sum(etapas[i - 1]["d"] for i in resultado["etapas_aceleradas"])
    return (cubiertas >= set(caso["categorias"]) and a == resultado["a"]
            and a + costo <= caso["B"] and reduccion == resultado["reduccion"])


__all__ = [
    "INFACTIBLE", "INFACTIBLE_VORAZ", "MAX_INTERACCIONES_FUERZA_BRUTA",
    "combinada_exacta", "combinada_voraz", "comparar", "tope_teorico", "no_decrece",
    "fuerza_bruta_conjunta", "es_valida",
]
