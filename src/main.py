"""Corre uno o varios casos y guarda resultado, tiempo y traza.

Uso: python src/main.py <archivo.json | carpeta> [carpeta_de_salida] [--detalle] [--entrega]

Cada caso deja además un log con formato de entrega en <salida>/logs/
(AAAAMMDD-HHMMSS_<id>.log y .json, ver bitacora.py) y una línea en
<salida>/historial.csv; con varios casos, un <fecha>_resumen.log. Con
--entrega se arma <salida>/entrega_<fecha>/ con todo eso y un .zip listo
para enviar. Se aceptan archivos en formato propio, del monitor (con
variante, o completo: un caso por problema) y lotes ([caso, ...] o
{"casos": [...]}).

El .json de cada log guarda completa la misma respuesta que recibe la página
(servidor.respuesta_de). Si un caso lanza una excepción, su .log lleva el
error y el traceback (veredicto ERROR), los demás casos siguen y al final el
programa termina con código 2.

Con un solo archivo se muestra el detalle completo del caso en cinco bloques:
datos, programación dinámica (tabla y reconstrucción), conteo por línea del
Algoritmo 4, comprobación por fuerza bruta y veredicto. Con una carpeta solo se muestra una línea por caso,
salvo que se agregue --detalle.

Si el caso es de auditoría ("tipo": "auditoria"), el detalle tiene seis
bloques: datos, factibilidad, voraz paso a paso, conteo por línea del voraz,
fuerza bruta con la razón voraz/óptimo contra H(d), y veredicto. Si además
las interacciones traen "costo" (variante ponderada), se agregan el voraz
ponderado, su conteo y la fuerza bruta ponderada, y el veredicto es el [9].

Si el caso es combinado ("tipo": "combinado", presupuesto conjunto), el
detalle tiene siete bloques: datos, auditoría exacta (a*), auditoría voraz
(a_v), presupuesto que sobra en cada una, etapas aceleradas y duración final,
pérdida real contra pérdida máxima teórica, y veredicto.

Si el caso es de etapas en paralelo ("tipo": "dag"), el detalle tiene ocho
bloques: datos, orden topológico, ruta crítica inicial, conteo por línea,
heurística paso a paso, exacto, comparación y veredicto.
"""

import json
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

import bitacora
import detalle_auditoria as da
import detalle_combinado as dc
import detalle_dag as dd
from dag import MAX_ETAPAS_EXACTO, dag_exacto, dag_heuristica
from aceleracion import resolver
from auditoria import (
    MAX_INTERACCIONES_FUERZA_BRUTA,
    cota,
    cota_ponderada,
    factibilidad,
    fuerza_bruta,
    fuerza_bruta_ponderada,
    voraz,
    voraz_ponderado,
)
from combinado import comparar
from comprobar import comprobar, escribir_datos, veredicto
from conteo import escribir_conteo
from lectura import CasoInvalido, leer_cualquiera, listar_casos, tiene_costos
from tabla import formatear

# Un caso pequeño tarda microsegundos: se repite y se promedia el tiempo.
REPETICIONES = 5
ANCHO = 72


def mostrar_detalle(id_caso, presupuesto, etapas, resultado, salida):
    """Imprime el caso en cinco bloques y guarda el registro de la comprobación."""
    registro = [f"=== Comprobación por fuerza bruta: {id_caso} ==="]

    def bloque(numero, titulo):
        print("-" * ANCHO)
        print(f"[{numero}] {titulo}")
        print("-" * ANCHO)

    def escribir(texto):
        print(texto)
        registro.append(texto)

    print("=" * ANCHO)
    print(f"CASO: {id_caso}")
    print("=" * ANCHO)

    bloque(1, "DATOS DEL CASO")
    escribir_datos(presupuesto, etapas, escribir)

    bloque(2, "PROGRAMACIÓN DINÁMICA: la solución")
    print("\n".join(formatear(etapas, resultado)))

    bloque(3, "CONTEO POR LÍNEA: operaciones del Algoritmo 4")
    registro.append("")
    registro.append("--- Conteo por línea (Algoritmo 4) ---")
    escribir_conteo(etapas, presupuesto, escribir)

    bloque(4, "COMPROBACIÓN POR FUERZA BRUTA: independiente de la DP")
    registro.append("")
    registro.append("--- Comprobación por fuerza bruta ---")
    fuerza = comprobar(etapas, presupuesto, escribir)

    bloque(5, "VEREDICTO")
    registro.append("")
    coincide = veredicto(resultado, fuerza, escribir)
    print("=" * ANCHO)
    print()

    carpeta = salida / "comprobacion"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / f"{id_caso}.log").write_text("\n".join(registro) + "\n", encoding="utf-8")
    return coincide


