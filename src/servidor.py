"""Servidor local para la página web: expone los resultados de los algoritmos.

Uso: python src/servidor.py [puerto]      (por defecto 8000)

Solo usa la biblioteca estándar (http.server). La página no calcula nada:
todo sale de las mismas funciones que usa main.py (lectura.leer_cualquiera,
aceleracion.resolver, auditoria.voraz / voraz_ponderado, combinado.comparar,
dag.dag_heuristica / dag_exacto, y los conteos y fuerzas brutas de --detalle).

Rutas:
  GET  /                 archivos estáticos de web/ (o un texto si web/ no existe)
  GET  /api/casos        historial: {"subidos": [...], "ejemplos": [...]}
  POST /api/casos        {"nombre", "contenido"}: valida y guarda en casos_web/
  GET  /api/resolver?origen=subidos|ejemplos&archivo=<nombre>

Las funciones api_listar, api_guardar y api_resolver devuelven
(código_http, cuerpo) y no dependen de la red: las pruebas las llaman directo.
"""

import json
import mimetypes
import os
import re
import sys
import tempfile
import time
from datetime import datetime
from fractions import Fraction
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import detalle_auditoria as da
import detalle_combinado as dc
import detalle_dag as dd
from aceleracion import LINEAS_ALGORITMO_4, contar_por_linea, formula_operaciones, llenar_tabla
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
    voraz,
    voraz_ponderado,
)
from combinado import MAX_FUERZA_BRUTA_CONJUNTA, comparar, fuerza_bruta_conjunta
from comprobar import comprobar, veredicto
from dag import (
    LINEAS_ORDEN,
    LINEAS_RUTA,
    MAX_ETAPAS_EXACTO,
    _duraciones,
    dag_exacto,
    dag_heuristica,
    orden_topologico,
    ruta_exhaustiva,
    ruta_mas_larga,
    sucesores,
)
import dag as modulo_dag
from lectura import CasoInvalido, leer_cualquiera
from main import REPETICIONES, medir

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_WEB = RAIZ / "web"
CARPETA_SUBIDOS = RAIZ / "casos_web"
CARPETA_EJEMPLOS = RAIZ / "pruebas" / "casos"

# La tabla DP completa solo se envía si tiene a lo sumo estas casillas.
MAX_CASILLAS_TABLA_WEB = 2500
# Tamaño máximo del cuerpo de un POST (1 MiB).
MAX_CUERPO = 1 << 20


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def a_json(valor):
    """Convierte el resultado a algo que json.dumps acepte.

    Fraction -> {"fraccion": "a/b", "valor": float}; tuplas y conjuntos ->
    listas; claves de diccionario -> texto.
    """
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


def _capturar():
    """Devuelve (lineas, escribir) para reutilizar las funciones escribir_* del detalle."""
    lineas = []
    return lineas, lineas.append


def _carpeta(origen):
    if origen == "subidos":
        return CARPETA_SUBIDOS
    if origen == "ejemplos":
        return CARPETA_EJEMPLOS
    return None


def nombre_valido(nombre):
    """True si es solo un nombre de archivo .json, sin rutas ni '..'."""
    return (isinstance(nombre, str) and nombre != "" and nombre.endswith(".json")
            and "/" not in nombre and "\\" not in nombre and ".." not in nombre
            and ":" not in nombre and Path(nombre).name == nombre)


def _id_de(tipo, datos):
    return datos["id"] if tipo in ("combinado", "dag") else datos[0]


def _entrada(tipo, datos):
    """Los datos ya validados por lectura, como objeto."""
    if tipo == "aceleracion":
        id_caso, presupuesto, etapas = datos
        return {"id": id_caso, "B": presupuesto, "etapas": etapas}
    if tipo == "auditoria":
        id_caso, categorias, interacciones = datos
        return {"id": id_caso, "categorias": categorias, "interacciones": interacciones}
    return datos


