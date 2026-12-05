"""Pruebas de la Parte 2 (cobertura mínima de auditoría).

Uso: python -m unittest discover -s pruebas
"""

import json
import random
import sys
import unittest
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from auditoria import (  # noqa: E402
    NoFactible,
    armonico,
    contar_voraz_por_linea,
    cota,
    es_cobertura,
    factibilidad,
    formula_voraz,
    fuerza_bruta,
    voraz,
)
from lectura import (  # noqa: E402
    CasoInvalido,
    leer_auditoria,
    leer_cualquiera,
    listar_casos,
    validar_auditoria,
)

CARPETA_CASOS = Path(__file__).resolve().parent / "casos"


def caso(nombre):
    _, categorias, interacciones = leer_auditoria(CARPETA_CASOS / f"{nombre}.json")
    return categorias, interacciones


def caso_aleatorio(rng, max_n=10, max_r=10):
    """Caso factible: cada interacción cubre un subconjunto al azar y cada
    categoría que quedó sin cubrir se le agrega a una interacción al azar."""
    n = rng.randint(1, max_n)
    r = rng.randint(0, max_r)
    categorias = [f"c{i}" for i in range(r)]
    cubre = [set(rng.sample(categorias, rng.randint(0, r))) for _ in range(n)]
    for c in categorias:
        if not any(c in s for s in cubre):
            cubre[rng.randrange(n)].add(c)
    interacciones = [{"id": f"I{j + 1}", "cubre": [c for c in categorias if c in s]}
                     for j, s in enumerate(cubre)]
    return categorias, interacciones


class CasosDeAuditoria(unittest.TestCase):
    def test_ejemplo(self):
        cats, inters = caso("auditoria_ejemplo")
        r = voraz(cats, inters)
        self.assertEqual(r["elegidas"], ["I1", "I4"])
        self.assertEqual(r["pasos"][0]["aportes"], {"I1": 3, "I2": 2, "I3": 2, "I4": 2, "I5": 1})
        self.assertEqual(r["pasos"][1]["faltan"], ["A", "T"])
        self.assertEqual(fuerza_bruta(cats, inters)["optimo"], 2)

    def test_voraz_falla_ana_beto_caro(self):
        cats, inters = caso("auditoria_voraz_falla")
        r = voraz(cats, inters)
        self.assertEqual(r["elegidas"], ["Caro", "Ana", "Beto"])
        self.assertTrue(r["pasos"][1]["empate"])
        self.assertEqual(r["pasos"][1]["empatadas"], ["Beto"])
        fb = fuerza_bruta(cats, inters)
        self.assertEqual((fb["optimo"], fb["elegidas"]), (2, ["Ana", "Beto"]))
        c = cota(inters, 3, 2)
        self.assertEqual(c["d"], 4)
        self.assertEqual(c["H_d"], Fraction(25, 12))
        self.assertEqual(c["razon"], Fraction(3, 2))
        self.assertTrue(c["cumple"])

    def test_no_factible_reporta_T(self):
        cats, inters = caso("auditoria_no_factible")
        self.assertEqual(factibilidad(cats, inters), ["T"])
        self.assertIsNone(fuerza_bruta(cats, inters))
        with self.assertRaises(NoFactible):
            voraz(cats, inters)
        with self.assertRaises(NoFactible):
            contar_voraz_por_linea(cats, inters)

    def test_una_cubre_todo(self):
        cats, inters = caso("auditoria_borde_una_cubre_todo")
        self.assertEqual(voraz(cats, inters)["elegidas"], ["I2"])
        self.assertEqual(fuerza_bruta(cats, inters)["optimo"], 1)

    def test_sin_categorias(self):
        r = voraz([], [{"id": "I1", "cubre": []}])
        self.assertEqual(r["elegidas"], [])
        self.assertEqual(fuerza_bruta([], [{"id": "I1", "cubre": []}])["optimo"], 0)

    def test_esperado_de_cada_caso(self):
        con_esperado = 0
        for ruta in sorted(CARPETA_CASOS.glob("auditoria_*.json")):
            esperado = json.loads(ruta.read_text(encoding="utf-8"))["esperado"]
            _, cats, inters = leer_auditoria(ruta)
            with self.subTest(caso=ruta.name):
                con_esperado += 1
                faltantes = factibilidad(cats, inters)
                self.assertEqual(not faltantes, esperado["factible"])
                if not esperado["factible"]:
                    self.assertEqual(faltantes, esperado["faltantes"])
                    continue
                self.assertEqual(voraz(cats, inters)["elegidas"], esperado["voraz"])
                self.assertEqual(fuerza_bruta(cats, inters)["optimo"], esperado["optimo"])
                self.assertTrue(contar_voraz_por_linea(cats, inters)["coincide"])
        self.assertEqual(con_esperado, 4)


