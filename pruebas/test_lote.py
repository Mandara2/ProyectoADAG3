"""Pruebas de la subida de casos en varios formatos y en lotes (POST /api/casos).

Llaman a servidor.api_guardar directamente, sin red, y guardan en una carpeta
temporal en lugar de casos_web/.

Uso: python -m unittest discover -s pruebas
"""

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import servidor  # noqa: E402
from lectura import leer_cualquiera  # noqa: E402

CASOS = RAIZ / "pruebas" / "casos"
MONITOR_COMPLETO = RAIZ / "casos" / "entrada_G3_mochila_20_nodos.json"
# El caso base del monitor no se versiona (.gitignore): sin él, estas pruebas se saltan.
sin_monitor = unittest.skipUnless(MONITOR_COMPLETO.is_file(),
                                  f"falta {MONITOR_COMPLETO.name} en casos/ (no se versiona; ver casos/LEEME.md)")


def cargar(ruta):
    return json.loads(Path(ruta).read_text(encoding="utf-8"))


class ConCarpetaTemporal(unittest.TestCase):

    def setUp(self):
        self.temporal = Path(tempfile.mkdtemp())
        self.subidos = self.temporal / "casos_web"
        self._original = servidor.CARPETA_SUBIDOS
        servidor.CARPETA_SUBIDOS = self.subidos
        self._resultados = servidor.CARPETA_RESULTADOS
        servidor.CARPETA_RESULTADOS = self.temporal / "resultados_web"

    def tearDown(self):
        servidor.CARPETA_SUBIDOS = self._original
        servidor.CARPETA_RESULTADOS = self._resultados
        shutil.rmtree(self.temporal, ignore_errors=True)

    def guardados_en_disco(self):
        return sorted(self.subidos.glob("*.json")) if self.subidos.exists() else []


class FormatoPropio(ConCarpetaTemporal):
    """a) Un caso en formato propio, como antes."""

    def test_un_caso_propio(self):
        codigo, r = servidor.api_guardar({"nombre": "tres.json", "contenido": cargar(CASOS / "ejemplo_tres_etapas.json")})
        self.assertEqual(codigo, 201)
        self.assertEqual(r["formato"], "propio")
        self.assertEqual(len(r["guardados"]), 1)
        self.assertEqual(r["fallidos"], [])
        g = r["guardados"][0]
        self.assertEqual((g["tipo"], g["pestana"]), ("aceleracion", "acelerar"))
        self.assertRegex(g["archivo"], r"^\d{8}-\d{6}_tres_aceleracion\.json$")
        self.assertEqual(r["archivo"], g["archivo"])          # compatibilidad: también arriba
        self.assertEqual(len(self.guardados_en_disco()), 1)

    def test_pestana_de_cada_tipo(self):
        esperado = {"auditoria_ejemplo.json": "auditar", "ponderada_ejemplo.json": "ponderada",
                    "combinado_con_perdida.json": "conjunto", "dag_ramas.json": "paralelo"}
        for archivo, pestana in esperado.items():
            with self.subTest(archivo=archivo):
                codigo, r = servidor.api_guardar({"nombre": archivo, "contenido": cargar(CASOS / archivo)})
                self.assertEqual(codigo, 201)
                self.assertEqual(r["guardados"][0]["pestana"], pestana)

    def test_texto_igual_que_contenido(self):
        texto = (CASOS / "ejemplo_tres_etapas.json").read_text(encoding="utf-8")
        codigo, r = servidor.api_guardar({"nombre": "tres.json", "texto": texto})
        self.assertEqual(codigo, 201)
        self.assertEqual(r["guardados"][0]["tipo"], "aceleracion")


class MonitorConVariante(ConCarpetaTemporal):
    """b) Un caso del monitor con parametros.variante, como antes (vía lectura)."""

    def test_cada_variante(self):
        esperado = {1: "ponderada", 2: "conjunto", 3: "paralelo", 4: "paralelo"}
        for n, pestana in esperado.items():
            with self.subTest(variante=n):
                archivo = CASOS / f"monitor_g3_variante_{n}.json"
                codigo, r = servidor.api_guardar({"nombre": archivo.name, "contenido": cargar(archivo)})
                self.assertEqual(codigo, 201)
                self.assertEqual(r["formato"], "monitor con variante")
                self.assertEqual(len(r["guardados"]), 1)
                self.assertEqual(r["guardados"][0]["pestana"], pestana)
                # Lo guardado se lee igual que el original.
                guardado = self.subidos / r["guardados"][0]["archivo"]
                self.assertEqual(leer_cualquiera(guardado), leer_cualquiera(archivo))