def _fecha_de(ruta, subido):
    """Fecha del caso: la del nombre (AAAAMMDD-HHMMSS_...) si es subido; si no, la del archivo."""
    if subido:
        m = re.match(r"(\d{8}-\d{6})", ruta.name)
        if m:
            return datetime.strptime(m.group(1), "%Y%m%d-%H%M%S")
    return datetime.fromtimestamp(ruta.stat().st_mtime).replace(microsecond=0)


def _entrada_historial(ruta, subido):
    try:
        tipo, datos = leer_cualquiera(ruta)
        id_caso = _id_de(tipo, datos)
    except (CasoInvalido, OSError, UnicodeDecodeError):
        return None
    return {"archivo": ruta.name, "id": a_json(id_caso), "tipo": tipo,
            "fecha": _fecha_de(ruta, subido).isoformat()}


def _historial(carpeta, subido):
    if not carpeta.is_dir():
        return []
    entradas = [e for e in (_entrada_historial(r, subido) for r in carpeta.glob("*.json")) if e]
    entradas.sort(key=lambda e: (e["fecha"], e["archivo"]), reverse=True)
    return entradas


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

def api_listar():
    """GET /api/casos."""
    return 200, {"subidos": _historial(CARPETA_SUBIDOS, True),
                 "ejemplos": _historial(CARPETA_EJEMPLOS, False)}


def api_guardar(cuerpo):
    """POST /api/casos con {"nombre": str, "contenido": objeto JSON del caso}."""
    if not isinstance(cuerpo, dict):
        return 400, {"error": "el cuerpo debe ser un objeto JSON con 'nombre' y 'contenido'"}
    nombre, contenido = cuerpo.get("nombre"), cuerpo.get("contenido")
    if not isinstance(nombre, str):
        return 400, {"error": "'nombre' debe ser un texto"}
    if "contenido" not in cuerpo:
        return 400, {"error": "falta 'contenido'"}

    # Se valida con lectura sobre un temporal: así se usa exactamente leer_cualquiera.
    descriptor, temporal = tempfile.mkstemp(suffix=".json")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as archivo:
            json.dump(contenido, archivo, ensure_ascii=False, indent=2)
        tipo, datos = leer_cualquiera(temporal)
    except CasoInvalido as error:
        return 400, {"error": str(error)}
    finally:
        os.remove(temporal)

    id_caso = _id_de(tipo, datos)
    seguro = re.sub(r"[^A-Za-z0-9_-]+", "_", str(id_caso)).strip("_")[:60] or "caso"
    CARPETA_SUBIDOS.mkdir(parents=True, exist_ok=True)
    sello = datetime.now().strftime("%Y%m%d-%H%M%S")
    destino = CARPETA_SUBIDOS / f"{sello}_{seguro}.json"
    extra = 2
    while destino.exists():
        destino = CARPETA_SUBIDOS / f"{sello}_{seguro}-{extra}.json"
        extra += 1
    with open(destino, "w", encoding="utf-8") as archivo:
        json.dump(contenido, archivo, ensure_ascii=False, indent=2)
    entrada = _entrada_historial(destino, True)
    entrada["nombre_original"] = nombre
    return 201, entrada


def api_resolver(origen, archivo):
    """GET /api/resolver?origen=...&archivo=..."""
    carpeta = _carpeta(origen)
    if carpeta is None:
        return 400, {"error": "'origen' debe ser 'subidos' o 'ejemplos'"}
    if not nombre_valido(archivo):
        return 400, {"error": "nombre de archivo no permitido"}
    ruta = carpeta / archivo
    if ruta.resolve().parent != carpeta.resolve() or not ruta.is_file():
        return 404, {"error": f"no existe {archivo} en {origen}"}
    try:
        tipo, datos = leer_cualquiera(ruta)
    except CasoInvalido as error:
        return 400, {"error": str(error)}

    inicio = time.perf_counter()
    respuesta = RESOLVEDORES[tipo](datos)
    respuesta = {"tipo": tipo, "entrada": _entrada(tipo, datos), **respuesta,
                 "tiempo_total_ms": (time.perf_counter() - inicio) * 1000}
    return 200, a_json(respuesta)


