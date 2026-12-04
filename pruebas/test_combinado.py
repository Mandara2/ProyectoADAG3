"""Pruebas de la variante «presupuesto conjunto» (src/combinado.py).

Uso: python -m unittest discover -s pruebas
"""

import json
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from aceleracion import llenar_tabla  # noqa: E402
from combinado import (  # noqa: E402
    INFACTIBLE,
    INFACTIBLE_VORAZ,
    combinada_exacta,
    combinada_voraz,
    comparar,
    es_valida,
    fuerza_bruta_conjunta,
    no_decrece,
    tope_teorico,
)
from lectura import CasoInvalido, leer_combinado, leer_cualquiera, listar_casos, validar_combinado  # noqa: E402

CARPETA_CASOS = Path(__file__).resolve().parent / "casos"
COMBINADOS = ["combinado_sin_perdida", "combinado_con_perdida", "combinado_infactible"]


def caso(nombre):
    return leer_combinado(CARPETA_CASOS / f"{nombre}.json")


def caso_aleatorio(rng):
    """Caso pequeño: hasta 6 etapas y 6 interacciones, costos chicos, B al azar.
    A veces la auditoría no es factible o no cabe en B."""
    n = rng.randint(0, 6)
    m = rng.randint(1, 6)
    r = rng.randint(0, 5)
    etapas = []
    for _ in range(n):
        t = rng.randint(0, 10)
        etapas.append({"t": t, "c": rng.randint(0, 8), "d": rng.randint(0, t)})
    categorias = [f"c{i}" for i in range(r)]
    interacciones = []
    for j in range(m):
        cubre = rng.sample(categorias, rng.randint(0, r))
        interacciones.append({"id": f"I{j + 1}", "cubre": cubre, "costo": rng.randint(0, 10)})
    if rng.random() < 0.85:   # casi siempre factible
        for c in categorias:
            if not any(c in i["cubre"] for i in interacciones):
                rng.choice(interacciones)["cubre"].append(c)
    B = rng.randint(0, 30)
    return {"id": "aleatorio", "B": B, "etapas": etapas, "categorias": categorias,
            "interacciones": interacciones}


class CasosCombinados(unittest.TestCase):
    def test_esperados(self):
        for nombre in COMBINADOS:
            esperado = json.loads((CARPETA_CASOS / f"{nombre}.json").read_text(encoding="utf-8"))["esperado"]
            r = comparar(caso(nombre))
            e, v = r["exacta"], r["voraz"]
            with self.subTest(caso=nombre):
                self.assertEqual(e["estado"], esperado["estado_exacta"])
                self.assertEqual(v["estado"], esperado["estado_voraz"])
                self.assertEqual(e["a"], esperado["a_exacta"])
                self.assertEqual(v["a"], esperado["a_voraz"])
                if e["estado"] == "ok":
                    self.assertEqual(e["etapas_aceleradas"], esperado["etapas_exacta"])
                    self.assertEqual(e["reduccion"], esperado["reduccion_exacta"])
                    self.assertEqual(e["duracion_final"], esperado["duracion_final_exacta"])
                if v["estado"] == "ok":
                    self.assertEqual(v["etapas_aceleradas"], esperado["etapas_voraz"])
                    self.assertEqual(v["reduccion"], esperado["reduccion_voraz"])
                    self.assertEqual(v["duracion_final"], esperado["duracion_final_voraz"])
                if "perdida" in esperado:
                    self.assertEqual(r["perdida"], esperado["perdida"])
                    self.assertEqual(r["perdida_teorica_max"], esperado["perdida_teorica_max"])

    def test_sin_perdida(self):
        r = comparar(caso("combinado_sin_perdida"))
        self.assertEqual((r["exacta"]["a"], r["voraz"]["a"]), (5, 5))
        self.assertEqual(r["exacta"]["presupuesto_aceleracion"], 10)
        self.assertEqual(r["perdida"], 0)

    def test_con_perdida(self):
        r = comparar(caso("combinado_con_perdida"))
        e, v = r["exacta"], r["voraz"]
        self.assertEqual((e["a"], e["presupuesto_aceleracion"], e["reduccion"]), (44, 6, 6))
        self.assertEqual((e["duracion_original"], e["duracion_final"]), (25, 19))
        self.assertEqual((v["a"], v["presupuesto_aceleracion"], v["reduccion"]), (45, 5, 4))
        self.assertEqual(v["duracion_final"], 21)
        self.assertEqual(r["perdida"], 2)
        # d = 4, H(4) = 25/12, ⌊25/12 · 44⌋ = 91 > B, el tope es B = 50.
        self.assertEqual(r["tope"], 50)
        self.assertEqual(r["perdida_teorica_max"], 6)

    def test_infactible(self):
        c = caso("combinado_infactible")
        self.assertLess(c["B"], 44)
        self.assertEqual(combinada_exacta(c)["estado"], INFACTIBLE)
        self.assertEqual(combinada_voraz(c)["estado"], INFACTIBLE_VORAZ)
        self.assertIsNone(fuerza_bruta_conjunta(c))
        self.assertIsNone(comparar(c)["perdida"])

    def test_solo_el_voraz_no_cabe(self):
        # Con B = 44 la exacta audita con todo el presupuesto (no acelera nada)
        # y el voraz (45) ya no cabe.
        c = dict(caso("combinado_con_perdida"), B=44)
        r = comparar(c)
        self.assertEqual(r["exacta"]["estado"], "ok")
        self.assertEqual(r["exacta"]["reduccion"], 0)
        self.assertEqual(r["voraz"]["estado"], INFACTIBLE_VORAZ)
        self.assertIsNone(r["perdida"])

    def test_categoria_sin_cubrir(self):
        c = dict(caso("combinado_sin_perdida"))
        c["categorias"] = c["categorias"] + ["Z"]
        self.assertEqual(combinada_exacta(c)["estado"], INFACTIBLE)
        self.assertEqual(combinada_voraz(c)["estado"], INFACTIBLE)
        self.assertIn("Z", combinada_exacta(c)["motivo"])

    def test_misma_tabla(self):
        c = caso("combinado_con_perdida")
        dp = llenar_tabla(c["etapas"], c["B"])
        self.assertEqual(combinada_exacta(c, dp), combinada_exacta(c))
        self.assertEqual(combinada_voraz(c, dp), combinada_voraz(c))

    def test_tope_teorico(self):
        self.assertEqual(tope_teorico(15, 5, 3), 9)     # ⌊11/6 · 5⌋ = ⌊9.17⌋
        self.assertEqual(tope_teorico(50, 44, 4), 50)   # ⌊25/12 · 44⌋ = 91, recortado a B
        self.assertEqual(tope_teorico(10, 0, 3), 0)


