"""Bloques del detalle de un caso de auditoría (Parte 2).

  [1] datos  [2] factibilidad  [3] voraz paso a paso  [4] conteo por línea
  [5] fuerza bruta y cota H(d)  [6] veredicto

Si el caso trae costos (variante ponderada) se agregan [6] voraz ponderado,
[7] conteo del ponderado y [8] fuerza bruta ponderada, y el veredicto pasa a
ser el bloque [9].

Cada función recibe escribir(texto), que imprime y guarda la línea en el
registro resultados/comprobacion/<caso>.log.
"""

from auditoria import (
    LINEAS_VORAZ,
    MAX_INTERACCIONES_FUERZA_BRUTA,
    contar_ponderado_por_linea,
    contar_voraz_por_linea,
    cota,
    cota_ponderada,
    es_cobertura,
    factibilidad,
    fuerza_bruta,
    fuerza_bruta_ponderada,
)


def _conjunto(elementos):
    return "{" + ", ".join(elementos) + "}"


def _fraccion(f):
    return f"{f.numerator}/{f.denominator} = {float(f):.4f}" if f.denominator != 1 else f"{f.numerator}"


def escribir_datos(categorias, interacciones, escribir):
    """Bloque [1]: los datos tal como se leyeron."""
    escribir(f"n = {len(interacciones)} interacciones, r = {len(categorias)} categorías: {_conjunto(categorias)}")
    for j, inter in enumerate(interacciones, start=1):
        costo = f", costo {inter['costo']}" if "costo" in inter else ""
        escribir(f"  {j:>2}. {inter['id']}: cubre {_conjunto(inter['cubre'])} ({len(inter['cubre'])}){costo}")


def escribir_factibilidad(categorias, interacciones, escribir):
    """Bloque [2]: devuelve la lista de categorías que nadie cubre."""
    faltantes = factibilidad(categorias, interacciones)
    escribir("Se revisa que la unión de todas las interacciones cubra las r categorías (O(n·r)).")
    if faltantes:
        escribir(f"NO FACTIBLE: ninguna interacción cubre {_conjunto(faltantes)}.")
        escribir("No existe ninguna auditoría que cubra todo; no se corre el voraz.")
    else:
        escribir("Factible: cada categoría la cubre al menos una interacción.")
    return faltantes


def escribir_voraz(resultado, escribir):
    """Bloque [3]: la traza del voraz, un paso por interacción elegida."""
    escribir("En cada paso se elige la interacción que cubre más categorías que todavía faltan;")
    escribir("en un empate gana la de menor índice.")
    for paso in resultado["pasos"]:
        escribir("")
        escribir(f"Paso {paso['paso']}: faltan {_conjunto(paso['faltan'])}")
        aportes = ", ".join(f"{i} = {a}" for i, a in paso["aportes"].items())
        escribir(f"  categorías nuevas que aportaría cada una: {aportes}")
        texto = f"  se elige {paso['elegida']} (aporta {paso['aporte']})"
        if paso["empate"]:
            texto += f"; empata con {', '.join(paso['empatadas'])} y gana por menor índice"
        escribir(texto)
    escribir("")
    escribir(f"Voraz: auditar {_conjunto(resultado['elegidas'])}, {len(resultado['elegidas'])} interacciones.")


def escribir_conteo(categorias, interacciones, escribir, ponderado=False):
    """Bloque [4] (o [7] con ponderado=True): veces de cada línea del voraz,
    esperadas contra contadas. La fórmula es la misma en las dos versiones."""
    n, r = len(interacciones), len(categorias)
    contar = contar_ponderado_por_linea if ponderado else contar_voraz_por_linea
    conteo = contar(categorias, interacciones)
    v, q = conteo["veces"], conteo["cantidades"]

    escribir("Cada línea ejecutada cuenta 1; la condición de un 'para' o 'mientras' de m vueltas cuenta m+1.")
    if ponderado:
        escribir("Numeración de docs/PSEUDOCODIGO.md, secciones 4 y 6: la línea 14 compara a[j]·maxNuevas < a[mejor]·nuevas.")
    else:
        escribir("Numeración de docs/PSEUDOCODIGO.md, sección 4 (líneas 1-20).")
    escribir("")
    escribir(f"{'Línea':>5}  {'Instrucción':<42} {'Fórmula':<7} {'Esperado':>9} {'Contado':>9}  ¿Coincide?")
    for linea, instruccion, texto, funcion in LINEAS_VORAZ:
        if ponderado and linea == 14:
            instruccion = "si nuevas>0 y (mejor=0 o aj·maxN<am·nuevas)"
        esperado = funcion(n, r, q)
        ok = esperado == v[linea]
        escribir(f"{linea:>5}  {instruccion:<42} {texto:<7} {esperado:>9} {v[linea]:>9}  {'sí' if ok else 'NO'}")
    escribir("")
    escribir(f"n = {n}, r = {r}, k = {q['k']}, N = {q['N']}, P = {q['P']}, Q = {q['Q']}, U = {q['U']}, S = {q['S']}")
    escribir(f"N = kn - k(k-1)/2 = {conteo['N_formula']}: {'sí' if q['N'] == conteo['N_formula'] else 'NO'}")
    escribir(f"Total contado: {conteo['total']}")
    escribir(f"3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S = {conteo['formula']}")
    escribir(f"Veredicto del conteo: {'coincide' if conteo['coincide'] else 'no coincide'}")
    return conteo