class ConteoDelVoraz(unittest.TestCase):
    def test_formula_en_500_casos_aleatorios(self):
        rng = random.Random(5050)
        for _ in range(500):
            cats, inters = caso_aleatorio(rng, max_n=15, max_r=15)
            n, r = len(inters), len(cats)
            conteo = contar_voraz_por_linea(cats, inters)
            q = conteo["cantidades"]
            k = q["k"]
            with self.subTest(n=n, r=r):
                self.assertEqual(conteo["total"], formula_voraz(n, r, **q))
                self.assertEqual(q["N"], k * n - k * (k - 1) // 2)
                self.assertTrue(conteo["coincide"])
                self.assertEqual(k, len(voraz(cats, inters)["elegidas"]))
                self.assertLessEqual(k, min(n, r))

    def test_ejemplo_a_mano(self):
        cats, inters = caso("auditoria_ejemplo")
        q = contar_voraz_por_linea(cats, inters)["cantidades"]
        # Vuelta 1: 5 revisadas, 3+2+2+2+1 = 10 categorías; vuelta 2: 4 revisadas, 2+2+2+1 = 7.
        self.assertEqual((q["k"], q["N"], q["P"], q["S"]), (2, 9, 17, 5))


class CotaDelVoraz(unittest.TestCase):
    def test_razon_y_cobertura_en_300_casos(self):
        rng = random.Random(3030)
        for _ in range(300):
            cats, inters = caso_aleatorio(rng, max_n=10, max_r=10)
            elegidas = voraz(cats, inters)["elegidas"]
            fb = fuerza_bruta(cats, inters)
            c = cota(inters, len(elegidas), fb["optimo"])
            with self.subTest(n=len(inters), r=len(cats)):
                self.assertTrue(es_cobertura(cats, inters, elegidas))
                self.assertTrue(es_cobertura(cats, inters, fb["elegidas"]))
                self.assertGreaterEqual(len(elegidas), fb["optimo"])
                self.assertTrue(c["cumple"])
                if fb["optimo"]:
                    self.assertLessEqual(Fraction(len(elegidas), fb["optimo"]), max(armonico(c["d"]), 1))

    def test_armonico(self):
        self.assertEqual(armonico(1), 1)
        self.assertEqual(armonico(3), Fraction(11, 6))
        self.assertEqual(armonico(4), Fraction(25, 12))


class LecturaDeAuditoria(unittest.TestCase):
    def test_caso_sin_tipo_es_de_aceleracion(self):
        tipo, datos = leer_cualquiera(CARPETA_CASOS / "ejemplo_tres_etapas.json")
        self.assertEqual(tipo, "aceleracion")
        self.assertEqual(datos[1], 10)

    def test_caso_de_auditoria(self):
        tipo, (id_caso, cats, inters) = leer_cualquiera(CARPETA_CASOS / "auditoria_ejemplo.json")
        self.assertEqual((tipo, id_caso, len(cats), len(inters)), ("auditoria", "auditoria_ejemplo", 5, 5))

    def test_listar_separa_los_tipos(self):
        solo_aceleracion = listar_casos(CARPETA_CASOS)
        todos = listar_casos(CARPETA_CASOS, incluir_auditoria=True)
        # El tipo lo decide lectura (los casos del monitor no traen el campo "tipo").
        de_auditoria = [r for r in todos if leer_cualquiera(r)[0] in ("auditoria", "combinado", "dag")]
        self.assertGreaterEqual(len(de_auditoria), 4)
        self.assertFalse(any(r in solo_aceleracion for r in de_auditoria))
        self.assertEqual(len(todos) - len(solo_aceleracion), len(de_auditoria))

    def test_categoria_desconocida(self):
        with self.assertRaises(CasoInvalido):
            validar_auditoria({"id": "x", "tipo": "auditoria", "categorias": ["S"],
                               "interacciones": [{"id": "I1", "cubre": ["Z"]}]})

    def test_id_repetido(self):
        with self.assertRaises(CasoInvalido):
            validar_auditoria({"id": "x", "tipo": "auditoria", "categorias": ["S"],
                               "interacciones": [{"id": "I1", "cubre": ["S"]}, {"id": "I1", "cubre": []}]})

    def test_tipo_desconocido(self):
        from lectura import tipo_de_caso

        with self.assertRaises(CasoInvalido):
            tipo_de_caso({"id": "x", "tipo": "otro"})


def con_costos(rng, interacciones, max_costo=20):
    return [dict(inter, costo=rng.randint(0, max_costo)) for inter in interacciones]


class VariantePonderada(unittest.TestCase):
    def test_ponderada_ejemplo(self):
        from auditoria import fuerza_bruta_ponderada, voraz_ponderado

        cats, inters = caso("ponderada_ejemplo")
        r = voraz_ponderado(cats, inters)
        self.assertEqual((r["elegidas"], r["costo_total"]), (["I2", "I3", "I5"], 5))
        self.assertEqual(r["pasos"][0]["razones"], {"I1": "6/3", "I2": "2/2", "I3": "2/2", "I4": "5/2", "I5": "1/1"})
        self.assertEqual(r["pasos"][0]["empatadas"], ["I3", "I5"])
        self.assertEqual(fuerza_bruta_ponderada(cats, inters)["costo_optimo"], 5)
        costo = {i["id"]: i["costo"] for i in inters}
        self.assertEqual(sum(costo[i] for i in voraz(cats, inters)["elegidas"]), 11)

    def test_ponderada_voraz_falla(self):
        from auditoria import cota_ponderada, fuerza_bruta_ponderada, voraz_ponderado

        cats, inters = caso("ponderada_voraz_falla")
        r = voraz_ponderado(cats, inters)
        self.assertEqual((r["elegidas"], r["costo_total"]), (["Y", "W"], 45))
        fb = fuerza_bruta_ponderada(cats, inters)
        self.assertEqual((fb["costo_optimo"], fb["elegidas"]), (44, ["X"]))
        c = cota_ponderada(inters, 45, 44)
        self.assertEqual((c["d"], c["razon"]), (4, Fraction(45, 44)))
        self.assertTrue(c["cumple"])

    def test_esperado_de_los_casos_ponderados(self):
        from auditoria import contar_ponderado_por_linea, fuerza_bruta_ponderada, voraz_ponderado

        rutas = sorted(CARPETA_CASOS.glob("ponderada_*.json"))
        self.assertEqual(len(rutas), 2)
        for ruta in rutas:
            esperado = json.loads(ruta.read_text(encoding="utf-8"))["esperado"]
            _, cats, inters = leer_auditoria(ruta)
            with self.subTest(caso=ruta.name):
                r = voraz_ponderado(cats, inters)
                self.assertEqual(r["elegidas"], esperado["voraz_ponderado"])
                self.assertEqual(r["costo_total"], esperado["costo_voraz"])
                self.assertEqual(fuerza_bruta_ponderada(cats, inters)["costo_optimo"], esperado["costo_optimo"])
                self.assertEqual(voraz(cats, inters)["elegidas"], esperado["voraz"])
                self.assertTrue(contar_ponderado_por_linea(cats, inters)["coincide"])

    def test_cota_en_300_casos_con_costos(self):
        from auditoria import cota_ponderada, fuerza_bruta_ponderada, voraz_ponderado

        rng = random.Random(6060)
        for _ in range(300):
            cats, inters = caso_aleatorio(rng, max_n=10, max_r=10)
            inters = con_costos(rng, inters)
            r = voraz_ponderado(cats, inters)
            fb = fuerza_bruta_ponderada(cats, inters)
            c = cota_ponderada(inters, r["costo_total"], fb["costo_optimo"])
            with self.subTest(n=len(inters), r=len(cats)):
                self.assertTrue(es_cobertura(cats, inters, r["elegidas"]))
                self.assertTrue(es_cobertura(cats, inters, fb["elegidas"]))
                self.assertGreaterEqual(r["costo_total"], fb["costo_optimo"])
                self.assertLessEqual(r["costo_total"], max(c["H_d"], 1) * fb["costo_optimo"])
                self.assertTrue(c["cumple"])

    def test_conteo_en_500_casos_con_costos(self):
        from auditoria import contar_ponderado_por_linea, voraz_ponderado

        rng = random.Random(7070)
        for _ in range(500):
            cats, inters = caso_aleatorio(rng, max_n=15, max_r=15)
            inters = con_costos(rng, inters)
            n, r = len(inters), len(cats)
            conteo = contar_ponderado_por_linea(cats, inters)
            q = conteo["cantidades"]
            k = q["k"]
            with self.subTest(n=n, r=r):
                self.assertEqual(conteo["total"], formula_voraz(n, r, **q))
                self.assertEqual(q["N"], k * n - k * (k - 1) // 2)
                self.assertTrue(conteo["coincide"])
                self.assertEqual(k, len(voraz_ponderado(cats, inters)["elegidas"]))

    def test_costos_iguales_es_el_voraz_sin_costos(self):
        from auditoria import voraz_ponderado

        rng = random.Random(8080)
        for _ in range(200):
            cats, inters = caso_aleatorio(rng)
            iguales = [dict(i, costo=7) for i in inters]
            self.assertEqual(voraz_ponderado(cats, iguales)["elegidas"], voraz(cats, inters)["elegidas"])

    def test_fuerza_bruta_ponderada_contra_enumeracion(self):
        from itertools import combinations

        from auditoria import fuerza_bruta_ponderada

        rng = random.Random(9090)
        for _ in range(100):
            cats, inters = caso_aleatorio(rng, max_n=8, max_r=8)
            inters = con_costos(rng, inters)
            mejor = min(
                sum(inters[j]["costo"] for j in g)
                for t in range(len(inters) + 1)
                for g in combinations(range(len(inters)), t)
                if es_cobertura(cats, inters, [inters[j]["id"] for j in g])
            )
            self.assertEqual(fuerza_bruta_ponderada(cats, inters)["costo_optimo"], mejor)

    def test_validacion_del_costo(self):
        base = {"id": "x", "tipo": "auditoria", "categorias": ["S"]}
        with self.assertRaises(CasoInvalido):
            validar_auditoria(dict(base, interacciones=[{"id": "I1", "cubre": ["S"], "costo": -1}]))
        with self.assertRaises(CasoInvalido):
            validar_auditoria(dict(base, interacciones=[{"id": "I1", "cubre": ["S"], "costo": 2},
                                                        {"id": "I2", "cubre": ["S"]}]))
        _, _, inters = validar_auditoria(dict(base, interacciones=[{"id": "I1", "cubre": ["S"], "costo": 3}]))
        self.assertEqual(inters[0]["costo"], 3)


if __name__ == "__main__":
    unittest.main()