def medir(etapas, presupuesto):
    """Devuelve el resultado y el tiempo promedio en milisegundos."""
    inicio = time.perf_counter()
    for _ in range(REPETICIONES):
        resultado = resolver(etapas, presupuesto)
    total = time.perf_counter() - inicio
    return resultado, total / REPETICIONES * 1000


# ---------------------------------------------------------------------------
# Casos de auditoría (Parte 2)
# ---------------------------------------------------------------------------

def mostrar_detalle_auditoria(id_caso, categorias, interacciones, salida):
    """Imprime el caso de auditoría en seis bloques (nueve si trae costos) y
    guarda el registro."""
    registro = [f"=== Auditoría: {id_caso} ==="]

    def bloque(numero, titulo):
        print("-" * ANCHO)
        print(f"[{numero}] {titulo}")
        print("-" * ANCHO)
        registro.append("")
        registro.append(f"--- [{numero}] {titulo} ---")

    def escribir(texto):
        print(texto)
        registro.append(texto)

    print("=" * ANCHO)
    print(f"CASO DE AUDITORÍA: {id_caso}")
    print("=" * ANCHO)

    bloque(1, "DATOS DEL CASO")
    da.escribir_datos(categorias, interacciones, escribir)

    bloque(2, "FACTIBILIDAD")
    faltantes = da.escribir_factibilidad(categorias, interacciones, escribir)

    resultado = conteo = comparacion = None
    if not faltantes:
        bloque(3, "VORAZ PASO A PASO")
        resultado = voraz(categorias, interacciones)
        da.escribir_voraz(resultado, escribir)

        bloque(4, "CONTEO POR LÍNEA: operaciones del voraz")
        conteo = da.escribir_conteo(categorias, interacciones, escribir)

        bloque(5, "FUERZA BRUTA: óptimo real y cota H(d)")
        comparacion = da.escribir_fuerza_bruta(categorias, interacciones, len(resultado["elegidas"]), escribir)

    ponderada = not faltantes and tiene_costos(interacciones)
    if ponderada:
        bloque(6, "VORAZ PONDERADO PASO A PASO: menor costo por categoría nueva")
        resultado_p = voraz_ponderado(categorias, interacciones)
        da.escribir_voraz_ponderado(resultado_p, interacciones, resultado["elegidas"], escribir)

        bloque(7, "CONTEO POR LÍNEA: operaciones del voraz ponderado")
        conteo_p = da.escribir_conteo(categorias, interacciones, escribir, ponderado=True)

        bloque(8, "FUERZA BRUTA PONDERADA: costo óptimo real y cota H(d)")
        comparacion_p = da.escribir_fuerza_bruta_ponderada(
            categorias, interacciones, resultado_p["costo_total"], escribir)

    bloque(9 if ponderada else 6, "VEREDICTO")
    ok = da.escribir_veredicto(categorias, interacciones, faltantes, resultado, conteo, comparacion, escribir)
    if ponderada:
        ok_p = da.escribir_veredicto_ponderado(
            categorias, interacciones, resultado_p, conteo_p, comparacion_p, escribir)
        if ok is False or ok_p is False:
            ok = False
        elif ok is None or ok_p is None:
            ok = None
    print("=" * ANCHO)
    print()

    carpeta = salida / "comprobacion"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / f"{id_caso}.log").write_text("\n".join(registro) + "\n", encoding="utf-8")
    return ok


