"""Comparar el algoritmo del proyecto con las otras formas de resolver el mismo caso.

Lo usa el botón «Comparar» de la página (GET /api/comparar). No hay algoritmos
nuevos: se llaman los que ya están en el proyecto y se miden igual que en la
bitácora (bitacora.medir_tiempo: mediana de 7 corridas; bitacora.medir_memoria:
pico de tracemalloc en una corrida aparte).

    Acelerar             DP (aceleracion.resolver) vs fuerza bruta 2^n (experimentos.fuerza_bruta)
    Auditar              voraz vs fuerza bruta 2^m (auditoria.fuerza_bruta)
    Ponderada            voraz con costos vs fuerza bruta ponderada 2^m
    Presupuesto conjunto exacta vs voraz vs fuerza bruta conjunta
    En paralelo          heurística vs exacto 2^n (dag.dag_exacto)

Cada fila: {algoritmo, resultado, operaciones_o_combinaciones, tiempo_ms,
memoria_kb, cota_tiempo, cota_memoria, corre, nota}. Si el caso es más
grande que el límite que ya usa el proyecto para esa fuerza bruta, la fila
dice «no se corre: 2^n = … combinaciones» y no trae tiempo ni memoria.
"""

from aceleracion import resolver
from auditoria import (
    MAX_INTERACCIONES_FUERZA_BRUTA,
    factibilidad,
    fuerza_bruta,
    fuerza_bruta_ponderada,
    voraz,
    voraz_ponderado,
)
from bitacora import REPETICIONES_TIEMPO, medir_memoria, medir_tiempo
from combinado import MAX_FUERZA_BRUTA_CONJUNTA, combinada_exacta, combinada_voraz, fuerza_bruta_conjunta
from comprobar import MAX_ETAPAS as MAX_ETAPAS_FUERZA_BRUTA
from dag import MAX_ETAPAS_EXACTO, dag_exacto, dag_heuristica
import experimentos
from lectura import tiene_costos

# Con más de tantos elementos, la fuerza bruta se mide con 1 corrida en vez de 7
# (igual que la bitácora con el exacto del grafo): 2^n ya tarda segundos.
MAX_N_SIETE_CORRIDAS = 12


def _miles(numero):
    """1 048 576; los números enormes (2^200) como ≈ 1,6·10^60."""
    if numero >= 10 ** 15:
        texto = f"{numero:.1e}"
        mantisa, exponente = texto.split("e")
        return f"≈ {mantisa.replace('.', ',')}·10^{int(exponente)}"
    return f"{numero:,}".replace(",", " ")


def _conjunto(elementos):
    return "{" + ", ".join(str(e) for e in elementos) + "}"


def _fila(algoritmo, funcion, resumir, operaciones, cota_tiempo, cota_memoria, n_grande=0):
    """Corre funcion() una vez para el resultado y la mide como la bitácora."""
    salida = funcion()
    repeticiones = REPETICIONES_TIEMPO if n_grande <= MAX_N_SIETE_CORRIDAS else 1
    tiempo = medir_tiempo(funcion, repeticiones)
    memoria = medir_memoria(funcion)
    return {"algoritmo": algoritmo, "resultado": resumir(salida),
            "operaciones_o_combinaciones": operaciones(salida) if callable(operaciones) else operaciones,
            "tiempo_ms": tiempo, "memoria_kb": memoria, "repeticiones": repeticiones,
            "cota_tiempo": cota_tiempo, "cota_memoria": cota_memoria, "corre": True, "nota": ""}


def _sin_correr(algoritmo, motivo, operaciones, cota_tiempo, cota_memoria):
    return {"algoritmo": algoritmo, "resultado": "—", "operaciones_o_combinaciones": operaciones,
            "tiempo_ms": None, "memoria_kb": None, "repeticiones": 0,
            "cota_tiempo": cota_tiempo, "cota_memoria": cota_memoria, "corre": False, "nota": motivo}


def _no_se_corre(n, limite, letra="n"):
    total = _miles(2 ** n)
    return f"no se corre: 2^{n} {'' if total.startswith('≈') else '= '}{total} combinaciones (el límite es {letra} ≤ {limite})"


# ---------------------------------------------------------------------------

def comparar_aceleracion(datos):
    _, B, etapas = datos
    n = len(etapas)
    filas = [_fila(
        "DP del proyecto (tabla n×B)", lambda: resolver(etapas, B),
        lambda r: f"acelera {_conjunto(r['etapas_aceleradas'])}, ahorro {r['reduccion']}, "
                  f"{r['duracion_original']}→{r['duracion_final']}",
        f"{_miles((n + 1) * (B + 1))} casillas de la tabla ((n+1)·(B+1))",
        "TIEMPO Θ(n·B)", "MEMORIA Θ(n·B) (la tabla completa, para reconstruir)")]
    cota_t, cota_m = "TIEMPO Θ(n·2^n)", "MEMORIA Θ(n) (una máscara y dos sumas)"
    if n <= MAX_ETAPAS_FUERZA_BRUTA:
        filas.append(_fila(
            "Fuerza bruta (todas las máscaras)", lambda: experimentos.fuerza_bruta(etapas, B),
            lambda r: f"ahorro {r[0]} (acelera {_conjunto([i + 1 for i in range(n) if r[1] >> i & 1])})",
            f"{_miles(2 ** n)} combinaciones (2^{n})", cota_t, cota_m, n))
    else:
        filas.append(_sin_correr("Fuerza bruta (todas las máscaras)", _no_se_corre(n, MAX_ETAPAS_FUERZA_BRUTA),
                                 f"{_miles(2 ** n)} combinaciones (2^{n})", cota_t, cota_m))
    return {"n": n, "B": B, "filas": filas}