# ---------------------------------------------------------------------------
# Un resolvedor por tipo de caso. Cada uno devuelve resultado, conteo,
# verificacion, veredicto y tiempo_ms (tiempo del algoritmo, como en main.py).
# ---------------------------------------------------------------------------

def _lineas_conteo(tabla, veces, esperado):
    return [{"linea": linea, "instruccion": instruccion, "formula": texto,
             "esperado": esperado(funcion), "contado": veces[linea]}
            for linea, instruccion, texto, funcion in tabla]


def _resolver_aceleracion(datos):
    id_caso, presupuesto, etapas = datos
    resultado, tiempo_ms = medir(etapas, presupuesto)          # misma medición que main.py
    n = len(etapas)

    # Tabla DP: completa si cabe, si no solo la última fila.
    dp = llenar_tabla(etapas, presupuesto)
    traza = resultado["traza"]
    traza.pop("tabla", None)
    if (n + 1) * (presupuesto + 1) <= MAX_CASILLAS_TABLA_WEB:
        traza.update(tabla_completa=True, tabla=dp)
    else:
        traza.update(tabla_completa=False, ultima_fila=dp[n])

    veces = contar_por_linea(etapas, presupuesto)
    s, k = veces[8], veces[15]
    lineas = _lineas_conteo(LINEAS_ALGORITMO_4, veces, lambda f: f(n, presupuesto, s, k))
    contado, formula = sum(veces.values()), formula_operaciones(n, presupuesto, s, k)
    conteo = {"contado": contado, "formula": formula,
              "coincide": contado == formula and all(l["esperado"] == l["contado"] for l in lineas),
              "expresion": "3nB + 9n + 2B + 9 + s + k", "cantidades": {"n": n, "B": presupuesto, "s": s, "k": k},
              "lineas": lineas}

    registro, escribir = _capturar()
    fuerza = comprobar(etapas, presupuesto, escribir)
    lineas_veredicto, escribir_v = _capturar()
    ok = veredicto(resultado, fuerza, escribir_v)
    verificacion = None
    if fuerza is not None:
        mejor, optimos = fuerza
        verificacion = {"reduccion_optima": mejor, "optimos": optimos, "coincide": ok,
                        "combinaciones": 2 ** n, "registro": registro}
    return {"resultado": resultado, "conteo": conteo, "verificacion": verificacion,
            "veredicto": {"ok": ok, "lineas": lineas_veredicto}, "tiempo_ms": tiempo_ms}


def _conteo_voraz(conteo, n, r):
    lineas = _lineas_conteo(LINEAS_VORAZ, conteo["veces"], lambda f: f(n, r, conteo["cantidades"]))
    return {"contado": conteo["total"], "formula": conteo["formula"], "coincide": conteo["coincide"],
            "expresion": "3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S",
            "cantidades": conteo["cantidades"], "N_formula": conteo["N_formula"], "lineas": lineas}


