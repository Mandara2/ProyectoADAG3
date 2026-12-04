"""Pruebas de la variante «etapas en paralelo» (src/dag.py).

Uso: python -m unittest discover -s pruebas
"""

import json
import random
import sys
import unittest
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from aceleracion import resolver  # noqa: E402
from dag import (  # noqa: E402
    HayCiclo,
    contar_orden,
    contar_por_linea,
    contar_ruta,
    dag_exacto,
    dag_heuristica,
    duracion,
    es_cadena,
    orden_topologico,
    ruta_exhaustiva,
    ruta_mas_larga,
    sucesores,
)
from lectura import CasoInvalido, leer_caso, leer_cualquiera, leer_dag, listar_casos, validar_dag  # noqa: E402

CARPETA_CASOS = Path(__file__).resolve().parent / "casos"
DAGS = ["dag_cadena_heuristica_falla", "dag_ramas", "dag_cadena_igual_parte1"]


def caso(nombre):
    return leer_dag(CARPETA_CASOS / f"{nombre}.json")


def dag_aleatorio(rng, n, m=None, t_max=20, c_max=10):
    """DAG al azar: se baraja el orden de las etapas y solo hay aristas de una
    etapa a otra que está después en ese orden, así no puede haber ciclos."""
    permutacion = list(range(n))
    rng.shuffle(permutacion)
    posibles = [(permutacion[i], permutacion[j]) for i, j in combinations(range(n), 2)]
    if m is None:
        m = rng.randint(0, len(posibles))
    pares = rng.sample(posibles, min(m, len(posibles)))
    etapas = []
    for i in range(n):
        t = rng.randint(0, t_max)
        etapas.append({"id": f"E{i + 1}", "t": t, "c": rng.randint(0, c_max), "d": rng.randint(0, t)})
    aristas = [[f"E{u + 1}", f"E{v + 1}"] for u, v in pares]
    B = rng.randint(0, sum(e["c"] for e in etapas) + 1)
    return {"id": "aleatorio", "B": B, "etapas": etapas, "aristas": aristas}


class CasosDag(unittest.TestCase):
    def test_esperados(self):
        for nombre in DAGS:
            esperado = json.loads((CARPETA_CASOS / f"{nombre}.json").read_text(encoding="utf-8"))["esperado"]
            c = caso(nombre)
            e, h = dag_exacto(c), dag_heuristica(c)
            with self.subTest(caso=nombre):
                self.assertEqual(e["duracion_original"], esperado["duracion_original"])
                self.assertEqual(e["duracion"], esperado["duracion_exacta"])
                if "heuristica" in esperado:
                    self.assertEqual(h["aceleradas"], esperado["heuristica"])
                    self.assertEqual(h["duracion"], esperado["duracion_heuristica"])
                    self.assertEqual(sorted(e["aceleradas"]), sorted(esperado["exacto"]))

    def test_cadena_heuristica_falla(self):
        c = caso("dag_cadena_heuristica_falla")
        h, e = dag_heuristica(c), dag_exacto(c)
        self.assertEqual((h["duracion_original"], h["duracion"], h["costo"]), (280, 120, 30))
        self.assertEqual((e["duracion"], e["costo"]), (60, 50))
        self.assertEqual([p["elegida"] for p in h["pasos"]], ["1", "2", None])

    def test_ramas(self):
        c = caso("dag_ramas")
        h, e = dag_heuristica(c), dag_exacto(c)
        primero = h["pasos"][0]
        self.assertEqual((primero["ruta_critica"], primero["duracion"]), (["B", "C", "D"], 11))
        self.assertEqual(h["pasos"][1]["ruta_critica"], ["A", "C", "D"])
        self.assertEqual((h["aceleradas"], h["duracion"]), (["B", "A"], 8))
        self.assertEqual((e["aceleradas"], e["duracion"], e["costo"]), (["B", "D"], 7, 4))

    def test_cadena_igual_parte1(self):
        c = caso("dag_cadena_igual_parte1")
        self.assertTrue(es_cadena(c))
        _, B, etapas = leer_caso(CARPETA_CASOS / "ejemplo_tres_etapas.json")
        self.assertEqual(c["B"], B)
        self.assertEqual(dag_exacto(c)["duracion"], resolver(etapas, B)["duracion_final"])


