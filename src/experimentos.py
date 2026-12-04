"""Validación experimental de la Parte 1: tiempo medido contra la T(n) teórica.

Uso: python src/experimentos.py --parte1
     python src/experimentos.py --parte2
     python src/experimentos.py --e6b      (solo E6b; compara con el CSV de E6 ya guardado)
     python src/experimentos.py --e8       (solo E8, variante ponderada)
     python src/experimentos.py --variantes (E9, E9b, E10, E11 y E12)
     python src/experimentos.py --e9b      (solo E9b)
     python src/experimentos.py --dag      (solo E11 y E12, etapas en paralelo)

Experimentos de la Parte 1:
  E1  tiempo de la DP contra n, con B = 1000 fijo.          T teórica: n*B
  E2  tiempo de la DP contra B, con n = 200 fijo.           T teórica: n*B
  E3  fuerza bruta contra DP, n = 10..20.                   T teórica: n*2^n y n*B
  E4  tabla completa contra dos filas, B creciente:         T teórica: n*B
      tiempo y memoria pico (tracemalloc).

Experimentos de la Parte 2 (auditoría, voraz de cobertura):
  E5  tiempo del voraz contra n, con r = 50 fijo.           T teórica: n*r*mín(n,r)
  E6  tiempo del voraz contra r, con n = 500 fijo.          T teórica: n*r*mín(n,r)
  E6b lo mismo en una familia de peor caso (k = r/2 + 1 elecciones con
      interacciones de r/2 categorías), que alcanza la cota n*r*mín(n,r).
  E7  300 casos con n <= 18: razón voraz/óptimo (fuerza bruta) contra H(d).
  E8  variante ponderada: tiempo del voraz ponderado contra n con r = 50
      (T teórica: n*r*mín(n,r)) y, en 300 casos con n <= 18, la razón
      costo(voraz)/costo(óptimo) contra H(d).

Variante «presupuesto conjunto» (src/combinado.py):
  E9  pérdida de reducción por auditar con el voraz: pérdida real
      DP[n][B-a*] - DP[n][B-a_v] y pérdida máxima teórica
      DP[n][B-a*] - DP[n][B-mín(B, piso(H(d)·a*))], con n (etapas) creciente;
      promedio y máximo sobre 200 casos aleatorios por n (m <= 14 interacciones).
  E9b con B al azar entre a* y a_v - 1 (cuando a_v > a*): en cuántos casos la
      exacta cabe y el voraz queda infactible.
  E10 tiempo de combinada_voraz contra n, con n etapas y n interacciones,
      r = 50. T: líneas contadas T_DP(n,B) + T_voraz (cota n*B + n*r*mín(n,r)).

Variante «etapas en paralelo» (src/dag.py):
  E11 orden topológico + ruta más larga con n + m creciente (m = 2n), cinco
      tamaños.                                   T teórica: n + m
  E12 exacto (2^n·(n+m)) contra heurística (n·(n+m)) con n = 8..18, m = 2n:
      tiempos y razón duración heurística / duración exacta.

Reglas de medición (las mismas en las dos partes):
  - Semillas fijas: el mismo comando da los mismos casos.
  - Los casos se generan antes de medir; la generación no entra en el tiempo.
  - time.perf_counter, recolector de basura (gc) desactivado mientras se mide.
  - 1 ejecución de calentamiento + 7 repeticiones; se guarda mediana, mínimo y máximo.
  - La memoria pico se mide en una ejecución aparte, porque tracemalloc hace
    más lento el programa y alteraría el tiempo.

Salidas: CSV en resultados/experimentos/ y PNG en figuras/.
Las gráficas necesitan matplotlib (pip install -r requirements.txt); el
resto del proyecto solo usa la biblioteca estándar.
"""

import csv
import gc
import math
import random
import statistics
import sys
import time
import tracemalloc
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from aceleracion import contar_operaciones, formula_operaciones, resolver, resolver_dos_filas  # noqa: E402
from auditoria import armonico, contar_voraz_por_linea, cota, es_cobertura, fuerza_bruta as fuerza_bruta_auditoria, voraz  # noqa: E402
from auditoria import contar_ponderado_por_linea, cota_ponderada, fuerza_bruta_ponderada, voraz_ponderado  # noqa: E402
from combinado import INFACTIBLE_VORAZ, combinada_voraz, comparar, no_decrece  # noqa: E402
import dag as dag_mod  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_CSV = RAIZ / "resultados" / "experimentos"
CARPETA_FIGURAS = RAIZ / "figuras"

CALENTAMIENTO = 1
REPETICIONES = 7
SEMILLA_BASE = 2026

# Colores: azul y naranja, primeros dos lugares de la paleta categórica validada.
AZUL = "#257de0"
NARANJA = "#f47230"
GRIS = "#666666"


# ---------------------------------------------------------------------------
# Generación de casos y medición
# ---------------------------------------------------------------------------

def generar(n, B, semilla, costo_max=100):
    """Caso reproducible: t en [1,100], d en [0,t], c en [1,costo_max]."""
    rng = random.Random(semilla)
    etapas = []
    for _ in range(n):
        t = rng.randint(1, 100)
        etapas.append({"t": t, "c": rng.randint(1, costo_max), "d": rng.randint(0, t)})
    if B is None:
        B = sum(e["c"] for e in etapas) // 2
    return etapas, B


def fuerza_bruta(etapas, B):
    """Algoritmo 2 del informe (Aceleración-FB): las 2^n máscaras. O(n*2^n)."""
    n = len(etapas)
    mejor, elegida = 0, 0
    for mascara in range(1 << n):
        costo = reduccion = 0
        for i in range(n):
            if mascara >> i & 1:
                costo += etapas[i]["c"]
                reduccion += etapas[i]["d"]
        if costo <= B and reduccion > mejor:
            mejor, elegida = reduccion, mascara
    return mejor, elegida


def medir(funcion, *argumentos):
    """1 calentamiento + 7 repeticiones con gc desactivado. Devuelve segundos."""
    for _ in range(CALENTAMIENTO):
        funcion(*argumentos)
    tiempos = []
    gc_activo = gc.isenabled()
    gc.disable()
    try:
        for _ in range(REPETICIONES):
            inicio = time.perf_counter()
            funcion(*argumentos)
            tiempos.append(time.perf_counter() - inicio)
    finally:
        if gc_activo:
            gc.enable()
    return {"mediana_s": statistics.median(tiempos), "min_s": min(tiempos), "max_s": max(tiempos)}


def memoria_pico(funcion, *argumentos):
    """Memoria pico en bytes de una ejecución, medida con tracemalloc."""
    gc.collect()
    tracemalloc.start()
    funcion(*argumentos)
    _, pico = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    return pico


def pendiente_loglog(xs, ys):
    """Pendiente de la recta de mínimos cuadrados de log(y) contra log(x)."""
    lx = [math.log(x) for x in xs]
    ly = [math.log(y) for y in ys]
    mx, my = statistics.mean(lx), statistics.mean(ly)
    num = sum((a - mx) * (b - my) for a, b in zip(lx, ly))
    den = sum((a - mx) ** 2 for a in lx)
    return num / den


def guardar_csv(nombre, filas):
    CARPETA_CSV.mkdir(parents=True, exist_ok=True)
    ruta = CARPETA_CSV / nombre
    with open(ruta, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=list(filas[0].keys()))
        escritor.writeheader()
        escritor.writerows(filas)
    print(f"  CSV: {ruta.relative_to(RAIZ)}")