def _resolver_auditoria(datos):
    _, categorias, interacciones = datos
    n, r = len(interacciones), len(categorias)
    faltantes = factibilidad(categorias, interacciones)
    lineas_v, escribir_v = _capturar()
    if faltantes:
        ok = da.escribir_veredicto(categorias, interacciones, faltantes, None, None, None, escribir_v)
        return {"resultado": {"factible": False, "faltantes": faltantes}, "conteo": None,
                "verificacion": None, "veredicto": {"ok": ok, "lineas": lineas_v}, "tiempo_ms": 0.0}

    inicio = time.perf_counter()
    for _ in range(REPETICIONES):
        res = voraz(categorias, interacciones)
    tiempo_ms = (time.perf_counter() - inicio) / REPETICIONES * 1000
    resultado = {"factible": True, "faltantes": [], **res, "tamano": len(res["elegidas"]),
                 "cubre_todo": es_cobertura(categorias, interacciones, res["elegidas"])}
    conteo_crudo = contar_voraz_por_linea(categorias, interacciones)
    conteo = _conteo_voraz(conteo_crudo, n, r)

    comparacion = verificacion = None
    if n <= MAX_INTERACCIONES_FUERZA_BRUTA:
        fb = fuerza_bruta(categorias, interacciones)
        c = cota(interacciones, len(res["elegidas"]), fb["optimo"])
        comparacion = {"fuerza": fb, "cota": c}
        verificacion = {**fb, "cota": c}
    ok = da.escribir_veredicto(categorias, interacciones, [], res, conteo_crudo, comparacion, escribir_v)

    if any("costo" in i for i in interacciones):
        inicio = time.perf_counter()
        for _ in range(REPETICIONES):
            res_p = voraz_ponderado(categorias, interacciones)
        resultado["ponderado"] = {**res_p, "tiempo_ms": (time.perf_counter() - inicio) / REPETICIONES * 1000,
                                  "cubre_todo": es_cobertura(categorias, interacciones, res_p["elegidas"])}
        conteo_p_crudo = contar_ponderado_por_linea(categorias, interacciones)
        conteo["ponderado"] = _conteo_voraz(conteo_p_crudo, n, r)
        comparacion_p = None
        if n <= MAX_INTERACCIONES_FUERZA_BRUTA:
            fb_p = fuerza_bruta_ponderada(categorias, interacciones)
            c_p = cota_ponderada(interacciones, res_p["costo_total"], fb_p["costo_optimo"])
            comparacion_p = {"fuerza": fb_p, "cota": c_p}
            verificacion["ponderado"] = {**fb_p, "cota": c_p}
        ok_p = da.escribir_veredicto_ponderado(categorias, interacciones, res_p, conteo_p_crudo,
                                               comparacion_p, escribir_v)
        if ok is False or ok_p is False:
            ok = False
        elif ok is None or ok_p is None:
            ok = None
    return {"resultado": resultado, "conteo": conteo, "verificacion": verificacion,
            "veredicto": {"ok": ok, "lineas": lineas_v}, "tiempo_ms": tiempo_ms}


def _resolver_combinado(caso):
    inicio = time.perf_counter()
    for _ in range(REPETICIONES):
        comparacion = comparar(caso)
    tiempo_ms = (time.perf_counter() - inicio) / REPETICIONES * 1000
    resultado = dict(comparacion)
    if comparacion["voraz"].get("a") is not None:
        resultado["traza_voraz"] = voraz_ponderado(caso["categorias"], caso["interacciones"])["pasos"]

    # Conteo: la tabla se llena una sola vez con presupuesto B (Algoritmo 4)
    # y, si la auditoría es factible, el voraz ponderado.
    etapas, B = caso["etapas"], caso["B"]
    n = len(etapas)
    veces = contar_por_linea(etapas, B)
    s, k = veces[8], veces[15]
    lineas = _lineas_conteo(LINEAS_ALGORITMO_4, veces, lambda f: f(n, B, s, k))
    contado, formula = sum(veces.values()), formula_operaciones(n, B, s, k)
    conteo = {"contado": contado, "formula": formula,
              "coincide": contado == formula and all(l["esperado"] == l["contado"] for l in lineas),
              "expresion": "3nB + 9n + 2B + 9 + s + k (tabla llenada con presupuesto B)",
              "cantidades": {"n": n, "B": B, "s": s, "k": k}, "lineas": lineas}
    if not factibilidad(caso["categorias"], caso["interacciones"]):
        conteo_v = contar_ponderado_por_linea(caso["categorias"], caso["interacciones"])
        conteo["voraz_ponderado"] = _conteo_voraz(conteo_v, len(caso["interacciones"]), len(caso["categorias"]))
        conteo["coincide"] = conteo["coincide"] and conteo_v["coincide"]

    m = len(caso["interacciones"])
    verificacion = None
    if n + m <= MAX_FUERZA_BRUTA_CONJUNTA and m <= MAX_INTERACCIONES_FUERZA_BRUTA:
        verificacion = {"fuerza_bruta_conjunta": fuerza_bruta_conjunta(caso)}
    lineas_v, escribir_v = _capturar()
    ok = dc.escribir_veredicto(caso, comparacion, escribir_v)
    if verificacion is not None:
        verificacion["coincide"] = ok
    return {"resultado": resultado, "conteo": conteo, "verificacion": verificacion,
            "veredicto": {"ok": ok, "lineas": lineas_v}, "tiempo_ms": tiempo_ms}