def correr_ponderado(id_caso, categorias, interacciones, fila):
    """Corre la variante ponderada (el caso ya es factible) y devuelve su registro."""
    n = len(interacciones)
    inicio = time.perf_counter()
    for _ in range(REPETICIONES):
        resultado = voraz_ponderado(categorias, interacciones)
    tiempo_ms = (time.perf_counter() - inicio) / REPETICIONES * 1000
    registro = {"voraz": resultado["elegidas"], "costo_voraz": resultado["costo_total"], "tiempo_ms": tiempo_ms}
    fila.update({"voraz_ponderado": resultado["elegidas"], "costo_voraz_ponderado": resultado["costo_total"]})
    texto = f"{id_caso} (ponderado): auditar {resultado['elegidas']}, costo {resultado['costo_total']}"
    if n <= MAX_INTERACCIONES_FUERZA_BRUTA:
        fuerza = fuerza_bruta_ponderada(categorias, interacciones)
        c = cota_ponderada(interacciones, resultado["costo_total"], fuerza["costo_optimo"])
        registro.update({"costo_optimo": fuerza["costo_optimo"], "optimo_elegidas": fuerza["elegidas"],
                         "d": c["d"], "H_d": float(c["H_d"]), "razon": float(c["razon"]),
                         "cumple_cota": c["cumple"]})
        fila.update({"costo_optimo_ponderado": fuerza["costo_optimo"], "cumple_cota_ponderada": c["cumple"]})
        texto += (f", óptimo {fuerza['costo_optimo']}, razón {float(c['razon']):.3f} "
                  f"<= H({c['d']}) = {float(c['H_d']):.3f}")
    print(f"{texto}, {tiempo_ms:.3f} ms")
    registro["traza"] = resultado["pasos"]
    return registro


def correr_auditoria(ruta, id_caso, categorias, interacciones, salida, detalle):
    """Procesa un caso de auditoría y devuelve su fila para el resumen."""
    n, r = len(interacciones), len(categorias)
    faltantes = factibilidad(categorias, interacciones)
    registro = {"id": id_caso, "tipo": "auditoria", "n": n, "r": r,
                "factible": not faltantes, "faltantes": faltantes}
    fila = {"archivo": ruta.name, "estado": "ok", "id": id_caso, "tipo": "auditoria", "n": n, "r": r,
            "factible": not faltantes}

    if faltantes:
        print(f"{id_caso}: NO FACTIBLE, nadie cubre {faltantes}")
    else:
        inicio = time.perf_counter()
        for _ in range(REPETICIONES):
            resultado = voraz(categorias, interacciones)
        tiempo_ms = (time.perf_counter() - inicio) / REPETICIONES * 1000
        k = len(resultado["elegidas"])
        registro.update({"voraz": resultado["elegidas"], "tamano_voraz": k, "tiempo_ms": tiempo_ms})
        fila.update({"voraz": resultado["elegidas"], "tamano_voraz": k, "tiempo_ms": tiempo_ms})
        texto = f"{id_caso}: auditar {resultado['elegidas']} ({k} de {n})"
        if n <= MAX_INTERACCIONES_FUERZA_BRUTA:
            fuerza = fuerza_bruta(categorias, interacciones)
            c = cota(interacciones, k, fuerza["optimo"])
            datos_cota = {"optimo": fuerza["optimo"], "optimo_elegidas": fuerza["elegidas"], "d": c["d"],
                          "H_d": float(c["H_d"]), "razon": float(c["razon"]), "cumple_cota": c["cumple"]}
            registro.update(datos_cota)
            fila.update({"optimo": fuerza["optimo"], "cumple_cota": c["cumple"]})
            texto += f", óptimo {fuerza['optimo']}, razón {float(c['razon']):.3f} <= H({c['d']}) = {float(c['H_d']):.3f}"
        print(f"{texto}, {tiempo_ms:.3f} ms")
        registro["traza"] = resultado["pasos"]
        if tiene_costos(interacciones):
            registro["ponderado"] = correr_ponderado(id_caso, categorias, interacciones, fila)

    with open(salida / f"{id_caso}.json", "w", encoding="utf-8") as archivo:
        json.dump(registro, archivo, ensure_ascii=False, indent=2)

    if detalle:
        print()
        fila["comprobacion_ok"] = mostrar_detalle_auditoria(id_caso, categorias, interacciones, salida)
    return fila


