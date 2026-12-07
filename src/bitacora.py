"""Logs con formato de entrega (segunda entrega, etapa grupal).

Cada vez que se corre un caso (python src/main.py ... o la página web) se
escriben en <salida>/logs/:

  AAAAMMDD-HHMMSS_<id>.log    texto en español, ancho 80, secciones [1]..[6]
  AAAAMMDD-HHMMSS_<id>.json   lo mismo, para máquina

y se agrega una línea a <salida>/historial.csv con las columnas de
COLUMNAS_HISTORIAL. Con varios casos (carpeta, lote o monitor completo) se
escribe además <salida>/logs/AAAAMMDD-HHMMSS_resumen.log, y con --entrega
se arma la carpeta <salida>/entrega_AAAAMMDD-HHMMSS/ y su .zip.

Ningún algoritmo cambia: se llaman las mismas funciones que usan main.py y el
servidor. El resultado y la traza salen de una corrida; el conteo por línea
sale de las funciones contar_* (una corrida aparte con contadores); el tiempo
(mediana de 7 repeticiones) y la memoria pico (tracemalloc) se miden en otras
corridas aparte, para que ni los contadores ni tracemalloc alteren el tiempo
y para que la medición no toque el conteo.
"""

import csv
import json
import platform
import re
import shutil
import statistics
import subprocess
import textwrap
import time
import tracemalloc
import zipfile
from datetime import datetime
from fractions import Fraction
from itertools import combinations
from pathlib import Path

from aceleracion import LINEAS_ALGORITMO_4, contar_por_linea, formula_operaciones, resolver
from auditoria import (
    MAX_INTERACCIONES_FUERZA_BRUTA,
    contar_ponderado_por_linea,
    contar_voraz_por_linea,
    cota,
    cota_ponderada,
    es_cobertura,
    factibilidad,
    fuerza_bruta,
    fuerza_bruta_ponderada,
    voraz,
    voraz_ponderado,
)
from combinado import MAX_FUERZA_BRUTA_CONJUNTA, comparar, es_valida, fuerza_bruta_conjunta, no_decrece
from comprobar import MAX_ETAPAS as MAX_ETAPAS_FUERZA_BRUTA
from comprobar import comprobar
from controles import comprobar_control_dag
import dag as modulo_dag
from dag import (
    MAX_ETAPAS_EXACTO,
    dag_exacto,
    dag_heuristica,
    es_cadena,
    orden_topologico,
    ruta_critica,
    ruta_exhaustiva,
    ruta_mas_larga,
    sucesores,
)
from lectura import tiene_costos

RAIZ = Path(__file__).resolve().parent.parent
ANCHO = 80
REPETICIONES_TIEMPO = 7
# La búsqueda exhaustiva de caminos (verificación del grafo) solo con hasta tantas etapas.
MAX_ETAPAS_EXHAUSTIVA = 18
# Listas largas (última fila de la DP) solo se escriben si tienen a lo sumo tantos valores.
MAX_VALORES_FILA = 200
COLUMNAS_HISTORIAL = ["fecha", "archivo", "id", "tipo", "resultado", "tiempo_ms", "memoria_kb",
                      "coincide_formula", "coincide_control"]
SI, NO = "✓", "✗"

TIPOS = {
    "aceleracion": "Aceleración",
    "auditoria": "Auditoría",
    "ponderada": "Ponderada",
    "conjunto": "Presupuesto conjunto",
    "paralelo_sin_cruce": "Paralelo sin cruce",
    "paralelo_con_cruces": "Paralelo con cruces",
}
VARIANTE_A_CLASE = {"paralelo_sin_cruce": "paralelo_sin_cruce", "paralelo_con_cruces": "paralelo_con_cruces"}

# Campos de la respuesta de servidor.RESOLVEDORES (la misma que recibe la página)
# que el .log ya escribe con su propio formato. Cualquier otro campo, por ejemplo
# uno que alguien agregue a un resolver, sale en [2] RESULTADO como «Otros datos»
# y queda completo en el .json (clave "respuesta"): no hay que tocar este archivo.
CAMPOS_CONOCIDOS = {
    "": {"tipo", "entrada", "resultado", "conteo", "verificacion", "veredicto", "tiempo_ms", "tiempo_total_ms"},
    "aceleracion": {"costo_usado", "duracion_final", "duracion_original", "etapas_aceleradas", "presupuesto",
                    "reduccion", "traza"},
    "auditoria": {"cubre_todo", "elegidas", "factible", "faltantes", "indices", "pasos", "ponderado", "tamano"},
    "combinado": {"H_d", "casillas_tabla", "d", "exacta", "perdida", "perdida_teorica_max", "tope", "traza_voraz",
                  "ultima_fila", "voraz"},
    "dag": {"aristas", "etapas", "exacto", "heuristica", "orden_topologico", "tiempo_exacto_ms"},
}
# Largo máximo con el que se escribe en el .log el valor de un campo de «Otros datos».
MAX_TEXTO_OTRO = 300
# Líneas del traceback que se guardan cuando un caso falla.
MAX_LINEAS_TRAZA = 40


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def marca(ok):
    """✓ / ✗ / «sin comprobar» (None)."""
    return "sin comprobar" if ok is None else (SI if ok else NO)


def _conjunto(elementos):
    return "{" + ", ".join(str(e) for e in elementos) + "}"


def _ruta(ids):
    return "→".join(ids) if ids else "(vacía)"


def _fraccion(f):
    f = Fraction(f)
    return str(f.numerator) if f.denominator == 1 else f"{f.numerator}/{f.denominator} ≈ {float(f):.4f}"