def _cronograma(caso, orden, suc, indices_1):
    """Duración, inicio y fin de cada etapa acelerando las etapas dadas (desde 1)."""
    etapas = caso["etapas"]
    tt = _duraciones(etapas, {i - 1 for i in indices_1})
    _, _, _, fin = ruta_mas_larga(orden, suc, tt)
    return [{"id": e["id"], "acelerada": (i + 1) in indices_1, "duracion": tt[i],
             "inicio": fin[i] - tt[i], "fin": fin[i]} for i, e in enumerate(etapas)]


def _resolver_dag(caso):
    n = len(caso["etapas"])
    inicio = time.perf_counter()
    for _ in range(REPETICIONES):
        heuristica = dag_heuristica(caso)
    tiempo_ms = (time.perf_counter() - inicio) / REPETICIONES * 1000
    exacto = tiempo_e = None
    if n <= MAX_ETAPAS_EXACTO:
        inicio = time.perf_counter()
        exacto = dag_exacto(caso)
        tiempo_e = (time.perf_counter() - inicio) * 1000

    suc = sucesores(caso)
    orden = orden_topologico(n, suc)
    etapas_por_indice = caso["etapas"]
    resultado = {
        "orden_topologico": [etapas_por_indice[v]["id"] for v in orden],
        "aristas": caso["aristas"],
        "heuristica": heuristica,
        "exacto": exacto,
        "tiempo_exacto_ms": tiempo_e,
        "etapas": {
            "original": _cronograma(caso, orden, suc, []),
            "heuristica": _cronograma(caso, orden, suc, heuristica["indices"]),
            "exacto": _cronograma(caso, orden, suc, exacto["indices"]) if exacto else None,
        },
    }

    k = modulo_dag.contar_por_linea(caso)
    m = k["m"]
    conteo = {"contado": k["total"], "formula": k["formula_orden"] + k["formula_ruta"], "coincide": k["coincide"],
              "expresion": "(8n + 5m + 7) + (5n + 2m + 3 + w + y)",
              "cantidades": {"n": n, "m": m, "z": k["z"], "w": k["w"], "y": k["y"]},
              "cota_inferior": k["cota_inferior"], "cota_superior": k["cota_superior"],
              "orden": {"contado": k["total_orden"], "formula": k["formula_orden"],
                        "lineas": _lineas_conteo(LINEAS_ORDEN, k["veces_orden"], lambda f: f(n, m, {"z": k["z"]}))},
              "ruta": {"contado": k["total_ruta"], "formula": k["formula_ruta"],
                       "lineas": _lineas_conteo(LINEAS_RUTA, k["veces_ruta"],
                                                lambda f: f(n, m, {"w": k["w"], "y": k["y"]}))}}

    verificacion = None
    if exacto is not None:
        verificacion = {"duracion_exacta": exacto["duracion"], "duracion_heuristica": heuristica["duracion"],
                        "heuristica_optima": exacto["duracion"] == heuristica["duracion"],
                        "subconjuntos_revisados": exacto["revisados"], "caben": exacto["caben"]}
        if n <= dd.MAX_ETAPAS_EXHAUSTIVA:
            exhaustiva = ruta_exhaustiva(caso)
            verificacion["ruta_exhaustiva"] = exhaustiva
            verificacion["ruta_exhaustiva_coincide"] = exhaustiva == heuristica["duracion_original"]
    lineas_v, escribir_v = _capturar()
    ok = dd.escribir_veredicto(caso, heuristica, exacto, k["coincide"], escribir_v)
    return {"resultado": resultado, "conteo": conteo, "verificacion": verificacion,
            "veredicto": {"ok": ok, "lineas": lineas_v}, "tiempo_ms": tiempo_ms}


