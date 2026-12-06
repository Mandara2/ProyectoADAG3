"""Casos de control de la guía de la segunda entrega, desempate de la
heurística y ruta crítica lexicográficamente menor.

Uso: python -m unittest discover -s pruebas

Los controles de las variantes 3 y 4 se leen de pruebas/casos/ (sus t, c, d
son los de la guía). Si el archivo no está, la prueba se salta con un mensaje
que lo dice: el número esperado NO se fuerza.
"""

import json
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from aceleracion import resolver  # noqa: E402
from controles import CONTROLES, comprobar_control_dag  # noqa: E402
from dag import (  # noqa: E402
    _mejor_razon,
    contar_por_linea,
    dag_exacto,
    dag_heuristica,
    orden_topologico,
    ruta_critica,
    ruta_mas_larga,
    sucesores,
)
from lectura import leer_caso, leer_dag  # noqa: E402

CARPETA_CASOS = Path(__file__).resolve().parent / "casos"


def control(clave):
    """El caso de control, o salta la prueba si su archivo no está."""
    ruta = CARPETA_CASOS / CONTROLES[clave]["archivo"]
    if not ruta.is_file():
        raise unittest.SkipTest(f"falta {ruta.name}: copie ahí el caso de control de la guía (t, c, d de cada etapa)")
    return leer_dag(ruta)


def dag(B, etapas, aristas, id_caso="x"):
    return {"id": id_caso, "B": B, "aristas": [list(a) for a in aristas],
            "etapas": [{"id": i, "t": t, "c": c, "d": d} for i, t, c, d in etapas]}


class ControlV3(unittest.TestCase):
    """Guía, variante 3: A→B, A→C, B→C, C→D, B = 4. Heurística {B} 35; óptimo {C} 28."""

    def test_control(self):
        caso = control("control_v3_paralelo")
        self.assertEqual(caso["B"], 4)
        self.assertEqual(sorted(map(tuple, caso["aristas"])), [("A", "B"), ("A", "C"), ("B", "C"), ("C", "D")])
        h, e = dag_heuristica(caso), dag_exacto(caso)
        self.assertEqual((sorted(h["aceleradas"]), h["duracion"]), (["B"], 35))
        self.assertEqual((sorted(e["aceleradas"]), e["duracion"]), (["C"], 28))
        self.assertTrue(comprobar_control_dag(caso, h, e)["ok"])


class ControlV4(unittest.TestCase):
    """Guía, variante 4 (ramas que se cruzan), B = 7."""

    def test_control(self):
        caso = control("control_v4_cruces")
        self.assertEqual(caso["B"], 7)
        h, e = dag_heuristica(caso), dag_exacto(caso)
        self.assertEqual((sorted(h["aceleradas"]), h["duracion"]), (["B", "F"], 22))
        self.assertEqual(h["ruta_critica"], ["A", "C", "E", "F"])
        self.assertEqual((sorted(e["aceleradas"]), e["costo"], e["duracion"]), (["A", "E", "F"], 7, 15))
        self.assertEqual(e["ruta_critica"], ["A", "B", "E", "F"])
        self.assertTrue(comprobar_control_dag(caso, h, e)["ok"])


