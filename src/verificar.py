"""Verificación de un comando: ¿sigue funcionando todo después de cambiar el código?

Uso: python src/verificar.py

Hace cuatro cosas, en este orden, y al final imprime un resumen ✓/✗ por caso
y un veredicto:

  1. Corre todas las pruebas (python -m unittest discover -s pruebas).
  2. Corre python src/main.py sobre pruebas/casos/ y sobre casos_demo/, con la
     salida en una carpeta temporal, y revisa caso por caso el historial y el
     .json de cada log: los casos buenos deben dar CORRECTO y «contado =
     fórmula»; los archivos mal_* de casos_demo/ deben rechazarse.
  3. Levanta el servidor (src/servidor.py) en un puerto libre, también con
     carpetas temporales, y llama /api/casos y /api/resolver para cada caso
     (los ejemplos y los de casos_demo/ subidos por POST): deben responder sin
     error y con las claves mínimas. Prueba además /api/log, /api/historial,
     /api/entrega, la descarga del .zip y /api/comparar.
  4. Resumen y veredicto. Termina con código 0 si todo está bien y 1 si no.

No escribe nada dentro del repositorio: todo va a carpetas temporales que se
borran al final. Tarda menos de un minuto.
"""

import csv
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CASOS = RAIZ / "pruebas" / "casos"
DEMO = RAIZ / "casos_demo"
# Claves que toda respuesta de /api/resolver debe traer (servidor.respuesta_de + el log).
# Casos del botón «Comparar»: (archivo, pestaña, ¿la fuerza bruta no se corre por tamaño?).
COMPARAR = [("ejemplo_tres_etapas.json", "acelerar", False), ("auditoria_voraz_falla.json", "auditar", False),
            ("ponderada_voraz_falla.json", "ponderada", False), ("combinado_con_perdida.json", "conjunto", False),
            ("dag_ramas.json", "paralelo", False), ("aleatorio_n200_s1.json", "acelerar", True)]
CLAVES_COMPARAR = ["algoritmo", "resultado", "operaciones_o_combinaciones", "tiempo_ms", "memoria_kb",
                   "cota_tiempo", "cota_memoria"]
CLAVES_MINIMAS = ["tipo", "entrada", "resultado", "conteo", "verificacion", "veredicto", "log_nombre", "medicion"]
SI, NO = "✓", "✗"

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


class Informe:
    """Acumula las filas ✓/✗ de cada parte."""

    def __init__(self):
        self.partes = []          # (titulo, [(nombre, ok, detalle)])

    def parte(self, titulo):
        filas = []
        self.partes.append((titulo, filas))
        return filas

    def fallas(self):
        return [(t, n, d) for t, filas in self.partes for n, ok, d in filas if not ok]


def entorno():
    return {**os.environ, "PYTHONIOENCODING": "utf-8"}


