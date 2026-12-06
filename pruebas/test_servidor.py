"""Pruebas del servidor web (src/servidor.py), sin red: llaman a las
funciones api_* directamente.

Uso: python -m unittest discover -s pruebas
"""

import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import main  # noqa: E402
import servidor  # noqa: E402

CARPETA_CASOS = Path(__file__).resolve().parent / "casos"


def correr_main(ruta, salida):
    """Corre main.correr_caso sin imprimir y devuelve (fila, registro_json)."""
    with contextlib.redirect_stdout(io.StringIO()):
        fila = main.correr_caso(ruta, salida, detalle=False)
    registro = json.loads((salida / f"{fila['id']}.json").read_text(encoding="utf-8"))
    return fila, registro


class ConCarpetaTemporal(unittest.TestCase):
    """Cambia casos_web/ por una carpeta temporal para no ensuciar el repositorio."""

    def setUp(self):
        self.temporal = Path(tempfile.mkdtemp())
        self.subidos = self.temporal / "casos_web"
        self.salida = self.temporal / "resultados"
        self.salida.mkdir()
        self._original = servidor.CARPETA_SUBIDOS
        servidor.CARPETA_SUBIDOS = self.subidos
        self._resultados = servidor.CARPETA_RESULTADOS
        servidor.CARPETA_RESULTADOS = self.temporal / "resultados_web"

    def tearDown(self):
        servidor.CARPETA_SUBIDOS = self._original
        servidor.CARPETA_RESULTADOS = self._resultados
        shutil.rmtree(self.temporal, ignore_errors=True)