# ---------------------------------------------------------------------------
# Casos combinados (variante «presupuesto conjunto»)
# ---------------------------------------------------------------------------

def mostrar_detalle_combinado(caso, comparacion, salida):
    """Imprime el caso combinado en siete bloques y guarda el registro."""
    registro = [f"=== Presupuesto conjunto: {caso['id']} ==="]

    def bloque(numero, titulo):
        print("-" * ANCHO)
        print(f"[{numero}] {titulo}")
        print("-" * ANCHO)
        registro.append("")
        registro.append(f"--- [{numero}] {titulo} ---")

    def escribir(texto):
        print(texto)
        registro.append(texto)

    print("=" * ANCHO)
    print(f"CASO COMBINADO (presupuesto conjunto): {caso['id']}")
    print("=" * ANCHO)
    bloque(1, "DATOS DEL CASO")
    dc.escribir_datos(caso, escribir)
    bloque(2, "AUDITORÍA EXACTA: cobertura de costo mínimo a*")
    dc.escribir_exacta(comparacion, escribir)
    bloque(3, "AUDITORÍA VORAZ: costo a_v <= H(d)·a*")
    dc.escribir_voraz(caso, comparacion, escribir)
    bloque(4, "PRESUPUESTO QUE SOBRA PARA ACELERAR")
    dc.escribir_presupuesto(caso, comparacion, escribir)
    bloque(5, "ACELERACIÓN: etapas aceleradas y duración final (una sola tabla)")
    dc.escribir_aceleracion(caso, comparacion, escribir)
    bloque(6, "PÉRDIDA: real contra máxima teórica")
    dc.escribir_perdida(caso, comparacion, escribir)
    bloque(7, "VEREDICTO")
    ok = dc.escribir_veredicto(caso, comparacion, escribir)
    print("=" * ANCHO)
    print()

    carpeta = salida / "comprobacion"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / f"{caso['id']}.log").write_text("\n".join(registro) + "\n", encoding="utf-8")
    return ok


def correr_combinado(ruta, caso, salida, detalle):
    """Procesa un caso combinado y devuelve su fila para el resumen."""
    inicio = time.perf_counter()
    for _ in range(REPETICIONES):
        comparacion = comparar(caso)
    tiempo_ms = (time.perf_counter() - inicio) / REPETICIONES * 1000
    e, v = comparacion["exacta"], comparacion["voraz"]
    registro = {
        "id": caso["id"], "tipo": "combinado", "B": caso["B"], "n": len(caso["etapas"]),
        "m": len(caso["interacciones"]), "r": len(caso["categorias"]),
        "exacta": e, "voraz": v,
        "d": comparacion["d"], "H_d": float(comparacion["H_d"]), "tope": comparacion["tope"],
        "perdida": comparacion["perdida"], "perdida_teorica_max": comparacion["perdida_teorica_max"],
        "tiempo_ms": tiempo_ms,
    }
    with open(salida / f"{caso['id']}.json", "w", encoding="utf-8") as archivo:
        json.dump(registro, archivo, ensure_ascii=False, indent=2)

    def texto(nombre, r, simbolo):
        if r["estado"] != "ok":
            return f"{nombre} {r['estado']}"
        return (f"{nombre} {simbolo} = {r['a']}, acelerar {r['etapas_aceleradas']}, "
                f"duración {r['duracion_original']} -> {r['duracion_final']}")
    print(f"{caso['id']}: {texto('exacta', e, 'a*')}; {texto('voraz', v, 'a_v')}; "
          f"pérdida {comparacion['perdida']} (máx. teórica {comparacion['perdida_teorica_max']}), "
          f"{tiempo_ms:.3f} ms")
    fila = {"archivo": ruta.name, "estado": "ok", "id": caso["id"], "tipo": "combinado", "B": caso["B"],
            "estado_exacta": e["estado"], "estado_voraz": v["estado"],
            "a_exacta": e.get("a"), "a_voraz": v.get("a"),
            "duracion_final_exacta": e.get("duracion_final"), "duracion_final_voraz": v.get("duracion_final"),
            "perdida": comparacion["perdida"], "perdida_teorica_max": comparacion["perdida_teorica_max"],
            "tiempo_ms": tiempo_ms}
    if detalle:
        print()
        fila["comprobacion_ok"] = mostrar_detalle_combinado(caso, comparacion, salida)
    return fila