def fila_tiempo(experimento, variante, tamano, n, B, medida, teorica):
    return {
        "experimento": experimento,
        "variante": variante,
        "tamano": tamano,
        "n": n,
        "B": B,
        "repeticiones": REPETICIONES,
        "mediana_s": f"{medida['mediana_s']:.6f}",
        "min_s": f"{medida['min_s']:.6f}",
        "max_s": f"{medida['max_s']:.6f}",
        "funcion_teorica": teorica,
        "cociente_ns": f"{medida['mediana_s'] / teorica * 1e9:.4f}",
    }


# ---------------------------------------------------------------------------
# Gráficas
# ---------------------------------------------------------------------------

def _plt():
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update({
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": GRIS,
        "axes.labelcolor": "#191919",
        "xtick.color": GRIS,
        "ytick.color": GRIS,
        "axes.grid": True,
        "grid.color": "#e6e6e6",
        "grid.linewidth": 0.8,
        "lines.linewidth": 2,
        "lines.markersize": 7,
        "font.size": 10,
    })
    return plt


def _guardar(fig, nombre):
    CARPETA_FIGURAS.mkdir(parents=True, exist_ok=True)
    ruta = CARPETA_FIGURAS / nombre
    fig.tight_layout()
    fig.savefig(ruta, dpi=150)
    print(f"  PNG: {ruta.relative_to(RAIZ)}")


def graficas_tiempo(prefijo, etiqueta_x, series, titulo, log_y_tiempo=False):
    """Tres gráficas: tiempo vs tamaño, cociente vs tamaño, log-log con pendiente.

    series: lista de (nombre, color, xs, medianas, mins, maxs, teoricas, texto_teorica).
    """
    plt = _plt()

    fig, ax = plt.subplots(figsize=(6.4, 4))
    for nombre, color, xs, med, mins, maxs, _, _ in series:
        err = [[m - lo for m, lo in zip(med, mins)], [hi - m for m, hi in zip(med, maxs)]]
        ax.errorbar(xs, med, yerr=err, color=color, marker="o", capsize=3, label=nombre)
    if log_y_tiempo:
        ax.set_yscale("log")
    ax.set_xlabel(etiqueta_x)
    ax.set_ylabel("tiempo (s), mediana de 7; barras = mín y máx")
    ax.set_title(f"{titulo}: tiempo contra tamaño")
    if len(series) > 1:
        ax.legend(frameon=False)
    _guardar(fig, f"{prefijo}_tiempo.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.4, 4))
    for nombre, color, xs, med, _, _, teor, texto in series:
        ax.plot(xs, [m / t * 1e9 for m, t in zip(med, teor)], color=color, marker="o",
                label=f"{nombre}: tiempo / ({texto})")
    ax.set_ylim(bottom=0)
    ax.set_xlabel(etiqueta_x)
    ax.set_ylabel("nanosegundos por unidad de T teórica")
    ax.set_title(f"{titulo}: tiempo / función teórica")
    ax.legend(frameon=False)
    _guardar(fig, f"{prefijo}_cociente.png")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6.4, 4))
    pendientes = {}
    for nombre, color, xs, med, _, _, _, _ in series:
        p = pendiente_loglog(xs, med)
        pendientes[nombre] = p
        ax.loglog(xs, med, color=color, marker="o", label=f"{nombre}: pendiente {p:.2f}")
    ax.set_xlabel(f"{etiqueta_x} (escala log)")
    ax.set_ylabel("tiempo (s, escala log)")
    ax.set_title(f"{titulo}: log-log")
    ax.legend(frameon=False)
    _guardar(fig, f"{prefijo}_loglog.png")
    plt.close(fig)
    return pendientes


# ---------------------------------------------------------------------------
# Experimentos
# ---------------------------------------------------------------------------

def e1():
    print("E1: DP con B = 1000 y n creciente")
    B = 1000
    filas, ops_filas = [], []
    xs, med, mins, maxs, teor = [], [], [], [], []
    for j, n in enumerate([50, 100, 200, 400, 800]):
        etapas, _ = generar(n, B, SEMILLA_BASE + j)
        m = medir(resolver, etapas, B)
        filas.append(fila_tiempo("E1", "dp_tabla_completa", n, n, B, m, n * B))
        xs.append(n); med.append(m["mediana_s"]); mins.append(m["min_s"]); maxs.append(m["max_s"]); teor.append(n * B)

        ops, s, k = contar_operaciones(etapas, B)
        formula = formula_operaciones(n, B, s, k)
        ops_filas.append({
            "n": n, "B": B, "s": s, "k": k, "ops_contadas": ops, "formula": formula,
            "coincide": ops == formula,
            "cota_inferior_3nB+9n+2B+9": 3 * n * B + 9 * n + 2 * B + 9,
            "cota_superior_4nB+11n+2B+9": 4 * n * B + 11 * n + 2 * B + 9,
        })
        print(f"  n = {n}: mediana {m['mediana_s']:.4f} s; ops {ops} = fórmula {formula}: {ops == formula}")
    guardar_csv("E1_dp_vs_n.csv", filas)
    guardar_csv("E1_operaciones.csv", ops_filas)

    pend = graficas_tiempo("E1", "n (etapas), B = 1000",
                           [("DP", AZUL, xs, med, mins, maxs, teor, "n·B")], "E1")

    plt = _plt()
    fig, ax = plt.subplots(figsize=(6.4, 4))
    ax.plot(xs, [f["ops_contadas"] for f in ops_filas], color=AZUL, marker="o", label="operaciones contadas")
    ax.plot(xs, [f["formula"] for f in ops_filas], color=NARANJA, marker="x", linestyle="--",
            label="3nB + 9n + 2B + 9 + s + k")
    ax.fill_between(xs, [f["cota_inferior_3nB+9n+2B+9"] for f in ops_filas],
                    [f["cota_superior_4nB+11n+2B+9"] for f in ops_filas], color=GRIS, alpha=0.12,
                    label="entre 3nB+9n+2B+9 y 4nB+11n+2B+9")
    ax.set_xlabel("n (etapas), B = 1000")
    ax.set_ylabel("líneas ejecutadas")
    ax.set_title("E1: operaciones contadas contra la fórmula")
    ax.legend(frameon=False)
    _guardar(fig, "E1_operaciones.png")
    plt.close(fig)
    return filas, ops_filas, pend


def e2():
    print("E2: DP con n = 200 y B creciente")
    n = 200
    filas = []
    xs, med, mins, maxs, teor = [], [], [], [], []
    for j, B in enumerate([250, 500, 1000, 2000, 4000]):
        etapas, _ = generar(n, B, SEMILLA_BASE + 100 + j)
        m = medir(resolver, etapas, B)
        filas.append(fila_tiempo("E2", "dp_tabla_completa", B, n, B, m, n * B))
        xs.append(B); med.append(m["mediana_s"]); mins.append(m["min_s"]); maxs.append(m["max_s"]); teor.append(n * B)
        print(f"  B = {B}: mediana {m['mediana_s']:.4f} s")
    guardar_csv("E2_dp_vs_B.csv", filas)
    pend = graficas_tiempo("E2", "B (presupuesto), n = 200",
                           [("DP", AZUL, xs, med, mins, maxs, teor, "n·B")], "E2")
    return filas, pend