@sin_monitor
class MonitorCompleto(ConCarpetaTemporal):
    """c) Un archivo del monitor sin variante: sale un caso por problema."""

    def test_salen_los_cinco_problemas(self):
        codigo, r = servidor.api_guardar({"nombre": MONITOR_COMPLETO.name, "contenido": cargar(MONITOR_COMPLETO)})
        self.assertEqual(codigo, 201)
        self.assertEqual(r["formato"], "monitor completo")
        self.assertEqual(r["fallidos"], [])
        por_problema = {g["problema"]: g for g in r["guardados"]}
        self.assertEqual(set(por_problema), {"aceleracion", "auditoria", "ponderada", "conjunto", "dag"})
        self.assertEqual({p: g["pestana"] for p, g in por_problema.items()},
                         {"aceleracion": "acelerar", "auditoria": "auditar", "ponderada": "ponderada",
                          "conjunto": "conjunto", "dag": "paralelo"})
        self.assertTrue(any("parcial" in nota for nota in r["notas"]))
        for g in r["guardados"]:
            self.assertRegex(g["archivo"], rf"^\d{{8}}-\d{{6}}_entrada_G3_mochila_20_nodos_{g['problema']}\.json$")

    def test_datos_de_cada_caso(self):
        crudo = cargar(MONITOR_COMPLETO)
        _, r = servidor.api_guardar({"nombre": "m.json", "contenido": crudo})
        leidos = {g["problema"]: leer_cualquiera(self.subidos / g["archivo"]) for g in r["guardados"]}
        n = len(crudo["etapas"])
        p = crudo["parametros"]

        tipo, (_, B, etapas) = leidos["aceleracion"]
        self.assertEqual((tipo, B, len(etapas)), ("aceleracion", p["presupuesto_aceleracion_B"], n))

        tipo, (_, cats, inters) = leidos["auditoria"]
        self.assertEqual(tipo, "auditoria")
        self.assertEqual(len(cats), len(crudo["categorias_riesgo"]))
        self.assertTrue(all("costo" not in i for i in inters))
        self.assertEqual(inters[0]["cubre"], crudo["etapas"][0]["riesgos_cubiertos_auditoria_completa"])

        _, (_, _, inters_p) = leidos["ponderada"]
        completa = [v["costo"] for v in crudo["etapas"][0]["variaciones_auditoria"] if v["id"] == "completa"][0]
        self.assertEqual(inters_p[0]["costo"], completa)        # sin costo_auditoria: el de "completa"

        tipo, caso = leidos["conjunto"]
        self.assertEqual((tipo, caso["B"]), ("combinado", p["presupuesto_conjunto_aceleracion_y_auditoria"]))

        tipo, caso = leidos["dag"]
        self.assertEqual((tipo, caso["B"]), ("dag", p["presupuesto_aceleracion_B"]))
        self.assertEqual(caso["aristas"], [[f["origen"], f["destino"]] for f in crudo["flujo"]])

    def test_costo_auditoria_tiene_prioridad(self):
        crudo = cargar(MONITOR_COMPLETO)
        crudo["etapas"][0]["costo_auditoria"] = 99
        _, r = servidor.api_guardar({"nombre": "m.json", "contenido": crudo})
        g = next(g for g in r["guardados"] if g["problema"] == "ponderada")
        _, (_, _, inters) = leer_cualquiera(self.subidos / g["archivo"])
        self.assertEqual(inters[0]["costo"], 99)

    def test_flujo_con_ramas_falla_solo_en_cadena(self):
        crudo = cargar(MONITOR_COMPLETO)
        crudo["flujo"].append({"origen": "E01", "destino": "E05"})
        codigo, r = servidor.api_guardar({"nombre": "m.json", "contenido": crudo})
        self.assertEqual(codigo, 201)
        self.assertEqual({f["problema"] for f in r["fallidos"]}, {"aceleracion", "conjunto"})
        self.assertEqual({g["problema"] for g in r["guardados"]}, {"auditoria", "ponderada", "dag"})

    def test_sin_presupuesto_conjunto_no_sale_ese_caso(self):
        crudo = cargar(MONITOR_COMPLETO)
        del crudo["parametros"]["presupuesto_conjunto_aceleracion_y_auditoria"]
        _, r = servidor.api_guardar({"nombre": "m.json", "contenido": crudo})
        self.assertNotIn("conjunto", {g["problema"] for g in r["guardados"]})
        self.assertTrue(any("presupuesto_conjunto" in nota for nota in r["notas"]))


