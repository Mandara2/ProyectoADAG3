"""Casos de control de la guía de la segunda entrega.

La guía fija, para dos grafos, qué deben dar la heurística y el exacto:

  Variante 3 (paralelo sin cruce): aristas A→B, A→C, B→C, C→D y B = 4.
      heurística {B}, duración 35; óptimo {C}, duración 28.
  Variante 4 (ramas que se cruzan): A→B, A→C, B→D, C→E, B→E, C→D, E→F, D→F y B = 7.
      heurística {B, F}, duración 22, ruta final A→C→E→F;
      óptimo {A, E, F}, costo 7, duración 15, ruta final A→B→E→F.

y además que, sobre una cadena, el resultado coincida con la mochila de la
primera entrega. Los t, c, d de cada control vienen en su archivo
(pruebas/casos/control_v3_paralelo.json y control_v4_cruces.json); aquí solo
están las expectativas. El control se reconoce por el id del caso.

Este módulo no cambia ningún algoritmo: solo compara lo que devuelven.
"""

from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CARPETA_CASOS = RAIZ / "pruebas" / "casos"

CONTROLES = {
    "control_v3_paralelo": {
        "archivo": "control_v3_paralelo.json",
        "nombre": "guía, variante 3 (paralelo sin cruce)",
        "B": 4,
        "aristas": [["A", "B"], ["A", "C"], ["B", "C"], ["C", "D"]],
        "heuristica": {"aceleradas": ["B"], "duracion": 35},
        "exacto": {"aceleradas": ["C"], "duracion": 28},
    },
    "control_v4_cruces": {
        "archivo": "control_v4_cruces.json",
        "nombre": "guía, variante 4 (ramas que se cruzan)",
        "B": 7,
        "aristas": [["A", "B"], ["A", "C"], ["B", "D"], ["C", "E"],
                    ["B", "E"], ["C", "D"], ["E", "F"], ["D", "F"]],
        "heuristica": {"aceleradas": ["B", "F"], "duracion": 22, "ruta_critica": ["A", "C", "E", "F"]},
        "exacto": {"aceleradas": ["A", "E", "F"], "costo": 7, "duracion": 15,
                   "ruta_critica": ["A", "B", "E", "F"]},
    },
}


def _conjunto(ids):
    return "{" + ", ".join(ids) + "}"


def _ruta(ids):
    return "→".join(ids)


def _items_dag(esperado, heuristica, exacto):
    """[(qué, esperado, obtenido, ok)] para un control de grafo."""
    items = []
    for nombre, obtenido in (("heurística", heuristica), ("exacto", exacto)):
        quiere = esperado[nombre if nombre == "exacto" else "heuristica"]
        if obtenido is None:
            items.append((f"{nombre}: resultado", "calculado", "no se corrió", False))
            continue
        items.append((f"{nombre}: conjunto", _conjunto(sorted(quiere["aceleradas"])),
                      _conjunto(sorted(obtenido["aceleradas"])),
                      sorted(quiere["aceleradas"]) == sorted(obtenido["aceleradas"])))
        if "costo" in quiere:
            items.append((f"{nombre}: costo", quiere["costo"], obtenido["costo"],
                          quiere["costo"] == obtenido["costo"]))
        items.append((f"{nombre}: duración", quiere["duracion"], obtenido["duracion"],
                      quiere["duracion"] == obtenido["duracion"]))
        if "ruta_critica" in quiere:
            items.append((f"{nombre}: ruta final", _ruta(quiere["ruta_critica"]), _ruta(obtenido["ruta_critica"]),
                          quiere["ruta_critica"] == obtenido["ruta_critica"]))
    return items


def comprobar_control_dag(caso, heuristica, exacto):
    """Si el caso es un control de la guía, devuelve {"nombre", "items", "ok"}; si no, None.

    Controles de grafo: el de la variante 3, el de la variante 4 (por id) y
    «cadena = mochila» para cualquier grafo que sea una cadena.
    """
    from aceleracion import resolver
    from dag import es_cadena

    esperado = CONTROLES.get(caso["id"])
    if esperado is not None:
        items = [("presupuesto B", esperado["B"], caso["B"], esperado["B"] == caso["B"]),
                 ("aristas", "las de la guía",
                  "las de la guía" if sorted(map(tuple, caso["aristas"])) == sorted(map(tuple, esperado["aristas"]))
                  else "otras", sorted(map(tuple, caso["aristas"])) == sorted(map(tuple, esperado["aristas"])))]
        items += _items_dag(esperado, heuristica, exacto)
        return {"nombre": esperado["nombre"], "items": items, "ok": all(i[3] for i in items)}

    if es_cadena(caso) and exacto is not None:
        etapas = [{"t": e["t"], "c": e["c"], "d": e["d"]} for e in caso["etapas"]]
        dp = resolver(etapas, caso["B"])
        ids = [e["id"] for e in caso["etapas"]]
        mochila = [ids[i - 1] for i in dp["etapas_aceleradas"]]
        items = [("duración: exacto del grafo = mochila", dp["duracion_final"], exacto["duracion"],
                  dp["duracion_final"] == exacto["duracion"]),
                 ("reducción: exacto del grafo = mochila", dp["reduccion"],
                  exacto["duracion_original"] - exacto["duracion"],
                  dp["reduccion"] == exacto["duracion_original"] - exacto["duracion"]),
                 ("conjunto acelerado", _conjunto(mochila), _conjunto(sorted(exacto["aceleradas"], key=ids.index)),
                  sorted(mochila) == sorted(exacto["aceleradas"]))]
        # El conjunto puede diferir si hay dos óptimos con la misma reducción y costo;
        # lo que la guía exige es el resultado (la duración), así que el control solo
        # depende de las dos primeras filas.
        return {"nombre": "guía: sobre una cadena el resultado coincide con la mochila (Parte 1)",
                "items": items, "ok": items[0][3] and items[1][3]}
    return None
