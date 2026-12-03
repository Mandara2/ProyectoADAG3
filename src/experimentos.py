"""Validación experimental de la Parte 1: tiempo medido contra la T(n) teórica.

Uso: python src/experimentos.py --parte1

Experimentos:
  E1  tiempo de la DP contra n, con B = 1000 fijo.          T teórica: n*B
  E2  tiempo de la DP contra B, con n = 200 fijo.           T teórica: n*B
  E3  fuerza bruta contra DP, n = 10..20.                   T teórica: n*2^n y n*B
  E4  tabla completa contra dos filas, B creciente:         T teórica: n*B
      tiempo y memoria pico (tracemalloc).

Reglas de medición:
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


def main():
    if "--parte1" not in sys.argv[1:]:
        print("Uso: python src/experimentos.py --parte1")
        return 1
    inicio = time.perf_counter()
    _, _, p1 = e1()
    _, p2 = e2()
    _, p3 = e3()
    _, p4, pm = e4()
    print("Pendientes log-log del tiempo:")
    for nombre, p in [("E1", p1), ("E2", p2), ("E3", p3), ("E4", p4), ("E4 memoria", pm)]:
        print(f"  {nombre}: " + ", ".join(f"{k} {v:.2f}" for k, v in p.items()))
    print(f"Listo en {time.perf_counter() - inicio:.1f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
