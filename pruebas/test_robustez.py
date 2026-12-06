"""Robustez ante cambios en vivo: errores visibles, campos nuevos y APIs de log/historial/entrega.

Uso: python -m unittest discover -s pruebas

Simula lo que puede pasar en la sustentación cuando alguien cambia un resolver:
que lance una excepción, que devuelva un campo nuevo o que le falte uno. El
servidor debe responder (500 con la traza, o 200), el log debe quedar escrito y
main.py debe seguir con los demás casos.
"""

import io
import json
import shutil
import sys
import tempfile
import unittest
import zipfile
from contextlib import redirect_stdout
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

import bitacora  # noqa: E402
import main as programa  # noqa: E402
import servidor  # noqa: E402

CASOS = RAIZ / "pruebas" / "casos"


class ConCarpetas(unittest.TestCase):
    """Resultados y casos subidos en carpetas temporales; RESOLVEDORES se restaura al final."""

    def setUp(self):
        self.temporal = Path(tempfile.mkdtemp())
        self._guardado = (servidor.CARPETA_RESULTADOS, servidor.CARPETA_SUBIDOS, dict(servidor.RESOLVEDORES))
        servidor.CARPETA_RESULTADOS = self.temporal / "resultados"
        servidor.CARPETA_SUBIDOS = self.temporal / "casos_web"

    def tearDown(self):
        servidor.CARPETA_RESULTADOS, servidor.CARPETA_SUBIDOS, resolvedores = self._guardado
        servidor.RESOLVEDORES.clear()
        servidor.RESOLVEDORES.update(resolvedores)
        shutil.rmtree(self.temporal, ignore_errors=True)

    def cambiar_resolver(self, tipo, funcion):
        original = self._guardado[2][tipo]
        servidor.RESOLVEDORES[tipo] = lambda datos: funcion(original, datos)


class ResolverCambiado(ConCarpetas):

    def test_excepcion_da_500_con_traza_y_log(self):
        def roto(original, datos):
            raise ZeroDivisionError("división por cero de prueba")
        self.cambiar_resolver("dag", roto)
        codigo, r = servidor.api_resolver("ejemplos", "dag_ramas.json")
        self.assertEqual(codigo, 500)
        self.assertIn("ZeroDivisionError", r["error"])
        self.assertIsInstance(r["traza"], list)
        self.assertIn("división por cero de prueba", r["traza"][-1])
        texto = (servidor.CARPETA_RESULTADOS / "logs" / r["log_nombre"]).read_text(encoding="utf-8")
        self.assertIn("Traceback", texto)
        self.assertIn("ERROR: ZeroDivisionError", texto.split("[6] VEREDICTO")[1])
        self.assertTrue(all(len(l) <= 80 for l in texto.splitlines()))
        # El resto de los casos sigue funcionando.
        self.assertEqual(servidor.api_resolver("ejemplos", "ejemplo_tres_etapas.json")[0], 200)

    def test_campo_nuevo_sale_en_el_log_y_en_la_respuesta(self):
        def con_campo(original, datos):
            r = original(datos)
            r["resultado"]["campo_nuevo"] = {"valor": 42}
            r["extra_arriba"] = "hola"
            return r
        self.cambiar_resolver("aceleracion", con_campo)
        codigo, r = servidor.api_resolver("ejemplos", "ejemplo_tres_etapas.json")
        self.assertEqual(codigo, 200)
        self.assertEqual(r["resultado"]["campo_nuevo"], {"valor": 42})
        self.assertEqual(sorted(r["medicion"]["otros_datos"]), ["extra_arriba", "resultado.campo_nuevo"])
        log = servidor.CARPETA_RESULTADOS / "logs" / r["log_nombre"]
        texto = log.read_text(encoding="utf-8")
        self.assertIn("Otros datos del resultado", texto)
        self.assertIn('resultado.campo_nuevo = {"valor": 42}', texto)
        registro = json.loads(log.with_suffix(".json").read_text(encoding="utf-8"))
        self.assertEqual(registro["respuesta"]["resultado"]["campo_nuevo"], {"valor": 42})
        self.assertEqual(registro["veredicto"], "CORRECTO")

    def test_campo_que_falta_no_rompe_ni_el_servidor_ni_el_log(self):
        def sin_campo(original, datos):
            r = original(datos)
            del r["resultado"]["orden_topologico"]
            return r
        self.cambiar_resolver("dag", sin_campo)
        codigo, r = servidor.api_resolver("ejemplos", "dag_ramas.json")
        self.assertEqual(codigo, 200)
        self.assertNotIn("orden_topologico", r["resultado"])
        self.assertTrue(r["log_correcto"])

    def test_la_respuesta_del_log_es_la_misma_de_la_pagina(self):
        codigo, r = servidor.api_resolver("ejemplos", "combinado_con_perdida.json")
        self.assertEqual(codigo, 200)
        log = servidor.CARPETA_RESULTADOS / "logs" / r["log_nombre"]
        guardada = json.loads(log.with_suffix(".json").read_text(encoding="utf-8"))["respuesta"]
        for clave in ("tipo", "entrada", "resultado", "conteo", "verificacion", "veredicto"):
            self.assertEqual(guardada[clave], r[clave], clave)