def escribir_fuerza_bruta(categorias, interacciones, tamano_voraz, escribir):
    """Bloque [5]: óptimo real y razón voraz/óptimo contra H(d).

    Devuelve {"fuerza": ..., "cota": ...}, o None si n es demasiado grande.
    """
    n = len(interacciones)
    if n > MAX_INTERACCIONES_FUERZA_BRUTA:
        escribir(f"No se calcula: con n = {n} habría 2^{n} subconjuntos (el límite es n = {MAX_INTERACCIONES_FUERZA_BRUTA}).")
        return None
    fuerza = fuerza_bruta(categorias, interacciones)
    c = cota(interacciones, tamano_voraz, fuerza["optimo"])
    escribir("Se revisan los subconjuntos por tamaño creciente; el primero que cubre todo es mínimo.")
    escribir(f"Subconjuntos revisados: {fuerza['revisados']} de 2^{n} = {2 ** n}.")
    escribir(f"Óptimo: {fuerza['optimo']} interacciones, por ejemplo {_conjunto(fuerza['elegidas'])}.")
    escribir("")
    escribir(f"d = máximo |cubre| de una interacción = {c['d']}; H({c['d']}) = {_fraccion(c['H_d'])}")
    escribir(f"Razón voraz / óptimo = {tamano_voraz}/{fuerza['optimo']} = {float(c['razon']):.4f}")
    escribir(f"¿Razón <= H(d)? {'sí' if c['cumple'] else 'NO'}")
    return {"fuerza": fuerza, "cota": c}


def escribir_veredicto(categorias, interacciones, faltantes, resultado, conteo, comparacion, escribir):
    """Bloque [6]. Devuelve True si todo se comprobó bien, False si algo falla,
    None si no se pudo comparar con el óptimo (n > 20)."""
    if faltantes:
        escribir(f"Resultado: NO FACTIBLE. Falta cubrir {_conjunto(faltantes)}.")
        return True
    valida = es_cobertura(categorias, interacciones, resultado["elegidas"])
    escribir(f"La selección del voraz cubre todas las categorías: {'sí' if valida else 'NO'}.")
    escribir(f"El conteo por línea coincide con la fórmula: {'sí' if conteo['coincide'] else 'NO'}.")
    if comparacion is None:
        escribir("Resultado: SIN COMPARAR con el óptimo. El caso es demasiado grande para la fuerza bruta.")
        return None if valida and conteo["coincide"] else False
    optimo = comparacion["fuerza"]["optimo"]
    k = len(resultado["elegidas"])
    ok = valida and conteo["coincide"] and comparacion["cota"]["cumple"]
    if not ok:
        escribir("Resultado: FALLA. Revisar el voraz.")
    elif k == optimo:
        escribir(f"Resultado: ÓPTIMO. El voraz usa {k}, igual que la fuerza bruta.")
    else:
        escribir(f"Resultado: DENTRO DE LA COTA. El voraz usa {k} y el óptimo {optimo}; "
                 f"{k}/{optimo} <= H({comparacion['cota']['d']}).")
    return ok


# ---------------------------------------------------------------------------
# Variante ponderada: bloques [6], [7] y [8]
# ---------------------------------------------------------------------------