class RutaMasLarga(unittest.TestCase):
    def test_contra_busqueda_exhaustiva(self):
        rng = random.Random(1111)
        for _ in range(300):
            c = dag_aleatorio(rng, rng.randint(0, 9))
            aceleradas = [i for i in range(len(c["etapas"])) if rng.random() < 0.3]
            with self.subTest(caso=c):
                self.assertEqual(duracion(c, aceleradas), ruta_exhaustiva(c, aceleradas))

    def test_ruta_critica_suma_la_duracion(self):
        rng = random.Random(2222)
        for _ in range(200):
            c = dag_aleatorio(rng, rng.randint(1, 12))
            h = dag_heuristica(c)
            t = {e["id"]: e["t"] for e in c["etapas"]}
            for e in c["etapas"]:
                if e["id"] in h["aceleradas"]:
                    t[e["id"]] -= e["d"]
            self.assertEqual(sum(t[i] for i in h["ruta_critica"]), h["duracion"])
            aristas = {tuple(a) for a in c["aristas"]}
            for u, v in zip(h["ruta_critica"], h["ruta_critica"][1:]):
                self.assertIn((u, v), aristas)

    def test_orden_respeta_las_aristas(self):
        rng = random.Random(3333)
        for _ in range(200):
            c = dag_aleatorio(rng, rng.randint(0, 15))
            orden = orden_topologico(len(c["etapas"]), sucesores(c))
            posicion = {v: k for k, v in enumerate(orden)}
            self.assertEqual(sorted(orden), list(range(len(c["etapas"]))))
            for u, v in c["aristas"]:
                self.assertLess(posicion[int(u[1:]) - 1], posicion[int(v[1:]) - 1])

    def test_ciclo(self):
        with self.assertRaises(HayCiclo):
            orden_topologico(3, [[1], [2], [0]])


class Conteo(unittest.TestCase):
    def test_formulas_en_aleatorios(self):
        rng = random.Random(4444)
        for _ in range(500):
            c = dag_aleatorio(rng, rng.randint(0, 25))
            k = contar_por_linea(c)
            with self.subTest(n=k["n"], m=k["m"]):
                self.assertTrue(k["coincide"])
                self.assertEqual(k["total_orden"], 8 * k["n"] + 5 * k["m"] + 7)
                self.assertEqual(k["total_ruta"], 5 * k["n"] + 2 * k["m"] + 3 + k["w"] + k["y"])
                self.assertTrue(13 * k["n"] + 7 * k["m"] + 10 <= k["total"] <= 14 * k["n"] + 8 * k["m"] + 10)

    def test_contadores_dan_lo_mismo(self):
        rng = random.Random(5555)
        for _ in range(200):
            c = dag_aleatorio(rng, rng.randint(0, 20))
            n, suc = len(c["etapas"]), sucesores(c)
            orden = orden_topologico(n, suc)
            self.assertEqual(contar_orden(n, suc)[0], orden)
            t = [e["t"] for e in c["etapas"]]
            self.assertEqual(contar_ruta(orden, suc, t)[0], ruta_mas_larga(orden, suc, t))

    def test_casos_propios(self):
        for nombre in DAGS:
            self.assertTrue(contar_por_linea(caso(nombre))["coincide"])


