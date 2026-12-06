"""Bloques del detalle de un caso de etapas en paralelo (dag).

  [1] datos                 [5] heurística paso a paso
  [2] orden topológico      [6] exacto por enumeración
  [3] ruta crítica inicial  [7] comparación heurística contra exacto
  [4] conteo por línea      [8] veredicto

Cada función recibe escribir(texto), que imprime y guarda la línea en el
registro resultados/comprobacion/<caso>.log.
"""

from dag import (
    LINEAS_ORDEN,
    LINEAS_RUTA,
    MAX_ETAPAS_EXACTO,
    contar_por_linea,
    es_cadena,
    orden_topologico,
    ruta_critica,
    ruta_exhaustiva,
    ruta_mas_larga,
    sucesores,
)

# La búsqueda exhaustiva de caminos solo se corre con hasta tantas etapas.
MAX_ETAPAS_EXHAUSTIVA = 18


def _lista(ids):
    return " -> ".join(ids) if ids else "(vacía)"


def escribir_datos(caso, escribir):
    etapas = caso["etapas"]
    escribir(f"n = {len(etapas)} etapas, m = {len(caso['aristas'])} aristas, presupuesto B = {caso['B']}")
    for e in etapas:
        escribir(f"  {e['id']}: t = {e['t']}, c = {e['c']}, d = {e['d']}")
    escribir("Aristas (u -> v: v empieza cuando termina u): "
             + (", ".join(f"{u} -> {v}" for u, v in caso["aristas"]) or "ninguna"))


def escribir_orden(caso, escribir):
    suc = sucesores(caso)
    orden = orden_topologico(len(caso["etapas"]), suc)
    escribir("Kahn: se empieza por las etapas sin predecesoras y se quita cada una del grafo.")
    escribir(f"Orden topológico: {_lista([caso['etapas'][v]['id'] for v in orden])}")
    return orden, suc


def escribir_ruta_inicial(caso, orden, suc, escribir):
    etapas = caso["etapas"]
    t = [e["t"] for e in etapas]
    dur, _, prev, fin = ruta_mas_larga(orden, suc, t)
    escribir("Programación dinámica en ese orden: fin[v] = inicio más temprano de v + t_v.")
    for v in orden:
        antes = etapas[prev[v]]["id"] if prev[v] != -1 else "-"
        escribir(f"  {etapas[v]['id']}: termina en {fin[v]} (viene de {antes})")
    ruta = [etapas[v]["id"] for v in ruta_critica(orden, suc, t, [e["id"] for e in etapas])]
    escribir(f"Ruta crítica inicial (la lexicográficamente menor): {_lista(ruta)}, duración {dur}")
    return dur


def escribir_conteo(caso, escribir):
    k = contar_por_linea(caso)
    n, m = k["n"], k["m"]
    escribir("Cada línea ejecutada cuenta 1; la condición de un ciclo de r vueltas cuenta r+1.")
    for titulo, lineas, veces, q in (
        ("Orden topológico (sección 9)", LINEAS_ORDEN, k["veces_orden"], {"z": k["z"]}),
        ("Ruta más larga (sección 10)", LINEAS_RUTA, k["veces_ruta"], {"w": k["w"], "y": k["y"]}),
    ):
        escribir("")
        escribir(titulo)
        escribir(f"{'Línea':>5}  {'Instrucción':<48} {'Fórmula':<7} {'Esperado':>8} {'Contado':>8}")
        for linea, instruccion, texto, funcion in lineas:
            esperado, contado = funcion(n, m, q), veces[linea]
            marca = "" if esperado == contado else "  NO COINCIDE"
            escribir(f"{linea:>5}  {instruccion:<48} {texto:<7} {esperado:>8} {contado:>8}{marca}")
    escribir("")
    escribir(f"z = {k['z']} fuentes, w = {k['w']} veces de la línea 9, y = {k['y']} veces de la línea 6")
    escribir(f"Orden: contado {k['total_orden']}, 8n + 5m + 7 = {k['formula_orden']}")
    escribir(f"Ruta:  contado {k['total_ruta']}, 5n + 2m + 3 + w + y = {k['formula_ruta']}")
    escribir(f"Total {k['total']} entre 13n + 7m + 10 = {k['cota_inferior']} "
             f"y 14n + 8m + 10 = {k['cota_superior']}: {k['cota_inferior'] <= k['total'] <= k['cota_superior']}")
    escribir(f"Veredicto del conteo: {'coincide' if k['coincide'] else 'NO coincide'}")
    return k["coincide"]


