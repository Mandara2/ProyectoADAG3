"""Lectura y validación de casos.

Es el único archivo que conoce el formato de entrada. Si la profesora entrega
los casos en otro formato, solo se cambia este archivo.

Hay dos tipos de caso:
  aceleración  {"id", "B", "etapas": [{"t", "c", "d"}, ...]}   (sin "tipo")
  auditoría    {"id", "tipo": "auditoria", "categorias": [...],
                "interacciones": [{"id", "cubre": [...]}, ...]}
               cada interacción puede traer "costo" (entero >= 0); si una lo
               trae, todas deben traerlo (variante ponderada).
  combinado    {"id", "tipo": "combinado", "B", "etapas": [...],
                "categorias": [...], "interacciones": [{"id", "cubre", "costo"}]}
               presupuesto único B para auditar y acelerar (variante
               «presupuesto conjunto»); todas las interacciones traen "costo".
  dag          {"id", "tipo": "dag", "B", "etapas": [{"id", "t", "c", "d"}],
                "aristas": [["A", "C"], ...]}  etapas en paralelo; las
               aristas son precedencias y el grafo no puede tener ciclos.
"""

import json
from pathlib import Path


class CasoInvalido(Exception):
    """El caso no cumple las condiciones del enunciado."""


def _entero_no_negativo(valor, nombre):
    # bool es subclase de int en Python, por eso se excluye aparte.
    if not isinstance(valor, int) or isinstance(valor, bool) or valor < 0:
        raise CasoInvalido(f"{nombre} debe ser un entero >= 0 y es {valor!r}")
    return valor


def validar_caso(datos):
    """Revisa un caso ya cargado y devuelve (id, B, etapas)."""
    if not isinstance(datos, dict):
        raise CasoInvalido("el caso debe ser un objeto JSON")
    for campo in ("id", "B", "etapas"):
        if campo not in datos:
            raise CasoInvalido(f"falta el campo '{campo}'")
    if not isinstance(datos["etapas"], list):
        raise CasoInvalido("'etapas' debe ser una lista")

    presupuesto = _entero_no_negativo(datos["B"], "B")

    etapas = []
    for i, etapa in enumerate(datos["etapas"], start=1):
        if not isinstance(etapa, dict):
            raise CasoInvalido(f"la etapa {i} debe ser un objeto con t, c y d")
        for campo in ("t", "c", "d"):
            if campo not in etapa:
                raise CasoInvalido(f"a la etapa {i} le falta '{campo}'")
        t = _entero_no_negativo(etapa["t"], f"t de la etapa {i}")
        c = _entero_no_negativo(etapa["c"], f"c de la etapa {i}")
        d = _entero_no_negativo(etapa["d"], f"d de la etapa {i}")
        if d > t:
            raise CasoInvalido(f"en la etapa {i} no se cumple d <= t ({d} > {t})")
        etapas.append({"t": t, "c": c, "d": d})

    return datos["id"], presupuesto, etapas


def _texto_no_vacio(valor, nombre):
    if not isinstance(valor, str) or not valor:
        raise CasoInvalido(f"{nombre} debe ser un texto no vacío y es {valor!r}")
    return valor


TIPOS = ("aceleracion", "auditoria", "combinado", "dag")


def tipo_de_caso(datos):
    """Devuelve "aceleracion", "auditoria" o "combinado". Un caso sin "tipo" es de aceleración."""
    if not isinstance(datos, dict):
        raise CasoInvalido("el caso debe ser un objeto JSON")
    tipo = datos.get("tipo", "aceleracion")
    if tipo not in TIPOS:
        raise CasoInvalido(f"'tipo' debe ser 'aceleracion', 'auditoria', 'combinado' o 'dag' y es {tipo!r}")
    return tipo