class ExactoYHeuristica(unittest.TestCase):
    def test_aleatorios(self):
        rng = random.Random(6666)
        falla = 0
        for _ in range(300):
            c = dag_aleatorio(rng, rng.randint(0, 9))
            e, h = dag_exacto(c), dag_heuristica(c)
            costo = {x["id"]: x["c"] for x in c["etapas"]}
            with self.subTest(caso=c):
                self.assertLessEqual(h["costo"], c["B"])
                self.assertEqual(sum(costo[i] for i in h["aceleradas"]), h["costo"])
                self.assertLessEqual(e["costo"], c["B"])
                self.assertLessEqual(e["duracion"], h["duracion"])
                self.assertEqual(len(set(h["aceleradas"])), len(h["aceleradas"]))
                indices = [int(i[1:]) - 1 for i in e["aceleradas"]]
                self.assertEqual(duracion(c, indices), e["duracion"])
                self.assertEqual(ruta_exhaustiva(c, indices), e["duracion"])
                # Ningún subconjunto que cabe es mejor que el exacto.
                n = len(c["etapas"])
                for s in range(1 << n):
                    sub = [i for i in range(n) if s >> i & 1]
                    if sum(c["etapas"][i]["c"] for i in sub) <= c["B"]:
                        self.assertGreaterEqual(ruta_exhaustiva(c, sub), e["duracion"])
            falla += h["duracion"] > e["duracion"]
        self.assertGreater(falla, 0)

    def test_heuristica_nunca_supera_el_presupuesto(self):
        rng = random.Random(7777)
        for _ in range(500):
            c = dag_aleatorio(rng, rng.randint(0, 30))
            h = dag_heuristica(c)
            self.assertLessEqual(h["costo"], c["B"])
            for p in h["pasos"]:
                self.assertGreaterEqual(p["presupuesto_restante"], 0)

    def test_cadena_aleatoria_igual_parte1(self):
        rng = random.Random(8888)
        for _ in range(200):
            n = rng.randint(0, 10)
            c = dag_aleatorio(rng, n, m=0)
            ids = [e["id"] for e in c["etapas"]]
            c["aristas"] = [[a, b] for a, b in zip(ids, ids[1:])]
            etapas = [{"t": e["t"], "c": e["c"], "d": e["d"]} for e in c["etapas"]]
            self.assertEqual(dag_exacto(c)["duracion"], resolver(etapas, c["B"])["duracion_final"])


class LecturaDag(unittest.TestCase):
    def base(self, **cambios):
        datos = {"id": "x", "tipo": "dag", "B": 3,
                 "etapas": [{"id": "A", "t": 2, "c": 1, "d": 1}, {"id": "B", "t": 2, "c": 1, "d": 1}],
                 "aristas": [["A", "B"]]}
        datos.update(cambios)
        return datos

    def test_valido(self):
        self.assertEqual(len(validar_dag(self.base())["aristas"]), 1)
        tipo, _ = leer_cualquiera(CARPETA_CASOS / "dag_ramas.json")
        self.assertEqual(tipo, "dag")

    def test_ciclo_con_mensaje_claro(self):
        with self.assertRaises(CasoInvalido) as error:
            validar_dag(self.base(aristas=[["A", "B"], ["B", "A"]]))
        self.assertIn("ciclo", str(error.exception))
        self.assertIn("A", str(error.exception))

    def test_lazo(self):
        with self.assertRaises(CasoInvalido):
            validar_dag(self.base(aristas=[["A", "A"]]))

    def test_etapa_inexistente_y_repetidas(self):
        for aristas in ([["A", "Z"]], [["A", "B"], ["A", "B"]], [["A"]]):
            with self.assertRaises(CasoInvalido):
                validar_dag(self.base(aristas=aristas))
        with self.assertRaises(CasoInvalido):
            validar_dag(self.base(etapas=[{"id": "A", "t": 1, "c": 1, "d": 2}], aristas=[]))

    def test_no_entra_en_los_de_aceleracion(self):
        solo = listar_casos(CARPETA_CASOS)
        for nombre in DAGS:
            self.assertNotIn(CARPETA_CASOS / f"{nombre}.json", solo)


if __name__ == "__main__":
    unittest.main()