class Lotes(ConCarpetaTemporal):
    """d) Una lista de casos o {"casos": [...]} con formatos mezclados."""

    def lote(self):
        return [cargar(CASOS / "ejemplo_tres_etapas.json"),
                cargar(CASOS / "monitor_g3_variante_1.json"),
                cargar(MONITOR_COMPLETO)]

    @sin_monitor
    def test_lista(self):
        codigo, r = servidor.api_guardar({"nombre": "lote.json", "contenido": self.lote()})
        self.assertEqual(codigo, 201)
        self.assertEqual(r["formato"], "lote")
        self.assertEqual(len(r["guardados"]), 1 + 1 + 5)
        self.assertEqual([g["indice"] for g in r["guardados"]], [1, 2, 3, 3, 3, 3, 3])
        self.assertEqual([g["formato"] for g in r["guardados"][:3]],
                         ["propio", "monitor con variante", "monitor completo"])
        self.assertEqual(len(self.guardados_en_disco()), 7)
        self.assertRegex(r["guardados"][0]["archivo"], r"^\d{8}-\d{6}_lote_1_aceleracion\.json$")

    @sin_monitor
    def test_objeto_con_casos(self):
        codigo, r = servidor.api_guardar({"nombre": "lote.json", "contenido": {"casos": self.lote()[:2]}})
        self.assertEqual(codigo, 201)
        self.assertEqual(r["formato"], "lote")
        self.assertEqual([g["pestana"] for g in r["guardados"]], ["acelerar", "ponderada"])

    def test_lote_con_un_caso_malo(self):
        malo = {"id": "malo", "B": 5, "etapas": [{"t": 2, "c": 1, "d": 9}]}
        lote = [cargar(CASOS / "ejemplo_tres_etapas.json"), malo, cargar(CASOS / "dag_ramas.json")]
        codigo, r = servidor.api_guardar({"nombre": "lote.json", "contenido": lote})
        self.assertEqual(codigo, 201)
        self.assertEqual(len(r["guardados"]), 2)
        self.assertEqual(len(r["fallidos"]), 1)
        self.assertEqual(r["fallidos"][0]["indice"], 2)
        self.assertIn("d <= t", r["fallidos"][0]["error"])
        self.assertEqual(len(self.guardados_en_disco()), 2)

    def test_lote_todo_malo_da_400(self):
        malo = {"id": "malo", "B": 5, "etapas": [{"t": 2, "c": 1, "d": 9}]}
        codigo, r = servidor.api_guardar({"nombre": "lote.json", "contenido": [malo, {"id": "x"}]})
        self.assertEqual(codigo, 400)
        self.assertEqual(len(r["fallidos"]), 2)
        self.assertIn("error", r)
        self.assertEqual(self.guardados_en_disco(), [])

    def test_lote_vacio_da_400(self):
        codigo, r = servidor.api_guardar({"nombre": "lote.json", "contenido": {"casos": []}})
        self.assertEqual(codigo, 400)

    def test_lote_dentro_de_lote_falla(self):
        codigo, r = servidor.api_guardar({"nombre": "lote.json", "contenido": [[cargar(CASOS / "dag_ramas.json")]]})
        self.assertEqual(codigo, 400)
        self.assertIn("lote", r["fallidos"][0]["error"])


class JsonMalEscrito(ConCarpetaTemporal):

    def test_linea_y_columna(self):
        texto = '{\n  "id": "x",\n  "B": 5\n  "etapas": []\n}'
        codigo, r = servidor.api_guardar({"nombre": "roto.json", "texto": texto})
        self.assertEqual(codigo, 400)
        self.assertEqual((r["linea"], r["columna"]), (4, 3))
        self.assertIn("línea 4", r["error"])
        self.assertEqual(r["formato"], "JSON mal escrito")
        self.assertEqual(self.guardados_en_disco(), [])


class CasosDemo(ConCarpetaTemporal):
    """Los archivos de casos_demo/ hacen lo que dice su nombre."""

    def subir(self, archivo):
        texto = (RAIZ / "casos_demo" / archivo).read_text(encoding="utf-8")
        return servidor.api_guardar({"nombre": archivo, "texto": texto})

    def test_los_malos_fallan(self):
        for ruta in sorted((RAIZ / "casos_demo").glob("mal_*.json")):
            with self.subTest(archivo=ruta.name):
                codigo, _ = self.subir(ruta.name)
                self.assertEqual(codigo, 400)

    def test_los_buenos(self):
        esperado = {"monitor_completo_demo.json": (5, 0), "monitor_variantes_demo.json": (4, 0),
                    "lote_mixto_demo.json": (5, 0), "lote_con_un_error.json": (4, 1)}
        for archivo, (buenos, malos) in esperado.items():
            with self.subTest(archivo=archivo):
                codigo, r = self.subir(archivo)
                self.assertEqual(codigo, 201)
                self.assertEqual((len(r["guardados"]), len(r["fallidos"])), (buenos, malos))
                for g in r["guardados"]:
                    self.assertEqual(servidor.api_resolver("subidos", g["archivo"])[0], 200)


if __name__ == "__main__":
    unittest.main()
