"""Bloque «Conteo por línea» del detalle de un caso.

Cuenta cuántas veces se ejecuta cada línea del Algoritmo 4 del informe en el
caso dado, lo compara con la fórmula de cada línea y al final compara el total
con T(n, B) = 3nB + 9n + 2B + 9 + s + k.
"""

from aceleracion import LINEAS_ALGORITMO_4, contar_por_linea, formula_operaciones


def escribir_conteo(etapas, presupuesto, escribir):
    """Escribe la tabla de conteo por línea. Devuelve True si todo coincide."""
    n, B = len(etapas), presupuesto
    veces = contar_por_linea(etapas, presupuesto)
    s, k = veces[8], veces[15]

    escribir("Cada línea ejecutada cuenta 1; la condición de un 'para' de m vueltas cuenta m+1.")
    escribir("Las líneas 'fin para' y 'fin si' (3, 9, 10, 11, 16, 17, 21) no cuentan.")
    escribir("")
    escribir(f"{'Línea':>5}  {'Instrucción':<46} {'Fórmula':<8} {'Esperado':>9} {'Contado':>9}  ¿Coincide?")
    todas = True
    for linea, instruccion, texto, funcion in LINEAS_ALGORITMO_4:
        esperado = funcion(n, B, s, k)
        contado = veces[linea]
        ok = esperado == contado
        todas = todas and ok
        escribir(f"{linea:>5}  {instruccion:<46} {texto:<8} {esperado:>9} {contado:>9}  {'sí' if ok else 'NO'}")

    total = sum(veces.values())
    formula = formula_operaciones(n, B, s, k)
    coincide = todas and total == formula
    escribir("")
    escribir(f"s = {s} (veces de la línea 8), k = {k} (etapas aceleradas), n = {n}, B = {B}")
    escribir(f"Total contado: {total}")
    escribir(f"3nB + 9n + 2B + 9 + s + k = {formula}")
    escribir(f"Veredicto del conteo: {'coincide' if coincide else 'no coincide'}")
    return coincide