def comparar_auditoria(datos, ponderada):
    _, categorias, interacciones = datos
    m, r = len(interacciones), len(categorias)
    faltantes = factibilidad(categorias, interacciones)
    if faltantes:
        return {"m": m, "r": r, "filas": [], "nota": f"no factible: nadie cubre {_conjunto(faltantes)}; no hay nada que comparar"}
    if ponderada:
        filas = [_fila(
            "Voraz con costos (menor costo / categorías nuevas)",
            lambda: voraz_ponderado(categorias, interacciones, con_traza=False),
            lambda v: f"{_conjunto(v['elegidas'])}, costo {v['costo_total']}",
            lambda v: f"{_miles(len(v['elegidas']) * m)} evaluaciones (k = {len(v['elegidas'])} vueltas × m = {m})",
            "TIEMPO O(k·m·r)", "MEMORIA Θ(m + r)")]
        nombre, funcion = "Fuerza bruta ponderada (todos los subconjuntos)", lambda: fuerza_bruta_ponderada(categorias, interacciones)
        resumir = lambda f: f"{_conjunto(f['elegidas'])}, costo mínimo {f['costo_optimo']}"
    else:
        filas = [_fila(
            "Voraz (la que más categorías nuevas cubre)",
            lambda: voraz(categorias, interacciones, con_traza=False),
            lambda v: f"{_conjunto(v['elegidas'])}, {len(v['elegidas'])} interacciones",
            lambda v: f"{_miles(len(v['elegidas']) * m)} evaluaciones (k = {len(v['elegidas'])} vueltas × m = {m})",
            "TIEMPO O(k·m·r)", "MEMORIA Θ(m + r)")]
        nombre, funcion = "Fuerza bruta (subconjuntos por tamaño)", lambda: fuerza_bruta(categorias, interacciones)
        resumir = lambda f: f"{_conjunto(f['elegidas'])}, mínimo {f['optimo']}"
    cota_t, cota_m = "TIEMPO O(2^m·m·r)", "MEMORIA Θ(m) (máscaras de bits)"
    if m <= MAX_INTERACCIONES_FUERZA_BRUTA:
        filas.append(_fila(nombre, funcion, resumir,
                           lambda f: f"{_miles(f['revisados'])} subconjuntos revisados de {_miles(2 ** m)} (2^{m})",
                           cota_t, cota_m, m))
    else:
        filas.append(_sin_correr(nombre, _no_se_corre(m, MAX_INTERACCIONES_FUERZA_BRUTA, "m"),
                                 f"{_miles(2 ** m)} subconjuntos (2^{m})", cota_t, cota_m))
    return {"m": m, "r": r, "filas": filas}


def _resumen_conjunto(x):
    if not x or x.get("estado", "ok") != "ok":
        return (x or {}).get("motivo") or "no alcanza el presupuesto"
    return (f"audita {_conjunto(x['auditar'])} (a = {x['a']}), acelera {_conjunto(x['etapas_aceleradas'])}, "
            f"ahorro {x['reduccion']}")


def comparar_conjunto(caso):
    n, m, B = len(caso["etapas"]), len(caso["interacciones"]), caso["B"]
    tabla = f"{_miles((n + 1) * (B + 1))} casillas de la tabla"
    filas = []
    cota_t = "TIEMPO O(2^m + n·B) (a* por fuerza bruta + una tabla)"
    cota_m = "MEMORIA Θ(n·B + m)"
    if m <= MAX_INTERACCIONES_FUERZA_BRUTA:
        filas.append(_fila("Exacta (a* más barata + una sola tabla)", lambda: combinada_exacta(caso), _resumen_conjunto,
                           lambda x: f"{_miles(x.get('subconjuntos_revisados', 2 ** m))} subconjuntos + {tabla}",
                           cota_t, cota_m, m))
    else:
        filas.append(_sin_correr("Exacta (a* más barata + una sola tabla)", _no_se_corre(m, MAX_INTERACCIONES_FUERZA_BRUTA, "m"),
                                 f"{_miles(2 ** m)} subconjuntos + {tabla}", cota_t, cota_m))
    filas.append(_fila("Voraz (auditoría del voraz + la misma tabla)", lambda: combinada_voraz(caso), _resumen_conjunto,
                       f"voraz O(k·m·r) + {tabla}", "TIEMPO O(k·m·r + n·B)", "MEMORIA Θ(n·B + m + r)"))
    cota_t, cota_m = "TIEMPO O(2^m·(m + 2^n) + 2^n·n)", "MEMORIA Θ(2^n) (costo y ahorro de cada subconjunto de etapas)"
    if n + m <= MAX_FUERZA_BRUTA_CONJUNTA and m <= MAX_INTERACCIONES_FUERZA_BRUTA:
        filas.append(_fila("Fuerza bruta conjunta (toda auditoría × todo subconjunto)", lambda: fuerza_bruta_conjunta(caso),
                           lambda f: (f"audita {_conjunto(f['auditar'])}, acelera {_conjunto(f['etapas_aceleradas'])}, "
                                      f"ahorro {f['reduccion']}") if f else "ninguna auditoría cabe en B",
                           lambda f: f"{_miles(f['pares_revisados']) if f else 0} pares revisados (de hasta 2^{m}·2^{n})",
                           cota_t, cota_m, n + m))
    else:
        filas.append(_sin_correr("Fuerza bruta conjunta (toda auditoría × todo subconjunto)",
                                 f"no se corre: 2^m·2^n = 2^{m + n} = {_miles(2 ** (m + n))} pares "
                                 f"(el límite es m + n ≤ {MAX_FUERZA_BRUTA_CONJUNTA})",
                                 f"{_miles(2 ** (m + n))} pares (2^{m + n})", cota_t, cota_m))
    return {"n": n, "m": m, "B": B, "filas": filas}


