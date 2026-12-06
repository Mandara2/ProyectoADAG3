"""Pruebas de los logs con formato de entrega (src/bitacora.py y main.py --entrega).

Uso: python -m unittest discover -s pruebas
"""

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import bitacora  # noqa: E402
from lectura import leer_cualquiera  # noqa: E402

CASOS = RAIZ / "pruebas" / "casos"
SECCIONES = ["[1] ENTRADA", "[2] RESULTADO", "[3] TRAZA", "[4] EFICIENCIA", "[5] VERIFICACIÓN", "[6] VEREDICTO"]


def correr(*argumentos):
    """python src/main.py ... (como lo corre el grupo). Devuelve la salida de texto."""
    entorno = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    r = subprocess.run([sys.executable, str(RAIZ / "src" / "main.py"), *map(str, argumentos)], cwd=RAIZ,
                       capture_output=True, text=True, encoding="utf-8", env=entorno, timeout=300)
    if r.returncode != 0:
        raise AssertionError(r.stdout + r.stderr)
    return r.stdout


class ConSalida(unittest.TestCase):
    def setUp(self):
        self.salida = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.salida, ignore_errors=True)

    def logs(self):
        return sorted(p for p in (self.salida / "logs").glob("*.log") if not p.name.endswith("_resumen.log"))

    def historial(self):
        with open(self.salida / "historial.csv", encoding="utf-8", newline="") as archivo:
            return list(csv.DictReader(archivo))


class FormatoDelLog(ConSalida):

    def test_un_caso_de_cada_tipo(self):
        esperados = {"ejemplo_tres_etapas": "Aceleración", "auditoria_ejemplo": "Auditoría",
                     "ponderada_voraz_falla": "Ponderada", "combinado_con_perdida": "Presupuesto conjunto",
                     "dag_ramas": "Paralelo sin cruce", "monitor_g3_variante_4": "Paralelo con cruces"}
        for nombre, tipo in esperados.items():
            correr(CASOS / f"{nombre}.json", self.salida)
        logs = self.logs()
        self.assertEqual(len(logs), len(esperados))
        for log in logs:
            texto = log.read_text(encoding="utf-8")
            with self.subTest(log=log.name):
                self.assertRegex(log.name, r"^\d{8}-\d{6}_.+\.log$")
                self.assertTrue(log.with_suffix(".json").is_file())
                lineas = texto.splitlines()
                self.assertTrue(all(len(linea) <= 80 for linea in lineas), [l for l in lineas if len(l) > 80])
                self.assertEqual(lineas[0], "=" * 80)
                self.assertTrue(lineas[1].startswith("PROYECTO RUTA · G3 · ADAG 2026-B"))
                cabecera = lineas[:lineas.index("=" * 80, 1)]
                self.assertTrue(any(l.startswith("Caso: ") and "Tipo: " in l for l in cabecera))
                self.assertTrue(any(l.startswith("Archivo: pruebas/casos/") for l in cabecera))
                self.assertTrue(any(l.startswith("Formato: ") or "   Formato: " in l for l in cabecera))
                self.assertTrue(any(re.match(r"^Versión: .+   Python: .+   Semilla: .+$", l) for l in cabecera))
                posiciones = [texto.index(s) for s in SECCIONES]
                self.assertEqual(posiciones, sorted(posiciones))
                self.assertIn("CORRECTO", texto.split("[6] VEREDICTO")[1])
                self.assertIn("mediana de 7", texto)
                self.assertIn("tracemalloc", texto)
                registro = json.loads(log.with_suffix(".json").read_text(encoding="utf-8"))
                self.assertIn(registro["tipo"], esperados.values())
                self.assertTrue(registro["eficiencia"]["coincide_formula"])
                self.assertEqual(registro["veredicto"], "CORRECTO")
        tipos = {json.loads(l.with_suffix(".json").read_text(encoding="utf-8"))["id"]:
                 json.loads(l.with_suffix(".json").read_text(encoding="utf-8"))["tipo"] for l in logs}
        self.assertEqual(tipos["variante_4"], "Paralelo con cruces")
        self.assertEqual(tipos["dag_ramas"], "Paralelo sin cruce")
        self.assertEqual(tipos["ponderada_voraz_falla"], "Ponderada")

    def test_historial(self):
        correr(CASOS / "ejemplo_tres_etapas.json", self.salida)
        correr(CASOS / "dag_cadena_igual_parte1.json", self.salida)
        filas = self.historial()
        self.assertEqual(len(filas), 2)
        self.assertEqual(list(filas[0].keys()), bitacora.COLUMNAS_HISTORIAL)
        self.assertEqual(filas[0]["coincide_formula"], "sí")
        self.assertEqual(filas[0]["coincide_control"], "no aplica")
        self.assertEqual(filas[1]["coincide_control"], "sí")       # cadena = mochila (guía)
        self.assertRegex(filas[0]["tiempo_ms"], r"^\d+\.\d{4}$")

    def test_ponderada_cita_chvatal_y_guarda_la_traza(self):
        correr(CASOS / "ponderada_voraz_falla.json", self.salida)
        log = self.logs()[0]
        texto = log.read_text(encoding="utf-8")
        self.assertIn("Chvátal 1979", texto)
        self.assertIn("H(", texto)
        self.assertIn("Sin costos el voraz elegía", texto)
        registro = json.loads(log.with_suffix(".json").read_text(encoding="utf-8"))
        self.assertGreater(len(registro["traza"]), 0)
        self.assertIn("razones", registro["traza"][0])

    def test_conjunto_reporta_la_perdida(self):
        correr(CASOS / "combinado_con_perdida.json", self.salida)
        texto = self.logs()[0].read_text(encoding="utf-8")
        self.assertIn("Pérdida = DP[n][B−a*] − DP[n][B−aᵥ]", texto)
        self.assertIn("tope teórico", texto)