class CadenaIgualMochila(unittest.TestCase):
    """Guía: sobre una cadena, el resultado coincide con la mochila de la Parte 1."""

    def test_dag_cadena_igual_parte1(self):
        caso = leer_dag(CARPETA_CASOS / "dag_cadena_igual_parte1.json")
        _, B, etapas = leer_caso(CARPETA_CASOS / "ejemplo_tres_etapas.json")
        self.assertEqual(([e["t"] for e in caso["etapas"]], [e["c"] for e in caso["etapas"]],
                          [e["d"] for e in caso["etapas"]], caso["B"]),
                         ([e["t"] for e in etapas], [e["c"] for e in etapas], [e["d"] for e in etapas], B))
        exacto, mochila = dag_exacto(caso), resolver(etapas, B)
        self.assertEqual(exacto["duracion"], mochila["duracion_final"])            # 15
        self.assertEqual(exacto["duracion_original"], mochila["duracion_original"])  # 22
        self.assertEqual(sorted(int(i) for i in exacto["aceleradas"]), mochila["etapas_aceleradas"])  # {1, 3}
        self.assertEqual(exacto["costo"], mochila["costo_usado"])                  # 9
        self.assertTrue(comprobar_control_dag(caso, dag_heuristica(caso), exacto)["ok"])

    def test_cadenas_aleatorias(self):
        rng = random.Random(9090)
        for _ in range(200):
            n = rng.randint(1, 10)
            etapas = []
            for i in range(n):
                t = rng.randint(0, 20)
                etapas.append((f"E{i + 1:02d}", t, rng.randint(0, 10), rng.randint(0, t)))
            B = rng.randint(0, 40)
            caso = dag(B, etapas, [(f"E{i:02d}", f"E{i + 1:02d}") for i in range(1, n)])
            mochila = resolver([{"t": t, "c": c, "d": d} for _, t, c, d in etapas], B)
            self.assertEqual(dag_exacto(caso)["duracion"], mochila["duracion_final"])


class Desempate(unittest.TestCase):
    """Mayor d/c; si empatan, mayor d; si empatan, menor índice. Sin forzar números."""

    def test_razon_empata_gana_mayor_d(self):
        # Una sola ruta A→B→C; las tres tienen d/c = 2. Antes ganaba A (la primera en la ruta).
        caso = dag(3, [("A", 10, 2, 4), ("B", 10, 3, 6), ("C", 10, 1, 2)], [("A", "B"), ("B", "C")])
        h = dag_heuristica(caso)
        self.assertEqual(h["pasos"][0]["elegida"], "B")
        self.assertEqual((h["aceleradas"], h["costo"], h["duracion"]), (["B"], 3, 24))

    def test_razon_y_d_empatan_gana_menor_indice(self):
        # Ruta Y→X; X e Y con la misma c y la misma d. X está antes en el archivo (índice 0).
        caso = dag(2, [("X", 5, 2, 3), ("Y", 5, 2, 3)], [("Y", "X")])
        self.assertEqual(dag_heuristica(caso)["pasos"][0]["elegida"], "X")

    def test_costo_cero(self):
        etapas = [{"c": 0, "d": 1}, {"c": 0, "d": 3}, {"c": 1, "d": 100}, {"c": 0, "d": 3}]
        self.assertTrue(_mejor_razon(etapas, 1, 0))      # dos infinitas: mayor d
        self.assertTrue(_mejor_razon(etapas, 0, 2))      # infinita gana a finita
        self.assertTrue(_mejor_razon(etapas, 1, 3))      # infinitas con igual d: menor índice
        self.assertFalse(_mejor_razon(etapas, 3, 1))

    def test_orden_total_contra_definicion(self):
        rng = random.Random(4321)
        for _ in range(2000):
            etapas = [{"c": rng.randint(0, 4), "d": rng.randint(0, 6)} for _ in range(2)]
            i, j = 0, 1

            def clave(k):
                e = etapas[k]
                razon = float("inf") if e["c"] == 0 else e["d"] / e["c"]
                return (-razon, -e["d"], k)
            # Con c, d pequeños los cocientes en coma flotante son exactos para comparar.
            self.assertEqual(_mejor_razon(etapas, i, j), clave(i) < clave(j))


def rutas_maximas(caso, tt):
    """Por fuerza bruta: todas las rutas fuente→sumidero, la duración máxima y la
    lexicográficamente menor entre las de duración máxima."""
    ids = [e["id"] for e in caso["etapas"]]
    suc = sucesores(caso)
    n = len(ids)
    tiene_pred = [False] * n
    for v in range(n):
        for u in suc[v]:
            tiene_pred[u] = True
    rutas = []

    def recorrer(v, camino):
        camino = camino + [v]
        if not suc[v]:
            rutas.append(camino)
        for u in suc[v]:
            recorrer(u, camino)

    for v in range(n):
        if not tiene_pred[v]:
            recorrer(v, [])
    mejor = max(sum(tt[v] for v in r) for r in rutas)
    return mejor, min([ids[v] for v in r] for r in rutas if sum(tt[v] for v in r) == mejor)