def comparar_dag(caso):
    n, m = len(caso["etapas"]), len(caso.get("aristas", []))
    filas = [_fila("Heurística (mayor d/c en la ruta crítica)", lambda: dag_heuristica(caso, con_traza=False),
                   lambda h: f"acelera {_conjunto(h['aceleradas'])}, duración {h['duracion_original']}→{h['duracion']}",
                   lambda h: f"{len(h['aceleradas']) + 1} rondas × (n + m) = {_miles((len(h['aceleradas']) + 1) * (n + m))} pasos",
                   "TIEMPO O(n·(n + m))", "MEMORIA Θ(n + m)")]
    cota_t, cota_m = "TIEMPO O(2^n·(n + m))", "MEMORIA Θ(n + m) por subconjunto"
    if n <= MAX_ETAPAS_EXACTO:
        filas.append(_fila("Exacto (todos los subconjuntos)", lambda: dag_exacto(caso),
                           lambda e: f"acelera {_conjunto(e['aceleradas'])}, duración {e['duracion']}",
                           lambda e: f"{_miles(e['revisados'])} combinaciones (2^{n}), {_miles(e['caben'])} caben en B",
                           cota_t, cota_m, n))
    else:
        filas.append(_sin_correr("Exacto (todos los subconjuntos)", _no_se_corre(n, MAX_ETAPAS_EXACTO),
                                 f"{_miles(2 ** n)} combinaciones (2^{n})", cota_t, cota_m))
    return {"n": n, "m": m, "B": caso["B"], "filas": filas}


def _d(x, decimales=3):
    """Número con coma decimal, como la página."""
    return f"{x:.{decimales}f}".replace(".", ",")


def conclusion(filas):
    """Una frase: el primero (el del proyecto) contra el más lento que sí corrió."""
    corrieron = [f for f in filas if f["corre"]]
    if not corrieron:
        return "No se corrió ningún algoritmo."
    propio = corrieron[0]
    otros = [f for f in corrieron[1:]]
    if not otros:
        saltadas = [f for f in filas if not f["corre"]]
        return (f"{propio['algoritmo']} tardó {_d(propio['tiempo_ms'])} ms y usó {_d(propio['memoria_kb'], 1)} KB. "
                + (saltadas[0]["nota"].capitalize() + "." if saltadas else ""))
    otro = max(otros, key=lambda f: f["tiempo_ms"])
    veces = otro["tiempo_ms"] / propio["tiempo_ms"] if propio["tiempo_ms"] > 0 else float("inf")
    comparacion = (f"{_d(veces, 1)} veces más rápido" if veces >= 1 else f"{_d(1 / veces, 1)} veces más lento")
    return (f"{propio['algoritmo']} tardó {_d(propio['tiempo_ms'])} ms contra {_d(otro['tiempo_ms'])} ms de "
            f"{otro['algoritmo'].lower()}: {comparacion}; usa {_d(propio['memoria_kb'], 1)} KB contra "
            f"{_d(otro['memoria_kb'], 1)} KB.")


def comparar_caso(tipo, datos, pestana=None):
    """Las filas de la comparación para un caso ya leído con lectura.leer_cualquiera."""
    if tipo == "aceleracion":
        salida = comparar_aceleracion(datos)
    elif tipo == "auditoria":
        ponderada = pestana == "ponderada" or (pestana != "auditar" and tiene_costos(datos[2]))
        salida = comparar_auditoria(datos, ponderada)
        salida["ponderada"] = ponderada
    elif tipo == "combinado":
        salida = comparar_conjunto(datos)
    elif tipo == "dag":
        salida = comparar_dag(datos)
    else:
        raise ValueError(f"tipo desconocido: {tipo}")
    salida["tipo"] = tipo
    salida["conclusion"] = salida.get("nota") or conclusion(salida["filas"])
    return salida