def e3():
    print("E3: fuerza bruta contra DP, n = 10..20")
    filas = []
    fb = {"xs": [], "med": [], "mins": [], "maxs": [], "teor": []}
    dp = {"xs": [], "med": [], "mins": [], "maxs": [], "teor": []}
    for j, n in enumerate([10, 12, 14, 16, 18, 20]):
        etapas, B = generar(n, None, SEMILLA_BASE + 200 + j)
        mejor_fb, _ = fuerza_bruta(etapas, B)
        if mejor_fb != resolver(etapas, B)["reduccion"]:
            raise RuntimeError(f"E3: la fuerza bruta y la DP no coinciden con n = {n}")
        for nombre, funcion, teorica, destino in [
            ("fuerza_bruta", fuerza_bruta, n * 2 ** n, fb),
            ("dp_tabla_completa", resolver, n * B, dp),
        ]:
            m = medir(funcion, etapas, B)
            filas.append(fila_tiempo("E3", nombre, n, n, B, m, teorica))
            destino["xs"].append(n); destino["med"].append(m["mediana_s"]); destino["mins"].append(m["min_s"])
            destino["maxs"].append(m["max_s"]); destino["teor"].append(teorica)
            print(f"  n = {n}, B = {B}, {nombre}: mediana {m['mediana_s']:.4f} s")
    guardar_csv("E3_fuerza_bruta_vs_dp.csv", filas)
    pend = graficas_tiempo("E3", "n (etapas); B = mitad de la suma de costos", [
        ("Fuerza bruta", NARANJA, fb["xs"], fb["med"], fb["mins"], fb["maxs"], fb["teor"], "n·2^n"),
        ("DP", AZUL, dp["xs"], dp["med"], dp["mins"], dp["maxs"], dp["teor"], "n·B"),
    ], "E3", log_y_tiempo=True)
    return filas, pend


def e4():
    print("E4: tabla completa contra dos filas, n = 200 y B creciente")
    n = 200
    filas = []
    datos = {"completa": {}, "dos": {}}
    for clave in datos:
        datos[clave] = {"xs": [], "med": [], "mins": [], "maxs": [], "teor": [], "mem": []}
    for j, B in enumerate([1000, 2000, 4000, 8000, 16000]):
        etapas, _ = generar(n, B, SEMILLA_BASE + 300 + j)
        a, b = resolver(etapas, B), resolver_dos_filas(etapas, B)
        if (a["reduccion"], a["etapas_aceleradas"]) != (b["reduccion"], b["etapas_aceleradas"]):
            raise RuntimeError(f"E4: las dos variantes no coinciden con B = {B}")
        for clave, nombre, funcion in [("completa", "dp_tabla_completa", resolver),
                                       ("dos", "dp_dos_filas", resolver_dos_filas)]:
            m = medir(funcion, etapas, B)
            pico = memoria_pico(funcion, etapas, B)
            fila = fila_tiempo("E4", nombre, B, n, B, m, n * B)
            fila["memoria_pico_bytes"] = pico
            filas.append(fila)
            d = datos[clave]
            d["xs"].append(B); d["med"].append(m["mediana_s"]); d["mins"].append(m["min_s"])
            d["maxs"].append(m["max_s"]); d["teor"].append(n * B); d["mem"].append(pico)
            print(f"  B = {B}, {nombre}: mediana {m['mediana_s']:.4f} s, memoria pico {pico / 2**20:.2f} MiB")
    guardar_csv("E4_tabla_vs_dos_filas.csv", filas)
    c, d = datos["completa"], datos["dos"]
    pend = graficas_tiempo("E4", "B (presupuesto), n = 200", [
        ("Tabla completa", AZUL, c["xs"], c["med"], c["mins"], c["maxs"], c["teor"], "n·B"),
        ("Dos filas + bits", NARANJA, d["xs"], d["med"], d["mins"], d["maxs"], d["teor"], "n·B"),
    ], "E4")

    plt = _plt()
    fig, ax = plt.subplots(figsize=(6.4, 4))
    pm = {}
    for nombre, color, serie in [("Tabla completa", AZUL, c), ("Dos filas + bits", NARANJA, d)]:
        mib = [m / 2 ** 20 for m in serie["mem"]]
        pm[nombre] = pendiente_loglog(serie["xs"], serie["mem"])
        ax.plot(serie["xs"], mib, color=color, marker="o", label=f"{nombre} (pendiente log-log {pm[nombre]:.2f})")
    ax.set_xlabel("B (presupuesto), n = 200")
    ax.set_ylabel("memoria pico (MiB, tracemalloc)")
    ax.set_title("E4: memoria pico")
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False)
    _guardar(fig, "E4_memoria.png")
    plt.close(fig)
    return filas, pend, pm


def parte1():
    _, _, p1 = e1()
    _, p2 = e2()
    _, p3 = e3()
    _, p4, pm = e4()
    print("Pendientes log-log del tiempo:")
    for nombre, p in [("E1", p1), ("E2", p2), ("E3", p3), ("E4", p4), ("E4 memoria", pm)]:
        print(f"  {nombre}: " + ", ".join(f"{k} {v:.2f}" for k, v in p.items()))


# ---------------------------------------------------------------------------
# Parte 2: voraz de cobertura de auditoría
# ---------------------------------------------------------------------------

def generar_auditoria(n, r, semilla, max_tamano=None):
    """Caso de auditoría reproducible y factible.

    Cada interacción cubre entre 1 y max_tamano categorías al azar (por defecto
    max(1, r // 5)). Cada categoría que quede sin cubrir se le agrega a una
    interacción al azar, para que el caso sea factible.
    """
    rng = random.Random(semilla)
    if max_tamano is None:
        max_tamano = max(1, r // 5)
    categorias = [f"c{i}" for i in range(r)]
    cubre = [set(rng.sample(range(r), rng.randint(1, min(max_tamano, r)))) for _ in range(n)]
    cubiertas = set().union(*cubre)
    for c in range(r):
        if c not in cubiertas:
            cubre[rng.randrange(n)].add(c)
    interacciones = [{"id": f"I{j + 1}", "cubre": [categorias[c] for c in sorted(s)]}
                     for j, s in enumerate(cubre)]
    return categorias, interacciones


def voraz_sin_traza(categorias, interacciones):
    return voraz(categorias, interacciones, con_traza=False)


def fila_voraz(experimento, tamano, n, r, medida, conteo):
    teorica = n * r * min(n, r)
    q = conteo["cantidades"]
    return {
        "experimento": experimento,
        "tamano": tamano,
        "n": n,
        "r": r,
        "repeticiones": REPETICIONES,
        "mediana_s": f"{medida['mediana_s']:.6f}",
        "min_s": f"{medida['min_s']:.6f}",
        "max_s": f"{medida['max_s']:.6f}",
        "funcion_teorica": teorica,
        "cociente_ns": f"{medida['mediana_s'] / teorica * 1e9:.4f}",
        "k": q["k"], "N": q["N"], "P": q["P"], "Q": q["Q"], "U": q["U"], "S": q["S"],
        "ops_contadas": conteo["total"],
        "formula": conteo["formula"],
        "coincide": conteo["coincide"],
        "ns_por_operacion": f"{medida['mediana_s'] / conteo['total'] * 1e9:.4f}",
    }


def grafica_operaciones(prefijo, etiqueta_x, xs, filas, titulo):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6.4, 4))
    ax.plot(xs, [f["ops_contadas"] for f in filas], color=AZUL, marker="o", label="operaciones contadas")
    ax.plot(xs, [f["formula"] for f in filas], color=NARANJA, marker="x", linestyle="--",
            label="3r+2n+5+2kn+5k+3N+2P+Q+U+2S")
    ax.set_xlabel(etiqueta_x)
    ax.set_ylabel("líneas ejecutadas")
    ax.set_title(f"{titulo}: operaciones contadas contra la fórmula")
    ax.legend(frameon=False)
    _guardar(fig, f"{prefijo}_operaciones.png")
    plt.close(fig)


