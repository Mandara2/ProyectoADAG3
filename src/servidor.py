"""Servidor local para la página web: expone los resultados de los algoritmos.

Uso: python src/servidor.py [puerto]      (por defecto 8000)

Solo usa la biblioteca estándar (http.server). La página no calcula nada:
todo sale de las mismas funciones que usa main.py (lectura.leer_cualquiera,
aceleracion.resolver, auditoria.voraz / voraz_ponderado, combinado.comparar,
dag.dag_heuristica / dag_exacto, y los conteos y fuerzas brutas de --detalle).

Rutas:
  GET  /                 archivos estáticos de web/ (o un texto si web/ no existe)
  GET  /api/casos        historial: {"subidos": [...], "ejemplos": [...]}
  POST /api/casos        {"nombre", "contenido"} o {"nombre", "texto"}: valida y guarda
                         en casos_web/. Acepta formato propio, del monitor (con o sin
                         variante) y lotes; ver api_guardar.
  GET  /api/demo?archivo=<nombre>   texto de un archivo de casos_demo/
  GET  /api/resolver?origen=subidos|ejemplos&archivo=<nombre>
                         además deja el log del caso en resultados/logs/ y una
                         línea en resultados/historial.csv (bitacora.registrar).
                         Si el resolver lanza una excepción: 500 con {"error",
                         "traza"} y un .log con el traceback.
  GET  /api/log?nombre=<AAAAMMDD-HHMMSS_id.log>   texto del .log y de su .json
  GET  /api/historial    resultados/historial.csv como {"columnas", "filas"}
  POST /api/entrega      {"indices": [...]} filas del historial: resumen,
                         carpeta entrega_<fecha>/ y .zip (como main.py --entrega)
  GET  /api/descargar?nombre=<.log | .json | entrega_*.zip>   el archivo tal cual
  GET  /api/controles    los casos de control de la guía (src/controles.py)
  GET  /api/comparar?origen=...&archivo=...[&pestana=...]   el algoritmo del
                         proyecto contra la fuerza bruta: tiempo y memoria (src/comparar.py)

Una sola fuente de verdad: respuesta_de(tipo, datos) arma el diccionario que
recibe la página; el mismo diccionario va al .json del log (bitacora.registrar)
y main.py lo usa igual. Las funciones api_* devuelven (código_http, cuerpo) y
no dependen de la red: las pruebas las llaman directo.

Variables de entorno (las usa src/verificar.py para no ensuciar el repositorio):
  ADAG_CASOS_WEB     carpeta de los casos subidos (por defecto casos_web/)
  ADAG_RESULTADOS    carpeta de logs e historial (por defecto resultados/)
"""

import csv
import json
import mimetypes
import os
import re
import sys
import tempfile
import time
import traceback
from datetime import datetime
from fractions import Fraction
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