def escribir_voraz_ponderado(resultado, interacciones, elegidas_sin_costos, escribir):
    """Bloque [6]: traza del voraz ponderado con la razón costo/nuevas."""
    costo = {inter["id"]: inter["costo"] for inter in interacciones}
    escribir("En cada paso se elige la interacción de menor costo por categoría nueva (costo/nuevas);")
    escribir("se comparan con productos cruzados, sin decimales; en un empate gana la de menor índice.")
    for paso in resultado["pasos"]:
        escribir("")
        escribir(f"Paso {paso['paso']}: faltan {_conjunto(paso['faltan'])}")
        razones = ", ".join(f"{i} = {t}" for i, t in paso["razones"].items())
        escribir(f"  costo/nuevas de cada una: {razones}")
        texto = f"  se elige {paso['elegida']} (costo {paso['costo']}, aporta {paso['aporte']})"
        if paso["empate"]:
            texto += f"; empata con {', '.join(paso['empatadas'])} y gana por menor índice"
        escribir(texto)
    escribir("")
    escribir(f"Voraz ponderado: auditar {_conjunto(resultado['elegidas'])}, costo total {resultado['costo_total']}.")
    sin = sum(costo[i] for i in elegidas_sin_costos)
    escribir(f"La selección del voraz sin costos, {_conjunto(elegidas_sin_costos)}, costaría {sin}.")


def escribir_fuerza_bruta_ponderada(categorias, interacciones, costo_voraz, escribir):
    """Bloque [8]: costo mínimo real y costo(voraz)/costo(óptimo) contra H(d).

    Devuelve {"fuerza": ..., "cota": ...}, o None si n es demasiado grande.
    """
    n = len(interacciones)
    if n > MAX_INTERACCIONES_FUERZA_BRUTA:
        escribir(f"No se calcula: con n = {n} habría 2^{n} subconjuntos (el límite es n = {MAX_INTERACCIONES_FUERZA_BRUTA}).")
        return None
    fuerza = fuerza_bruta_ponderada(categorias, interacciones)
    c = cota_ponderada(interacciones, costo_voraz, fuerza["costo_optimo"])
    escribir("Se revisan todos los subconjuntos (uno más grande puede ser más barato) y se queda el más barato que cubre todo.")
    escribir(f"Subconjuntos revisados: {fuerza['revisados']} = 2^{n}.")
    escribir(f"Costo óptimo: {fuerza['costo_optimo']}, con {_conjunto(fuerza['elegidas'])}.")
    escribir("")
    escribir(f"d = máximo |cubre| de una interacción = {c['d']}; H({c['d']}) = {_fraccion(c['H_d'])}")
    if fuerza["costo_optimo"]:
        escribir(f"Razón costo(voraz) / costo(óptimo) = {costo_voraz}/{fuerza['costo_optimo']} = {float(c['razon']):.4f}")
    else:
        escribir(f"El óptimo cuesta 0 y el voraz cuesta {costo_voraz}.")
    escribir(f"¿Razón <= H(d)? {'sí' if c['cumple'] else 'NO'}")
    return {"fuerza": fuerza, "cota": c}


def escribir_veredicto_ponderado(categorias, interacciones, resultado, conteo, comparacion, escribir):
    """Parte ponderada del veredicto. Devuelve True, False o None (sin comparar)."""
    valida = es_cobertura(categorias, interacciones, resultado["elegidas"])
    escribir("")
    escribir("Variante ponderada:")
    escribir(f"La selección del voraz ponderado cubre todas las categorías: {'sí' if valida else 'NO'}.")
    escribir(f"El conteo por línea del ponderado coincide con la fórmula: {'sí' if conteo['coincide'] else 'NO'}.")
    if comparacion is None:
        escribir("Resultado ponderado: SIN COMPARAR con el óptimo. El caso es demasiado grande para la fuerza bruta.")
        return None if valida and conteo["coincide"] else False
    costo_v = resultado["costo_total"]
    costo_o = comparacion["fuerza"]["costo_optimo"]
    ok = valida and conteo["coincide"] and comparacion["cota"]["cumple"]
    if not ok:
        escribir("Resultado ponderado: FALLA. Revisar el voraz ponderado.")
    elif costo_v == costo_o:
        escribir(f"Resultado ponderado: ÓPTIMO. El voraz cuesta {costo_v}, igual que la fuerza bruta.")
    else:
        escribir(f"Resultado ponderado: DENTRO DE LA COTA. El voraz cuesta {costo_v} y el óptimo {costo_o}; "
                 f"{costo_v}/{costo_o} <= H({comparacion['cota']['d']}).")
    return ok