class AleatoriosContraFuerzaBrutaConjunta(unittest.TestCase):
    def test_200_casos(self):
        rng = random.Random(2026)
        factibles = 0
        for i in range(200):
            c = caso_aleatorio(rng)
            r = comparar(c)
            e, v = r["exacta"], r["voraz"]
            fb = fuerza_bruta_conjunta(c)
            with self.subTest(caso=i):
                if fb is None:
                    self.assertEqual(e["estado"], INFACTIBLE)
                    self.assertIn(v["estado"], (INFACTIBLE, INFACTIBLE_VORAZ))
                    continue
                factibles += 1
                self.assertEqual(e["estado"], "ok")
                self.assertTrue(es_valida(c, e))
                self.assertEqual(e["reduccion"], fb["reduccion"])
                fila = r["ultima_fila"]
                self.assertTrue(no_decrece(fila))
                self.assertGreaterEqual(v["a"], e["a"])
                self.assertLessEqual(r["perdida_teorica_max"], fila[c["B"]])
                if v["estado"] == "ok":
                    self.assertTrue(es_valida(c, v))
                    self.assertGreaterEqual(r["perdida"], 0)
                    self.assertLessEqual(r["perdida"], r["perdida_teorica_max"])
                    self.assertEqual(r["perdida"], e["reduccion"] - v["reduccion"])
                else:
                    self.assertGreater(v["a"], c["B"])
        self.assertGreater(factibles, 100)

    def test_ultima_fila_no_decrece(self):
        rng = random.Random(7)
        for _ in range(200):
            n = rng.randint(0, 15)
            etapas = []
            for _ in range(n):
                t = rng.randint(0, 50)
                etapas.append({"t": t, "c": rng.randint(0, 20), "d": rng.randint(0, t)})
            B = rng.randint(0, 80)
            dp = llenar_tabla(etapas, B)
            for fila in dp:
                self.assertTrue(no_decrece(fila))


class LecturaCombinada(unittest.TestCase):
    def test_leer_cualquiera(self):
        tipo, datos = leer_cualquiera(CARPETA_CASOS / "combinado_con_perdida.json")
        self.assertEqual(tipo, "combinado")
        self.assertEqual((datos["B"], len(datos["etapas"]), len(datos["interacciones"])), (50, 3, 3))

    def test_no_entra_en_los_de_aceleracion(self):
        solo = listar_casos(CARPETA_CASOS)
        todos = listar_casos(CARPETA_CASOS, incluir_auditoria=True)
        for nombre in COMBINADOS:
            ruta = CARPETA_CASOS / f"{nombre}.json"
            self.assertNotIn(ruta, solo)
            self.assertIn(ruta, todos)

    def test_sin_costo(self):
        with self.assertRaises(CasoInvalido):
            validar_combinado({"id": "x", "tipo": "combinado", "B": 3, "etapas": [],
                               "categorias": ["S"], "interacciones": [{"id": "I1", "cubre": ["S"]}]})

    def test_etapa_invalida(self):
        with self.assertRaises(CasoInvalido):
            validar_combinado({"id": "x", "tipo": "combinado", "B": 3,
                               "etapas": [{"t": 1, "c": 1, "d": 2}],
                               "categorias": [], "interacciones": []})


if __name__ == "__main__":
    unittest.main()