import bitacora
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
from lectura import CasoInvalido, convertir_monitor, es_formato_monitor, leer_cualquiera, tiene_costos
from main import REPETICIONES, medir

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_WEB = RAIZ / "web"
CARPETA_SUBIDOS = Path(os.environ.get("ADAG_CASOS_WEB") or RAIZ / "casos_web")
CARPETA_EJEMPLOS = RAIZ / "pruebas" / "casos"
CARPETA_DEMO = RAIZ / "casos_demo"
# Logs con formato de entrega de cada caso resuelto desde la página (bitacora.py).
CARPETA_RESULTADOS = Path(os.environ.get("ADAG_RESULTADOS") or RAIZ / "resultados")
# Líneas finales del traceback que se mandan a la página cuando un resolver falla.
LINEAS_TRAZA_WEB = 12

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
    # con_costos: la página separa la auditoría simple de la ponderada sin resolver el caso.
    con_costos = tipo == "auditoria" and tiene_costos(datos[2])
    return {"archivo": ruta.name, "id": a_json(id_caso), "tipo": tipo, "con_costos": con_costos,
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
    demo = sorted(r.name for r in CARPETA_DEMO.glob("*.json")) if CARPETA_DEMO.is_dir() else []
    return 200, {"subidos": _historial(CARPETA_SUBIDOS, True),
                 "ejemplos": _historial(CARPETA_EJEMPLOS, False),
                 "demo": [{"archivo": a} for a in demo]}


# ---------------------------------------------------------------------------
# Subida de casos: formatos aceptados y lotes
# ---------------------------------------------------------------------------
#
#   propio                {"id", "B", "etapas"} o con "tipo" (lectura.py)
#   monitor con variante  formato del monitor con parametros.variante
#   monitor completo      formato del monitor SIN variante: de él salen varios
#                         casos, uno por problema (ver _casos_monitor_completo)
#   lote                  [caso, caso, ...] o {"casos": [...]}; cada elemento en
#                         cualquiera de los tres formatos anteriores
#
# Toda conversión y validación la hace lectura.py (convertir_monitor y
# leer_cualquiera); aquí solo se arman copias del JSON con la variante puesta.

PESTANAS = {"acelerar": "Acelerar", "auditar": "Auditar", "ponderada": "Ponderada",
            "conjunto": "Presupuesto conjunto", "paralelo": "En paralelo"}

# problema -> (pestaña, variante del monitor que lo produce)
PROBLEMAS_MONITOR = {
    "aceleracion": ("acelerar", None),
    "auditoria": ("auditar", "auditoria_ponderada"),
    "ponderada": ("ponderada", "auditoria_ponderada"),
    "conjunto": ("conjunto", "presupuesto_conjunto"),
    "dag": ("paralelo", "paralelo_con_cruces"),
}


def pestana_de(tipo, con_costos):
    if tipo == "auditoria":
        return "ponderada" if con_costos else "auditar"
    return {"aceleracion": "acelerar", "combinado": "conjunto", "dag": "paralelo"}[tipo]


def _problema_de(pestana):
    return {"acelerar": "aceleracion", "auditar": "auditoria", "ponderada": "ponderada",
            "conjunto": "conjunto", "paralelo": "dag"}[pestana]


def error_json(error):
    """Respuesta 400 para un JSON mal escrito, con la línea y la columna."""
    return {"error": f"el JSON está mal escrito: {error.msg} (línea {error.lineno}, columna {error.colno})",
            "linea": error.lineno, "columna": error.colno, "formato": "JSON mal escrito"}


def _validar(contenido):
    """Valida con lectura.leer_cualquiera sobre un temporal. Devuelve (tipo, datos)."""
    descriptor, temporal = tempfile.mkstemp(suffix=".json")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as archivo:
            json.dump(contenido, archivo, ensure_ascii=False, indent=2)
        return leer_cualquiera(temporal)
    finally:
        os.remove(temporal)


def _es_lote(datos):
    return isinstance(datos, list) or (isinstance(datos, dict) and isinstance(datos.get("casos"), list)
                                       and not any(k in datos for k in ("etapas", "interacciones", "parametros")))


def detectar_formato(datos):
    """'lote', 'monitor completo', 'monitor con variante' o 'propio'."""
    if _es_lote(datos):
        return "lote"
    if es_formato_monitor(datos):
        parametros = datos.get("parametros")
        if isinstance(parametros, dict) and parametros.get("variante") is None:
            return "monitor completo"
        return "monitor con variante"
    return "propio"


def _costo_completa(etapa):
    """Costo de la variación de auditoría con id "completa", o None."""
    for variacion in etapa.get("variaciones_auditoria") or []:
        if isinstance(variacion, dict) and variacion.get("id") == "completa" and "costo" in variacion:
            return variacion["costo"]
    return None


def _casos_monitor_completo(datos):
    """De un archivo del monitor sin variante saca un caso propio por problema.

    Devuelve (casos, notas) con casos = [(problema, contenido_propio | CasoInvalido)].
    Cada contenido sale de lectura.convertir_monitor sobre una copia del JSON
    con parametros.variante puesta.
    """
    parametros = datos["parametros"]
    base = str(datos.get("caso", "monitor"))
    notas, casos = [], []
    etapas = datos.get("etapas") if isinstance(datos.get("etapas"), list) else []
    hay_riesgos = isinstance(datos.get("categorias_riesgo"), list)
    if any(isinstance(v, dict) and v.get("id") != "completa"
           for e in etapas if isinstance(e, dict) for v in (e.get("variaciones_auditoria") or [])):
        notas.append("Se ignoran las variaciones de auditoría «parcial»: solo cuenta la auditoría completa "
                     "(igual que en lectura.py).")

    def convertir(problema, costo_por_defecto=None):
        variante = PROBLEMAS_MONITOR[problema][1]
        copia = json.loads(json.dumps(datos))
        copia["caso"] = f"{base}_{problema}"
        copia["parametros"] = dict(parametros)
        if variante:
            copia["parametros"]["variante"] = variante
        if variante in ("auditoria_ponderada", "presupuesto_conjunto"):
            for e in copia.get("etapas", []):
                if isinstance(e, dict) and "costo_auditoria" not in e:
                    costo = _costo_completa(e)
                    if costo is None:
                        costo = costo_por_defecto
                    if costo is not None:
                        e["costo_auditoria"] = costo
        return convertir_monitor(copia)

    for problema in PROBLEMAS_MONITOR:
        if problema in ("auditoria", "ponderada", "conjunto") and not hay_riesgos:
            if problema == "auditoria":
                notas.append("No trae 'categorias_riesgo': no salen los casos de auditoría ni de presupuesto conjunto.")
            continue
        if problema == "conjunto" and "presupuesto_conjunto_aceleracion_y_auditoria" not in parametros:
            notas.append("No trae parametros.presupuesto_conjunto_aceleracion_y_auditoria: "
                         "no sale el caso de presupuesto conjunto.")
            continue
        try:
            if problema == "auditoria":
                caso = convertir(problema, costo_por_defecto=0)
                for inter in caso["interacciones"]:
                    inter.pop("costo", None)       # sin costos: solo importa qué cubre
            else:
                caso = convertir(problema)
            casos.append((problema, caso))
        except CasoInvalido as error:
            casos.append((problema, error))
    return casos, notas


def _guardar_archivo(contenido, base, problema):
    seguro = re.sub(r"[^A-Za-z0-9_-]+", "_", base).strip("_")[:50] or "caso"
    CARPETA_SUBIDOS.mkdir(parents=True, exist_ok=True)
    sello = datetime.now().strftime("%Y%m%d-%H%M%S")
    destino = CARPETA_SUBIDOS / f"{sello}_{seguro}_{problema}.json"
    extra = 2
    while destino.exists():
        destino = CARPETA_SUBIDOS / f"{sello}_{seguro}_{problema}-{extra}.json"
        extra += 1
    with open(destino, "w", encoding="utf-8") as archivo:
        json.dump(contenido, archivo, ensure_ascii=False, indent=2)
    return destino


def _procesar_elemento(contenido, base, indice, guardados, fallidos, notas):
    """Valida y guarda un caso (formato propio, monitor con variante o completo)."""
    formato = detectar_formato(contenido)
    etiqueta = f"caso {indice}" if indice is not None else None
    base_k = f"{base}_{indice}" if indice is not None else base

    def fallo(problema, error):
        origen = " · ".join(x for x in (etiqueta, problema) if x) or "caso"
        fallidos.append({"indice": indice, "problema": problema, "origen": origen,
                         "formato": formato, "error": str(error)})

    def guardar(contenido_propio, problema_pedido=None):
        try:
            tipo, datos = _validar(contenido_propio)
        except CasoInvalido as error:
            return fallo(problema_pedido, error)
        con_costos = tipo == "auditoria" and tiene_costos(datos[2])
        pestana = pestana_de(tipo, con_costos)
        problema = problema_pedido or _problema_de(pestana)
        destino = _guardar_archivo(contenido_propio, base_k, problema)
        entrada = _entrada_historial(destino, True)
        origen = " · ".join(x for x in (etiqueta, problema) if x)
        guardados.append({**entrada, "pestana": pestana, "nombre_pestana": PESTANAS[pestana],
                          "indice": indice, "problema": problema, "origen": origen, "formato": formato})

    if formato == "lote":
        return fallo(None, "un lote no puede traer otro lote adentro")
    if formato == "monitor completo":
        casos, notas_m = _casos_monitor_completo(contenido)
        for nota in notas_m:
            if nota not in notas:
                notas.append(nota)
        for problema, caso in casos:
            if isinstance(caso, CasoInvalido):
                fallo(problema, caso)
            else:
                guardar(caso, problema)
        return None
    return guardar(contenido)


def api_guardar(cuerpo):
    """POST /api/casos con {"nombre": str, "contenido": JSON} o {"nombre": str, "texto": str}.

    "texto" es el archivo tal cual: si está mal escrito se responde con la
    línea y la columna. Responde 201 si se guardó al menos un caso y 400 si no.
    """
    if not isinstance(cuerpo, dict):
        return 400, {"error": "el cuerpo debe ser un objeto JSON con 'nombre' y 'contenido'"}
    nombre = cuerpo.get("nombre")
    if not isinstance(nombre, str):
        return 400, {"error": "'nombre' debe ser un texto"}
    if "contenido" in cuerpo:
        contenido = cuerpo["contenido"]
    elif isinstance(cuerpo.get("texto"), str):
        try:
            contenido = json.loads(cuerpo["texto"])
        except json.JSONDecodeError as error:
            return 400, {**error_json(error), "nombre_original": nombre, "guardados": [], "fallidos": [], "notas": []}
    else:
        return 400, {"error": "falta 'contenido'"}

    formato = detectar_formato(contenido)
    base = Path(nombre).stem or "caso"
    guardados, fallidos, notas = [], [], []
    if formato == "lote":
        elementos = contenido if isinstance(contenido, list) else contenido["casos"]
        if not elementos:
            fallidos.append({"indice": None, "problema": None, "origen": "lote", "formato": "lote",
                             "error": "el lote está vacío"})
        for k, elemento in enumerate(elementos, start=1):
            _procesar_elemento(elemento, base, k, guardados, fallidos, notas)
    else:
        _procesar_elemento(contenido, base, None, guardados, fallidos, notas)

    respuesta = {"formato": formato, "nombre_original": nombre,
                 "guardados": guardados, "fallidos": fallidos, "notas": notas}
    if not guardados:
        respuesta["error"] = fallidos[0]["error"] if fallidos else "no salió ningún caso"
        return 400, respuesta
    if len(guardados) == 1 and formato in ("propio", "monitor con variante"):
        respuesta.update({k: v for k, v in guardados[0].items() if k not in ("formato",)})
    return 201, respuesta


def api_demo(archivo):
    """GET /api/demo?archivo=...: el texto de un archivo de casos_demo/ (para subirlo)."""
    if not nombre_valido(archivo):
        return 400, {"error": "nombre de archivo no permitido"}
    ruta = CARPETA_DEMO / archivo
    if ruta.resolve().parent != CARPETA_DEMO.resolve() or not ruta.is_file():
        return 404, {"error": f"no existe {archivo} en casos_demo"}
    return 200, {"nombre": archivo, "texto": ruta.read_text(encoding="utf-8")}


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

    formato, variante = _formato_de(ruta, origen)
    try:
        respuesta = respuesta_de(tipo, datos)
    except Exception as error:   # el algoritmo falló: la página muestra el error, no una pantalla en blanco
        traza = traceback.format_exc()
        cuerpo = {"error": f"el resolver de «{tipo}» lanzó {type(error).__name__}: {error}",
                  "traza": _ultimas_lineas(traza), "tipo": tipo, "archivo": archivo}
        try:
            r = bitacora.registrar_error(ruta.resolve(), formato, tipo, datos, error, traza, CARPETA_RESULTADOS,
                                         variante)
            cuerpo.update(log=str(r["log"]), log_nombre=r["log"].name)
        except Exception as error_log:
            cuerpo["log_error"] = f"{type(error_log).__name__}: {error_log}"
        return 500, a_json(cuerpo)
    respuesta.update(_registrar_log(ruta, formato, variante, tipo, datos, respuesta))
    return 200, a_json(respuesta)


def respuesta_de(tipo, datos):
    """El diccionario de resultado de un caso ya validado: lo que recibe la página.

    Es la única fuente de verdad: api_resolver lo manda a la página, y
    bitacora.registrar (desde aquí y desde main.py) lo guarda completo en el
    .json del log y muestra en el .log los campos que no conoce.
    """
    inicio = time.perf_counter()
    respuesta = RESOLVEDORES[tipo](datos)
    return {"tipo": tipo, "entrada": _entrada(tipo, datos), **respuesta,
            "tiempo_total_ms": (time.perf_counter() - inicio) * 1000}


def _ultimas_lineas(traza):
    return str(traza).rstrip().splitlines()[-LINEAS_TRAZA_WEB:]


def _formato_de(ruta, origen):
    try:
        formato, variante = bitacora.describir_formato(json.loads(ruta.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        formato, variante = "propio", None
    return f"web · {origen} · {formato}", variante


def _registrar_log(ruta, formato, variante, tipo, datos, respuesta):
    """Deja el log con formato de entrega (bitacora.py) en CARPETA_RESULTADOS/logs/.

    Devuelve las claves que se agregan a la respuesta: log, log_nombre,
    log_correcto y medicion (tiempo mediano, memoria pico, contado = fórmula,
    tal como quedaron en el .json del log). Si algo falla al escribirlo, el
    caso igual se responde: el error va en "log_error".
    """
    try:
        r = bitacora.registrar(ruta.resolve(), formato, tipo, datos, CARPETA_RESULTADOS, variante,
                               respuesta=a_json(respuesta))
        eficiencia = r["registro"].get("eficiencia", {})
        return {"log": str(r["log"]), "log_nombre": r["log"].name, "log_correcto": r["correcto"],
                "medicion": {"tiempo_ms_mediana": eficiencia.get("tiempo_ms_mediana"),
                             "repeticiones": eficiencia.get("repeticiones"),
                             "memoria_pico_kb": eficiencia.get("memoria_pico_kb"),
                             "que_se_mide": eficiencia.get("que_se_mide"),
                             "coincide_formula": eficiencia.get("coincide_formula"),
                             "veredicto": r["registro"].get("veredicto"),
                             "otros_datos": list(r["registro"].get("otros_datos", {}))}}
    except Exception as error:   # el log no debe impedir que la página muestre el caso
        return {"log_error": f"{type(error).__name__}: {error}"}


# ---------------------------------------------------------------------------
# Logs, historial y entrega (los mismos archivos que deja main.py)
# ---------------------------------------------------------------------------

PATRON_LOG = re.compile(r"^[\w.-]+\.(log|json)$")
PATRON_ZIP = re.compile(r"^entrega_[\w-]+\.zip$")


def _carpeta_logs():
    return CARPETA_RESULTADOS / "logs"


def _archivo_de_logs(nombre):
    """La ruta de un .log/.json de resultados/logs/, o None si el nombre no es válido o no existe."""
    if not isinstance(nombre, str) or not PATRON_LOG.match(nombre) or ".." in nombre:
        return None
    ruta = _carpeta_logs() / nombre
    if ruta.resolve().parent != _carpeta_logs().resolve() or not ruta.is_file():
        return None
    return ruta


def api_log(nombre):
    """GET /api/log?nombre=...: el texto del .log y el de su .json (si existe)."""
    ruta = _archivo_de_logs(nombre)
    if ruta is None or ruta.suffix != ".log":
        return 404, {"error": f"no existe el log {nombre} en resultados/logs"}
    json_ruta = ruta.with_suffix(".json")
    return 200, {"nombre": ruta.name, "texto": ruta.read_text(encoding="utf-8"),
                 "json_nombre": json_ruta.name if json_ruta.is_file() else None,
                 "json_texto": json_ruta.read_text(encoding="utf-8") if json_ruta.is_file() else None}


def _leer_historial():
    ruta = CARPETA_RESULTADOS / "historial.csv"
    if not ruta.is_file():
        return list(bitacora.COLUMNAS_HISTORIAL), []
    with open(ruta, encoding="utf-8", newline="") as archivo:
        lector = csv.DictReader(archivo)
        return list(lector.fieldnames or bitacora.COLUMNAS_HISTORIAL), list(lector)


def ubicar_log(fila, usados=None):
    """El .log que escribió esa fila del historial: <fecha>_<id>.log (o -2, -3, …)."""
    try:
        sello = datetime.fromisoformat(fila["fecha"]).strftime("%Y%m%d-%H%M%S")
    except (KeyError, TypeError, ValueError):
        return None
    base = f"{sello}_{bitacora._seguro(fila.get('id') or 'caso')}"
    candidatos = [_carpeta_logs() / f"{base}.log"] + sorted(_carpeta_logs().glob(f"{base}-*.log"))
    for ruta in candidatos:
        if ruta.is_file() and (usados is None or ruta not in usados):
            return ruta
    return None


def api_historial():
    """GET /api/historial: las filas de historial.csv (la más nueva primero) con su log."""
    columnas, filas = _leer_historial()
    usados, salida = set(), []
    for indice, fila in enumerate(filas):
        log = ubicar_log(fila, usados) if fila.get("tipo") != "inválido" else None
        if log:
            usados.add(log)
        salida.append({**fila, "indice": indice, "log_nombre": log.name if log else None})
    salida.reverse()
    return 200, {"columnas": columnas, "filas": salida}


def api_entrega(cuerpo):
    """POST /api/entrega con {"indices": [...]}: arma la entrega de esas filas del historial.

    Igual que main.py --entrega: un <fecha>_resumen.log, la carpeta
    entrega_<fecha>/ con los .log, .json, el resumen e historial.csv, y su .zip.
    """
    indices = cuerpo.get("indices") if isinstance(cuerpo, dict) else None
    if not isinstance(indices, list) or not indices or not all(isinstance(i, int) for i in indices):
        return 400, {"error": "'indices' debe ser una lista no vacía de números de fila del historial"}
    _, filas = _leer_historial()
    usados, ubicados = set(), {}
    for indice, fila in enumerate(filas):          # mismo orden que api_historial: mismos logs
        log = ubicar_log(fila, usados) if fila.get("tipo") != "inválido" else None
        if log:
            usados.add(log)
        ubicados[indice] = log
    registros, faltan = [], []
    for i in indices:
        if not 0 <= i < len(filas):
            faltan.append({"indice": i, "motivo": "no existe esa fila"})
            continue
        log = ubicados[i]
        if log is None:
            faltan.append({"indice": i, "id": filas[i].get("id"), "motivo": "no se encontró su .log"})
            continue
        json_ruta = log.with_suffix(".json")
        veredicto = None
        if json_ruta.is_file():
            try:
                veredicto = json.loads(json_ruta.read_text(encoding="utf-8")).get("veredicto")
            except ValueError:
                pass
        registros.append({"log": log, "json": json_ruta if json_ruta.is_file() else None, "fila": filas[i],
                          "correcto": veredicto == "CORRECTO"})
    if not registros:
        return 400, {"error": "ninguna de las filas elegidas tiene un .log", "faltan": faltan}
    ahora = datetime.now().replace(microsecond=0)
    resumen = bitacora.escribir_resumen(registros, CARPETA_RESULTADOS, ahora)
    carpeta, zip_ruta = bitacora.empaquetar_entrega(registros, resumen, CARPETA_RESULTADOS, ahora)
    return 200, {"carpeta": carpeta.name, "zip": zip_ruta.name, "tamano": zip_ruta.stat().st_size,
                 "archivos": sorted(p.name for p in carpeta.iterdir()), "casos": len(registros), "faltan": faltan}


def archivo_para_descargar(nombre):
    """La ruta de un .log/.json de resultados/logs/ o de un entrega_*.zip de resultados/, o None."""
    if isinstance(nombre, str) and PATRON_ZIP.match(nombre):
        ruta = CARPETA_RESULTADOS / nombre
        if ruta.resolve().parent == CARPETA_RESULTADOS.resolve() and ruta.is_file():
            return ruta
        return None
    return _archivo_de_logs(nombre)


def api_comparar(origen, archivo, pestana=None):
    """GET /api/comparar?origen=...&archivo=...[&pestana=auditar|ponderada]: el algoritmo
    del proyecto contra la fuerza bruta (y la voraz) del mismo caso, con tiempo y
    memoria medidos como en la bitácora (src/comparar.py)."""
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
    from comparar import comparar_caso
    try:
        salida = comparar_caso(tipo, datos, pestana or None)
    except Exception as error:   # igual que /api/resolver: la página muestra el error y la traza
        return 500, {"error": f"la comparación de «{tipo}» lanzó {type(error).__name__}: {error}",
                     "traza": _ultimas_lineas(traceback.format_exc())}
    return 200, a_json({"archivo": archivo, **salida})


def api_controles():
    """GET /api/controles: los casos de control de la guía, tal como están en src/controles.py."""
    from controles import CONTROLES
    return 200, {"controles": [{"clave": clave, **{k: v for k, v in c.items()}} for clave, c in CONTROLES.items()]}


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
            codigo, cuerpo = 500, {"error": f"error interno: {type(error).__name__}: {error}",
                                   "traza": _ultimas_lineas(traceback.format_exc())}
        self._enviar(codigo, cuerpo)

    def _descargar(self, nombre):
        ruta = archivo_para_descargar(nombre)
        if ruta is None:
            return self._enviar(404, {"error": f"no se puede descargar {nombre}"})
        tipo = {".log": "text/plain; charset=utf-8", ".json": "application/json; charset=utf-8",
                ".zip": "application/zip"}[ruta.suffix]
        cuerpo = ruta.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Content-Disposition", f'attachment; filename="{ruta.name}"')
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        url = urlparse(self.path)
        if url.path == "/api/casos":
            return self._api(api_listar)
        if url.path == "/api/resolver":
            q = parse_qs(url.query)
            return self._api(api_resolver, q.get("origen", [""])[0], q.get("archivo", [""])[0])
        if url.path == "/api/demo":
            return self._api(api_demo, parse_qs(url.query).get("archivo", [""])[0])
        if url.path == "/api/log":
            return self._api(api_log, parse_qs(url.query).get("nombre", [""])[0])
        if url.path == "/api/historial":
            return self._api(api_historial)
        if url.path == "/api/comparar":
            q = parse_qs(url.query)
            return self._api(api_comparar, q.get("origen", [""])[0], q.get("archivo", [""])[0],
                             q.get("pestana", [""])[0])
        if url.path == "/api/controles":
            return self._api(api_controles)
        if url.path == "/api/descargar":
            return self._descargar(parse_qs(url.query).get("nombre", [""])[0])
        if url.path.startswith("/api/"):
            return self._enviar(404, {"error": "ruta desconocida"})
        self._estatico(unquote(url.path))

    def do_POST(self):
        ruta = urlparse(self.path).path
        if ruta not in ("/api/casos", "/api/entrega"):
            return self._enviar(404, {"error": "ruta desconocida"})
        largo = int(self.headers.get("Content-Length") or 0)
        if largo > MAX_CUERPO:
            return self._enviar(413, {"error": "el caso es demasiado grande"})
        try:
            cuerpo = json.loads(self.rfile.read(largo).decode("utf-8"))
        except json.JSONDecodeError as error:
            return self._enviar(400, error_json(error))
        except UnicodeDecodeError as error:
            return self._enviar(400, {"error": f"el cuerpo no es texto UTF-8 ({error})"})
        self._api(api_guardar if ruta == "/api/casos" else api_entrega, cuerpo)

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
