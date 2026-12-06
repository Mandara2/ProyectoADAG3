"""Pruebas de la lectura del formato de los casos del monitor (lectura.py).

Los archivos pruebas/casos/monitor_g3_variante_*.json son copias sin cambios
de data-segunda-entrega.zip (carpeta g3). Los valores esperados se calcularon
con fuerza bruta (auditoría y presupuesto conjunto) y con el exacto (dag).

Uso: python -m unittest discover -s pruebas
"""

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from auditoria import fuerza_bruta_ponderada, voraz_ponderado  # noqa: E402
from combinado import comparar, fuerza_bruta_conjunta  # noqa: E402
from dag import dag_exacto, dag_heuristica  # noqa: E402
from lectura import (  # noqa: E402
    CasoInvalido,
    convertir_monitor,
    es_formato_monitor,
    leer_cualquiera,
    listar_casos,
)

CARPETA_CASOS = Path(__file__).resolve().parent / "casos"
RAIZ = Path(__file__).resolve().parent.parent


def ruta(n):
    return CARPETA_CASOS / f"monitor_g3_variante_{n}.json"


def crudo(n):
    return json.loads(ruta(n).read_text(encoding="utf-8"))


def leer_dict(datos):
    """Escribe el dict en un temporal y lo lee con leer_cualquiera."""
    with tempfile.TemporaryDirectory() as carpeta:
        archivo = Path(carpeta) / "caso.json"
        archivo.write_text(json.dumps(datos), encoding="utf-8")
        return leer_cualquiera(archivo)


class Deteccion(unittest.TestCase):

    def test_reconoce_el_formato(self):
        for n in range(1, 5):
            self.assertTrue(es_formato_monitor(crudo(n)))
        propio = json.loads((CARPETA_CASOS / "ejemplo_tres_etapas.json").read_text(encoding="utf-8"))
        self.assertFalse(es_formato_monitor(propio))

    def test_tipo_de_cada_variante(self):
        tipos = {1: "auditoria", 2: "combinado", 3: "dag", 4: "dag"}
        for n, tipo in tipos.items():
            with self.subTest(variante=n):
                self.assertEqual(leer_cualquiera(ruta(n))[0], tipo)

    def test_listar_casos_no_los_toma_como_aceleracion(self):
        solo = listar_casos(CARPETA_CASOS)
        todos = listar_casos(CARPETA_CASOS, incluir_auditoria=True)
        for n in range(1, 5):
            self.assertNotIn(ruta(n), solo)
            self.assertIn(ruta(n), todos)


class Conversion(unittest.TestCase):

    def test_auditoria_ponderada(self):
        tipo, (id_caso, cats, inters) = leer_cualquiera(ruta(1))
        self.assertEqual(id_caso, "variante_1")
        self.assertEqual(cats, [f"R{i}" for i in range(1, 9)])
        self.assertEqual(len(inters), 10)
        self.assertEqual(inters[0], {"id": "E01", "cubre": ["R1", "R2", "R3"], "costo": 4})
        r = voraz_ponderado(cats, inters)
        self.assertEqual(r["elegidas"], ["E03", "E01", "E05", "E09"])
        self.assertEqual(r["costo_total"], 14)
        fb = fuerza_bruta_ponderada(cats, inters)
        self.assertEqual(fb["costo_optimo"], 13)
        self.assertEqual(fb["elegidas"], ["E01", "E05", "E06"])

    def test_presupuesto_conjunto(self):
        _, caso = leer_cualquiera(ruta(2))
        self.assertEqual(caso["B"], 30)
        self.assertEqual(caso["etapas"][0], {"t": 12, "c": 4, "d": 5})
        r = comparar(caso)
        # El LEEME del monitor: el voraz cuesta más que la cobertura mínima.
        self.assertEqual(r["exacta"]["a"], 7)
        self.assertEqual(r["voraz"]["a"], 10)
        self.assertEqual(r["exacta"]["duracion_final"], 89)
        self.assertEqual(r["voraz"]["duracion_final"], 93)
        self.assertEqual(r["perdida"], 4)
        self.assertEqual(fuerza_bruta_conjunta(caso)["reduccion"], r["exacta"]["reduccion"])

    def test_paralelo_sin_cruce(self):
        _, caso = leer_cualquiera(ruta(3))
        self.assertEqual(caso["B"], 20)
        self.assertEqual(len(caso["aristas"]), 11)
        self.assertEqual(caso["etapas"][0], {"id": "E01", "t": 10, "c": 4, "d": 3})
        e = dag_exacto(caso)
        self.assertEqual(e["duracion_original"], 69)
        self.assertEqual(e["duracion"], 48)
        self.assertLessEqual(e["duracion"], dag_heuristica(caso)["duracion"])

    def test_paralelo_con_cruces(self):
        _, caso = leer_cualquiera(ruta(4))
        self.assertEqual(caso["B"], 24)
        self.assertEqual(len(caso["aristas"]), 16)
        e = dag_exacto(caso)
        self.assertEqual(e["duracion_original"], 75)
        self.assertEqual(e["duracion"], 49)

    def test_sin_variante_es_aceleracion_en_cadena(self):
        datos = crudo(2)
        del datos["parametros"]["variante"]
        datos["parametros"]["presupuesto_aceleracion_B"] = 10
        tipo, (id_caso, B, etapas) = leer_dict(datos)
        self.assertEqual((tipo, id_caso, B, len(etapas)), ("aceleracion", "variante_2", 10, 10))

    @unittest.skipUnless((RAIZ / "casos" / "entrada_G3_mochila_20_nodos.json").exists(),
                         "el caso de la primera entrega no está en el repositorio")
    def test_caso_de_la_primera_entrega(self):
        tipo, (_, B, etapas) = leer_cualquiera(RAIZ / "casos" / "entrada_G3_mochila_20_nodos.json")
        self.assertEqual((tipo, B, len(etapas)), ("aceleracion", 72, 20))