# ---------------------------------------------------------------------------
# Casos de etapas en paralelo (variante «dag»)
# ---------------------------------------------------------------------------

def mostrar_detalle_dag(caso, heuristica, exacto, salida):
    """Imprime el caso de etapas en paralelo en ocho bloques y guarda el registro."""
    registro = [f"=== Etapas en paralelo: {caso['id']} ==="]

    def bloque(numero, titulo):
        print("-" * ANCHO)
        print(f"[{numero}] {titulo}")
        print("-" * ANCHO)
        registro.append("")
        registro.append(f"--- [{numero}] {titulo} ---")

    def escribir(texto):
        print(texto)
        registro.append(texto)

    print("=" * ANCHO)
    print(f"CASO DE ETAPAS EN PARALELO (dag): {caso['id']}")
    print("=" * ANCHO)
    bloque(1, "DATOS DEL CASO")
    dd.escribir_datos(caso, escribir)
    bloque(2, "ORDEN TOPOLÓGICO")
    orden, suc = dd.escribir_orden(caso, escribir)
    bloque(3, "RUTA CRÍTICA INICIAL: ruta más larga sin acelerar")
    dd.escribir_ruta_inicial(caso, orden, suc, escribir)
    bloque(4, "CONTEO POR LÍNEA: orden topológico y ruta más larga")
    conteo_ok = dd.escribir_conteo(caso, escribir)
    bloque(5, "HEURÍSTICA PASO A PASO: mayor d/c en la ruta crítica")
    dd.escribir_heuristica(heuristica, caso, escribir)
    bloque(6, "EXACTO: enumeración de los 2^n subconjuntos")
    if exacto is None:
        escribir(f"No se corre: n = {len(caso['etapas'])} > {MAX_ETAPAS_EXACTO}.")
    else:
        dd.escribir_exacto(exacto, caso, escribir)
    bloque(7, "COMPARACIÓN: duración heurística contra exacta")
    if exacto is None:
        escribir("No hay exacto con qué comparar.")
    else:
        dd.escribir_comparacion(heuristica, exacto, escribir)
    bloque(8, "VEREDICTO")
    ok = dd.escribir_veredicto(caso, heuristica, exacto, conteo_ok, escribir)
    print("=" * ANCHO)
    print()

    carpeta = salida / "comprobacion"
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / f"{caso['id']}.log").write_text("\n".join(registro) + "\n", encoding="utf-8")
    return ok


def correr_dag(ruta, caso, salida, detalle):
    """Procesa un caso de etapas en paralelo y devuelve su fila para el resumen."""
    n = len(caso["etapas"])
    inicio = time.perf_counter()
    for _ in range(REPETICIONES):
        heuristica = dag_heuristica(caso)
    tiempo_h = (time.perf_counter() - inicio) / REPETICIONES * 1000
    exacto = tiempo_e = None
    if n <= MAX_ETAPAS_EXACTO:
        inicio = time.perf_counter()
        exacto = dag_exacto(caso)
        tiempo_e = (time.perf_counter() - inicio) * 1000
    registro = {"id": caso["id"], "tipo": "dag", "n": n, "m": len(caso["aristas"]), "B": caso["B"],
                "heuristica": heuristica, "tiempo_heuristica_ms": tiempo_h,
                "exacto": exacto, "tiempo_exacto_ms": tiempo_e}
    with open(salida / f"{caso['id']}.json", "w", encoding="utf-8") as archivo:
        json.dump(registro, archivo, ensure_ascii=False, indent=2)

    texto = (f"{caso['id']}: heurística acelera {heuristica['aceleradas']}, duración "
             f"{heuristica['duracion_original']} -> {heuristica['duracion']}")
    if exacto is not None:
        texto += f"; exacto acelera {exacto['aceleradas']}, duración {exacto['duracion']}"
    print(f"{texto}; {tiempo_h:.3f} ms la heurística")
    fila = {"archivo": ruta.name, "estado": "ok", "id": caso["id"], "tipo": "dag", "n": n,
            "m": len(caso["aristas"]), "B": caso["B"],
            "duracion_original": heuristica["duracion_original"],
            "duracion_heuristica": heuristica["duracion"],
            "duracion_exacta": exacto["duracion"] if exacto else None,
            "tiempo_heuristica_ms": tiempo_h, "tiempo_exacto_ms": tiempo_e}
    if detalle:
        print()
        fila["comprobacion_ok"] = mostrar_detalle_dag(caso, heuristica, exacto, salida)
    return fila