class RutaLexicografica(unittest.TestCase):

    def test_dos_rutas_criticas(self):
        # S→B y S→A empatan (B y A duran 4). Como S→B aparece primero, el orden de
        # Kahn es S, B, A, T y antes salía S→B→T; la lexicográficamente menor es S→A→T.
        caso = dag(0, [("S", 1, 0, 0), ("A", 4, 0, 0), ("B", 4, 0, 0), ("T", 1, 0, 0)],
                   [("S", "B"), ("S", "A"), ("B", "T"), ("A", "T")])
        suc = sucesores(caso)
        orden = orden_topologico(4, suc)
        t = [e["t"] for e in caso["etapas"]]
        dur, ultima, prev, _ = ruta_mas_larga(orden, suc, t)
        anterior = []
        v = ultima
        while v != -1:
            anterior.append(caso["etapas"][v]["id"])
            v = prev[v]
        self.assertEqual(anterior[::-1], ["S", "B", "T"])           # lo que daban las comparaciones estrictas
        ids = [e["id"] for e in caso["etapas"]]
        self.assertEqual([ids[v] for v in ruta_critica(orden, suc, t, ids)], ["S", "A", "T"])
        self.assertEqual(dag_heuristica(caso)["ruta_critica"], ["S", "A", "T"])

    def test_dos_fuentes(self):
        caso = dag(0, [("Z", 3, 0, 0), ("A", 3, 0, 0), ("F", 2, 0, 0)], [("Z", "F"), ("A", "F")])
        self.assertEqual(dag_heuristica(caso)["ruta_critica"], ["A", "F"])

    def test_contra_fuerza_bruta(self):
        rng = random.Random(2468)
        for _ in range(400):
            n = rng.randint(1, 8)
            nombres = rng.sample("ABCDEFGHJK", n)
            pares = [(i, j) for i in range(n) for j in range(i + 1, n) if rng.random() < 0.4]
            etapas = [(nombres[i], rng.randint(0, 3), 1, 0) for i in range(n)]   # t pequeño: muchos empates
            caso = dag(0, etapas, [(nombres[i], nombres[j]) for i, j in pares])
            suc = sucesores(caso)
            orden = orden_topologico(n, suc)
            t = [e["t"] for e in caso["etapas"]]
            ids = [e["id"] for e in caso["etapas"]]
            mejor, esperada = rutas_maximas(caso, t)
            ruta = [ids[v] for v in ruta_critica(orden, suc, t, ids)]
            with self.subTest(caso=caso):
                self.assertEqual(ruta_mas_larga(orden, suc, t)[0], mejor)   # la duración no cambia
                self.assertEqual(ruta, esperada)

    def test_conteo_por_linea_no_cambia(self):
        # ruta_critica es una pasada aparte: la fórmula de Ruta-Más-Larga sigue igual.
        for nombre in ("dag_ramas", "dag_cadena_igual_parte1", "monitor_g3_variante_4"):
            k = contar_por_linea(leer_dag(CARPETA_CASOS / f"{nombre}.json"))
            self.assertTrue(k["coincide"])
            self.assertEqual(k["total_ruta"], 5 * k["n"] + 2 * k["m"] + 3 + k["w"] + k["y"])


class ArchivosDeControl(unittest.TestCase):
    """Si los archivos de control están, sus aristas y B son los de la guía."""

    def test_datos_de_la_guia(self):
        for clave, esperado in CONTROLES.items():
            ruta = CARPETA_CASOS / esperado["archivo"]
            if not ruta.is_file():
                continue
            caso = leer_dag(ruta)
            with self.subTest(control=clave):
                self.assertEqual(caso["id"], clave)
                self.assertEqual(caso["B"], esperado["B"])
                self.assertEqual(sorted(map(tuple, caso["aristas"])), sorted(map(tuple, esperado["aristas"])))


if __name__ == "__main__":
    unittest.main()