class Errores(unittest.TestCase):

    def test_variante_desconocida(self):
        datos = crudo(1)
        datos["parametros"]["variante"] = "otra_cosa"
        with self.assertRaisesRegex(CasoInvalido, "variante desconocida"):
            convertir_monitor(datos)

    def test_falta_un_campo_de_etapa(self):
        datos = crudo(3)
        del datos["etapas"][4]["costo_aceleracion"]
        with self.assertRaisesRegex(CasoInvalido, "E05 le falta 'costo_aceleracion'"):
            leer_dict(datos)

    def test_falta_el_presupuesto(self):
        datos = crudo(2)
        del datos["parametros"]["presupuesto_conjunto_aceleracion_y_auditoria"]
        with self.assertRaisesRegex(CasoInvalido, "presupuesto_conjunto_aceleracion_y_auditoria"):
            leer_dict(datos)

    def test_presupuesto_conjunto_exige_cadena(self):
        datos = crudo(2)
        datos["flujo"][0] = {"origen": "E01", "destino": "E03"}
        with self.assertRaisesRegex(CasoInvalido, "no es la cadena"):
            leer_dict(datos)

    def test_d_mayor_que_t_lo_valida_lectura(self):
        datos = crudo(3)
        datos["etapas"][0]["reduccion_tiempo_si_acelera"] = 99
        with self.assertRaisesRegex(CasoInvalido, "d <= t"):
            leer_dict(datos)

    def test_ciclo_en_el_flujo(self):
        datos = crudo(4)
        datos["flujo"].append({"origen": "E10", "destino": "E01"})
        with self.assertRaisesRegex(CasoInvalido, "ciclo"):
            leer_dict(datos)

    def test_riesgo_que_no_existe(self):
        datos = copy.deepcopy(crudo(1))
        datos["etapas"][0]["riesgos_cubiertos_auditoria_completa"] = ["R99"]
        with self.assertRaisesRegex(CasoInvalido, "R99"):
            leer_dict(datos)


class ServidorAceptaElFormato(unittest.TestCase):

    def test_api_guardar_y_resolver(self):
        import servidor
        original, resultados = servidor.CARPETA_SUBIDOS, servidor.CARPETA_RESULTADOS
        with tempfile.TemporaryDirectory() as carpeta:
            servidor.CARPETA_SUBIDOS = Path(carpeta) / "subidos"
            servidor.CARPETA_RESULTADOS = Path(carpeta) / "resultados"
            try:
                codigo, entrada = servidor.api_guardar({"nombre": "variante_2.json", "contenido": crudo(2)})
                self.assertEqual(codigo, 201)
                self.assertEqual((entrada["id"], entrada["tipo"]), ("variante_2", "combinado"))
                codigo, r = servidor.api_resolver("subidos", entrada["archivo"])
                self.assertEqual(codigo, 200)
                self.assertEqual(r["resultado"]["perdida"], 4)
            finally:
                servidor.CARPETA_SUBIDOS, servidor.CARPETA_RESULTADOS = original, resultados


if __name__ == "__main__":
    unittest.main()