def correr_caso(ruta, salida, detalle=False):
    """Procesa un caso y devuelve su fila para el resumen."""
    try:
        tipo, datos = leer_cualquiera(ruta)
    except CasoInvalido as error:
        print(f"{ruta.name}: INVÁLIDO, {error}")
        return {"archivo": ruta.name, "estado": f"inválido: {error}"}
    return correr_validado(ruta, tipo, datos, salida, detalle)


def correr_validado(ruta, tipo, datos, salida, detalle=False):
    """Procesa un caso ya leído y validado (tipo, datos de leer_cualquiera)."""
    if tipo == "auditoria":
        return correr_auditoria(ruta, *datos, salida, detalle)
    if tipo == "dag":
        return correr_dag(ruta, datos, salida, detalle)
    if tipo == "combinado":
        return correr_combinado(ruta, datos, salida, detalle)
    id_caso, presupuesto, etapas = datos

    resultado, tiempo_ms = medir(etapas, presupuesto)
    registro = {"id": id_caso, "n": len(etapas), "tiempo_ms": tiempo_ms, **resultado}

    with open(salida / f"{id_caso}.json", "w", encoding="utf-8") as archivo:
        json.dump(registro, archivo, ensure_ascii=False, indent=2)

    print(
        f"{id_caso}: acelerar {resultado['etapas_aceleradas']}, "
        f"costo {resultado['costo_usado']}/{presupuesto}, "
        f"duración {resultado['duracion_original']} -> {resultado['duracion_final']}, "
        f"{tiempo_ms:.3f} ms"
    )
    fila = {
        "archivo": ruta.name,
        "estado": "ok",
        "id": id_caso,
        "n": len(etapas),
        "B": presupuesto,
        "etapas_aceleradas": resultado["etapas_aceleradas"],
        "costo_usado": resultado["costo_usado"],
        "duracion_final": resultado["duracion_final"],
        "tiempo_ms": tiempo_ms,
    }
    if detalle:
        print()
        fila["coincide_con_fuerza_bruta"] = mostrar_detalle(id_caso, presupuesto, etapas, resultado, salida)
    return fila


# ---------------------------------------------------------------------------
# Formatos de archivo: propio, monitor con variante, monitor completo y lote
# ---------------------------------------------------------------------------

def expandir(ruta):
    """Los casos que salen de un archivo: [(formato, variante, origen)].

    origen es la ruta (el caso se lee con leer_cualquiera) o un dict ya en
    formato propio (salido de un lote o de un monitor completo). Un monitor
    completo (sin parametros.variante) da un caso por problema, igual que la
    página web; el primero es el de aceleración (la primera entrega).
    """
    from servidor import _casos_monitor_completo   # import local: servidor importa main
    try:
        with open(ruta, encoding="utf-8") as archivo:
            contenido = json.load(archivo)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return [("propio", None, ruta)]            # correr_caso informa el error
    formato, variante = bitacora.describir_formato(contenido)
    if formato == "lote":
        elementos = contenido if isinstance(contenido, list) else contenido["casos"]
        salida = []
        for k, elemento in enumerate(elementos, start=1):
            f_k, v_k = bitacora.describir_formato(elemento)
            if f_k == "lote":
                salida.append((f"lote #{k}", None, CasoInvalido("un lote no puede traer otro lote adentro")))
            elif f_k.startswith("monitor completo"):
                salida += _expandir_monitor_completo(elemento, f"lote #{k} · ", _casos_monitor_completo)
            else:
                salida.append((f"lote #{k} · {f_k}", v_k, elemento))
        return salida
    if formato.startswith("monitor completo"):
        return _expandir_monitor_completo(contenido, "", _casos_monitor_completo)
    return [(formato, variante, ruta)]


