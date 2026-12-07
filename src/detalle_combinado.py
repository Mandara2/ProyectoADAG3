"""Bloques del detalle de un caso combinado (presupuesto conjunto).

  [1] datos                      [5] etapas aceleradas y duración final
  [2] auditoría exacta (a*)      [6] pérdida real contra pérdida máxima teórica
  [3] auditoría voraz (a_v)      [7] veredicto
  [4] presupuesto que sobra

Cada función recibe escribir(texto), que imprime y guarda la línea en el
registro resultados/comprobacion/<caso>.log.
"""

from auditoria import MAX_INTERACCIONES_FUERZA_BRUTA, cota_ponderada, voraz_ponderado
from combinado import MAX_FUERZA_BRUTA_CONJUNTA, es_valida, fuerza_bruta_conjunta, no_decrece

# La última fila DP[n][0..B] solo se imprime entera si tiene a lo sumo estas casillas.
MAX_FILA_IMPRESA = 80


def _conjunto(elementos):
    return "{" + ", ".join(str(e) for e in elementos) + "}"


def _fraccion(f):
    return f"{f.numerator}/{f.denominator} = {float(f):.4f}" if f.denominator != 1 else f"{f.numerator}"


def escribir_datos(caso, escribir):
    etapas, inters = caso["etapas"], caso["interacciones"]
    duracion = sum(e["t"] for e in etapas)
    escribir(f"Presupuesto único B = {caso['B']} para auditar y acelerar.")
    escribir(f"n = {len(etapas)} etapas, duración sin acelerar = {duracion}")
    for i, e in enumerate(etapas, start=1):
        escribir(f"  etapa {i}: t = {e['t']}, c = {e['c']}, d = {e['d']}")
    escribir(f"m = {len(inters)} interacciones, r = {len(caso['categorias'])} categorías: "
             f"{_conjunto(caso['categorias'])}")
    for j, inter in enumerate(inters, start=1):
        escribir(f"  {j:>2}. {inter['id']}: cubre {_conjunto(inter['cubre'])}, costo {inter['costo']}")


def escribir_exacta(comparacion, escribir):
    e = comparacion["exacta"]
    escribir("Cobertura de costo mínimo por fuerza bruta ponderada (las 2^m auditorías posibles).")
    if "a" not in e:
        escribir(f"INFACTIBLE: {e['motivo']}.")
        return
    escribir(f"Auditar {_conjunto(e['auditar'])}: a* = {e['a']} "
             f"({e['subconjuntos_revisados']} subconjuntos revisados).")
    if e["estado"] != "ok":
        escribir(f"INFACTIBLE: {e['motivo']}. No queda forma de cubrir todo con B.")


def escribir_voraz(caso, comparacion, escribir):
    v = comparacion["voraz"]
    escribir("Voraz ponderado: en cada paso, la interacción de menor costo por categoría nueva.")
    if "a" not in v:
        escribir(f"INFACTIBLE: {v['motivo']}.")
        return
    traza = voraz_ponderado(caso["categorias"], caso["interacciones"])
    for paso in traza["pasos"]:
        escribir(f"  paso {paso['paso']}: faltan {_conjunto(paso['faltan'])}; razones {paso['razones']}; "
                 f"elige {paso['elegida']} (costo {paso['costo']}, {paso['aporte']} nuevas)")
    escribir(f"Auditar {_conjunto(v['auditar'])}: a_v = {v['a']}.")
    e = comparacion["exacta"]
    if "a" in e:
        c = cota_ponderada(caso["interacciones"], v["a"], e["a"])
        escribir(f"a_v / a* = {_fraccion(c['razon'])} <= H({c['d']}) = {_fraccion(c['H_d'])}: {c['cumple']}")
    if v["estado"] != "ok":
        escribir(f"INFACTIBLE CON EL VORAZ: {v['motivo']}.")


def escribir_presupuesto(caso, comparacion, escribir):
    B = caso["B"]
    for nombre, r, simbolo in (("exacta", comparacion["exacta"], "a*"), ("voraz", comparacion["voraz"], "a_v")):
        if r["estado"] == "ok":
            escribir(f"  {nombre:<6}: B - {simbolo} = {B} - {r['a']} = {r['presupuesto_aceleracion']} para acelerar")
        else:
            escribir(f"  {nombre:<6}: no sobra nada ({r['estado']})")


def escribir_aceleracion(caso, comparacion, escribir):
    n, B = len(caso["etapas"]), caso["B"]
    if comparacion["casillas_tabla"] == 0:
        escribir("No se llenó la tabla: ninguna de las dos auditorías cabe en B.")
        return
    escribir(f"Se llena la tabla DP UNA sola vez con presupuesto B = {B}: "
             f"{n + 1} x {B + 1} = {comparacion['casillas_tabla']} casillas.")
    escribir("Las dos soluciones se reconstruyen en esa misma tabla, cada una desde su columna.")
    for nombre, r in (("exacta", comparacion["exacta"]), ("voraz", comparacion["voraz"])):
        if r["estado"] != "ok":
            escribir(f"  {nombre}: {r['estado']}")
            continue
        escribir(f"  {nombre}: reconstrucción desde b = {r['presupuesto_aceleracion']}")
        for p in r["reconstruccion"]:
            escribir(f"    etapa {p['etapa']}: DP[{p['etapa']}][{p['b']}] = {p['DP[i][b]']}, "
                     f"DP[{p['etapa'] - 1}][{p['b']}] = {p['DP[i-1][b]']} -> {p['decision']}")
        escribir(f"    acelerar {_conjunto(r['etapas_aceleradas'])}, costo {r['costo_aceleracion']}, "
                 f"reducción {r['reduccion']}, duración {r['duracion_original']} -> {r['duracion_final']}; "
                 f"gasto total {r['a']} + {r['costo_aceleracion']} = {r['gasto_total']} <= {B}")