def _experimento_voraz(nombre, etiqueta_x, tamanos, a_caso, semilla):
    filas = []
    xs, med, mins, maxs, teor = [], [], [], [], []
    for j, tamano in enumerate(tamanos):
        n, r = a_caso(tamano)
        categorias, interacciones = generar_auditoria(n, r, semilla + j)
        m = medir(voraz_sin_traza, categorias, interacciones)
        conteo = contar_voraz_por_linea(categorias, interacciones)
        if not conteo["coincide"]:
            raise RuntimeError(f"{nombre}: el conteo no coincide con la fórmula en n = {n}, r = {r}")
        fila = fila_voraz(nombre, tamano, n, r, m, conteo)
        filas.append(fila)
        xs.append(tamano); med.append(m["mediana_s"]); mins.append(m["min_s"]); maxs.append(m["max_s"])
        teor.append(fila["funcion_teorica"])
        print(f"  n = {n}, r = {r}: mediana {m['mediana_s']:.4f} s, k = {conteo['cantidades']['k']}, "
              f"ops {conteo['total']} = fórmula {conteo['formula']}: {conteo['coincide']}")
    pend = graficas_tiempo(nombre, etiqueta_x,
                           [("Voraz", AZUL, xs, med, mins, maxs, teor, "n·r·mín(n,r)")], nombre)
    grafica_operaciones(nombre, etiqueta_x, xs, filas, nombre)
    return filas, pend


def e5():
    print("E5: voraz con r = 50 y n creciente")
    filas, pend = _experimento_voraz("E5", "n (interacciones), r = 50", [200, 400, 800, 1600, 3200],
                                     lambda n: (n, 50), SEMILLA_BASE + 500)
    guardar_csv("E5_voraz_vs_n.csv", filas)
    return filas, pend


def e6():
    print("E6: voraz con n = 500 y r creciente")
    filas, pend = _experimento_voraz("E6", "r (categorías), n = 500", [25, 50, 100, 200, 400],
                                     lambda r: (500, r), SEMILLA_BASE + 600)
    guardar_csv("E6_voraz_vs_r.csv", filas)
    return filas, pend