class CarpetaYEntrega(ConSalida):

    def test_carpeta_con_entrega(self):
        salida = correr(CASOS, self.salida, "--entrega")
        n = len(list(CASOS.glob("*.json")))
        self.assertEqual(len(self.logs()), n)
        self.assertEqual(len(self.historial()), n)
        resumenes = list((self.salida / "logs").glob("*_resumen.log"))
        self.assertEqual(len(resumenes), 1)
        self.assertIn(f"Correctos: {n} de {n}.", resumenes[0].read_text(encoding="utf-8"))
        entregas = [p for p in self.salida.glob("entrega_*") if p.is_dir()]
        self.assertEqual(len(entregas), 1)
        dentro = {p.name for p in entregas[0].iterdir()}
        self.assertIn("historial.csv", dentro)
        self.assertEqual(sum(1 for x in dentro if x.endswith(".json")), n)
        self.assertEqual(sum(1 for x in dentro if x.endswith(".log")), n + 1)
        zip_ruta = entregas[0].with_suffix(".zip")
        self.assertTrue(zip_ruta.is_file())
        with zipfile.ZipFile(zip_ruta) as z:
            self.assertEqual(len(z.namelist()), len(dentro))
        self.assertIn("Zip listo para enviar", salida)

    def test_lote_y_monitor_completo(self):
        correr(RAIZ / "casos_demo" / "lote_mixto_demo.json", self.salida)
        formatos = [json.loads(p.with_suffix(".json").read_text(encoding="utf-8"))["formato"] for p in self.logs()]
        self.assertTrue(formatos)
        self.assertTrue(all(re.match(r"^lote #\d+", f) for f in formatos), formatos)
        self.assertTrue(list((self.salida / "logs").glob("*_resumen.log")))


class Medicion(unittest.TestCase):

    def test_medir_no_cambia_el_conteo(self):
        tipo, datos = leer_cualquiera(CASOS / "ejemplo_tres_etapas.json")
        inf = bitacora.construir_informe(tipo, datos, "aceleracion")
        self.assertTrue(inf.coincide_formula)
        self.assertGreaterEqual(bitacora.medir_tiempo(inf.funcion_medida), 0)
        self.assertGreater(bitacora.medir_memoria(inf.funcion_medida), 0)
        self.assertTrue(bitacora.construir_informe(tipo, datos, "aceleracion").coincide_formula)

    def test_cruces(self):
        self.assertFalse(bitacora.tiene_cruces({"aristas": [["A", "B"], ["A", "C"], ["B", "C"], ["C", "D"]]}))
        self.assertTrue(bitacora.tiene_cruces({"aristas": [["A", "B"], ["A", "C"], ["B", "D"], ["C", "E"],
                                                           ["B", "E"], ["C", "D"], ["E", "F"], ["D", "F"]]}))


if __name__ == "__main__":
    unittest.main()