def validar_auditoria(datos):
    """Revisa un caso de auditoría ya cargado y devuelve (id, categorias, interacciones).

    categorias: lista de nombres distintos. interacciones: lista de
    {"id", "cubre"} con ids distintos; cada "cubre" es una lista sin repetidos
    de categorías que existen. Si las interacciones traen "costo" (todas o
    ninguna), se agrega "costo" a cada una. No revisa la factibilidad: eso lo
    hace auditoria.factibilidad, para poder reportar qué categoría falta.
    """
    if tipo_de_caso(datos) not in ("auditoria", "combinado"):
        raise CasoInvalido("el caso no es de auditoría")
    for campo in ("id", "categorias", "interacciones"):
        if campo not in datos:
            raise CasoInvalido(f"falta el campo '{campo}'")
    if not isinstance(datos["categorias"], list):
        raise CasoInvalido("'categorias' debe ser una lista")
    if not isinstance(datos["interacciones"], list):
        raise CasoInvalido("'interacciones' debe ser una lista")

    categorias = []
    for i, c in enumerate(datos["categorias"], start=1):
        _texto_no_vacio(c, f"la categoría {i}")
        if c in categorias:
            raise CasoInvalido(f"la categoría {c!r} está repetida")
        categorias.append(c)
    existentes = set(categorias)

    interacciones, ids = [], set()
    for j, inter in enumerate(datos["interacciones"], start=1):
        if not isinstance(inter, dict):
            raise CasoInvalido(f"la interacción {j} debe ser un objeto con id y cubre")
        for campo in ("id", "cubre"):
            if campo not in inter:
                raise CasoInvalido(f"a la interacción {j} le falta '{campo}'")
        id_inter = _texto_no_vacio(inter["id"], f"el id de la interacción {j}")
        if id_inter in ids:
            raise CasoInvalido(f"el id de interacción {id_inter!r} está repetido")
        ids.add(id_inter)
        if not isinstance(inter["cubre"], list):
            raise CasoInvalido(f"'cubre' de {id_inter} debe ser una lista")
        cubre = []
        for c in inter["cubre"]:
            if c not in existentes:
                raise CasoInvalido(f"{id_inter} cubre {c!r}, que no está en 'categorias'")
            if c in cubre:
                raise CasoInvalido(f"{id_inter} repite la categoría {c!r}")
            cubre.append(c)
        nueva = {"id": id_inter, "cubre": cubre}
        if "costo" in inter:
            nueva["costo"] = _entero_no_negativo(inter["costo"], f"el costo de {id_inter}")
        interacciones.append(nueva)

    con_costo = sum(1 for inter in interacciones if "costo" in inter)
    if 0 < con_costo < len(interacciones):
        raise CasoInvalido("si una interacción trae 'costo', todas deben traerlo")

    return datos["id"], categorias, interacciones


def validar_combinado(datos):
    """Revisa un caso combinado (presupuesto conjunto) y lo devuelve normalizado.

    Devuelve {"id", "B", "etapas", "categorias", "interacciones"}: las etapas
    se validan como en un caso de aceleración y las interacciones como en uno
    de auditoría, y además todas deben traer "costo". No revisa la
    factibilidad de la auditoría: eso lo reporta combinado.py.
    """
    if tipo_de_caso(datos) != "combinado":
        raise CasoInvalido("el caso no es combinado")
    id_caso, presupuesto, etapas = validar_caso(datos)
    _, categorias, interacciones = validar_auditoria(datos)
    if not tiene_costos(interacciones) and interacciones:
        raise CasoInvalido("en un caso combinado todas las interacciones deben traer 'costo'")
    return {"id": id_caso, "B": presupuesto, "etapas": etapas,
            "categorias": categorias, "interacciones": interacciones}


def tiene_costos(interacciones):
    """True si el caso de auditoría es ponderado (las interacciones traen costo)."""
    return bool(interacciones) and all("costo" in inter for inter in interacciones)


def _cargar(ruta):
    try:
        with open(ruta, encoding="utf-8") as archivo:
            return json.load(archivo)
    except json.JSONDecodeError as error:
        raise CasoInvalido(f"el archivo no es JSON válido ({error})") from error


def leer_caso(ruta):
    """Lee un caso de aceleración desde un archivo JSON."""
    return validar_caso(_cargar(ruta))


def leer_auditoria(ruta):
    """Lee un caso de auditoría desde un archivo JSON."""
    return validar_auditoria(_cargar(ruta))


def leer_cualquiera(ruta):
    """Lee un caso de cualquier tipo. Devuelve (tipo, datos_validados)."""
    datos = _cargar(ruta)
    tipo = tipo_de_caso(datos)
    if tipo == "auditoria":
        return tipo, validar_auditoria(datos)
    if tipo == "combinado":
        return tipo, validar_combinado(datos)
    if tipo == "dag":
        return tipo, validar_dag(datos)
    return tipo, validar_caso(datos)