def a_json(valor):
    """Fraction -> {"fraccion", "valor"}; tuplas y conjuntos -> listas; claves -> texto."""
    if isinstance(valor, Fraction):
        return {"fraccion": f"{valor.numerator}/{valor.denominator}", "valor": float(valor)}
    if isinstance(valor, dict):
        return {str(k): a_json(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [a_json(v) for v in valor]
    if isinstance(valor, (set, frozenset)):
        return [a_json(v) for v in sorted(valor, key=str)]
    if isinstance(valor, Path):
        return str(valor)
    return valor


def _envolver(linea):
    """Corta una línea a ANCHO columnas, con sangría para las continuaciones."""
    if len(linea) <= ANCHO:
        return [linea]
    sangria = " " * (len(linea) - len(linea.lstrip(" ")) + 4)
    return textwrap.wrap(linea, ANCHO, subsequent_indent=sangria,
                         break_long_words=True, break_on_hyphens=False) or [linea[:ANCHO]]


_VERSION = None


def version_git():
    """Salida de git describe --always --dirty (o «sin git»)."""
    global _VERSION
    if _VERSION is None:
        try:
            salida = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=RAIZ,
                                    capture_output=True, text=True, timeout=10)
            _VERSION = salida.stdout.strip() or "sin git"
        except (OSError, subprocess.SubprocessError):
            _VERSION = "sin git"
    return _VERSION


def semilla_de(id_caso):
    """Los casos de generar_casos.py se llaman aleatorio_n<n>_s<semilla>."""
    m = re.fullmatch(r"aleatorio_n\d+_s(\d+)", str(id_caso))
    return m.group(1) if m else "no aplica"


def medir_tiempo(funcion, repeticiones=REPETICIONES_TIEMPO):
    """Mediana, en ms, de `repeticiones` corridas de funcion() (sin contadores ni tracemalloc)."""
    tiempos = []
    for _ in range(repeticiones):
        inicio = time.perf_counter()
        funcion()
        tiempos.append(time.perf_counter() - inicio)
    return statistics.median(tiempos) * 1000


def medir_memoria(funcion):
    """Memoria pico, en KB, de una corrida aparte de funcion() medida con tracemalloc."""
    ya_estaba = tracemalloc.is_tracing()
    if not ya_estaba:
        tracemalloc.start()
    tracemalloc.reset_peak()
    base = tracemalloc.get_traced_memory()[0]
    try:
        funcion()
        pico = tracemalloc.get_traced_memory()[1]
    finally:
        if not ya_estaba:
            tracemalloc.stop()
    return max(0, pico - base) / 1024


def tiene_cruces(caso):
    """True si dos etapas distintas comparten dos o más sucesoras: sus ramas se
    cruzan (como B→D, B→E, C→D, C→E en el control de la variante 4)."""
    suc = {}
    for u, v in caso["aristas"]:
        suc.setdefault(u, set()).add(v)
    abiertas = [s for s in suc.values() if len(s) >= 2]
    return any(len(a & b) >= 2 for a, b in combinations(abiertas, 2))


def clase_de(tipo, datos, variante=None):
    """Clave de TIPOS para un caso ya validado."""
    if tipo == "auditoria":
        return "ponderada" if tiene_costos(datos[2]) else "auditoria"
    if tipo == "combinado":
        return "conjunto"
    if tipo == "dag":
        if variante in VARIANTE_A_CLASE:
            return VARIANTE_A_CLASE[variante]
        return "paralelo_con_cruces" if tiene_cruces(datos) else "paralelo_sin_cruce"
    return "aceleracion"


def describir_formato(datos):
    """(formato, variante) de un JSON ya cargado: propio, monitor (variante) o lote."""
    from lectura import es_formato_monitor
    if isinstance(datos, list) or (isinstance(datos, dict) and isinstance(datos.get("casos"), list)
                                   and not any(k in datos for k in ("etapas", "interacciones", "parametros"))):
        return "lote", None
    if es_formato_monitor(datos):
        parametros = datos.get("parametros") if isinstance(datos.get("parametros"), dict) else {}
        variante = parametros.get("variante")
        if variante is None:
            return "monitor completo (sin variante)", None
        return f"monitor ({variante})", variante
    return "propio", (datos.get("variante") if isinstance(datos, dict) else None)


def _tabla(encabezados, filas, anchos):
    lineas = ["  " + " ".join(f"{h:>{a}}" if i else f"{h:<{a}}" for i, (h, a) in enumerate(zip(encabezados, anchos)))]
    lineas.append("  " + "-" * (sum(anchos) + len(anchos) - 1))
    for fila in filas:
        lineas.append("  " + " ".join(f"{str(v):>{a}}" if i else f"{str(v):<{a}}" for i, (v, a) in enumerate(zip(fila, anchos))))
    return lineas


# ---------------------------------------------------------------------------
# Un «informe» por tipo: devuelve las secciones [1]..[5] y los datos del json.
# Cada uno llama a los algoritmos tal como están; no los cambia.
# ---------------------------------------------------------------------------

class Informe:
    def __init__(self):
        self.entrada, self.resultado, self.traza, self.eficiencia, self.verificacion = [], [], [], [], []
        self.datos_json = {}
        self.corto = ""
        self.coincide_formula = None
        self.comprobaciones = []          # (texto, ok) que deciden el veredicto
        self.control = None               # {"nombre", "items", "ok"} si es un control de la guía
        self.funcion_medida = None        # lo que se cronometra y se mide con tracemalloc
        self.que_se_mide = ""
        self.extra_medicion = []          # [(texto, funcion)] otras mediciones aparte
        self.n_entrada = {}


def _informe_aceleracion(datos):
    id_caso, B, etapas = datos
    inf = Informe()
    n = len(etapas)
    T = sum(e["t"] for e in etapas)
    inf.n_entrada = {"n": n, "B": B}
    inf.entrada.append(f"Tamaño de la entrada: n = {n} etapas, B = {B}; duración sin acelerar Σt = {T}")
    inf.entrada += _tabla(["etapa", "t", "c", "d"], [(i, e["t"], e["c"], e["d"]) for i, e in enumerate(etapas, 1)],
                          [6, 6, 6, 6])

    r = resolver(etapas, B)
    k = len(r["etapas_aceleradas"])
    inf.resultado += [
        f"Etapas aceleradas: {_conjunto(r['etapas_aceleradas'])} ({k} de {n})",
        f"Costo usado de B: {r['costo_usado']} de {B} (sobran {B - r['costo_usado']})",
        f"Ahorro: {r['reduccion']}",
        f"Duración: Σt = {T} → {r['duracion_final']}",
    ]
    inf.corto = f"acelera {_conjunto(r['etapas_aceleradas'])}, {T}→{r['duracion_final']}"

    # [3] Traza: tabla DP (si cabe en 80 columnas) y reconstrucción.
    from aceleracion import llenar_tabla
    dp = llenar_tabla(etapas, B)
    ancho_celda = max(len(str(dp[n][B])), len(str(B))) + 1
    etiquetas = ["0"] + [str(i) for i in range(1, n + 1)]
    if 2 + 6 + 2 + (B + 1) * ancho_celda <= ANCHO and n <= 60:
        inf.traza.append("Tabla DP[i][b] = mayor reducción con las primeras i etapas y presupuesto b:")
        esquina = "i \\ b"
        inf.traza.append("  " + f"{esquina:<6}|" + "".join(f"{b:>{ancho_celda}}" for b in range(B + 1)))
        inf.traza.append("  " + "-" * (7 + (B + 1) * ancho_celda))
        for i, fila in enumerate(dp):
            inf.traza.append("  " + f"{etiquetas[i]:<6}|" + "".join(f"{v:>{ancho_celda}}" for v in fila))
    else:
        inf.traza.append(f"Tabla DP de (n+1)×(B+1) = {(n + 1) * (B + 1)} casillas: no cabe en {ANCHO} columnas.")
        if B + 1 <= MAX_VALORES_FILA:
            inf.traza.append(f"Última fila DP[n][b], b = 0..{B}: {dp[n]}")
    inf.traza.append("")
    inf.traza.append("Reconstrucción (de la última etapa a la primera):")
    inf.traza += _tabla(["etapa", "b", "DP[i][b]", "DP[i-1][b]", "decisión", "queda"],
                        [(p["etapa"], p["b"], p["DP[i][b]"], p["DP[i-1][b]"], p["decision"], p["presupuesto_restante"])
                         for p in r["traza"]["reconstruccion"]], [6, 6, 9, 10, 12, 6])

    # [4] Conteo por línea (corrida aparte con contadores).
    veces = contar_por_linea(etapas, B)
    s, k_c = veces[8], veces[15]
    total, formula = sum(veces.values()), formula_operaciones(n, B, s, k_c)
    por_linea = sum(1 for linea, _, _, f in LINEAS_ALGORITMO_4 if f(n, B, s, k_c) == veces[linea])
    inf.coincide_formula = total == formula and por_linea == len(LINEAS_ALGORITMO_4)
    inf.eficiencia += [
        "Ecuación: T(n, B) = 3nB + 9n + 2B + 9 + s + k   (Algoritmo 4, docs/PSEUDOCODIGO.md)",
        f"Cantidades: n = {n}, B = {B}, s = {s} (veces de la línea 8), k = {k_c} (etapas aceleradas)",
        f"Operaciones contadas = {total}; fórmula = {formula}; "
        f"por línea {por_linea}/{len(LINEAS_ALGORITMO_4)} {marca(inf.coincide_formula)}",
        "Cota de TIEMPO: Θ(n·B) (pseudo-polinomial: depende del valor de B)",
        "Cota de MEMORIA: Θ(n·B) (tabla completa de (n+1)(B+1) casillas)",
    ]
    inf.funcion_medida = lambda: resolver(etapas, B)
    inf.que_se_mide = "resolver (llenar la tabla + reconstruir)"

    # [5] Verificación por fuerza bruta.
    if n <= MAX_ETAPAS_FUERZA_BRUTA:
        mejor, optimos = comprobar(etapas, B, lambda _: None)
        ok = r["reduccion"] == mejor and r["etapas_aceleradas"] in optimos
        inf.verificacion.append(f"Fuerza bruta (2^{n} = {2 ** n} subconjuntos): reducción máxima {mejor}; "
                                f"la DP da {r['reduccion']} con {_conjunto(r['etapas_aceleradas'])} {marca(ok)}")
        inf.comprobaciones.append(("fuerza bruta", ok))
        fb = {"reduccion_maxima": mejor, "optimos": optimos, "coincide": ok}
    else:
        inf.verificacion.append(f"Fuerza bruta: no aplica (n = {n} > {MAX_ETAPAS_FUERZA_BRUTA}).")
        fb = None
    inf.verificacion.append("Garantía H(d): no aplica (la DP es exacta).")
    inf.comprobaciones.append(("conteo por línea", inf.coincide_formula))
    inf.datos_json = {"resultado": {k2: v for k2, v in r.items() if k2 != "traza"},
                      "traza": {"reconstruccion": r["traza"]["reconstruccion"],
                                "ultima_fila": dp[n] if B + 1 <= MAX_VALORES_FILA else None},
                      "conteo": {"ecuacion": "3nB + 9n + 2B + 9 + s + k", "cantidades": {"n": n, "B": B, "s": s, "k": k_c},
                                 "contado": total, "formula": formula, "veces_por_linea": veces},
                      "fuerza_bruta": fb}
    return inf


def _datos_auditoria(inf, categorias, interacciones, con_costo):
    n, r = len(interacciones), len(categorias)
    d = max((len(i["cubre"]) for i in interacciones), default=0)
    inf.n_entrada = {"n": n, "r": r}
    inf.entrada.append(f"Tamaño de la entrada: n = {n} interacciones, r = {r} categorías, d = máx |cubre| = {d}")
    inf.entrada.append(f"Categorías: {_conjunto(categorias)}")
    filas = [(i["id"], _conjunto(i["cubre"])) + ((i["costo"],) if con_costo else ()) for i in interacciones]
    ancho_id = max([len("interacción")] + [len(i["id"]) for i in interacciones])
    encabezados = ["interacción", "cubre"] + (["costo"] if con_costo else [])
    anchos = [ancho_id, max([5] + [len(f[1]) for f in filas])] + ([6] if con_costo else [])
    if sum(anchos) + 6 <= ANCHO:
        inf.entrada += _tabla(encabezados, filas, anchos)
    else:
        for f in filas:
            inf.entrada.append(f"  {f[0]}: cubre {f[1]}" + (f", costo {f[2]}" if con_costo else ""))


def _eficiencia_voraz(inf, conteo, n, r, nombre):
    q = conteo["cantidades"]
    inf.coincide_formula = conteo["coincide"]
    inf.eficiencia += [
        f"Ecuación ({nombre}): T(n, r) = 3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S",
        f"Cantidades: n = {n}, r = {r}, k = {q['k']}, N = {q['N']}, P = {q['P']}, Q = {q['Q']}, "
        f"U = {q['U']}, S = {q['S']}  (N = kn − k(k−1)/2 = {conteo['N_formula']})",
        f"Operaciones contadas = {conteo['total']}; fórmula = {conteo['formula']} {marca(conteo['coincide'])}",
        "Cota de TIEMPO: O(n·r·mín(n, r))",
        "Cota de MEMORIA: Θ(n + r) (marcas falta[] y elegida[]; la traza aparte es O(k·n))",
    ]


def _informe_auditoria(datos, ponderada):
    _, categorias, interacciones = datos
    inf = Informe()
    n, r = len(interacciones), len(categorias)
    _datos_auditoria(inf, categorias, interacciones, ponderada)
    faltantes = factibilidad(categorias, interacciones)
    if faltantes:
        inf.resultado.append(f"NO FACTIBLE: ninguna interacción cubre {_conjunto(faltantes)}.")
        inf.resultado.append("No existe auditoría que cubra todo: no se corre el voraz.")
        inf.corto = f"no factible (falta {_conjunto(faltantes)})"
        inf.traza.append("Factibilidad: la unión de todas las interacciones no cubre todas las categorías.")
        inf.eficiencia += ["Ecuación: factibilidad O(n·r) (sección 3); el voraz no se ejecuta.",
                           "Cota de TIEMPO: O(n·r)   Cota de MEMORIA: Θ(r)"]
        inf.funcion_medida = lambda: factibilidad(categorias, interacciones)
        inf.que_se_mide = "factibilidad"
        inf.verificacion.append("Fuerza bruta: no aplica (no hay cobertura posible).")
        inf.verificacion.append("Garantía H(d): no aplica (caso no factible).")
        inf.comprobaciones.append(("no factible detectado", True))
        inf.datos_json = {"resultado": {"factible": False, "faltantes": faltantes}}
        return inf

    simple = voraz(categorias, interacciones)
    k = len(simple["elegidas"])
    if not ponderada:
        inf.resultado.append(f"Interacciones elegidas (voraz): {_conjunto(simple['elegidas'])}, {k} de {n}")
        fb = c = None
        if n <= MAX_INTERACCIONES_FUERZA_BRUTA:
            fb = fuerza_bruta(categorias, interacciones)
            c = cota(interacciones, k, fb["optimo"])
            inf.resultado.append(f"Mínimo real (fuerza bruta): {fb['optimo']}, por ejemplo {_conjunto(fb['elegidas'])}")
            inf.resultado.append(f"Razón {k}/{fb['optimo']} = {float(c['razon']):.4f} ≤ H({c['d']}) = "
                                 f"{float(c['H_d']):.4f} {marca(c['cumple'])}")
        else:
            inf.resultado.append(f"Mínimo real: no se calcula (n = {n} > {MAX_INTERACCIONES_FUERZA_BRUTA}).")
        inf.corto = f"voraz {k}" + (f", mínimo {fb['optimo']}" if fb else "")
        inf.traza.append("Vuelta por vuelta: se elige la que cubre más categorías que faltan (empate: menor índice).")
        for p in simple["pasos"]:
            inf.traza.append(f"Vuelta {p['paso']}: faltan {_conjunto(p['faltan'])}")
            inf.traza.append("  aportes: " + ", ".join(f"{i} = {a}" for i, a in p["aportes"].items()))
            texto = f"  elige {p['elegida']} (aporta {p['aporte']})"
            if p["empate"]:
                texto += f"; empata con {', '.join(p['empatadas'])} y gana por menor índice"
            inf.traza.append(texto)
        conteo = contar_voraz_por_linea(categorias, interacciones)
        _eficiencia_voraz(inf, conteo, n, r, "voraz, sección 4")
        inf.funcion_medida = lambda: voraz(categorias, interacciones, con_traza=False)
        inf.que_se_mide = "voraz (sin traza)"
        cubre = es_cobertura(categorias, interacciones, simple["elegidas"])
        inf.verificacion.append(f"La selección del voraz cubre todas las categorías {marca(cubre)}")
        inf.comprobaciones += [("cobertura", cubre), ("conteo por línea", conteo["coincide"])]
        if fb:
            inf.verificacion.append(f"Fuerza bruta ({2 ** n} subconjuntos como máximo, por tamaño): mínimo = "
                                    f"{fb['optimo']} ≤ {k} del voraz {SI}")
            inf.verificacion.append(f"Garantía H(d): d = {c['d']}, H(d) = {_fraccion(c['H_d'])}, razón = "
                                    f"{_fraccion(c['razon'])} ≤ H(d) {marca(c['cumple'])}")
            inf.comprobaciones.append(("razón ≤ H(d)", c["cumple"]))
        else:
            inf.verificacion.append(f"Fuerza bruta: no aplica (n = {n} > {MAX_INTERACCIONES_FUERZA_BRUTA}).")
        inf.datos_json = {"resultado": {"elegidas": simple["elegidas"], "tamano": k,
                                        "optimo": fb["optimo"] if fb else None,
                                        "optimo_elegidas": fb["elegidas"] if fb else None,
                                        "d": c["d"] if c else None, "H_d": c["H_d"] if c else None,
                                        "razon": c["razon"] if c else None},
                          "traza": simple["pasos"], "conteo": conteo}
        return inf

    # Ponderada (Chvátal 1979).
    pond = voraz_ponderado(categorias, interacciones)
    costo = {i["id"]: i["costo"] for i in interacciones}
    sin_costos = sum(costo[i] for i in simple["elegidas"])
    inf.resultado.append(f"Voraz ponderado: {_conjunto(pond['elegidas'])}, costo {pond['costo_total']}")
    fb = c = None
    if n <= MAX_INTERACCIONES_FUERZA_BRUTA:
        fb = fuerza_bruta_ponderada(categorias, interacciones)
        c = cota_ponderada(interacciones, pond["costo_total"], fb["costo_optimo"])
        inf.resultado.append(f"Costo mínimo (fuerza bruta): {fb['costo_optimo']} con {_conjunto(fb['elegidas'])}")
        inf.resultado.append(f"Razón {pond['costo_total']}/{fb['costo_optimo']} = {float(c['razon']):.4f} ≤ "
                             f"H({c['d']}) = {float(c['H_d']):.4f} (Chvátal 1979) {marca(c['cumple'])}")
    else:
        inf.resultado.append(f"Costo mínimo: no se calcula (n = {n} > {MAX_INTERACCIONES_FUERZA_BRUTA}).")
    inf.resultado.append(f"Sin costos el voraz elegía {_conjunto(simple['elegidas'])} (costo {sin_costos})")
    inf.corto = f"costo {pond['costo_total']}" + (f", mínimo {fb['costo_optimo']}" if fb else "")
    inf.traza.append("Vuelta por vuelta: menor costo/nuevas (productos cruzados; empate: menor índice).")
    for p in pond["pasos"]:
        inf.traza.append(f"Vuelta {p['paso']}: faltan {_conjunto(p['faltan'])}")
        inf.traza.append("  costo/nuevas: " + ", ".join(f"{i} = {t}" for i, t in p["razones"].items()))
        texto = f"  elige {p['elegida']} (costo {p['costo']}, aporta {p['aporte']})"
        if p["empate"]:
            texto += f"; empata con {', '.join(p['empatadas'])} y gana por menor índice"
        inf.traza.append(texto)
    inf.traza.append(f"Costo total del voraz ponderado: {pond['costo_total']}")
    conteo = contar_ponderado_por_linea(categorias, interacciones)
    _eficiencia_voraz(inf, conteo, n, r, "voraz ponderado, secciones 4 y 6")
    inf.funcion_medida = lambda: voraz_ponderado(categorias, interacciones, con_traza=False)
    inf.que_se_mide = "voraz ponderado (sin traza)"
    cubre = es_cobertura(categorias, interacciones, pond["elegidas"])
    inf.verificacion.append(f"La selección del voraz ponderado cubre todas las categorías {marca(cubre)}")
    inf.comprobaciones += [("cobertura", cubre), ("conteo por línea", conteo["coincide"])]
    if fb:
        inf.verificacion.append(f"Fuerza bruta ponderada (2^{n} = {2 ** n} subconjuntos): costo mínimo "
                                f"{fb['costo_optimo']} ≤ {pond['costo_total']} del voraz {SI}")
        inf.verificacion.append(f"Garantía H(d) (Chvátal 1979): d = {c['d']}, H(d) = {_fraccion(c['H_d'])}, "
                                f"razón = {_fraccion(c['razon'])} ≤ H(d) {marca(c['cumple'])}")
        inf.comprobaciones.append(("razón ≤ H(d)", c["cumple"]))
    else:
        inf.verificacion.append(f"Fuerza bruta: no aplica (n = {n} > {MAX_INTERACCIONES_FUERZA_BRUTA}).")
    inf.datos_json = {"resultado": {"elegidas": pond["elegidas"], "costo": pond["costo_total"],
                                    "costo_optimo": fb["costo_optimo"] if fb else None,
                                    "optimo_elegidas": fb["elegidas"] if fb else None,
                                    "d": c["d"] if c else None, "H_d": c["H_d"] if c else None,
                                    "razon": c["razon"] if c else None, "cita": "Chvátal (1979)",
                                    "sin_costos": {"elegidas": simple["elegidas"], "costo": sin_costos}},
                      "traza": pond["pasos"], "conteo": conteo}
    return inf


def _informe_conjunto(caso):
    inf = Informe()
    etapas, inters, B = caso["etapas"], caso["interacciones"], caso["B"]
    n, m, r = len(etapas), len(inters), len(caso["categorias"])
    T = sum(e["t"] for e in etapas)
    inf.n_entrada = {"n": n, "m": m, "r": r, "B": B}
    inf.entrada.append(f"Tamaño de la entrada: n = {n} etapas, m = {m} interacciones, r = {r} categorías, "
                       f"B = {B} (único, para auditar y acelerar)")
    inf.entrada += _tabla(["etapa", "t", "c", "d"], [(i, e["t"], e["c"], e["d"]) for i, e in enumerate(etapas, 1)],
                          [6, 6, 6, 6])
    tmp = Informe()
    _datos_auditoria(tmp, caso["categorias"], inters, True)
    inf.entrada += tmp.entrada[1:]

    comp = comparar(caso)
    e, v = comp["exacta"], comp["voraz"]

    def linea_auditoria(nombre, simbolo, x):
        if "a" not in x:
            return f"Auditoría {nombre}: INFACTIBLE ({x['motivo']})"
        sobra = f"sobra B − {simbolo} = {B - x['a']}" if x["estado"] == "ok" else x["motivo"]
        return f"Auditoría {nombre}: {simbolo} = {x['a']} {_conjunto(x['auditar'])}; {sobra}"

    inf.resultado.append(linea_auditoria("exacta", "a*", e))
    inf.resultado.append(linea_auditoria("voraz ", "aᵥ", v))
    partes = []
    for nombre, x in (("exacta", e), ("voraz", v)):
        if x["estado"] == "ok":
            partes.append(f"{nombre} acelera {_conjunto(x['etapas_aceleradas'])}, duración {T} → {x['duracion_final']}")
    if partes:
        inf.resultado.append("; ".join(partes))
    fila = comp["ultima_fila"]
    if comp["perdida"] is not None:
        inf.resultado.append(f"Pérdida = DP[n][B−a*] − DP[n][B−aᵥ] = {fila[B - e['a']]} − {fila[B - v['a']]} = "
                             f"{comp['perdida']}; tope teórico {comp['perdida_teorica_max']} "
                             f"(aᵥ ≤ mín(B, ⌊H({comp['d']})·a*⌋) = {comp['tope']})")
    elif e["estado"] == "ok":
        inf.resultado.append(f"Pérdida: no se puede calcular ({v.get('motivo', v['estado'])}); "
                             f"tope teórico {comp['perdida_teorica_max']}")
    inf.corto = (f"a*={e.get('a', '-')}, aᵥ={v.get('a', '-')}, pérdida "
                 f"{comp['perdida'] if comp['perdida'] is not None else '-'}")

    # [3] Traza: vueltas del voraz ponderado, última fila de la DP y reconstrucciones.
    if not factibilidad(caso["categorias"], inters):
        pond = voraz_ponderado(caso["categorias"], inters)
        inf.traza.append("Voraz ponderado, vuelta por vuelta (menor costo/nuevas):")
        for p in pond["pasos"]:
            inf.traza.append(f"  Vuelta {p['paso']}: faltan {_conjunto(p['faltan'])}; costo/nuevas: "
                             + ", ".join(f"{i} = {t}" for i, t in p["razones"].items())
                             + f"; elige {p['elegida']} (costo {p['costo']}, aporta {p['aporte']})")
        inf.datos_json["traza_voraz"] = pond["pasos"]
    if fila is not None:
        inf.traza.append(f"Tabla DP llenada UNA vez con presupuesto B = {B}: {comp['casillas_tabla']} casillas.")
        if len(fila) <= MAX_VALORES_FILA:
            inf.traza.append(f"Última fila DP[n][b], b = 0..{B}: {fila}")
        for nombre, x in (("exacta", e), ("voraz", v)):
            if x["estado"] != "ok":
                continue
            inf.traza.append(f"Reconstrucción {nombre}, desde la columna b = {x['presupuesto_aceleracion']}:")
            inf.traza += _tabla(["etapa", "b", "DP[i][b]", "DP[i-1][b]", "decisión", "queda"],
                                [(p["etapa"], p["b"], p["DP[i][b]"], p["DP[i-1][b]"], p["decision"],
                                  p["presupuesto_restante"]) for p in x["reconstruccion"]], [6, 6, 9, 10, 12, 6])

    # [4] Conteo: la tabla con presupuesto B (Algoritmo 4) y el voraz ponderado.
    veces = contar_por_linea(etapas, B)
    s, k = veces[8], veces[15]
    total, formula = sum(veces.values()), formula_operaciones(n, B, s, k)
    ok_dp = total == formula and all(f(n, B, s, k) == veces[ln] for ln, _, _, f in LINEAS_ALGORITMO_4)
    inf.eficiencia += [
        "Ecuación: T = T_DP(n, B) + T_voraz(m, r)",
        "  T_DP(n, B) = 3nB + 9n + 2B + 9 + s + k   (tabla llenada una vez con B)",
        f"  Cantidades: n = {n}, B = {B}, s = {s}, k = {k}; contadas = {total}; fórmula = {formula} {marca(ok_dp)}",
    ]
    ok_v = True
    if not factibilidad(caso["categorias"], inters):
        cv = contar_ponderado_por_linea(caso["categorias"], inters)
        q = cv["cantidades"]
        ok_v = cv["coincide"]
        inf.eficiencia += [
            "  T_voraz(m, r) = 3r + 2m + 5 + 2km + 5k + 3N + 2P + Q + U + 2S",
            f"  Cantidades: m = {m}, r = {r}, k = {q['k']}, N = {q['N']}, P = {q['P']}, Q = {q['Q']}, "
            f"U = {q['U']}, S = {q['S']}; contadas = {cv['total']}; fórmula = {cv['formula']} {marca(ok_v)}",
        ]
    inf.coincide_formula = ok_dp and ok_v
    inf.eficiencia += [
        "Cota de TIEMPO: exacta O(2^m + m·r + n·B); voraz O(m·r·mín(m, r) + n·B)",
        "Cota de MEMORIA: Θ(2^m + n·B) (arreglos de la fuerza bruta ponderada y la tabla DP)",
    ]
    inf.funcion_medida = lambda: comparar(caso)
    inf.que_se_mide = "comparar (exacta + voraz sobre la misma tabla)"

    # [5] Verificación.
    inf.comprobaciones.append(("conteo por línea", inf.coincide_formula))
    if e["estado"] == "ok":
        val = es_valida(caso, e)
        inf.verificacion.append(f"La solución exacta cubre todo y cabe en B {marca(val)}")
        inf.comprobaciones.append(("exacta válida", val))
        nd = no_decrece(fila)
        inf.verificacion.append(f"DP[n][b] no decrece en b {marca(nd)}")
        inf.comprobaciones.append(("DP no decrece", nd))
    if v["estado"] == "ok":
        val = es_valida(caso, v)
        inf.verificacion.append(f"La solución con el voraz cubre todo y cabe en B {marca(val)}")
        cumple = comp["perdida"] is None or 0 <= comp["perdida"] <= comp["perdida_teorica_max"]
        inf.verificacion.append(f"0 ≤ pérdida ({comp['perdida']}) ≤ tope teórico ({comp['perdida_teorica_max']}) "
                                f"{marca(cumple)}")
        inf.comprobaciones += [("voraz válida", val), ("pérdida ≤ tope", cumple)]
    if "a" in e and "a" in v:
        c = cota_ponderada(inters, v["a"], e["a"])
        inf.verificacion.append(f"Garantía H(d) (Chvátal 1979): d = {c['d']}, H(d) = {_fraccion(c['H_d'])}, "
                                f"aᵥ/a* = {_fraccion(c['razon'])} ≤ H(d) {marca(c['cumple'])}")
        inf.comprobaciones.append(("aᵥ/a* ≤ H(d)", c["cumple"]))
    if n + m <= MAX_FUERZA_BRUTA_CONJUNTA and m <= MAX_INTERACCIONES_FUERZA_BRUTA:
        fb = fuerza_bruta_conjunta(caso)
        if fb is None:
            ok = e["estado"] != "ok"
            inf.verificacion.append(f"Fuerza bruta conjunta: ninguna auditoría cabe en B; la exacta dice "
                                    f"«{e['estado']}» {marca(ok)}")
        else:
            ok = e["estado"] == "ok" and e["reduccion"] == fb["reduccion"]
            inf.verificacion.append(f"Fuerza bruta conjunta ({fb['pares_revisados']} pares): reducción "
                                    f"{fb['reduccion']}; la exacta da {e.get('reduccion', '-')} {marca(ok)}")
        inf.comprobaciones.append(("fuerza bruta conjunta", ok))
    else:
        inf.verificacion.append(f"Fuerza bruta conjunta: no aplica (m + n = {m + n} > {MAX_FUERZA_BRUTA_CONJUNTA}).")
    inf.datos_json.update({"resultado": comp})
    return inf


def _informe_paralelo(caso):
    inf = Informe()
    etapas, aristas, B = caso["etapas"], caso["aristas"], caso["B"]
    n, m = len(etapas), len(aristas)
    ids = [e["id"] for e in etapas]
    inf.n_entrada = {"n": n, "m": m, "B": B}
    inf.entrada.append(f"Tamaño de la entrada: n = {n} etapas, m = {m} aristas, B = {B}")
    ancho_id = max([5] + [len(i) for i in ids])
    inf.entrada += _tabla(["etapa", "t", "c", "d"], [(e["id"], e["t"], e["c"], e["d"]) for e in etapas],
                          [ancho_id, 6, 6, 6])
    inf.entrada.append("Aristas (u→v: v empieza cuando termina u): "
                       + (", ".join(f"{u}→{v}" for u, v in aristas) or "ninguna"))

    suc = sucesores(caso)
    orden = orden_topologico(n, suc)
    t = [e["t"] for e in etapas]
    dur0 = ruta_mas_larga(orden, suc, t)[0]
    ruta0 = [ids[v] for v in ruta_critica(orden, suc, t, ids)]
    h = dag_heuristica(caso)
    ex = dag_exacto(caso) if n <= MAX_ETAPAS_EXACTO else None

    def ordenado(lista):
        return _conjunto(sorted(lista, key=ids.index))

    inf.resultado.append(f"Orden topológico: {', '.join(ids[v] for v in orden)}; duración original {dur0}, "
                         f"ruta crítica {_ruta(ruta0)}")
    inf.resultado.append(f"Heurística: {ordenado(h['aceleradas'])}, costo {h['costo']}, duración {h['duracion']}, "
                         f"ruta final {_ruta(h['ruta_critica'])}")
    if ex:
        inf.resultado.append(f"Exacto:     {ordenado(ex['aceleradas'])}, costo {ex['costo']}, duración "
                             f"{ex['duracion']}, ruta final {_ruta(ex['ruta_critica'])}")
    else:
        inf.resultado.append(f"Exacto: no se corre (n = {n} > {MAX_ETAPAS_EXACTO}).")
    inf.corto = (f"heur {ordenado(h['aceleradas'])} {h['duracion']}"
                 + (f"; exacto {ordenado(ex['aceleradas'])} {ex['duracion']}" if ex else ""))

    inf.traza.append("Heurística vuelta por vuelta: ruta crítica (la lexicográficamente menor),")
    inf.traza.append("candidatas d/c (mayor razón; empate: mayor d, luego menor índice) y resto de B.")
    for p in h["pasos"]:
        inf.traza.append(f"Vuelta {p['paso']}: ruta crítica {_ruta(p['ruta_critica'])}, duración {p['duracion']}")
        if p["candidatas"]:
            inf.traza.append("  candidatas d/c: " + ", ".join(f"{i} = {r}" for i, r in p["candidatas"].items()))
        if p["elegida"] is None:
            inf.traza.append(f"  ninguna candidata cabe; presupuesto restante {p['presupuesto_restante']}: fin")
        else:
            inf.traza.append(f"  acelera {p['elegida']}; presupuesto restante {p['presupuesto_restante']}")
    if ex:
        inf.traza.append(f"Exacto: 2^{n} = {ex['revisados']} subconjuntos, {ex['caben']} caben en B; gana el de menor")
        inf.traza.append("duración (empate: menor costo, luego el primero en orden de máscara).")

    k = modulo_dag.contar_por_linea(caso)
    inf.coincide_formula = k["coincide"]
    inf.eficiencia += [
        "Ecuación: T(n, m) = T_orden + T_ruta = (8n + 5m + 7) + (5n + 2m + 3 + w + y)",
        f"Cantidades: n = {n}, m = {m}, w = {k['w']} (mejoras de ini), y = {k['y']} (mejoras de duración)",
        f"Operaciones contadas = {k['total']}; fórmula = {k['formula_orden'] + k['formula_ruta']}; "
        f"{k['cota_inferior']} ≤ T ≤ {k['cota_superior']} {marca(k['coincide'])}",
        "Cota de TIEMPO: duración Θ(n+m); heurística O(n·(n+m)); exacto O(2^n·(n+m))",
        "Cota de MEMORIA: heurística Θ(n+m); exacto Θ(2^n) (costo de cada subconjunto)",
    ]
    inf.funcion_medida = lambda: dag_heuristica(caso, con_traza=False)
    inf.que_se_mide = "heurística (sin traza)"
    if ex:
        inf.extra_medicion.append(("exacto", lambda: dag_exacto(caso)))

    inf.comprobaciones.append(("conteo por línea", k["coincide"]))
    cabe = h["costo"] <= B
    inf.verificacion.append(f"Heurística dentro del presupuesto ({h['costo']} ≤ {B}) {marca(cabe)}")
    inf.comprobaciones.append(("heurística ≤ B", cabe))
    if ex:
        mejor = ex["duracion"] <= h["duracion"]
        inf.verificacion.append(f"Exacto (fuerza bruta, 2^{n} subconjuntos) no peor que la heurística: "
                                f"{ex['duracion']} ≤ {h['duracion']} {marca(mejor)}")
        inf.comprobaciones.append(("exacto ≤ heurística", mejor))
    if n <= MAX_ETAPAS_EXHAUSTIVA:
        exh = ruta_exhaustiva(caso)
        igual = exh == dur0
        inf.verificacion.append(f"Ruta más larga por búsqueda exhaustiva de caminos: {exh} = {dur0} {marca(igual)}")
        inf.comprobaciones.append(("ruta exhaustiva", igual))
        suma = sum((etapas[ids.index(i)]["t"] - (etapas[ids.index(i)]["d"] if i in h["aceleradas"] else 0))
                   for i in h["ruta_critica"])
        inf.verificacion.append(f"La ruta final de la heurística suma su duración ({suma}) {marca(suma == h['duracion'])}")
        inf.comprobaciones.append(("ruta suma la duración", suma == h["duracion"]))
    inf.verificacion.append("Garantía H(d): no aplica (la heurística del grafo no tiene una cota como H(d)).")
    inf.control = comprobar_control_dag(caso, h, ex)
    inf.datos_json = {"resultado": {"orden_topologico": [ids[v] for v in orden], "duracion_original": dur0,
                                    "ruta_critica_original": ruta0, "heuristica": h, "exacto": ex,
                                    "es_cadena": es_cadena(caso)},
                      "conteo": k}
    return inf


def construir_informe(tipo, datos, clase):
    if tipo == "aceleracion":
        return _informe_aceleracion(datos)
    if tipo == "auditoria":
        return _informe_auditoria(datos, clase == "ponderada")
    if tipo == "combinado":
        return _informe_conjunto(datos)
    return _informe_paralelo(datos)


# ---------------------------------------------------------------------------
# Escribir el .log, el .json y la línea del historial
# ---------------------------------------------------------------------------

def _id_de(tipo, datos):
    return datos["id"] if tipo in ("combinado", "dag") else datos[0]


def _seguro(texto):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", str(texto)).strip("_")[:60] or "caso"


def _destino(carpeta, sello, id_caso, extension):
    base = f"{sello}_{_seguro(id_caso)}"
    ruta, extra = carpeta / f"{base}{extension}", 2
    while ruta.exists():
        ruta = carpeta / f"{base}-{extra}{extension}"
        extra += 1
    return ruta


def _encabezado(ahora, id_caso, clase, archivo, formato, semilla):
    titulo = "PROYECTO RUTA · G3 · ADAG 2026-B"
    fecha = ahora.strftime("%Y-%m-%d %H:%M:%S")

    def par(izq, der):
        """Las dos columnas en una línea; si no caben en ANCHO, una debajo de la otra."""
        junto = f"{izq:<20}{der}" if len(izq) < 20 else f"{izq}   {der}"
        return [junto] if len(junto) <= ANCHO else _envolver(izq) + _envolver(der)

    return (["=" * ANCHO, titulo + fecha.rjust(ANCHO - len(titulo))]
            + par(f"Caso: {id_caso}", f"Tipo: {TIPOS[clase]}")
            + par(f"Archivo: {archivo}", f"Formato: {formato}")
            + _envolver(f"Versión: {version_git()}   Python: {platform.python_version()}   Semilla: {semilla}")
            + ["=" * ANCHO])


def ruta_mostrada(ruta):
    """La ruta relativa a la raíz del repositorio si está dentro; si no, tal cual."""
    try:
        return Path(ruta).resolve().relative_to(RAIZ).as_posix()
    except (ValueError, OSError):
        return str(ruta)


def otros_datos(tipo, respuesta):
    """[(clave, valor)] de la respuesta del resolver que el .log no conoce (ver CAMPOS_CONOCIDOS)."""
    if not isinstance(respuesta, dict):
        return []
    otros = [(k, v) for k, v in respuesta.items()
             if k not in CAMPOS_CONOCIDOS[""] and not str(k).startswith(("log", "medicion"))]
    resultado = respuesta.get("resultado")
    if isinstance(resultado, dict):
        otros += [(f"resultado.{k}", v) for k, v in resultado.items() if k not in CAMPOS_CONOCIDOS.get(tipo, set())]
    return otros


def _texto_corto(valor):
    try:
        texto = json.dumps(a_json(valor), ensure_ascii=False)
    except (TypeError, ValueError):
        texto = repr(valor)
    return texto if len(texto) <= MAX_TEXTO_OTRO else texto[:MAX_TEXTO_OTRO - 1] + "…"


def registrar(archivo, formato, tipo, datos, salida, variante=None, ahora=None, respuesta=None):
    """Escribe el .log y el .json del caso y agrega su línea al historial.

    archivo: ruta (o nombre) del archivo de entrada, tal como se mostrará.
    formato: «propio», «monitor (variante)», «lote #k», ...
    tipo, datos: lo que devuelve lectura.leer_cualquiera.
    respuesta: el diccionario que devuelve servidor.RESOLVEDORES[tipo] (el mismo
        que recibe la página). Va completo al .json y sus campos desconocidos
        salen en [2] RESULTADO como «Otros datos».
    Devuelve {"log", "json", "fila", "correcto", "registro"}.
    """
    ahora = ahora or datetime.now().replace(microsecond=0)
    sello = ahora.strftime("%Y%m%d-%H%M%S")
    salida = Path(salida)
    carpeta = salida / "logs"
    carpeta.mkdir(parents=True, exist_ok=True)
    clase = clase_de(tipo, datos, variante)
    id_caso = _id_de(tipo, datos)
    archivo = ruta_mostrada(archivo)
    semilla = semilla_de(id_caso)

    inf = construir_informe(tipo, datos, clase)
    otros = otros_datos(tipo, respuesta)
    if otros:
        inf.resultado.append("Otros datos del resultado (campos de la respuesta que este log no conoce):")
        inf.resultado += [f"  {k} = {_texto_corto(v)}" for k, v in otros]

    # Mediciones aparte: no tocan la corrida de la que salen el resultado y el conteo.
    tiempo_ms = medir_tiempo(inf.funcion_medida)
    memoria_kb = medir_memoria(inf.funcion_medida)
    inf.eficiencia.append(f"Tiempo medido ({inf.que_se_mide}, mediana de {REPETICIONES_TIEMPO}) = {tiempo_ms:.4f} ms")
    inf.eficiencia.append(f"Memoria pico medida con tracemalloc (corrida aparte): {memoria_kb:.1f} KB")
    extras = {}
    for nombre, funcion in inf.extra_medicion:
        t_extra = medir_tiempo(funcion, REPETICIONES_TIEMPO if inf.n_entrada.get("n", 0) <= 12 else 1)
        m_extra = medir_memoria(funcion)
        reps = REPETICIONES_TIEMPO if inf.n_entrada.get("n", 0) <= 12 else 1
        cuantas = f"mediana de {reps}" if reps > 1 else "1 corrida"
        inf.eficiencia.append(f"Tiempo medido ({nombre}, {cuantas}) = {t_extra:.4f} ms; memoria pico {m_extra:.1f} KB")
        extras[nombre] = {"tiempo_ms": t_extra, "repeticiones": reps, "memoria_kb": m_extra}

    if inf.control is not None:
        inf.verificacion.append(f"Control de la guía ({inf.control['nombre']}): {marca(inf.control['ok'])}")
        for que, esperado, obtenido, ok in inf.control["items"]:
            inf.verificacion.append(f"  {que}: esperado {esperado}, obtenido {obtenido} {marca(ok)}")
        inf.comprobaciones.append(("control de la guía", inf.control["ok"]))
    else:
        inf.verificacion.append("Control de la guía: no aplica (el caso no es un control).")

    fallas = [nombre for nombre, ok in inf.comprobaciones if ok is False]
    correcto = not fallas
    veredicto = ("CORRECTO: todas las comprobaciones pasan." if correcto
                 else "REVISAR: falla " + ", ".join(fallas) + ".")

    texto = _encabezado(ahora, id_caso, clase, archivo, formato, semilla)
    for numero, titulo, cuerpo in ((1, "ENTRADA", inf.entrada), (2, "RESULTADO", inf.resultado),
                                   (3, "TRAZA", inf.traza), (4, "EFICIENCIA", inf.eficiencia),
                                   (5, "VERIFICACIÓN", inf.verificacion), (6, "VEREDICTO", [veredicto])):
        texto += [f"[{numero}] {titulo}", "-" * ANCHO]
        for linea in cuerpo:
            texto += _envolver(linea)
        texto.append("")
    texto[-1] = "=" * ANCHO

    ruta_log = _destino(carpeta, sello, id_caso, ".log")
    ruta_log.write_text("\n".join(texto) + "\n", encoding="utf-8")
    ruta_json = ruta_log.with_suffix(".json")
    registro = {
        "fecha": ahora.isoformat(), "archivo": str(archivo), "formato": formato, "id": id_caso,
        "tipo": TIPOS[clase], "clase": clase, "version": version_git(),
        "python": platform.python_version(), "semilla": semilla, "entrada_tamano": inf.n_entrada,
        "resultado_corto": inf.corto, **inf.datos_json,
        "eficiencia": {"coincide_formula": inf.coincide_formula, "tiempo_ms_mediana": tiempo_ms,
                       "repeticiones": REPETICIONES_TIEMPO, "memoria_pico_kb": memoria_kb,
                       "que_se_mide": inf.que_se_mide, "otras": extras},
        "verificacion": [{"comprobacion": c, "ok": ok} for c, ok in inf.comprobaciones],
        "control": inf.control, "veredicto": "CORRECTO" if correcto else "REVISAR", "fallas": fallas,
        "otros_datos": {k: v for k, v in otros},
        "respuesta": respuesta,
    }
    ruta_json.write_text(json.dumps(a_json(registro), ensure_ascii=False, indent=2), encoding="utf-8")

    fila = {"fecha": ahora.isoformat(sep=" "), "archivo": str(archivo), "id": id_caso, "tipo": TIPOS[clase],
            "resultado": inf.corto, "tiempo_ms": f"{tiempo_ms:.4f}", "memoria_kb": f"{memoria_kb:.1f}",
            "coincide_formula": _si_no(inf.coincide_formula),
            "coincide_control": _si_no(inf.control["ok"]) if inf.control else "no aplica"}
    agregar_historial(salida / "historial.csv", fila)
    return {"log": ruta_log, "json": ruta_json, "fila": fila, "correcto": correcto, "registro": registro}


def registrar_error(archivo, formato, tipo, datos, error, traza, salida, variante=None, ahora=None):
    """Un caso válido cuyo resolver lanzó una excepción: .log y .json con el traceback.

    traza: el texto de traceback.format_exc(). Se guardan las últimas
    MAX_LINEAS_TRAZA líneas. El veredicto es ERROR y la línea del historial lo dice.
    """
    ahora = ahora or datetime.now().replace(microsecond=0)
    salida = Path(salida)
    carpeta = salida / "logs"
    carpeta.mkdir(parents=True, exist_ok=True)
    try:
        clase = clase_de(tipo, datos, variante)
    except Exception:                          # los datos mismos pueden ser el problema
        clase = {"auditoria": "auditoria", "combinado": "conjunto", "dag": "paralelo_sin_cruce"}.get(tipo, "aceleracion")
    try:
        id_caso = _id_de(tipo, datos)
    except Exception:
        id_caso = Path(str(archivo)).stem
    archivo = ruta_mostrada(archivo)
    mensaje = f"{type(error).__name__}: {error}"
    lineas_traza = [l for l in str(traza).rstrip().splitlines()][-MAX_LINEAS_TRAZA:]
    secciones = [
        (1, "ENTRADA", [f"Datos leídos: {_texto_corto(datos)}"]),
        (2, "RESULTADO", [f"No se obtuvo: el resolver lanzó {mensaje}"]),
        (3, "TRAZA", ["Traceback (últimas líneas):"] + ["  " + l for l in lineas_traza]),
        (4, "EFICIENCIA", ["No se midió: el caso no terminó."]),
        (5, "VERIFICACIÓN", ["No aplica: no hay resultado que comprobar."]),
        (6, "VEREDICTO", [f"ERROR: {mensaje}"]),
    ]
    texto = _encabezado(ahora, id_caso, clase, archivo, formato, semilla_de(id_caso))
    for numero, titulo, cuerpo in secciones:
        texto += [f"[{numero}] {titulo}", "-" * ANCHO]
        for linea in cuerpo:
            texto += _envolver(linea)
        texto.append("")
    texto[-1] = "=" * ANCHO
    ruta_log = _destino(carpeta, ahora.strftime("%Y%m%d-%H%M%S"), id_caso, ".log")
    ruta_log.write_text("\n".join(texto) + "\n", encoding="utf-8")
    ruta_json = ruta_log.with_suffix(".json")
    registro = {"fecha": ahora.isoformat(), "archivo": str(archivo), "formato": formato, "id": id_caso,
                "tipo": TIPOS[clase], "clase": clase, "version": version_git(), "python": platform.python_version(),
                "veredicto": "ERROR", "error": mensaje, "traza": lineas_traza}
    ruta_json.write_text(json.dumps(a_json(registro), ensure_ascii=False, indent=2), encoding="utf-8")
    fila = {"fecha": ahora.isoformat(sep=" "), "archivo": str(archivo), "id": id_caso, "tipo": TIPOS[clase],
            "resultado": f"ERROR: {mensaje}", "tiempo_ms": "", "memoria_kb": "", "coincide_formula": "sin comprobar",
            "coincide_control": "no aplica"}
    agregar_historial(salida / "historial.csv", fila)
    return {"log": ruta_log, "json": ruta_json, "fila": fila, "correcto": False, "registro": registro}


def _si_no(valor):
    return "sin comprobar" if valor is None else ("sí" if valor else "no")


def agregar_historial(ruta, fila):
    nuevo = not Path(ruta).exists()
    with open(ruta, "a", encoding="utf-8", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=COLUMNAS_HISTORIAL)
        if nuevo:
            escritor.writeheader()
        escritor.writerow(fila)


def registrar_invalido(archivo, error, salida, ahora=None):
    """Un caso que no se pudo leer: solo va al historial (no tiene .log)."""
    ahora = ahora or datetime.now().replace(microsecond=0)
    fila = {"fecha": ahora.isoformat(sep=" "), "archivo": ruta_mostrada(archivo), "id": "", "tipo": "inválido",
            "resultado": str(error), "tiempo_ms": "", "memoria_kb": "", "coincide_formula": "no aplica",
            "coincide_control": "no aplica"}
    Path(salida).mkdir(parents=True, exist_ok=True)
    agregar_historial(Path(salida) / "historial.csv", fila)
    return {"log": None, "json": None, "fila": fila, "correcto": False}


def escribir_resumen(registros, salida, ahora):
    """resultados/logs/<fecha>_resumen.log: una fila por caso (caso, tipo, resultado, tiempo, ✓/✗)."""
    carpeta = Path(salida) / "logs"
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta = _destino(carpeta, ahora.strftime("%Y%m%d-%H%M%S"), "resumen", ".log")
    lineas = ["=" * ANCHO,
              "PROYECTO RUTA · G3 · ADAG 2026-B · RESUMEN".ljust(ANCHO - 19) + ahora.strftime("%Y-%m-%d %H:%M:%S"),
              f"Versión: {version_git()}   Python: {platform.python_version()}   Casos: {len(registros)}",
              "=" * ANCHO,
              f"{'caso':<22} {'tipo':<20} {'tiempo ms':>9} ok resultado",
              "-" * ANCHO]
    correctos = 0
    for r in registros:
        f = r["fila"]
        ok = r["correcto"]
        correctos += bool(ok)
        caso = str(f["id"] or Path(f["archivo"]).name)
        if len(caso) > 22:
            lineas.append(caso)
            caso = ""
        inicio = f"{caso:<22} {f['tipo'][:20]:<20} {f['tiempo_ms']:>9} {SI if ok else NO}  "
        partes = textwrap.wrap(f["resultado"], ANCHO - len(inicio)) or [""]
        lineas.append(inicio + partes[0])
        lineas += [" " * len(inicio) + p for p in partes[1:]]
    lineas += ["-" * ANCHO, f"Correctos: {correctos} de {len(registros)}.", "=" * ANCHO]
    ruta.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    return ruta


def empaquetar_entrega(registros, resumen, salida, ahora):
    """Crea <salida>/entrega_<fecha>/ con los .log, .json, el resumen y el historial, y su .zip."""
    salida = Path(salida)
    carpeta = salida / f"entrega_{ahora.strftime('%Y%m%d-%H%M%S')}"
    extra = 2
    while carpeta.exists():
        carpeta = salida / f"entrega_{ahora.strftime('%Y%m%d-%H%M%S')}-{extra}"
        extra += 1
    carpeta.mkdir(parents=True)
    for r in registros:
        for clave in ("log", "json"):
            if r.get(clave):
                shutil.copy2(r[clave], carpeta / Path(r[clave]).name)
    if resumen:
        shutil.copy2(resumen, carpeta / Path(resumen).name)
    historial = salida / "historial.csv"
    if historial.exists():
        shutil.copy2(historial, carpeta / "historial.csv")
    zip_ruta = carpeta.with_suffix(".zip")
    with zipfile.ZipFile(zip_ruta, "w", zipfile.ZIP_DEFLATED) as z:
        for archivo in sorted(carpeta.iterdir()):
            z.write(archivo, f"{carpeta.name}/{archivo.name}")
    return carpeta, zip_ruta
