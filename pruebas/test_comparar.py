"""Botón «Comparar»: GET /api/comparar (src/comparar.py).

Uso: python -m unittest discover -s pruebas

Una prueba por pestaña (el resultado de cada algoritmo coincide con el que
ya da el proyecto) y una con un caso grande, donde la fuerza bruta no se corre.
"""

import sys
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import comparar  # noqa: E402
import servidor  # noqa: E402

CLAVES = {"algoritmo", "resultado", "operaciones_o_combinaciones", "tiempo_ms", "memoria_kb",
          "cota_tiempo", "cota_memoria", "corre", "nota"}


class Comparar(unittest.TestCase):

    def pedir(self, archivo, pestana=""):
        codigo, r = servidor.api_comparar("ejemplos", archivo, pestana)
        self.assertEqual(codigo, 200, r)
        for f in r["filas"]:
            self.assertEqual(set(f) - {"repeticiones"}, CLAVES)
            self.assertIn("TIEMPO", f["cota_tiempo"])
            self.assertIn("MEMORIA", f["cota_memoria"])
            if f["corre"]:
                self.assertGreaterEqual(f["tiempo_ms"], 0)
                self.assertGreaterEqual(f["memoria_kb"], 0)
        self.assertTrue(r["conclusion"])
        return r

    def test_acelerar(self):
        r = self.pedir("ejemplo_tres_etapas.json", "acelerar")
        dp, fb = r["filas"]
        self.assertIn("acelera {1, 3}, ahorro 7, 22→15", dp["resultado"])
        self.assertIn("ahorro 7", fb["resultado"])
        self.assertIn("8 combinaciones (2^3)", fb["operaciones_o_combinaciones"])
        self.assertEqual(fb["repeticiones"], 7)

    def test_auditar(self):
        r = self.pedir("auditoria_voraz_falla.json", "auditar")
        voraz, fb = r["filas"]
        self.assertIn("3 interacciones", voraz["resultado"])
        self.assertIn("mínimo 2", fb["resultado"])
        self.assertFalse(r["ponderada"])

    def test_ponderada(self):
        r = self.pedir("ponderada_voraz_falla.json", "ponderada")
        voraz, fb = r["filas"]
        self.assertIn("costo 45", voraz["resultado"])
        self.assertIn("costo mínimo 44", fb["resultado"])
        self.assertTrue(r["ponderada"])

    def test_conjunto(self):
        r = self.pedir("combinado_con_perdida.json", "conjunto")
        exacta, voraz, fb = r["filas"]
        self.assertIn("a = 44", exacta["resultado"])
        self.assertIn("a = 45", voraz["resultado"])
        self.assertIn("ahorro 6", fb["resultado"])   # la fuerza bruta conjunta coincide con la exacta

    def test_paralelo(self):
        r = self.pedir("dag_ramas.json", "paralelo")
        heur, exacto = r["filas"]
        self.assertIn("11→8", heur["resultado"])
        self.assertIn("duración 7", exacto["resultado"])
        self.assertIn("16 combinaciones (2^4)", exacto["operaciones_o_combinaciones"])

    def test_caso_grande_no_corre_la_fuerza_bruta(self):
        r = self.pedir("aleatorio_n200_s1.json", "acelerar")
        dp, fb = r["filas"]
        self.assertTrue(dp["corre"])
        self.assertFalse(fb["corre"])
        self.assertIsNone(fb["tiempo_ms"])
        self.assertTrue(fb["nota"].startswith("no se corre: 2^200"))
        self.assertIn("No se corre", r["conclusion"])

    def test_no_factible_y_errores(self):
        r = self.pedir("auditoria_no_factible.json", "auditar")
        self.assertEqual(r["filas"], [])
        self.assertIn("no factible", r["conclusion"])
        self.assertEqual(servidor.api_comparar("ejemplos", "no_existe.json")[0], 404)
        self.assertEqual(servidor.api_comparar("otro", "x.json")[0], 400)

    def test_numeros_grandes(self):
        self.assertEqual(comparar._miles(2 ** 20), "1 048 576")
        self.assertTrue(comparar._miles(2 ** 200).startswith("≈ 1,6·10^60"))


if __name__ == "__main__":
    unittest.main()