def validar_dag(datos):
    """Revisa un caso de etapas en paralelo y lo devuelve normalizado.

    Devuelve {"id", "B", "etapas": [{"id","t","c","d"}], "aristas": [[u, v]]}.
    Cada etapa trae un "id" de texto distinto y t, c, d enteros >= 0 con
    d <= t. Cada arista es un par [u, v] de ids existentes, distintos, sin
    aristas repetidas. Si el grafo tiene un ciclo se rechaza con un mensaje
    que nombra las etapas que quedaron en él.
    """
    if tipo_de_caso(datos) != "dag":
        raise CasoInvalido("el caso no es de etapas en paralelo (dag)")
    for campo in ("id", "B", "etapas", "aristas"):
        if campo not in datos:
            raise CasoInvalido(f"falta el campo '{campo}'")
    if not isinstance(datos["etapas"], list):
        raise CasoInvalido("'etapas' debe ser una lista")
    if not isinstance(datos["aristas"], list):
        raise CasoInvalido("'aristas' debe ser una lista")
    presupuesto = _entero_no_negativo(datos["B"], "B")

    etapas, ids = [], set()
    for i, etapa in enumerate(datos["etapas"], start=1):
        if not isinstance(etapa, dict):
            raise CasoInvalido(f"la etapa {i} debe ser un objeto con id, t, c y d")
        for campo in ("id", "t", "c", "d"):
            if campo not in etapa:
                raise CasoInvalido(f"a la etapa {i} le falta '{campo}'")
        id_etapa = _texto_no_vacio(etapa["id"], f"el id de la etapa {i}")
        if id_etapa in ids:
            raise CasoInvalido(f"el id de etapa {id_etapa!r} está repetido")
        ids.add(id_etapa)
        t = _entero_no_negativo(etapa["t"], f"t de la etapa {id_etapa}")
        c = _entero_no_negativo(etapa["c"], f"c de la etapa {id_etapa}")
        d = _entero_no_negativo(etapa["d"], f"d de la etapa {id_etapa}")
        if d > t:
            raise CasoInvalido(f"en la etapa {id_etapa} no se cumple d <= t ({d} > {t})")
        etapas.append({"id": id_etapa, "t": t, "c": c, "d": d})

    aristas, vistas = [], set()
    for k, arista in enumerate(datos["aristas"], start=1):
        if not isinstance(arista, list) or len(arista) != 2:
            raise CasoInvalido(f"la arista {k} debe ser un par [desde, hasta]")
        u, v = arista
        for extremo in (u, v):
            if extremo not in ids:
                raise CasoInvalido(f"la arista {k} usa la etapa {extremo!r}, que no existe")
        if u == v:
            raise CasoInvalido(f"la arista {k} va de {u!r} a sí misma (es un ciclo)")
        if (u, v) in vistas:
            raise CasoInvalido(f"la arista {u!r} -> {v!r} está repetida")
        vistas.add((u, v))
        aristas.append([u, v])

    caso = {"id": datos["id"], "B": presupuesto, "etapas": etapas, "aristas": aristas}
    from dag import HayCiclo, orden_topologico, sucesores   # import local: dag no depende de lectura
    try:
        orden_topologico(len(etapas), sucesores(caso))
    except HayCiclo as error:
        nombres = [etapas[i]["id"] for i in error.etapas]
        raise CasoInvalido(f"el grafo tiene un ciclo: no se pueden ordenar las etapas {', '.join(nombres)}") from error
    return caso


def leer_dag(ruta):
    """Lee un caso de etapas en paralelo desde un archivo JSON."""
    return validar_dag(_cargar(ruta))


def leer_combinado(ruta):
    """Lee un caso combinado (presupuesto conjunto) desde un archivo JSON."""
    return validar_combinado(_cargar(ruta))


def _es_auditoria(ruta):
    """True si el archivo es un caso de auditoría o combinado (no de solo aceleración)."""
    try:
        datos = _cargar(ruta)
    except (CasoInvalido, OSError, UnicodeDecodeError):
        return False
    return isinstance(datos, dict) and datos.get("tipo") in ("auditoria", "combinado", "dag")


def listar_casos(ruta, incluir_auditoria=False):
    """Devuelve los casos a correr: el archivo dado o los .json de la carpeta.

    De una carpeta, por defecto solo devuelve los casos de aceleración (los
    que leen leer_caso y comprobar.py); con incluir_auditoria=True devuelve
    todos los .json (también los de auditoría y los combinados). Un archivo dado
    directamente siempre se devuelve.
    """
    ruta = Path(ruta)
    if ruta.is_file():
        return [ruta]
    todos = sorted(ruta.glob("*.json"))
    if incluir_auditoria:
        return todos
    return [archivo for archivo in todos if not _es_auditoria(archivo)]