def correr(argumentos, timeout=180, env=None):
    return subprocess.run([sys.executable, *argumentos], cwd=RAIZ, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", env=env or entorno(), timeout=timeout)


# ---------------------------------------------------------------------------
# 1. Pruebas
# ---------------------------------------------------------------------------

def pruebas(informe):
    filas = informe.parte("1. Pruebas (python -m unittest discover -s pruebas)")
    r = correr(["-m", "unittest", "discover", "-s", "pruebas"], timeout=300)
    salida = (r.stdout + r.stderr).strip().splitlines()
    resumen = [l for l in salida if l.startswith("Ran ") or l.startswith("OK") or l.startswith("FAILED")]
    ok = r.returncode == 0
    filas.append(("unittest", ok, " · ".join(resumen) or "sin resumen"))
    if not ok:
        # Las líneas de cada prueba que falló, para leer el error sin volver a correr nada.
        errores = [l for l in salida if l.startswith(("ERROR:", "FAIL:"))]
        for l in errores[:15]:
            filas.append((l.split(":", 1)[1].strip(), False, l.split(":", 1)[0]))
        filas.append(("salida (últimas líneas)", False, "\n      ".join(salida[-12:])))


# ---------------------------------------------------------------------------
# 2. main.py sobre las carpetas de casos
# ---------------------------------------------------------------------------

def esperado_de(archivo):
    """'malo' (todo debe rechazarse), 'mixto' (al menos uno bueno y uno malo) o 'bueno'."""
    nombre = Path(archivo).name
    if nombre.startswith("mal_"):
        return "malo"
    if "error" in nombre:
        return "mixto"
    return "bueno"


def revisar_salida_main(filas, carpeta_casos, salida, codigo):
    historial = salida / "historial.csv"
    if not historial.is_file():
        filas.append((carpeta_casos.name, False, f"main.py no dejó historial.csv (código {codigo})"))
        return
    with open(historial, encoding="utf-8", newline="") as f:
        registros = list(csv.DictReader(f))
    logs = {p.stem: p for p in (salida / "logs").glob("*.json")}
    veredictos = {}
    for p in logs.values():
        try:
            datos = json.loads(p.read_text(encoding="utf-8"))
            veredictos[(datos.get("archivo"), str(datos.get("id")))] = datos.get("veredicto")
        except ValueError:
            pass
    por_archivo = {}
    for fila in registros:
        por_archivo.setdefault(fila["archivo"], []).append(fila)
    archivos = sorted(p for p in carpeta_casos.glob("*.json"))
    for ruta in archivos:
        clave = ruta.relative_to(RAIZ).as_posix()
        filas_archivo = por_archivo.get(clave, [])
        esperado = esperado_de(ruta)
        invalidos = [f for f in filas_archivo if f["tipo"] == "inválido"]
        buenos = [f for f in filas_archivo if f["tipo"] != "inválido"]
        problemas = []
        if not filas_archivo:
            problemas.append("no aparece en el historial")
        if esperado == "malo" and buenos:
            problemas.append("debía rechazarse y se aceptó")
        if esperado == "bueno" and invalidos:
            problemas.append("se rechazó: " + invalidos[0]["resultado"])
        if esperado == "mixto" and (not invalidos or not buenos):
            problemas.append("debía tener casos buenos y uno malo")
        for f in buenos:
            if f["resultado"].startswith("ERROR"):
                problemas.append(f"{f['id']}: {f['resultado']}")
            elif f["coincide_formula"] == "no":
                problemas.append(f"{f['id']}: el conteo no coincide con la fórmula")
            elif veredictos.get((clave, f["id"])) not in ("CORRECTO", None):
                problemas.append(f"{f['id']}: veredicto {veredictos.get((clave, f['id']))}")
        if problemas:
            detalle = "; ".join(problemas)
        elif esperado == "malo":
            detalle = "rechazado como se esperaba: " + (invalidos[0]["resultado"][:70] if invalidos else "")
        else:
            detalle = ", ".join(f"{f['id']}: {f['resultado'][:40]}" for f in buenos[:3]) + (" …" if len(buenos) > 3 else "")
            if invalidos:
                detalle += f" (+{len(invalidos)} rechazado como se esperaba)"
        filas.append((ruta.name, not problemas, detalle))


def main_py(informe, temporal):
    for carpeta in (CASOS, DEMO):
        filas = informe.parte(f"2. python src/main.py {carpeta.relative_to(RAIZ).as_posix()}")
        salida = temporal / f"main_{carpeta.name}"
        r = correr([str(RAIZ / "src" / "main.py"), str(carpeta), str(salida)])
        if r.returncode != 0:
            filas.append(("main.py", False, f"terminó con código {r.returncode}: "
                          + " | ".join((r.stdout + r.stderr).strip().splitlines()[-4:])))
        revisar_salida_main(filas, carpeta, salida, r.returncode)


# ---------------------------------------------------------------------------
# 3. Servidor
# ---------------------------------------------------------------------------

def puerto_libre():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pedir(base, ruta, cuerpo=None):
    datos = json.dumps(cuerpo).encode("utf-8") if cuerpo is not None else None
    peticion = urllib.request.Request(base + ruta, data=datos, method="POST" if datos else "GET",
                                      headers={"Content-Type": "application/json"} if datos else {})
    try:
        with urllib.request.urlopen(peticion, timeout=60) as r:
            crudo, codigo, tipo = r.read(), r.status, r.headers.get("Content-Type", "")
    except urllib.error.HTTPError as error:
        crudo, codigo, tipo = error.read(), error.code, error.headers.get("Content-Type", "")
    if "json" in tipo:
        return codigo, json.loads(crudo.decode("utf-8"))
    return codigo, crudo


def revisar_resolver(base, origen, archivo):
    """(ok, detalle) de /api/resolver para un caso."""
    from urllib.parse import quote
    try:
        codigo, r = pedir(base, f"/api/resolver?origen={origen}&archivo={quote(archivo)}")
    except (urllib.error.URLError, OSError, ValueError) as error:
        return False, f"sin respuesta: {type(error).__name__}: {error}"
    if codigo != 200:
        traza = r.get("traza", []) if isinstance(r, dict) else []
        return False, f"HTTP {codigo}: {r.get('error') if isinstance(r, dict) else r!r}" + (f" | {traza[-1]}" if traza else "")
    faltan = [k for k in CLAVES_MINIMAS if k not in r]
    if faltan:
        return False, "faltan claves: " + ", ".join(faltan)
    if (r.get("veredicto") or {}).get("ok") is False:
        return False, "veredicto del servidor: ✗ " + " ".join((r["veredicto"].get("lineas") or [])[-1:])
    m = r.get("medicion") or {}
    formula = m.get("coincide_formula")
    if formula is False:
        return False, f"{r['tipo']} · el conteo por línea no coincide con la fórmula"
    return True, f"{r['tipo']} · {m.get('veredicto')} · " + ("contado = fórmula ✓" if formula else "conteo: no aplica")


def servidor(informe, temporal):
    filas = informe.parte("3. Servidor (src/servidor.py): /api/casos y /api/resolver")
    puerto = puerto_libre()
    env = {**entorno(), "ADAG_CASOS_WEB": str(temporal / "casos_web"), "ADAG_RESULTADOS": str(temporal / "resultados_web")}
    # La salida del servidor va a un archivo: un pipe sin leer se llena con el registro de pedidos y lo traba.
    registro = open(temporal / "servidor.log", "w", encoding="utf-8")
    proceso = subprocess.Popen([sys.executable, str(RAIZ / "src" / "servidor.py"), str(puerto)], cwd=RAIZ, env=env,
                               stdout=registro, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{puerto}"
    try:
        listo = False
        for _ in range(100):
            if proceso.poll() is not None:
                break
            try:
                codigo, lista = pedir(base, "/api/casos")
                listo = codigo == 200
                break
            except (urllib.error.URLError, ConnectionError, OSError):
                time.sleep(0.1)
        if not listo:
            registro.flush()
            error = (temporal / "servidor.log").read_text(encoding="utf-8", errors="replace") or "no respondió en 10 s"
            filas.append(("arrancar el servidor", False, error.strip()[-300:]))
            return
        filas.append(("GET /api/casos", True, f"{len(lista['ejemplos'])} ejemplos, {len(lista.get('demo', []))} de demostración"))

        for caso in lista["ejemplos"]:
            ok, detalle = revisar_resolver(base, "ejemplos", caso["archivo"])
            filas.append((caso["archivo"], ok, detalle))

        for demo in lista.get("demo", []):
            nombre = demo["archivo"]
            texto = (DEMO / nombre).read_text(encoding="utf-8")
            codigo, r = pedir(base, "/api/casos", {"nombre": nombre, "texto": texto})
            esperado = esperado_de(nombre)
            guardados = r.get("guardados", []) if isinstance(r, dict) else []
            fallidos = r.get("fallidos", []) if isinstance(r, dict) else []
            if esperado == "malo":
                ok = codigo == 400 and bool(r.get("error"))
                filas.append((f"POST {nombre}", ok, f"HTTP {codigo}: {r.get('error', '')[:70]}"))
                continue
            ok = codigo == 201 and bool(guardados) and (bool(fallidos) == (esperado == "mixto"))
            filas.append((f"POST {nombre}", ok, f"HTTP {codigo}: {len(guardados)} guardados, {len(fallidos)} rechazados"))
            for g in guardados:
                ok, detalle = revisar_resolver(base, "subidos", g["archivo"])
                filas.append((f"  {g['archivo']}", ok, detalle))

        # Log, historial, entrega y descarga (lo que usan los paneles «Log» e «Historial»).
        codigo, h = pedir(base, "/api/historial")
        con_log = [f for f in h.get("filas", []) if f.get("log_nombre")] if codigo == 200 else []
        filas.append(("GET /api/historial", codigo == 200 and bool(con_log), f"{len(h.get('filas', []))} filas, {len(con_log)} con .log"))
        if con_log:
            from urllib.parse import quote
            codigo, l = pedir(base, "/api/log?nombre=" + quote(con_log[0]["log_nombre"]))
            ok = codigo == 200 and "[6] VEREDICTO" in l.get("texto", "") and all(len(x) <= 80 for x in l["texto"].splitlines())
            filas.append(("GET /api/log", ok, con_log[0]["log_nombre"]))
            codigo, e = pedir(base, "/api/entrega", {"indices": [f["indice"] for f in con_log[:5]]})
            ok = codigo == 200 and e.get("casos") == min(5, len(con_log))
            filas.append(("POST /api/entrega", ok, f"{e.get('zip')} · {e.get('tamano')} bytes · {len(e.get('archivos', []))} archivos"))
            if ok:
                codigo, crudo = pedir(base, "/api/descargar?nombre=" + quote(e["zip"]))
                filas.append(("GET /api/descargar (.zip)", codigo == 200 and crudo[:2] == b"PK", f"HTTP {codigo}, {len(crudo)} bytes"))
        # Botón «Comparar»: una pestaña de cada tipo y un caso grande que no corre la fuerza bruta.
        for archivo, pestana, grande in COMPARAR:
            codigo, c = pedir(base, f"/api/comparar?origen=ejemplos&archivo={quote(archivo)}&pestana={pestana}")
            filas_c = c.get("filas", []) if isinstance(c, dict) else []
            ok = (codigo == 200 and len(filas_c) >= 2 and all(not (set(CLAVES_COMPARAR) - set(f)) for f in filas_c)
                  and filas_c[0]["corre"] and (not filas_c[-1]["corre"]) == grande)
            filas.append((f"GET /api/comparar {archivo}", ok,
                          f"HTTP {codigo}: {len(filas_c)} filas" + (f" · {c.get('conclusion', '')[:70]}" if ok else f" {c.get('error', '')}")))
    except (urllib.error.URLError, OSError, ValueError) as error:   # el servidor se cayó o no contestó
        filas.append(("servidor", False, f"{type(error).__name__}: {error}"))
    finally:
        proceso.terminate()
        try:
            proceso.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proceso.kill()
        registro.close()


# ---------------------------------------------------------------------------
# 4. Resumen
# ---------------------------------------------------------------------------

def imprimir(informe, segundos):
    for titulo, filas in informe.partes:
        buenos = sum(1 for _, ok, _ in filas if ok)
        print()
        print(f"{titulo}  —  {buenos} de {len(filas)} {SI if buenos == len(filas) else NO}")
        print("-" * 80)
        for nombre, ok, detalle in filas:
            print(f"  {SI if ok else NO} {nombre}: {detalle}")
    fallas = informe.fallas()
    total = sum(len(f) for _, f in informe.partes)
    print()
    print("=" * 80)
    if not fallas:
        print(f"VEREDICTO: TODO BIEN {SI}  ({total} comprobaciones, {segundos:.1f} s)")
    else:
        print(f"VEREDICTO: HAY PROBLEMAS {NO}  ({len(fallas)} de {total} comprobaciones fallaron, {segundos:.1f} s)")
        print()
        print("Cómo leer el error:")
        print("  · Parte 1 (pruebas): corre  python -m unittest discover -s pruebas  y lee el")
        print("    bloque FAIL/ERROR: dice qué prueba falló, el archivo y la línea.")
        print("  · Parte 2 (main.py): corre  python src/main.py <archivo>  sobre el caso con ✗;")
        print("    si un algoritmo lanzó una excepción, el traceback está en su .log (sección [3]).")
        print("  · Parte 3 (servidor): abre la página y el caso con ✗: la alerta muestra el")
        print("    mensaje y la traza del servidor; la última línea dice archivo, línea y error.")
    print("=" * 80)


def main():
    inicio = time.perf_counter()
    informe = Informe()
    temporal = Path(tempfile.mkdtemp(prefix="verificar_adag_"))
    try:
        print("Verificando… (pruebas, main.py y servidor; menos de un minuto)")
        pruebas(informe)
        main_py(informe, temporal)
        servidor(informe, temporal)
    finally:
        shutil.rmtree(temporal, ignore_errors=True)
    imprimir(informe, time.perf_counter() - inicio)
    return 0 if not informe.fallas() else 1


if __name__ == "__main__":
    sys.exit(main())