def e7(cantidad=300):
    print(f"E7: razón voraz/óptimo en {cantidad} casos con n <= 18")
    rng = random.Random(SEMILLA_BASE + 700)
    filas = []
    for i in range(cantidad):
        n = rng.randint(4, 18)
        r = rng.randint(4, 12)
        categorias, interacciones = generar_auditoria(n, r, SEMILLA_BASE + 7000 + i,
                                                      max_tamano=rng.randint(2, max(2, r // 2)))
        elegidas = voraz(categorias, interacciones, con_traza=False)["elegidas"]
        fb = fuerza_bruta_auditoria(categorias, interacciones)
        if not es_cobertura(categorias, interacciones, elegidas):
            raise RuntimeError(f"E7: el voraz no dio una cobertura en el caso {i}")
        c = cota(interacciones, len(elegidas), fb["optimo"])
        filas.append({
            "caso": i, "semilla": SEMILLA_BASE + 7000 + i, "n": n, "r": r, "d": c["d"],
            "voraz": len(elegidas), "optimo": fb["optimo"],
            "razon": f"{float(c['razon']):.6f}", "H_d": f"{float(c['H_d']):.6f}",
            "cumple": c["cumple"],
        })
    guardar_csv("E7_razon_voraz_optimo.csv", filas)

    razones = [float(f["razon"]) for f in filas]
    hs = [float(f["H_d"]) for f in filas]
    peores = sum(1 for x in razones if x > 1)
    print(f"  voraz óptimo en {cantidad - peores} de {cantidad}; peor razón {max(razones):.4f}; "
          f"todos cumplen razón <= H(d): {all(f['cumple'] for f in filas)}")

    plt = _plt()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    valores = sorted(set(razones))
    conteos = [razones.count(v) for v in valores]
    ax1.bar([f"{v:.3f}" for v in valores], conteos, color=AZUL)
    ax1.set_xlabel("razón |voraz| / |óptimo|")
    ax1.set_ylabel("casos")
    ax1.set_title(f"E7: razón en {cantidad} casos (n <= 18)")
    for x, y in zip(range(len(valores)), conteos):
        ax1.annotate(str(y), (x, y), ha="center", va="bottom", fontsize=9)
    ax1.grid(axis="x", visible=False)

    ds = [f["d"] for f in filas]
    ax2.scatter(ds, razones, color=AZUL, alpha=0.35, label="un caso")
    dmax = max(ds)
    xs = list(range(1, dmax + 1))
    ax2.plot(xs, [float(armonico(d)) for d in xs], color=NARANJA, marker="s", linestyle=":",
             label="cota H(d)")
    ax2.axhline(1, color=GRIS, linestyle="--", linewidth=1.2, label="razón 1 (óptimo)")
    ax2.set_xlabel("d = máximo de categorías de una interacción")
    ax2.set_ylabel("razón |voraz| / |óptimo|")
    ax2.set_title("E7: razón contra la cota H(d)")
    ax2.set_ylim(0.9, max(hs) + 0.2)
    ax2.legend(frameon=False, loc="upper left")
    _guardar(fig, "E7_razon.png")
    plt.close(fig)
    return filas


def generar_peor_caso(n, r):
    """Familia de peor caso para el voraz (E6b). Determinista, no usa azar.

    Las categorías se parten en C1, con a = r - r//2 categorías, y C2, con
    m = r//2. La interacción 1 cubre todo C1 (a categorías). Cada una de las
    demás cubre a - 1 categorías de C1 (rotando cuál deja fuera) y una de C2
    (I2 cubre la primera de C2, I3 la segunda, ..., y luego se repiten).
    Todas cubren a categorías, así que:
      - vuelta 1: todas aportan a; empatan y gana I1 por menor índice;
      - vueltas 2..m+1: C1 ya está cubierto y cada interacción aporta a lo sumo
        1, así que cada vuelta tacha exactamente una categoría de C2.
    Entonces k = m + 1 = r//2 + 1 y cada interacción revisada tiene a ≈ r/2
    categorías: P ≈ k·n·a = Θ(n·r²), que con r <= n es Θ(n·r·mín(n, r)).

    Por qué no k = r exactamente: en la primera vuelta faltan todas las
    categorías, así que el aporte de cada interacción es su tamaño; para que
    cada vuelta tache solo una, todas tendrían que cubrir 1 categoría (d = 1) y
    el trabajo sería solo Θ(n·r). El trabajo k·d es máximo con k ≈ d ≈ r/2.
    Requiere n >= r//2 + 1.
    """
    m = r // 2
    a = r - m
    if n < m + 1:
        raise ValueError(f"peor caso: hace falta n >= {m + 1}")
    c1 = [f"c{i}" for i in range(a)]
    c2 = [f"c{a + i}" for i in range(m)]
    interacciones = [{"id": "I1", "cubre": list(c1)}]
    for j in range(1, n):
        fuera = (j - 1) % a
        cubre = [c for i, c in enumerate(c1) if i != fuera]
        if m:
            cubre.append(c2[(j - 1) % m])
        interacciones.append({"id": f"I{j + 1}", "cubre": cubre})
    return c1 + c2, interacciones


def _leer_csv(nombre):
    with open(CARPETA_CSV / nombre, encoding="utf-8") as archivo:
        return list(csv.DictReader(archivo))


def e6b(filas_e6=None):
    """E6b: el voraz en la familia de peor caso, n = 500 y r creciente.

    Compara con E6 (datos aleatorios). Si no se pasan las filas de E6, las lee
    de resultados/experimentos/E6_voraz_vs_r.csv.
    """
    print("E6b: voraz en el peor caso, n = 500 y r creciente")
    n = 500
    filas = []
    xs, med, mins, maxs, teor = [], [], [], [], []
    for r in [25, 50, 100, 200, 400]:
        categorias, interacciones = generar_peor_caso(n, r)
        m = medir(voraz_sin_traza, categorias, interacciones)
        conteo = contar_voraz_por_linea(categorias, interacciones)
        if not conteo["coincide"]:
            raise RuntimeError(f"E6b: el conteo no coincide con la fórmula en r = {r}")
        if conteo["cantidades"]["k"] != r // 2 + 1:
            raise RuntimeError(f"E6b: se esperaban {r // 2 + 1} elecciones en r = {r}")
        fila = fila_voraz("E6b", r, n, r, m, conteo)
        fila["ops_entre_nrmin"] = f"{conteo['total'] / fila['funcion_teorica']:.4f}"
        filas.append(fila)
        xs.append(r); med.append(m["mediana_s"]); mins.append(m["min_s"]); maxs.append(m["max_s"])
        teor.append(fila["funcion_teorica"])
        print(f"  n = {n}, r = {r}: mediana {m['mediana_s']:.4f} s, k = {conteo['cantidades']['k']}, "
              f"ops {conteo['total']} = fórmula {conteo['formula']}: {conteo['coincide']}, "
              f"ops/(n·r·mín) = {fila['ops_entre_nrmin']}")
    guardar_csv("E6b_voraz_peor_caso.csv", filas)

    if filas_e6 is None:
        filas_e6 = _leer_csv("E6_voraz_vs_r.csv")
    e6 = {k: [float(f[k]) for f in filas_e6] for k in ("mediana_s", "min_s", "max_s", "funcion_teorica")}
    x6 = [int(f["r"]) for f in filas_e6]
    pend = graficas_tiempo("E6b", "r (categorías), n = 500", [
        ("Peor caso (E6b)", NARANJA, xs, med, mins, maxs, teor, "n·r·mín(n,r)"),
        ("Aleatorio (E6)", AZUL, x6, e6["mediana_s"], e6["min_s"], e6["max_s"], e6["funcion_teorica"],
         "n·r·mín(n,r)"),
    ], "E6b")
    grafica_operaciones("E6b", "r (categorías), n = 500", xs, filas, "E6b")
    return filas, pend


def con_costos(interacciones, semilla, max_costo):
    """Agrega a cada interacción un costo entero al azar en [1, max_costo]."""
    rng = random.Random(semilla)
    return [dict(inter, costo=rng.randint(1, max_costo)) for inter in interacciones]


def voraz_ponderado_sin_traza(categorias, interacciones):
    return voraz_ponderado(categorias, interacciones, con_traza=False)


def e8(cantidad=300):
    """E8: variante ponderada. Tiempo contra n (r = 50) y calidad contra H(d)."""
    print("E8: voraz ponderado con r = 50 y n creciente")
    r = 50
    filas = []
    xs, med, mins, maxs, teor = [], [], [], [], []
    for j, n in enumerate([200, 400, 800, 1600, 3200]):
        categorias, interacciones = generar_auditoria(n, r, SEMILLA_BASE + 800 + j)
        interacciones = con_costos(interacciones, SEMILLA_BASE + 850 + j, 100)
        m = medir(voraz_ponderado_sin_traza, categorias, interacciones)
        conteo = contar_ponderado_por_linea(categorias, interacciones)
        if not conteo["coincide"]:
            raise RuntimeError(f"E8: el conteo no coincide con la fórmula en n = {n}")
        fila = fila_voraz("E8", n, n, r, m, conteo)
        filas.append(fila)
        xs.append(n); med.append(m["mediana_s"]); mins.append(m["min_s"]); maxs.append(m["max_s"])
        teor.append(fila["funcion_teorica"])
        print(f"  n = {n}, r = {r}: mediana {m['mediana_s']:.4f} s, k = {conteo['cantidades']['k']}, "
              f"ops {conteo['total']} = fórmula {conteo['formula']}: {conteo['coincide']}")
    guardar_csv("E8_ponderado_vs_n.csv", filas)
    pend = graficas_tiempo("E8", "n (interacciones), r = 50",
                           [("Voraz ponderado", AZUL, xs, med, mins, maxs, teor, "n·r·mín(n,r)")], "E8")
    grafica_operaciones("E8", "n (interacciones), r = 50", xs, filas, "E8")

    print(f"E8: razón costo(voraz)/costo(óptimo) en {cantidad} casos con n <= 18")
    rng = random.Random(SEMILLA_BASE + 900)
    razones_filas = []
    for i in range(cantidad):
        n = rng.randint(4, 18)
        r_i = rng.randint(4, 12)
        semilla = SEMILLA_BASE + 9000 + i
        categorias, interacciones = generar_auditoria(n, r_i, semilla, max_tamano=rng.randint(2, max(2, r_i // 2)))
        interacciones = con_costos(interacciones, semilla + 50000, 20)
        res = voraz_ponderado(categorias, interacciones, con_traza=False)
        fb = fuerza_bruta_ponderada(categorias, interacciones)
        if not es_cobertura(categorias, interacciones, res["elegidas"]):
            raise RuntimeError(f"E8: el voraz ponderado no dio una cobertura en el caso {i}")
        c = cota_ponderada(interacciones, res["costo_total"], fb["costo_optimo"])
        razones_filas.append({
            "caso": i, "semilla": semilla, "n": n, "r": r_i, "d": c["d"],
            "costo_voraz": res["costo_total"], "costo_optimo": fb["costo_optimo"],
            "razon": f"{float(c['razon']):.6f}", "H_d": f"{float(c['H_d']):.6f}", "cumple": c["cumple"],
        })
    guardar_csv("E8_razon_ponderada.csv", razones_filas)

    razones = [float(f["razon"]) for f in razones_filas]
    optimos = sum(1 for x in razones if x == 1)
    print(f"  voraz óptimo en {optimos} de {cantidad}; peor razón {max(razones):.4f}; "
          f"todos cumplen razón <= H(d): {all(f['cumple'] for f in razones_filas)}")

    plt = _plt()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    ax1.hist(razones, bins=20, color=AZUL)
    ax1.axvline(1, color=GRIS, linestyle="--", linewidth=1.2, label="razón 1 (óptimo)")
    ax1.annotate(f"{optimos} casos con razón exactamente 1\nninguno pasa su H(d) (panel derecho)",
                 xy=(0.98, 0.95), xycoords="axes fraction", ha="right", va="top", fontsize=9)
    ax1.set_xlabel("razón costo(voraz) / costo(óptimo)")
    ax1.set_ylabel("casos")
    ax1.set_title(f"E8: razón en {cantidad} casos con costos (n <= 18)")
    ax1.legend(frameon=False)
    ds = [f["d"] for f in razones_filas]
    ax2.scatter(ds, razones, color=AZUL, alpha=0.35, label="un caso")
    dx = list(range(1, max(ds) + 1))
    ax2.plot(dx, [float(armonico(d)) for d in dx], color=NARANJA, marker="s", linestyle=":", label="cota H(d)")
    ax2.axhline(1, color=GRIS, linestyle="--", linewidth=1.2, label="razón 1 (óptimo)")
    ax2.set_xlabel("d = máximo de categorías de una interacción")
    ax2.set_ylabel("razón costo(voraz) / costo(óptimo)")
    ax2.set_title("E8: razón contra la cota H(d)")
    ax2.set_ylim(0.9, max(float(f["H_d"]) for f in razones_filas) + 0.2)
    ax2.legend(frameon=False, loc="upper left")
    _guardar(fig, "E8_razon.png")
    plt.close(fig)
    return filas, pend, razones_filas


# ---------------------------------------------------------------------------
# Variante «presupuesto conjunto»: E9 y E10
# ---------------------------------------------------------------------------

def generar_combinado(n, m, r, semilla, costo_etapa=30, costo_auditoria=30, max_tamano=None):
    """Caso combinado reproducible y con auditoría factible.

    Etapas como generar (t en [1,100], d en [0,t], c en [1,costo_etapa]);
    interacciones como generar_auditoria con costos en [1,costo_auditoria].
    B = a_v + (suma de los c de las etapas) // 2: el voraz siempre cabe y,
    como en los otros experimentos, no todas las etapas caben.
    """
    etapas, _ = generar(n, 0, semilla, costo_max=costo_etapa)
    categorias, interacciones = generar_auditoria(m, r, semilla + 1, max_tamano=max_tamano)
    interacciones = con_costos(interacciones, semilla + 2, costo_auditoria)
    a_v = voraz_ponderado(categorias, interacciones, con_traza=False)["costo_total"]
    B = a_v + sum(e["c"] for e in etapas) // 2
    return {"id": f"combinado_n{n}_m{m}_s{semilla}", "B": B, "etapas": etapas,
            "categorias": categorias, "interacciones": interacciones}


def e9(cantidad=200, tamanos=(5, 10, 20, 40, 80, 160)):
    """E9: pérdida real y pérdida máxima teórica contra n."""
    print(f"E9: pérdida por auditar con el voraz, {cantidad} casos por cada n")
    rng = random.Random(SEMILLA_BASE + 1000)
    casos_filas, resumen = [], []
    for n in tamanos:
        perdidas, teoricas, relativas = [], [], []
        for i in range(cantidad):
            m = rng.randint(6, 14)
            r = rng.randint(4, 10)
            semilla = SEMILLA_BASE + 10000 + 1000 * n + 3 * i
            caso = generar_combinado(n, m, r, semilla, max_tamano=rng.randint(2, max(2, r // 2)))
            c = comparar(caso)
            e, v = c["exacta"], c["voraz"]
            if e["estado"] != "ok" or v["estado"] != "ok":
                raise RuntimeError(f"E9: caso {caso['id']} infactible (B = a_v + ... siempre debería caber)")
            if not no_decrece(c["ultima_fila"]) or not 0 <= c["perdida"] <= c["perdida_teorica_max"]:
                raise RuntimeError(f"E9: la pérdida no respeta la cota en {caso['id']}")
            relativa = c["perdida"] / e["reduccion"] if e["reduccion"] else 0.0
            perdidas.append(c["perdida"]); teoricas.append(c["perdida_teorica_max"]); relativas.append(relativa)
            casos_filas.append({
                "n": n, "caso": i, "semilla": semilla, "m": m, "r": r, "d": c["d"], "B": caso["B"],
                "a_exacta": e["a"], "a_voraz": v["a"], "tope": c["tope"],
                "reduccion_exacta": e["reduccion"], "reduccion_voraz": v["reduccion"],
                "perdida": c["perdida"], "perdida_teorica_max": c["perdida_teorica_max"],
                "perdida_relativa": f"{relativa:.6f}",
            })
        fila = {
            "n": n, "casos": cantidad,
            "casos_con_perdida": sum(1 for x in perdidas if x > 0),
            "casos_voraz_mas_caro": sum(1 for f in casos_filas[-cantidad:] if f["a_voraz"] > f["a_exacta"]),
            "perdida_prom": f"{statistics.mean(perdidas):.4f}", "perdida_max": max(perdidas),
            "teorica_prom": f"{statistics.mean(teoricas):.4f}", "teorica_max": max(teoricas),
            "perdida_relativa_prom": f"{statistics.mean(relativas):.6f}",
            "perdida_relativa_max": f"{max(relativas):.6f}",
        }
        resumen.append(fila)
        print(f"  n = {n}: voraz más caro en {fila['casos_voraz_mas_caro']}, pérdida > 0 en "
              f"{fila['casos_con_perdida']} de {cantidad}; pérdida prom {fila['perdida_prom']} "
              f"máx {fila['perdida_max']}; teórica prom {fila['teorica_prom']} máx {fila['teorica_max']}")
    guardar_csv("E9_perdida_casos.csv", casos_filas)
    guardar_csv("E9_perdida_vs_n.csv", resumen)

    plt = _plt()
    xs = [f["n"] for f in resumen]
    fig, ax = plt.subplots(figsize=(6.4, 4))
    ax.plot(xs, [float(f["teorica_prom"]) for f in resumen], color=NARANJA, marker="s", label="máxima teórica, promedio")
    ax.plot(xs, [f["teorica_max"] for f in resumen], color=NARANJA, marker="s", linestyle=":", label="máxima teórica, máximo")
    ax.plot(xs, [float(f["perdida_prom"]) for f in resumen], color=AZUL, marker="o", label="real, promedio")
    ax.plot(xs, [f["perdida_max"] for f in resumen], color=AZUL, marker="o", linestyle=":", label="real, máximo")
    ax.set_xscale("log")
    ax.set_yscale("symlog", linthresh=1)
    ax.set_ylim(bottom=0)
    ax.set_xticks(xs)
    ax.set_xticklabels([str(x) for x in xs])
    ax.set_xlabel("n (etapas, escala log)")
    ax.set_ylabel("reducción perdida (escala log; lineal bajo 1)")
    ax.set_title(f"E9: pérdida por auditar con el voraz ({cantidad} casos por n)")
    ax.legend(frameon=False)
    _guardar(fig, "E9_perdida.png")
    plt.close(fig)
    return resumen, casos_filas


def e10(tamanos=(100, 200, 400, 800, 1600), r=50):
    """E10: tiempo de combinada_voraz contra n (n etapas y n interacciones).

    Se divide el tiempo entre las líneas ejecutadas que cuentan los contadores
    ya validados: T_DP(n, B) del Algoritmo 4 (contar_operaciones) más T_voraz
    del voraz ponderado (contar_ponderado_por_linea). La cota asintótica
    n·B + n·r·mín(n,r) se guarda aparte: sobreestima al voraz, que elige
    muchas menos de mín(n, r) interacciones.
    """
    print(f"E10: combinada_voraz con n etapas, n interacciones y r = {r}")
    filas = []
    xs, med, mins, maxs, teor = [], [], [], [], []
    for j, n in enumerate(tamanos):
        caso = generar_combinado(n, n, r, SEMILLA_BASE + 1100 + 10 * j, costo_etapa=20, costo_auditoria=100)
        m = medir(combinada_voraz, caso)
        B = caso["B"]
        res = combinada_voraz(caso)
        ops_dp, _, _ = contar_operaciones(caso["etapas"], B)
        conteo_v = contar_ponderado_por_linea(caso["categorias"], caso["interacciones"])
        ops = ops_dp + conteo_v["total"]
        fila = {
            "experimento": "E10", "n": n, "m": n, "r": r, "B": B, "a_voraz": res["a"],
            "k_voraz": conteo_v["cantidades"]["k"],
            "repeticiones": REPETICIONES,
            "mediana_s": f"{m['mediana_s']:.6f}", "min_s": f"{m['min_s']:.6f}", "max_s": f"{m['max_s']:.6f}",
            "casillas_tabla": (n + 1) * (B + 1),
            "ops_dp": ops_dp, "ops_voraz": conteo_v["total"], "ops_contadas": ops,
            "ns_por_operacion": f"{m['mediana_s'] / ops * 1e9:.4f}",
            "cota_asintotica": n * B + n * r * min(n, r),
            "cociente_cota_ns": f"{m['mediana_s'] / (n * B + n * r * min(n, r)) * 1e9:.4f}",
        }
        filas.append(fila)
        xs.append(n); med.append(m["mediana_s"]); mins.append(m["min_s"]); maxs.append(m["max_s"])
        teor.append(ops)
        print(f"  n = {n}, B = {B}, k = {fila['k_voraz']}: mediana {m['mediana_s']:.4f} s, "
              f"ops DP {ops_dp} + voraz {conteo_v['total']}, {fila['ns_por_operacion']} ns/op")
    guardar_csv("E10_combinada_voraz_vs_n.csv", filas)
    pend = graficas_tiempo("E10", f"n (etapas = interacciones), r = {r}",
                           [("Combinada-Voraz", AZUL, xs, med, mins, maxs, teor, "T_DP(n,B) + T_voraz")], "E10")
    return filas, pend


def e9b(cantidad=200, tamanos=(5, 10, 20, 40, 80, 160)):
    """E9b: casos donde el voraz no alcanza a auditar con B y la exacta sí.

    Para cada n se generan 200 casos como en E9; en los que a_v > a* se toma
    B al azar entre a* y a_v - 1 y se corre comparar; los que tienen
    a_v = a* se saltan (no hay ningún B que separe a las dos). Se cuenta en
    cuántos la exacta cabe y el voraz queda «infactible con el voraz», y la
    reducción que logra la exacta en esos casos (el voraz no logra ninguna).
    """
    print(f"E9b: B entre a* y a_v - 1, {cantidad} casos generados por cada n")
    rng = random.Random(SEMILLA_BASE + 1200)
    casos_filas, resumen = [], []
    for n in tamanos:
        usados = exacta_cabe = voraz_infactible = ambas = 0
        reducciones = []
        for i in range(cantidad):
            m = rng.randint(6, 14)
            r = rng.randint(4, 10)
            semilla = SEMILLA_BASE + 20000 + 1000 * n + 3 * i
            caso = generar_combinado(n, m, r, semilla, max_tamano=rng.randint(2, max(2, r // 2)))
            a_v = voraz_ponderado(caso["categorias"], caso["interacciones"], con_traza=False)["costo_total"]
            a_exacta = fuerza_bruta_ponderada(caso["categorias"], caso["interacciones"])["costo_optimo"]
            if a_v == a_exacta:
                continue
            usados += 1
            caso["B"] = rng.randint(a_exacta, a_v - 1)
            c = comparar(caso)
            e, v = c["exacta"], c["voraz"]
            cabe = e["estado"] == "ok"
            infactible = v["estado"] == INFACTIBLE_VORAZ
            exacta_cabe += cabe
            voraz_infactible += infactible
            ambas += cabe and infactible
            if cabe:
                reducciones.append(e["reduccion"])
            casos_filas.append({
                "n": n, "caso": i, "semilla": semilla, "m": m, "r": r, "B": caso["B"],
                "a_exacta": e.get("a"), "a_voraz": v.get("a"),
                "estado_exacta": e["estado"], "estado_voraz": v["estado"],
                "reduccion_exacta": e.get("reduccion"),
            })
        fila = {
            "n": n, "generados": cantidad, "saltados_a_v_igual_a_a": cantidad - usados, "usados": usados,
            "exacta_cabe": exacta_cabe, "voraz_infactible": voraz_infactible,
            "exacta_cabe_y_voraz_infactible": ambas,
            "reduccion_exacta_prom": f"{statistics.mean(reducciones):.4f}" if reducciones else "",
            "reduccion_exacta_max": max(reducciones) if reducciones else "",
        }
        resumen.append(fila)
        print(f"  n = {n}: {usados} usados ({cantidad - usados} saltados con a_v = a*); exacta cabe y voraz "
              f"infactible en {ambas} de {usados}; reducción de la exacta prom {fila['reduccion_exacta_prom']} "
              f"máx {fila['reduccion_exacta_max']}")
    guardar_csv("E9b_voraz_infactible_casos.csv", casos_filas)
    guardar_csv("E9b_voraz_infactible.csv", resumen)
    return resumen


# ---------------------------------------------------------------------------
# Variante «etapas en paralelo»: E11 y E12
# ---------------------------------------------------------------------------

def generar_dag(n, m, semilla, t_max=100, c_max=100):
    """DAG reproducible con n etapas y m aristas distintas (sin ciclos).

    Se baraja el orden de las etapas y cada arista va de una etapa a otra que
    está después en ese orden. t en [1, t_max], c en [1, c_max], d en [0, t];
    B = (suma de los c) // 2.
    """
    rng = random.Random(semilla)
    posicion = list(range(n))
    rng.shuffle(posicion)
    m = min(m, n * (n - 1) // 2)
    pares = set()
    while len(pares) < m:
        a, b = rng.randrange(n), rng.randrange(n)
        if a != b:
            pares.add((a, b) if posicion[a] < posicion[b] else (b, a))
    etapas = []
    for i in range(n):
        t = rng.randint(1, t_max)
        etapas.append({"id": f"E{i + 1}", "t": t, "c": rng.randint(1, c_max), "d": rng.randint(0, t)})
    aristas = [[f"E{u + 1}", f"E{v + 1}"] for u, v in sorted(pares)]
    return {"id": f"dag_n{n}_m{m}_s{semilla}", "B": sum(e["c"] for e in etapas) // 2,
            "etapas": etapas, "aristas": aristas}


def duracion_del_grafo(n, suc, t):
    """Lo que mide E11: orden topológico más ruta más larga."""
    orden = dag_mod.orden_topologico(n, suc)
    return dag_mod.ruta_mas_larga(orden, suc, t)[0]


def e11(tamanos=(20000, 40000, 80000, 160000, 320000)):
    """E11: orden topológico + ruta más larga con n + m creciente (m = 2n)."""
    print("E11: orden topológico + ruta más larga, m = 2n")
    filas = []
    xs, med, mins, maxs, teor = [], [], [], [], []
    for j, n in enumerate(tamanos):
        caso = generar_dag(n, 2 * n, SEMILLA_BASE + 1300 + j)
        m = len(caso["aristas"])
        suc = dag_mod.sucesores(caso)
        t = [e["t"] for e in caso["etapas"]]
        medida = medir(duracion_del_grafo, n, suc, t)
        k = dag_mod.contar_por_linea(caso)
        if not k["coincide"]:
            raise RuntimeError(f"E11: el conteo no coincide con las fórmulas en n = {n}")
        fila = {
            "experimento": "E11", "n": n, "m": m, "n_mas_m": n + m, "repeticiones": REPETICIONES,
            "mediana_s": f"{medida['mediana_s']:.6f}", "min_s": f"{medida['min_s']:.6f}",
            "max_s": f"{medida['max_s']:.6f}",
            "cociente_ns_por_n_mas_m": f"{medida['mediana_s'] / (n + m) * 1e9:.4f}",
            "z": k["z"], "w": k["w"], "y": k["y"],
            "ops_orden": k["total_orden"], "formula_orden": k["formula_orden"],
            "ops_ruta": k["total_ruta"], "formula_ruta": k["formula_ruta"],
            "ops_total": k["total"], "cota_inferior": k["cota_inferior"], "cota_superior": k["cota_superior"],
            "coincide": k["coincide"],
            "ns_por_operacion": f"{medida['mediana_s'] / k['total'] * 1e9:.4f}",
        }
        filas.append(fila)
        xs.append(n + m); med.append(medida["mediana_s"]); mins.append(medida["min_s"])
        maxs.append(medida["max_s"]); teor.append(n + m)
        print(f"  n = {n}, m = {m}: mediana {medida['mediana_s']:.4f} s, "
              f"{fila['cociente_ns_por_n_mas_m']} ns por (n+m), ops {k['total']} "
              f"(orden {k['total_orden']} = {k['formula_orden']}, ruta {k['total_ruta']} = {k['formula_ruta']})")
    guardar_csv("E11_ruta_mas_larga.csv", filas)
    pend = graficas_tiempo("E11", "n + m (m = 2n)",
                           [("Orden + ruta", AZUL, xs, med, mins, maxs, teor, "n + m")], "E11")
    return filas, pend


def e12(tamanos=(8, 10, 12, 14, 16, 18), calidad=50):
    """E12: exacto contra heurística. Tiempo de cada uno (con m = 2n) y razón
    duración heurística / duración exacta en `calidad` casos por n."""
    print("E12: exacto (2^n·(n+m)) contra heurística (n·(n+m)), m = 2n")
    filas, razones_filas = [], []
    for j, n in enumerate(tamanos):
        caso = generar_dag(n, 2 * n, SEMILLA_BASE + 1400 + j)
        m = len(caso["aristas"])
        me = medir(dag_mod.dag_exacto, caso)
        mh = medir(lambda c: dag_mod.dag_heuristica(c, con_traza=False), caso)
        te, th = (1 << n) * (n + m), n * (n + m)
        pasos = len(dag_mod.dag_heuristica(caso)["pasos"])
        filas.append({
            "experimento": "E12", "n": n, "m": m, "repeticiones": REPETICIONES,
            "exacto_mediana_s": f"{me['mediana_s']:.6f}", "exacto_min_s": f"{me['min_s']:.6f}",
            "exacto_max_s": f"{me['max_s']:.6f}", "exacto_teorica": te,
            "exacto_cociente_ns": f"{me['mediana_s'] / te * 1e9:.4f}",
            "heuristica_mediana_s": f"{mh['mediana_s']:.6f}", "heuristica_min_s": f"{mh['min_s']:.6f}",
            "heuristica_max_s": f"{mh['max_s']:.6f}", "heuristica_teorica": th,
            "heuristica_cociente_ns": f"{mh['mediana_s'] / th * 1e9:.4f}",
            "heuristica_pasos": pasos,
            "heuristica_ns_por_paso_y_n_mas_m": f"{mh['mediana_s'] / (pasos * (n + m)) * 1e9:.4f}",
        })
        print(f"  n = {n}, m = {m}: exacto {me['mediana_s']:.4f} s ({filas[-1]['exacto_cociente_ns']} ns por "
              f"2^n(n+m)), heurística {mh['mediana_s']:.6f} s ({filas[-1]['heuristica_cociente_ns']} ns por n(n+m), "
              f"{pasos} pasos)")
        rng = random.Random(SEMILLA_BASE + 1500 + n)
        for i in range(calidad):
            semilla = rng.randrange(10 ** 9)
            c = generar_dag(n, 2 * n, semilla)
            e, h = dag_mod.dag_exacto(c), dag_mod.dag_heuristica(c, con_traza=False)
            if h["costo"] > c["B"] or e["duracion"] > h["duracion"]:
                raise RuntimeError(f"E12: resultado imposible en n = {n}, semilla {semilla}")
            razones_filas.append({
                "n": n, "caso": i, "semilla": semilla, "m": len(c["aristas"]), "B": c["B"],
                "duracion_original": e["duracion_original"], "duracion_exacta": e["duracion"],
                "duracion_heuristica": h["duracion"],
                "razon": f"{h['duracion'] / e['duracion']:.6f}" if e["duracion"] else "1.000000",
                "costo_exacto": e["costo"], "costo_heuristica": h["costo"],
            })
        de_n = [float(f["razon"]) for f in razones_filas if f["n"] == n]
        print(f"     calidad: heurística óptima en {sum(1 for x in de_n if x == 1)} de {calidad}, "
              f"razón promedio {statistics.mean(de_n):.4f}, máxima {max(de_n):.4f}")
    guardar_csv("E12_exacto_vs_heuristica.csv", filas)
    guardar_csv("E12_razon_heuristica.csv", razones_filas)

    plt = _plt()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 4))
    xs = [f["n"] for f in filas]
    ax1.semilogy(xs, [float(f["exacto_mediana_s"]) for f in filas], color=AZUL, marker="o", label="exacto")
    ax1.semilogy(xs, [float(f["heuristica_mediana_s"]) for f in filas], color=NARANJA, marker="s",
                 label="heurística")
    ax1.set_xlabel("n (etapas), m = 2n")
    ax1.set_ylabel("tiempo (s, escala log), mediana de 7")
    ax1.set_title("E12: tiempo del exacto y de la heurística")
    ax1.legend(frameon=False)
    for n in tamanos:
        de_n = [float(f["razon"]) for f in razones_filas if f["n"] == n]
        ax2.scatter([n] * len(de_n), de_n, color=AZUL, alpha=0.35)
    ax2.plot(xs, [statistics.mean(float(f["razon"]) for f in razones_filas if f["n"] == n) for n in xs],
             color=NARANJA, marker="s", label="promedio")
    ax2.axhline(1, color=GRIS, linestyle="--", linewidth=1.2, label="razón 1 (óptima)")
    ax2.set_xlabel("n (etapas), m = 2n")
    ax2.set_ylabel("duración heurística / duración exacta")
    ax2.set_title(f"E12: calidad de la heurística ({calidad} casos por n)")
    ax2.legend(frameon=False)
    _guardar(fig, "E12_exacto_vs_heuristica.png")
    plt.close(fig)
    return filas, razones_filas


def experimentos_dag():
    _, p11 = e11()
    print("Pendientes log-log del tiempo: E11 " + ", ".join(f"{k} {v:.2f}" for k, v in p11.items()))
    e12()


def variantes():
    e9()
    e9b()
    _, p10 = e10()
    print("Pendientes log-log del tiempo: E10 " + ", ".join(f"{k} {v:.2f}" for k, v in p10.items()))
    experimentos_dag()


def main():
    argumentos = sys.argv[1:]
    if not {"--parte1", "--parte2", "--e6b", "--e8", "--e9b", "--dag", "--variantes"} & set(argumentos):
        print("Uso: python src/experimentos.py --parte1 | --parte2 | --e6b | --e8 | --e9b | --dag | --variantes")
        return 1
    inicio = time.perf_counter()
    if "--parte1" in argumentos:
        parte1()
    if "--parte2" in argumentos:
        parte2()
    else:
        if "--e6b" in argumentos:
            _, p = e6b()
            print("Pendientes log-log del tiempo: E6b " + ", ".join(f"{k} {v:.2f}" for k, v in p.items()))
        if "--e8" in argumentos:
            _, p, _ = e8()
            print("Pendientes log-log del tiempo: E8 " + ", ".join(f"{k} {v:.2f}" for k, v in p.items()))
    if "--variantes" in argumentos:
        variantes()
    else:
        if "--e9b" in argumentos:
            e9b()
        if "--dag" in argumentos:
            experimentos_dag()
    print(f"Listo en {time.perf_counter() - inicio:.1f} s")
    return 0


def parte2():
    _, p5 = e5()
    filas_e6, p6 = e6()
    _, p6b = e6b(filas_e6)
    e7()
    _, p8, _ = e8()
    print("Pendientes log-log del tiempo:")
    for nombre, p in [("E5", p5), ("E6", p6), ("E6b", p6b), ("E8", p8)]:
        print(f"  {nombre}: " + ", ".join(f"{k} {v:.2f}" for k, v in p.items()))


if __name__ == "__main__":
    sys.exit(main())