RESOLVEDORES = {
    "aceleracion": _resolver_aceleracion,
    "auditoria": _resolver_auditoria,
    "combinado": _resolver_combinado,
    "dag": _resolver_dag,
}


# ---------------------------------------------------------------------------
# HTTP
# ---------------------------------------------------------------------------

class Manejador(BaseHTTPRequestHandler):
    server_version = "ServidorADAG/1.0"

    def _enviar(self, codigo, cuerpo, tipo="application/json; charset=utf-8"):
        if isinstance(cuerpo, (dict, list)):
            cuerpo = json.dumps(cuerpo, ensure_ascii=False).encode("utf-8")
        elif isinstance(cuerpo, str):
            cuerpo = cuerpo.encode("utf-8")
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def _api(self, funcion, *argumentos):
        try:
            codigo, cuerpo = funcion(*argumentos)
        except Exception as error:   # un fallo inesperado no debe tumbar el servidor
            codigo, cuerpo = 500, {"error": f"error interno: {type(error).__name__}: {error}"}
        self._enviar(codigo, cuerpo)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/api/casos":
            return self._api(api_listar)
        if url.path == "/api/resolver":
            q = parse_qs(url.query)
            return self._api(api_resolver, q.get("origen", [""])[0], q.get("archivo", [""])[0])
        if url.path.startswith("/api/"):
            return self._enviar(404, {"error": "ruta desconocida"})
        self._estatico(unquote(url.path))

    def do_POST(self):
        if urlparse(self.path).path != "/api/casos":
            return self._enviar(404, {"error": "ruta desconocida"})
        largo = int(self.headers.get("Content-Length") or 0)
        if largo > MAX_CUERPO:
            return self._enviar(413, {"error": "el caso es demasiado grande"})
        try:
            cuerpo = json.loads(self.rfile.read(largo).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            return self._enviar(400, {"error": f"el cuerpo no es JSON válido ({error})"})
        self._api(api_guardar, cuerpo)

    def _estatico(self, ruta_url):
        if not CARPETA_WEB.is_dir():
            if ruta_url in ("/", "/index.html"):
                return self._enviar(200, "Servidor ADAG en marcha. La carpeta web/ todavía no existe; "
                                         "la API está en /api/casos y /api/resolver.\n",
                                    "text/plain; charset=utf-8")
            return self._enviar(404, "No encontrado\n", "text/plain; charset=utf-8")
        relativa = ruta_url.lstrip("/") or "index.html"
        ruta = (CARPETA_WEB / relativa).resolve()
        base = CARPETA_WEB.resolve()
        if ruta.is_dir():
            ruta = ruta / "index.html"
        if base not in ruta.parents or not ruta.is_file():
            return self._enviar(404, "No encontrado\n", "text/plain; charset=utf-8")
        tipo = mimetypes.guess_type(ruta.name)[0] or "application/octet-stream"
        if tipo.startswith("text/") or tipo in ("application/javascript", "application/json"):
            tipo += "; charset=utf-8"
        self._enviar(200, ruta.read_bytes(), tipo)

    def log_message(self, formato, *argumentos):
        sys.stderr.write(f"[{self.log_date_time_string()}] {formato % argumentos}\n")


def main():
    puerto = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    servidor = ThreadingHTTPServer(("127.0.0.1", puerto), Manejador)
    print(f"Servidor en http://127.0.0.1:{puerto}/  (Ctrl+C para detener)")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        servidor.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