def _expandir_monitor_completo(contenido, prefijo, casos_monitor_completo):
    from servidor import PROBLEMAS_MONITOR
    casos, _ = casos_monitor_completo(contenido)
    return [(f"{prefijo}monitor completo → {problema}", PROBLEMAS_MONITOR[problema][1], caso)
            for problema, caso in casos]


def _leer_origen(origen):
    """(tipo, datos) de una ruta o de un dict en formato propio. Lanza CasoInvalido."""
    if isinstance(origen, CasoInvalido):
        raise origen
    if isinstance(origen, Path):
        return leer_cualquiera(origen)
    from servidor import _validar                  # valida con lectura.py sobre un temporal
    return _validar(origen)


def main():
    opciones = {"--detalle", "--tabla", "--entrega"}
    argumentos = [a for a in sys.argv[1:] if a not in opciones]
    if not argumentos:
        print("Uso: python src/main.py <archivo.json | carpeta> [carpeta_de_salida] [--detalle] [--entrega]")
        return 1

    entrada = Path(argumentos[0])
    salida = Path(argumentos[1]) if len(argumentos) > 1 else Path("resultados")
    salida.mkdir(parents=True, exist_ok=True)
    entrega = "--entrega" in sys.argv[1:]

    casos = listar_casos(entrada, incluir_auditoria=True)
    if not casos:
        print(f"No se encontraron casos .json en {entrada}")
        return 1

    detalle = entrada.is_file() or any(a in ("--detalle", "--tabla") for a in sys.argv[1:])
    ahora = datetime.now().replace(microsecond=0)
    resumen, registros = [], []
    errores = 0
    for ruta in casos:
        partes = expandir(ruta)
        for formato, variante, origen in partes:
            nombre = ruta if len(partes) == 1 else Path(f"{ruta}#{formato.split(' ·')[0]}")
            try:
                tipo, datos = _leer_origen(origen)
            except CasoInvalido as error:
                print(f"{nombre.name}: INVÁLIDO, {error}")
                resumen.append({"archivo": nombre.name, "estado": f"inválido: {error}"})
                registros.append(bitacora.registrar_invalido(ruta, error, salida, ahora))
                continue
            try:
                # La misma respuesta que recibe la página (servidor.respuesta_de): va al .json del log.
                from servidor import respuesta_de       # import local: servidor importa main
                respuesta = respuesta_de(tipo, datos)
                resumen.append(correr_validado(nombre, tipo, datos, salida, detalle))
                registros.append(bitacora.registrar(ruta, formato, tipo, datos, salida, variante, respuesta=respuesta))
            except Exception as error:   # un caso que falla no detiene a los demás
                traza = traceback.format_exc()
                print(f"{nombre.name}: ERROR, {type(error).__name__}: {error}")
                resumen.append({"archivo": nombre.name, "estado": f"error: {type(error).__name__}: {error}"})
                registros.append(bitacora.registrar_error(ruta, formato, tipo, datos, error, traza, salida,
                                                          variante, ahora))
                errores += 1
    with open(salida / "resumen.json", "w", encoding="utf-8") as archivo:
        json.dump(resumen, archivo, ensure_ascii=False, indent=2)

    print()
    for r in registros:
        if r["log"]:
            print(f"Log: {r['log']}")
    ruta_resumen = None
    if len(registros) > 1 or entrega:
        ruta_resumen = bitacora.escribir_resumen(registros, salida, ahora)
        print(f"Resumen: {ruta_resumen}")
    print(f"Historial: {salida / 'historial.csv'}")
    if entrega:
        carpeta, zip_ruta = bitacora.empaquetar_entrega(registros, ruta_resumen, salida, ahora)
        print(f"Entrega: {carpeta}")
        print(f"Zip listo para enviar: {zip_ruta} ({zip_ruta.stat().st_size} bytes)")
    if errores:
        print(f"{errores} caso(s) terminaron con ERROR: el traceback está en su .log.")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