def escribir_heuristica(resultado, caso, escribir):
    escribir("En cada paso: ruta crítica actual; entre sus etapas no aceleradas que caben en el")
    escribir("presupuesto restante (y con d > 0), se acelera la de mayor d/c; empate: mayor d,")
    escribir("luego menor índice. Con varias rutas críticas se toma la lexicográficamente menor.")
    for p in resultado["pasos"]:
        escribir(f"  paso {p['paso']}: ruta {_lista(p['ruta_critica'])}, duración {p['duracion']}")
        if p["elegida"] is None:
            escribir(f"    candidatas: ninguna cabe (presupuesto restante {p['presupuesto_restante']}); fin")
        else:
            cands = ", ".join(f"{i}: {r}" for i, r in p["candidatas"].items())
            escribir(f"    candidatas {cands}; acelera {p['elegida']}, quedan {p['presupuesto_restante']}")
    escribir(f"Heurística: acelera {resultado['aceleradas'] or 'nada'} (costo {resultado['costo']} <= "
             f"{caso['B']}), duración {resultado['duracion_original']} -> {resultado['duracion']}")


def escribir_exacto(resultado, caso, escribir):
    escribir(f"Se revisan los 2^n = {resultado['revisados']} subconjuntos; {resultado['caben']} caben en B.")
    escribir(f"Exacto: acelera {resultado['aceleradas'] or 'nada'} (costo {resultado['costo']}), "
             f"duración {resultado['duracion_original']} -> {resultado['duracion']}; "
             f"ruta crítica final {_lista(resultado['ruta_critica'])}")


def escribir_comparacion(heuristica, exacto, escribir):
    h, e = heuristica["duracion"], exacto["duracion"]
    escribir(f"Duración heurística {h} contra exacta {e}: razón {h}/{e} = {h / e:.4f}" if e
             else f"Duración heurística {h} contra exacta {e}")
    if h == e:
        escribir("La heurística encontró la duración óptima.")
    else:
        escribir(f"La heurística NO es óptima: termina {h - e} unidades después que el exacto.")


def escribir_veredicto(caso, heuristica, exacto, conteo_ok, escribir):
    """Devuelve True si todas las comprobaciones pasan."""
    ok = conteo_ok
    cabe = heuristica["costo"] <= caso["B"]
    escribir(f"Heurística dentro del presupuesto ({heuristica['costo']} <= {caso['B']}): {cabe}")
    ok &= cabe
    if exacto is not None:
        mejor = exacto["duracion"] <= heuristica["duracion"]
        escribir(f"Exacto no peor que la heurística: {mejor}")
        ok &= mejor
    if len(caso["etapas"]) <= MAX_ETAPAS_EXHAUSTIVA:
        exhaustiva = ruta_exhaustiva(caso)
        igual = exhaustiva == heuristica["duracion_original"]
        escribir(f"Ruta más larga por búsqueda exhaustiva de caminos: {exhaustiva}; coincide: {igual}")
        ok &= igual
    if es_cadena(caso) and exacto is not None:
        from aceleracion import resolver
        etapas = [{"t": e["t"], "c": e["c"], "d": e["d"]} for e in caso["etapas"]]
        dp = resolver(etapas, caso["B"])["duracion_final"]
        igual = dp == exacto["duracion"]
        escribir(f"El grafo es una cadena: la DP de la Parte 1 da {dp}; coincide con el exacto: {igual}")
        ok &= igual
    if not ok:
        escribir("VEREDICTO: ERROR. Alguna comprobación falló.")
    elif exacto is None:
        escribir(f"VEREDICTO: comprobaciones correctas; exacto no corrido (n > {MAX_ETAPAS_EXACTO}).")
    elif heuristica["duracion"] == exacto["duracion"]:
        escribir("VEREDICTO: CORRECTO. La heurística es óptima en este caso.")
    else:
        escribir(f"VEREDICTO: CORRECTO. La heurística no es óptima: {heuristica['duracion']} contra "
                 f"{exacto['duracion']} del exacto.")
    return bool(ok)