class TestResolverIgualQueMain(ConCarpetaTemporal):
    """Para cada caso de pruebas/casos/, /api/resolver da lo mismo que main.py."""

    def test_cada_caso(self):
        casos = sorted(CARPETA_CASOS.glob("*.json"))
        self.assertGreater(len(casos), 0)
        for ruta in casos:
            with self.subTest(caso=ruta.name):
                codigo, r = servidor.api_resolver("ejemplos", ruta.name)
                self.assertEqual(codigo, 200)
                json.dumps(r)   # todo debe ser serializable (sin Fraction)
                self.assertTrue(Path(r["log"]).is_file(), r.get("log_error"))   # log con formato de entrega
                self.assertTrue(r["log_correcto"])
                fila, registro = correr_main(ruta, self.salida)
                self.assertEqual(r["tipo"], fila.get("tipo", "aceleracion"))
                for clave in ("entrada", "resultado", "conteo", "verificacion", "tiempo_ms"):
                    self.assertIn(clave, r)
                getattr(self, f"_comparar_{r['tipo']}")(r, fila, registro)

    def _comparar_aceleracion(self, r, fila, registro):
        res = r["resultado"]
        self.assertEqual(res["etapas_aceleradas"], fila["etapas_aceleradas"])
        self.assertEqual(res["costo_usado"], fila["costo_usado"])
        self.assertEqual(res["duracion_final"], fila["duracion_final"])
        self.assertEqual(res["reduccion"], registro["reduccion"])
        self.assertEqual(res["traza"]["reconstruccion"], registro["traza"]["reconstruccion"])
        self.assertTrue(r["conteo"]["coincide"])
        n, B = len(r["entrada"]["etapas"]), r["entrada"]["B"]
        traza = res["traza"]
        if (n + 1) * (B + 1) <= servidor.MAX_CASILLAS_TABLA_WEB:
            self.assertTrue(traza["tabla_completa"])
            self.assertEqual(len(traza["tabla"]), n + 1)
            self.assertEqual(traza["tabla"][n][B], res["reduccion"])
        else:
            self.assertFalse(traza["tabla_completa"])
            self.assertNotIn("tabla", traza)
            self.assertEqual(len(traza["ultima_fila"]), B + 1)
            self.assertEqual(traza["ultima_fila"][B], res["reduccion"])
        if r["verificacion"] is not None:
            self.assertTrue(r["verificacion"]["coincide"])
            self.assertEqual(r["verificacion"]["reduccion_optima"], res["reduccion"])

    def _comparar_auditoria(self, r, fila, registro):
        res = r["resultado"]
        self.assertEqual(res["factible"], fila["factible"])
        if not fila["factible"]:
            self.assertEqual(res["faltantes"], registro["faltantes"])
            return
        self.assertEqual(res["elegidas"], fila["voraz"])
        self.assertEqual(res["tamano"], fila["tamano_voraz"])
        self.assertEqual(res["pasos"], registro["traza"])
        self.assertTrue(r["conteo"]["coincide"])
        if "optimo" in fila:
            self.assertEqual(r["verificacion"]["optimo"], fila["optimo"])
            self.assertEqual(r["verificacion"]["cota"]["cumple"], fila["cumple_cota"])
            self.assertAlmostEqual(r["verificacion"]["cota"]["razon"]["valor"], registro["razon"])
        if "voraz_ponderado" in fila:
            self.assertEqual(res["ponderado"]["elegidas"], fila["voraz_ponderado"])
            self.assertEqual(res["ponderado"]["costo_total"], fila["costo_voraz_ponderado"])
            self.assertTrue(r["conteo"]["ponderado"]["coincide"])
            if "costo_optimo_ponderado" in fila:
                self.assertEqual(r["verificacion"]["ponderado"]["costo_optimo"], fila["costo_optimo_ponderado"])

    def _comparar_combinado(self, r, fila, registro):
        e, v = r["resultado"]["exacta"], r["resultado"]["voraz"]
        self.assertEqual(e["estado"], fila["estado_exacta"])
        self.assertEqual(v["estado"], fila["estado_voraz"])
        self.assertEqual(e.get("a"), fila["a_exacta"])
        self.assertEqual(v.get("a"), fila["a_voraz"])
        self.assertEqual(e.get("duracion_final"), fila["duracion_final_exacta"])
        self.assertEqual(v.get("duracion_final"), fila["duracion_final_voraz"])
        self.assertEqual(e.get("etapas_aceleradas"), registro["exacta"].get("etapas_aceleradas"))
        self.assertEqual(v.get("etapas_aceleradas"), registro["voraz"].get("etapas_aceleradas"))
        self.assertEqual(r["resultado"]["perdida"], fila["perdida"])
        self.assertEqual(r["resultado"]["perdida_teorica_max"], fila["perdida_teorica_max"])
        self.assertTrue(r["conteo"]["coincide"])
        self.assertIsNot(r["veredicto"]["ok"], False)

    def _comparar_dag(self, r, fila, registro):
        res = r["resultado"]
        self.assertEqual(res["heuristica"]["aceleradas"], registro["heuristica"]["aceleradas"])
        self.assertEqual(res["heuristica"]["duracion"], fila["duracion_heuristica"])
        self.assertEqual(res["heuristica"]["duracion_original"], fila["duracion_original"])
        if fila["duracion_exacta"] is None:
            self.assertIsNone(res["exacto"])
        else:
            self.assertEqual(res["exacto"]["aceleradas"], registro["exacto"]["aceleradas"])
            self.assertEqual(res["exacto"]["duracion"], fila["duracion_exacta"])
        self.assertEqual(res["aristas"], r["entrada"]["aristas"])
        self.assertEqual(sorted(res["orden_topologico"]), sorted(e["id"] for e in r["entrada"]["etapas"]))
        # Duración de cada etapa y fin del flujo coherentes con la heurística.
        cron = res["etapas"]["heuristica"]
        self.assertEqual(max((x["fin"] for x in cron), default=0), res["heuristica"]["duracion"])
        for x, e in zip(cron, r["entrada"]["etapas"]):
            self.assertEqual(x["duracion"], e["t"] - e["d"] if x["acelerada"] else e["t"])
        self.assertTrue(r["conteo"]["coincide"])
        self.assertTrue(r["veredicto"]["ok"])