class MainSigueConLosDemas(ConCarpetas):

    def test_un_caso_que_falla_no_detiene_el_lote(self):
        carpeta = self.temporal / "casos"
        carpeta.mkdir()
        for nombre in ("ejemplo_tres_etapas.json", "dag_ramas.json", "auditoria_ejemplo.json"):
            shutil.copy(CASOS / nombre, carpeta / nombre)

        def roto(original, datos):
            raise RuntimeError("resolver roto a propósito")
        self.cambiar_resolver("dag", roto)
        salida = self.temporal / "salida"
        argv = sys.argv
        sys.argv = ["main.py", str(carpeta), str(salida)]
        try:
            with redirect_stdout(io.StringIO()) as consola:
                codigo = programa.main()
        finally:
            sys.argv = argv
        self.assertEqual(codigo, 2)
        self.assertIn("dag_ramas.json: ERROR, RuntimeError: resolver roto a propósito", consola.getvalue())
        logs = {p.name.split("_", 1)[1]: p for p in (salida / "logs").glob("*.log") if not p.name.endswith("_resumen.log")}
        self.assertEqual(sorted(logs), ["auditoria_ejemplo.log", "dag_ramas.log", "ejemplo_tres_etapas.log"])
        self.assertIn("ERROR: RuntimeError", logs["dag_ramas.log"].read_text(encoding="utf-8"))
        self.assertIn("Traceback", logs["dag_ramas.log"].read_text(encoding="utf-8"))
        self.assertIn("CORRECTO", logs["ejemplo_tres_etapas.log"].read_text(encoding="utf-8"))
        historial = (salida / "historial.csv").read_text(encoding="utf-8")
        self.assertIn("ERROR: RuntimeError", historial)
        self.assertEqual(historial.count("\n"), 4)


class LogHistorialEntrega(ConCarpetas):

    def test_log_historial_y_entrega(self):
        nombres = []
        for archivo in ("ejemplo_tres_etapas.json", "auditoria_ejemplo.json", "dag_ramas.json"):
            codigo, r = servidor.api_resolver("ejemplos", archivo)
            self.assertEqual(codigo, 200)
            nombres.append(r["log_nombre"])
        codigo, l = servidor.api_log(nombres[0])
        self.assertEqual(codigo, 200)
        self.assertIn("[1] ENTRADA", l["texto"])
        self.assertEqual(l["json_nombre"], nombres[0].replace(".log", ".json"))

        codigo, h = servidor.api_historial()
        self.assertEqual(codigo, 200)
        self.assertEqual(h["columnas"], bitacora.COLUMNAS_HISTORIAL)
        self.assertEqual(sorted(f["log_nombre"] for f in h["filas"]), sorted(nombres))

        codigo, e = servidor.api_entrega({"indices": [f["indice"] for f in h["filas"]]})
        self.assertEqual(codigo, 200)
        self.assertEqual(e["casos"], 3)
        zip_ruta = servidor.CARPETA_RESULTADOS / e["zip"]
        with zipfile.ZipFile(zip_ruta) as z:
            dentro = sorted(Path(n).name for n in z.namelist())
        self.assertEqual(dentro, sorted(e["archivos"]))
        self.assertIn("historial.csv", dentro)
        self.assertEqual(sum(1 for n in dentro if n.endswith("_resumen.log")), 1)
        self.assertEqual(servidor.archivo_para_descargar(e["zip"]), zip_ruta)

    def test_nombres_no_permitidos(self):
        for nombre in ("../historial.csv", "..\\x.log", "x.txt", "", "/etc/passwd.log"):
            self.assertEqual(servidor.api_log(nombre)[0], 404, nombre)
            self.assertIsNone(servidor.archivo_para_descargar(nombre), nombre)
        self.assertEqual(servidor.api_entrega({"indices": []})[0], 400)
        self.assertEqual(servidor.api_entrega({"indices": ["a"]})[0], 400)

    def test_controles(self):
        codigo, c = servidor.api_controles()
        self.assertEqual(codigo, 200)
        v3 = next(x for x in c["controles"] if x["clave"] == "control_v3_paralelo")
        self.assertEqual((v3["B"], v3["aristas"]), (4, [["A", "B"], ["A", "C"], ["B", "C"], ["C", "D"]]))


class PaginaWeb(unittest.TestCase):
    """La página carga los archivos nuevos y no trae números ni ids de casos concretos en su lógica."""

    def test_scripts(self):
        html = (RAIZ / "web" / "index.html").read_text(encoding="utf-8")
        orden = [html.index(f'src="{n}"') for n in ("robusto.js", "registro.js", "mano.js", "app.js")]
        self.assertEqual(orden, sorted(orden))

    def test_sin_datos_de_casos_en_el_codigo_nuevo(self):
        ejemplos = [p.stem for p in CASOS.glob("*.json")]
        for nombre in ("robusto.js", "registro.js", "mano.js"):
            texto = (RAIZ / "web" / nombre).read_text(encoding="utf-8")
            for caso in ejemplos:
                self.assertNotIn(caso, texto, f"{nombre} menciona el caso {caso}")
            self.assertNotIn("control_v3", texto)        # el control llega de /api/controles


if __name__ == "__main__":
    unittest.main()