def escribir_perdida(caso, comparacion, escribir):
    e, v = comparacion["exacta"], comparacion["voraz"]
    if e["estado"] != "ok":
        escribir("No aplica: el caso es infactible.")
        return
    B, fila = caso["B"], comparacion["ultima_fila"]
    if len(fila) <= MAX_FILA_IMPRESA:
        escribir(f"Última fila DP[n][b], b = 0..{B}: {fila}")
    escribir(f"DP[n][·] no decrece en b: {no_decrece(fila)}")
    a, tope = e["a"], comparacion["tope"]
    escribir(f"H(d) = H({comparacion['d']}) = {_fraccion(comparacion['H_d'])}; "
             f"tope = mín(B, piso(H(d)·a*)) = mín({B}, piso({float(comparacion['H_d']) * a:.4f})) = {tope}")
    escribir(f"Pérdida máxima teórica = DP[n][{B - a}] - DP[n][{B - tope}] = "
             f"{fila[B - a]} - {fila[B - tope]} = {comparacion['perdida_teorica_max']}")
    if v["estado"] == "ok":
        escribir(f"Pérdida real = DP[n][B - a*] - DP[n][B - a_v] = DP[n][{B - a}] - DP[n][{B - v['a']}] = "
                 f"{fila[B - a]} - {fila[B - v['a']]} = {comparacion['perdida']}")
    else:
        escribir(f"Pérdida real: no se puede calcular; {v['motivo']}.")


def escribir_veredicto(caso, comparacion, escribir):
    """Devuelve True/False si se pudo comprobar, None si el caso es muy grande
    para la fuerza bruta conjunta."""
    e, v = comparacion["exacta"], comparacion["voraz"]
    n, m = len(caso["etapas"]), len(caso["interacciones"])
    ok = True
    if e["estado"] == "ok":
        valida = es_valida(caso, e)
        escribir(f"Solución exacta cubre todo y cabe en B: {valida}")
        ok &= valida
        fila_ok = no_decrece(comparacion["ultima_fila"])
        escribir(f"DP[n][b] no decrece en b: {fila_ok}")
        ok &= fila_ok
    if v["estado"] == "ok":
        valida = es_valida(caso, v)
        escribir(f"Solución voraz cubre todo y cabe en B: {valida}")
        ok &= valida
    if v["estado"] == "ok" and comparacion["perdida"] is not None:
        cumple = 0 <= comparacion["perdida"] <= comparacion["perdida_teorica_max"]
        escribir(f"0 <= pérdida real ({comparacion['perdida']}) <= pérdida máxima teórica "
                 f"({comparacion['perdida_teorica_max']}): {cumple}")
        ok &= cumple
    if n + m <= MAX_FUERZA_BRUTA_CONJUNTA and m <= MAX_INTERACCIONES_FUERZA_BRUTA:
        fb = fuerza_bruta_conjunta(caso)
        if fb is None:
            coincide = e["estado"] != "ok"
            escribir(f"Fuerza bruta conjunta: ninguna auditoría cabe en B; la exacta dice "
                     f"{e['estado']!r}: {coincide}")
        else:
            coincide = e["estado"] == "ok" and e["reduccion"] == fb["reduccion"]
            escribir(f"Fuerza bruta conjunta ({fb['pares_revisados']} pares auditoría-etapas): reducción "
                     f"{fb['reduccion']} con auditar {_conjunto(fb['auditar'])} y acelerar "
                     f"{_conjunto(fb['etapas_aceleradas'])}; coincide con la exacta: {coincide}")
        ok &= coincide
    else:
        escribir(f"Fuerza bruta conjunta: no se corre (m + n = {m + n} > {MAX_FUERZA_BRUTA_CONJUNTA}).")
        if ok:
            ok = None
    if ok is None:
        escribir("VEREDICTO: comprobaciones internas correctas (sin fuerza bruta conjunta).")
    elif ok:
        if e["estado"] != "ok":
            escribir("VEREDICTO: CORRECTO. El caso es infactible y la fuerza bruta lo confirma.")
        elif comparacion["perdida"] == 0:
            escribir("VEREDICTO: CORRECTO. El voraz no pierde reducción en este caso.")
        elif comparacion["perdida"] is None:
            escribir("VEREDICTO: CORRECTO. La exacta cabe en B pero el voraz no.")
        else:
            escribir(f"VEREDICTO: CORRECTO. El voraz pierde {comparacion['perdida']} unidades de "
                     f"reducción (máximo teórico {comparacion['perdida_teorica_max']}).")
    else:
        escribir("VEREDICTO: ERROR. Alguna comprobación falló.")
    return ok