class TestGuardar(ConCarpetaTemporal):

    def test_caso_valido_se_guarda_y_aparece_en_el_historial(self):
        contenido = json.loads((CARPETA_CASOS / "ejemplo_tres_etapas.json").read_text(encoding="utf-8"))
        codigo, entrada = servidor.api_guardar({"nombre": "mio.json", "contenido": contenido})
        self.assertEqual(codigo, 201)
        self.assertRegex(entrada["archivo"], r"^\d{8}-\d{6}_.+\.json$")
        self.assertEqual(entrada["id"], contenido["id"])
        self.assertEqual(entrada["tipo"], "aceleracion")
        self.assertTrue((self.subidos / entrada["archivo"]).is_file())

        codigo, historial = servidor.api_listar()
        self.assertEqual(codigo, 200)
        self.assertEqual([e["archivo"] for e in historial["subidos"]], [entrada["archivo"]])
        self.assertEqual(len(historial["ejemplos"]), len(list(CARPETA_CASOS.glob("*.json"))))

        codigo, r = servidor.api_resolver("subidos", entrada["archivo"])
        self.assertEqual(codigo, 200)
        self.assertEqual(r["entrada"]["id"], contenido["id"])

    def test_dos_subidas_seguidas_no_se_pisan(self):
        contenido = {"id": "x", "B": 1, "etapas": [{"t": 2, "c": 1, "d": 1}]}
        _, a = servidor.api_guardar({"nombre": "a.json", "contenido": contenido})
        _, b = servidor.api_guardar({"nombre": "b.json", "contenido": contenido})
        self.assertNotEqual(a["archivo"], b["archivo"])
        self.assertEqual(len(list(self.subidos.glob("*.json"))), 2)

    def test_caso_invalido_da_400_y_no_se_guarda(self):
        invalido = {"id": "malo", "B": 5, "etapas": [{"t": 2, "c": 1, "d": 9}]}   # d > t
        codigo, cuerpo = servidor.api_guardar({"nombre": "malo.json", "contenido": invalido})
        self.assertEqual(codigo, 400)
        self.assertIn("d <= t", cuerpo["error"])
        self.assertEqual(list(self.subidos.glob("*")) if self.subidos.exists() else [], [])

    def test_cuerpo_mal_formado_da_400(self):
        for cuerpo in ([], {"contenido": {}}, {"nombre": "x.json"}, {"nombre": "x.json", "contenido": "texto"}):
            with self.subTest(cuerpo=cuerpo):
                codigo, _ = servidor.api_guardar(cuerpo)
                self.assertEqual(codigo, 400)
        self.assertFalse(self.subidos.exists() and any(self.subidos.iterdir()))


class TestNombres(ConCarpetaTemporal):

    def test_rutas_rechazadas(self):
        for nombre in ("../x", "../x.json", "..\\x.json", "sub/x.json", "/etc/passwd", "..", "", "C:x.json"):
            for origen in ("ejemplos", "subidos"):
                with self.subTest(nombre=nombre, origen=origen):
                    codigo, cuerpo = servidor.api_resolver(origen, nombre)
                    self.assertEqual(codigo, 400)
                    self.assertIn("error", cuerpo)

    def test_origen_desconocido(self):
        codigo, _ = servidor.api_resolver("otro", "ejemplo_tres_etapas.json")
        self.assertEqual(codigo, 400)

    def test_archivo_que_no_existe(self):
        codigo, _ = servidor.api_resolver("ejemplos", "no_existe.json")
        self.assertEqual(codigo, 404)


class TestAJson(unittest.TestCase):

    def test_fraccion(self):
        from fractions import Fraction
        self.assertEqual(servidor.a_json({1: Fraction(11, 6)}),
                         {"1": {"fraccion": "11/6", "valor": 11 / 6}})


if __name__ == "__main__":
    unittest.main()
