# Guía para hacer un cambio en vivo (sin IA)

Esta guía es para el momento en que la profesora dice «cambie esto» y hay que
hacerlo en el computador, sin ayuda. Tiene cinco partes:

1. [Mapa del código](#1-mapa-del-código): dónde está cada cosa.
2. [El recorrido de un caso](#2-el-recorrido-de-un-caso): qué función llama a cuál.
3. [Recetas de cambios probables](#3-recetas-de-cambios-probables): el código ANTES y DESPUÉS.
4. [Cómo correr las pruebas y leer un error](#4-cómo-correr-las-pruebas-y-leer-un-error).
5. [Ejercicios de práctica](#5-ejercicios-de-práctica-sin-solución).

Los números de línea son de la versión de esta guía (pueden moverse unas
pocas líneas si alguien cambia algo arriba). Para encontrar una función sin
depender del número, busque su nombre: en VS Code `Ctrl+Shift+F` y escriba
`def nombre_de_la_funcion`.

**Regla de oro** (se repite al final): después de *cualquier* cambio, correr

```
python src/verificar.py
```

y abrir el caso en la página web (`python src/servidor.py` → <http://127.0.0.1:8000>).

---

## 1. Mapa del código

### 1.1 «Si te piden cambiar X…»

| Si te piden cambiar… | Archivo | Función | Líneas aprox. |
|---|---|---|---|
| Qué campos trae el JSON o cómo se validan (`t`, `c`, `d`, `B`, `id`…) | `src/lectura.py` | `validar_caso` (aceleración), `validar_auditoria`, `validar_combinado`, `validar_dag` | 39-65, 87-143, 146-161, 324-384 |
| Los nombres de campos del formato del monitor | `src/lectura.py` | `convertir_monitor`, `_CAMPOS_ETAPA_MONITOR`, `VARIANTES_MONITOR` | 200-298 |
| Un tipo de caso nuevo (`"tipo": ...`) | `src/lectura.py` | `TIPOS`, `tipo_de_caso`, `leer_cualquiera` | 74-84, 311-321 |
| La tabla DP de la Parte 1 (la recurrencia) | `src/aceleracion.py` | `llenar_tabla` | 11-24 |
| Cómo se sacan las etapas aceleradas de la tabla | `src/aceleracion.py` | `reconstruir` | 27-55 |
| Lo que devuelve la Parte 1 (claves del resultado) | `src/aceleracion.py` | `resolver` | 58-80 |
| La versión de memoria O(B) | `src/aceleracion.py` | `resolver_dos_filas` | 213-260 |
| El conteo por línea del Algoritmo 4 y su fórmula | `src/aceleracion.py` | `LINEAS_ALGORITMO_4`, `formula_operaciones`, `contar_por_linea` | 112-196 |
| El criterio o el desempate del voraz de auditoría | `src/auditoria.py` | `_mejora` (y `_empata` para la traza) | 96-112 |
| El ciclo del voraz (qué falta, qué se elige) | `src/auditoria.py` | `_voraz` | 115-177 |
| Qué es «factible» en auditoría | `src/auditoria.py` | `factibilidad` | 35-51 |
| El óptimo de auditoría por fuerza bruta | `src/auditoria.py` | `fuerza_bruta`, `fuerza_bruta_ponderada` | 322-357, 385-433 |
| La cota H(d) | `src/auditoria.py` | `armonico`, `cota`, `cota_ponderada` | 364-378, 436-451 |
| El conteo por línea del voraz y su fórmula | `src/auditoria.py` | `LINEAS_VORAZ`, `formula_voraz`, `_contar` | 192-315 |
| Presupuesto conjunto: cuánto sobra para acelerar | `src/combinado.py` | `_exacta`, `_voraz`, `_aceleracion` | 45-99 |
| La pérdida (real y teórica) del presupuesto conjunto | `src/combinado.py` | `comparar`, `tope_teorico` | 128-165 |
| El criterio o el desempate de la heurística del DAG | `src/dag.py` | `_mejor_razon` | 343-363 |
| El ciclo de la heurística del DAG (qué es candidata, cuándo para) | `src/dag.py` | `dag_heuristica` | 373-434 |
| El exacto del DAG (desempate entre óptimos) | `src/dag.py` | `dag_exacto` | 298-340 |
| La ruta crítica que se reporta | `src/dag.py` | `ruta_critica` | 209-249 |
| Orden topológico / ruta más larga | `src/dag.py` | `orden_topologico`, `ruta_mas_larga` | 51-69, 143-164 |
| La tabla de conteo que sale en el detalle de la terminal (Parte 1) | `src/conteo.py` | `escribir_conteo` | 11-37 |
| Lo que imprime la terminal (una línea por caso) | `src/main.py` | `correr_validado` (aceleración), `correr_auditoria`, `correr_combinado`, `correr_dag` | 447-483, 224-263, 311-346, 402-434 |
| Los bloques del detalle en la terminal | `src/main.py` + `src/detalle_*.py` | `mostrar_detalle*` | 73-115, 131-197, 270-308, 353-399 |
| Las opciones de la línea de comandos (`--detalle`, `--entrega`) | `src/main.py` | `main` | 539-603 |
| El log de entrega (`resultados/logs/*.log` y `.json`) | `src/bitacora.py` | `_informe_aceleracion`, `_informe_auditoria`, `_informe_conjunto`, `_informe_paralelo`, `registrar` | 269-347, 380-493, 496-622, 625-714, 792-879 |
| Las columnas de `historial.csv` | `src/bitacora.py` | `COLUMNAS_HISTORIAL`, fila en `registrar` | 77-78, 874-878 |
| Lo que recibe la página web | `src/servidor.py` | `respuesta_de`, `_resolver_aceleracion`, `_resolver_auditoria`, `_resolver_combinado`, `_resolver_dag` | 485-495, 673-866 |
| Una ruta nueva de la API (`/api/...`) | `src/servidor.py` | `Manejador.do_GET` / `do_POST` | 919-953 |
| Los resultados esperados de los controles de la guía | `src/controles.py` | `CONTROLES` | 24-43 |

### 1.2 Qué hace cada función, módulo por módulo

**`src/lectura.py`** — el único archivo que conoce el formato de entrada.

| Líneas | Función | Qué hace |
|---|---|---|
| 28-29 | `CasoInvalido` | La excepción que se lanza cuando un caso está mal (el mensaje es el que ve el usuario). |
| 32-36 | `_entero_no_negativo` | Revisa que un valor sea entero ≥ 0 (y no `True`/`False`). |
| 39-65 | `validar_caso` | Valida un caso de aceleración y devuelve `(id, B, etapas)`; aquí está la regla `d <= t`. |
| 68-71 | `_texto_no_vacio` | Revisa que un valor sea un texto no vacío. |
| 74-84 | `TIPOS`, `tipo_de_caso` | Lee el campo `"tipo"`; si no está, el caso es de aceleración. |
| 87-143 | `validar_auditoria` | Valida categorías e interacciones; si una trae `costo`, todas deben traerlo. |
| 146-161 | `validar_combinado` | Valida un caso de presupuesto conjunto (etapas + interacciones con costo). |
| 164-166 | `tiene_costos` | `True` si todas las interacciones traen `costo` (variante ponderada). |
| 169-178 | `_cargar` | Abre el JSON; si viene en formato del monitor lo pasa al propio. |
| 200-208 | `VARIANTES_MONITOR`, `_CAMPOS_ETAPA_MONITOR` | Traducción de nombres del monitor a los nuestros. |
| 211-213 | `es_formato_monitor` | Reconoce el formato del monitor. |
| 216-235 | `_lista_monitor`, `_categorias_monitor`, `_presupuesto_monitor` | Ayudantes de la conversión del monitor. |
| 238-298 | `convertir_monitor` | Convierte un caso del monitor al formato propio (sin validar números). |
| 301-308 | `leer_caso`, `leer_auditoria` | Leen un archivo de un tipo fijo. |
| 311-321 | `leer_cualquiera` | Lee un archivo de cualquier tipo y devuelve `(tipo, datos_validados)`. **La usan main.py y el servidor.** |
| 324-384 | `validar_dag` | Valida etapas con `id`, aristas y que no haya ciclos. |
| 387-394 | `leer_dag`, `leer_combinado` | Leen un archivo de ese tipo. |
| 397-403 | `_es_auditoria` | `True` si el archivo no es de solo aceleración. |
| 406-420 | `listar_casos` | Devuelve el archivo dado o los `.json` de una carpeta. |

**`src/aceleracion.py`** — Parte 1 (mochila 0/1 con programación dinámica).

| Líneas | Función | Qué hace |
|---|---|---|
| 8 | `MAX_CASILLAS_TRAZA` | La tabla completa solo se copia a la traza si tiene menos casillas que esto. |
| 11-24 | `llenar_tabla` | `DP[i][b]` = mayor ahorro con las primeras `i` etapas gastando como máximo `b`. O(n·B). |
| 27-55 | `reconstruir` | Recorre la tabla de la última etapa a la primera: si `DP[i][b] != DP[i-1][b]`, la etapa `i` se acelera. |
| 58-80 | `resolver` | Llama a las dos anteriores y arma el resultado (`etapas_aceleradas`, `costo_usado`, `reduccion`, `duracion_final`, `traza`). |
| 112-128 | `LINEAS_ALGORITMO_4` | Cuántas veces debe correr cada línea del Algoritmo 4. |
| 131-134 | `formula_operaciones` | T(n, B) = 3nB + 9n + 2B + 9 + s + k. |
| 137-196 | `contar_por_linea` | El mismo algoritmo con un contador por línea. **Es una copia aparte**: si cambia `llenar_tabla`, cambie también esta. |
| 199-206 | `contar_operaciones` | Total de líneas, `s` y `k`. |
| 213-260 | `resolver_dos_filas` | La misma solución con dos filas + 1 bit por casilla (memoria O(B) + n·B bits). |

**`src/auditoria.py`** — Parte 2 (cobertura mínima, voraz).

| Líneas | Función | Qué hace |
|---|---|---|
| 24 | `MAX_INTERACCIONES_FUERZA_BRUTA` | Con más de 20 interacciones no se corre la fuerza bruta. |
| 27-28 | `NoFactible` | Excepción: alguna categoría no la cubre nadie. |
| 35-51 | `factibilidad` | Devuelve las categorías que ninguna interacción cubre (lista vacía = factible). |
| 58-71 | `voraz` | Voraz sin costos (llama a `_voraz` con `ponderado=False`). |
| 74-93 | `voraz_ponderado` | Voraz con costos: menor costo por categoría nueva; agrega `costo_total`. |
| 96-103 | `_mejora` | **Línea 14 del pseudocódigo**: decide si la interacción `j` le gana a la mejor hasta ahora. Aquí están el criterio y el desempate. |
| 106-112 | `_empata` | Solo para la traza: marca que `j` empató y perdió por índice. |
| 115-177 | `_voraz` | El ciclo del voraz (líneas 1-20 del pseudocódigo) y la traza paso a paso. |
| 192-213 | `LINEAS_VORAZ` | Cuántas veces debe correr cada línea del voraz. |
| 216-218 | `formula_voraz` | T(n, r) = 3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S. |
| 221-241 | `contar_voraz_por_linea`, `contar_ponderado_por_linea` | Llaman a `_contar`. |
| 244-315 | `_contar` | El voraz otra vez, con un contador por línea. **Copia aparte**: si cambia `_voraz`, cambie también esta. |
| 322-357 | `fuerza_bruta` | Óptimo real: revisa subconjuntos por tamaño creciente (máscaras de bits). |
| 364-366 | `armonico` | H(d) = 1 + 1/2 + … + 1/d como fracción exacta. |
| 369-378 | `cota` | Compara voraz/óptimo con H(d). |
| 385-433 | `fuerza_bruta_ponderada` | Costo mínimo real revisando los 2^n subconjuntos. |
| 436-451 | `cota_ponderada` | Compara costo(voraz)/costo(óptimo) con H(d). |
| 454-460 | `es_cobertura` | `True` si unas interacciones cubren todas las categorías. |

**`src/combinado.py`** — variante «presupuesto conjunto».

| Líneas | Función | Qué hace |
|---|---|---|
| 41-42 | `INFACTIBLE`, `INFACTIBLE_VORAZ` | Los dos estados de «no se puede». |
| 45-63 | `_aceleracion` | Reconstruye desde la columna `B - gasto_auditoria` de la tabla ya llena. |
| 66-67 | `_infactible` | Arma el resultado de un caso que no se puede. |
| 70-83 | `_exacta` | a* = cobertura de costo mínimo (fuerza bruta) y luego la DP con lo que sobra. |
| 86-99 | `_voraz` | Lo mismo con la auditoría del voraz ponderado (a_v). |
| 102-125 | `combinada_exacta`, `combinada_voraz` | Versiones públicas de las dos anteriores. |
| 128-132 | `tope_teorico` | mín(B, ⌊H(d)·a*⌋): lo máximo que puede costar el voraz. |
| 135-165 | `comparar` | Exacta y voraz sobre la **misma** tabla; pérdida real y teórica. |
| 168-170 | `no_decrece` | Revisa que la última fila de la DP nunca baje. |
| 177-224 | `fuerza_bruta_conjunta` | Comprobación independiente: todas las auditorías × todos los subconjuntos de etapas. |
| 227-239 | `es_valida` | Revisa que una solución cubra todo, quepa en B y su ahorro sea la suma de sus `d`. |

**`src/dag.py`** — variante «etapas en paralelo».

| Líneas | Función | Qué hace |
|---|---|---|
| 26 | `MAX_ETAPAS_EXACTO` | Con más de 18 etapas no se corre el exacto. |
| 29-35 | `HayCiclo` | Excepción con las etapas que quedaron en un ciclo. |
| 38-44 | `sucesores` | `suc[v]` = índices de las etapas que empiezan cuando termina `v`. |
| 51-69 | `orden_topologico` | Algoritmo de Kahn (sección 9). |
| 72-94 | `LINEAS_ORDEN`, `formula_orden` | Conteo esperado del orden: 8n + 5m + 7. |
| 97-136 | `contar_orden` | El orden topológico con contadores (copia aparte). |
| 143-164 | `ruta_mas_larga` | DP en el orden topológico: duración del flujo y `fin[v]` de cada etapa. |
| 167-183 | `LINEAS_RUTA`, `formula_ruta` | Conteo esperado: 5n + 2m + 3 + w + y. |
| 186-206 | `contar_ruta` | La ruta más larga con contadores (copia aparte). |
| 209-249 | `ruta_critica` | La ruta crítica lexicográficamente menor (la que se reporta). |
| 252-274 | `contar_por_linea` | Conteo de orden + ruta y comparación con las fórmulas. |
| 281-291 | `_duraciones`, `duracion` | Duración del flujo acelerando unas etapas. |
| 298-340 | `dag_exacto` | Revisa los 2^n subconjuntos; gana menor duración, luego menor costo. |
| 343-363 | `_mejor_razon` | **Desempate de la heurística**: mayor d/c, luego mayor d, luego menor índice. |
| 366-370 | `_texto_razon` | El texto «d/c = 0.667» de la traza. |
| 373-434 | `dag_heuristica` | En cada paso: ruta crítica, candidatas que caben, acelera la mejor según `_mejor_razon`. |
| 441-458 | `ruta_exhaustiva` | Comprobación: prueba todos los caminos (solo grafos pequeños). |
| 461-465 | `es_cadena` | `True` si el grafo es una sola cadena en el orden del archivo. |

**`src/conteo.py`**

| Líneas | Función | Qué hace |
|---|---|---|
| 11-37 | `escribir_conteo` | Imprime la tabla «línea, instrucción, fórmula, esperado, contado» del Algoritmo 4 en el detalle de la terminal. |

**`src/main.py`** — la línea de comandos.

| Líneas | Función | Qué hace |
|---|---|---|
| 69-70 | `REPETICIONES`, `ANCHO` | Veces que se repite un caso para medir el tiempo; ancho de las rayas. |
| 73-115 | `mostrar_detalle` | Detalle de aceleración en 5 bloques; guarda `resultados/comprobacion/<id>.log`. |
| 118-124 | `medir` | Corre `resolver` 5 veces y devuelve el resultado y el tiempo promedio. |
| 131-197 | `mostrar_detalle_auditoria` | Detalle de auditoría en 6 bloques (9 si trae costos). |
| 200-221 | `correr_ponderado` | Parte ponderada de un caso de auditoría. |
| 224-263 | `correr_auditoria` | Corre un caso de auditoría, imprime su línea y guarda `resultados/<id>.json`. |
| 270-308 | `mostrar_detalle_combinado` | Detalle de presupuesto conjunto en 7 bloques. |
| 311-346 | `correr_combinado` | Corre un caso combinado. |
| 353-399 | `mostrar_detalle_dag` | Detalle del DAG en 8 bloques. |
| 402-434 | `correr_dag` | Corre un caso de DAG. |
| 437-444 | `correr_caso` | Lee y corre un archivo (lo usan las pruebas). |
| 447-483 | `correr_validado` | Reparte por tipo; si es aceleración lo corre aquí mismo e imprime su línea. |
| 490-519 | `expandir` | Saca los casos de un archivo (propio, monitor, monitor completo o lote). |
| 522-526 | `_expandir_monitor_completo` | Un caso por problema de un archivo del monitor sin variante. |
| 529-536 | `_leer_origen` | Lee y valida una ruta o un caso que ya es un diccionario. |
| 539-603 | `main` | Lee los argumentos, recorre los casos, escribe logs, historial, resumen y entrega. |

**`src/servidor.py`** — la página web (solo biblioteca estándar).

| Líneas | Función | Qué hace |
|---|---|---|
| 91-104 | constantes | Carpetas (`web/`, `casos_web/`, `pruebas/casos/`, `resultados/`) y límites. |
| 111-127 | `a_json` | Convierte `Fraction`, tuplas y conjuntos a algo que JSON acepte. |
| 130-163 | `_capturar`, `_carpeta`, `nombre_valido`, `_id_de`, `_entrada` | Ayudantes (capturar líneas, carpetas, nombres de archivo seguros). |
| 166-204 | `_fecha_de`, `_entrada_historial`, `_historial`, `api_listar` | `GET /api/casos`: la lista de ejemplos y casos subidos. |
| 221-242 | `PESTANAS`, `PROBLEMAS_MONITOR`, `pestana_de`, `_problema_de` | Qué pestaña de la página le toca a cada tipo. |
| 245-276 | `error_json`, `_validar`, `_es_lote`, `detectar_formato` | Errores de JSON con línea y columna; validación con `lectura.py`. |
| 279-340 | `_costo_completa`, `_casos_monitor_completo` | Un archivo del monitor sin variante → un caso por problema. |
| 343-439 | `_guardar_archivo`, `_procesar_elemento`, `api_guardar` | `POST /api/casos`: valida y guarda en `casos_web/`. |
| 442-449 | `api_demo` | `GET /api/demo`: texto de un archivo de `casos_demo/`. |
| 452-482 | `api_resolver` | `GET /api/resolver`: lee el caso, llama a `respuesta_de` y escribe el log. |
| 485-495 | `respuesta_de` | **Una sola fuente de verdad**: el diccionario que recibe la página (y que va al `.json` del log). |
| 498-531 | `_ultimas_lineas`, `_formato_de`, `_registrar_log` | Traza corta para la página; escribe el log con `bitacora.registrar`. |
| 542-659 | `_carpeta_logs`, `_archivo_de_logs`, `api_log`, `_leer_historial`, `ubicar_log`, `api_historial`, `api_entrega`, `archivo_para_descargar`, `api_controles` | Paneles «Log» e «Historial», entrega `.zip` y controles. |
| 667-670 | `_lineas_conteo` | Arma las filas de la tabla de conteo para la página. |
| 673-706 | `_resolver_aceleracion` | Resultado, tabla DP, conteo, fuerza bruta y veredicto de la Parte 1. |
| 709-713 | `_conteo_voraz` | Conteo del voraz para la página. |
| 716-764 | `_resolver_auditoria` | Igual para auditoría (y ponderada). |
| 767-802 | `_resolver_combinado` | Igual para presupuesto conjunto. |
| 805-811 | `_cronograma` | Inicio y fin de cada etapa del DAG (para el dibujo). |
| 814-866 | `_resolver_dag` | Igual para el DAG. |
| 869-874 | `RESOLVEDORES` | Diccionario tipo → función que resuelve. |
| 881-975 | `Manejador` | Atiende HTTP: `do_GET`, `do_POST`, archivos estáticos. |
| 978-988 | `main` | Arranca el servidor en `127.0.0.1:8000` (o el puerto dado). |

**Otros archivos de `src/`** (por si acaso):

| Archivo | Qué tiene |
|---|---|
| `bitacora.py` | El log de entrega `[1] ENTRADA … [6] VEREDICTO` (`_informe_*`, `registrar`), `historial.csv`, resumen y `.zip`. `CAMPOS_CONOCIDOS` (95-103) dice qué campos ya sabe escribir; uno nuevo sale solo como «Otros datos». |
| `comprobar.py` | Fuerza bruta de la Parte 1 (`fuerza_bruta` 32-73, `comprobar` 84-100, `veredicto` 103-116). |
| `tabla.py` | Dibuja la tabla DP en la terminal (`formatear` 12-61; no dibuja si B + 1 > 31 columnas). |
| `controles.py` | Resultados esperados de los controles de la guía y `comprobar_control_dag`. |
| `detalle_auditoria.py`, `detalle_combinado.py`, `detalle_dag.py` | Los bloques del detalle en la terminal (funciones `escribir_*`). Los textos «gana por menor índice» están aquí. |
| `verificar.py` | Comprueba todo con un comando: pruebas, `main.py` sobre las carpetas de casos y el servidor. |
| `generar_casos.py` | Genera casos aleatorios reproducibles (`python src/generar_casos.py <n> <semilla>`). |
| `experimentos.py` | Experimentos E1-E12 del informe (tiempos, gráficas). No hace falta tocarlo para un cambio en vivo. |

### 1.3 Copias que hay que cambiar juntas

Hay código repetido **a propósito** (para que medir el tiempo no pague los
contadores). Si cambia uno, cambie el otro o el conteo dejará de coincidir:

| Si cambia… | Cambie también… |
|---|---|
| `aceleracion.llenar_tabla` / `reconstruir` | `aceleracion.contar_por_linea` (137-196) y `resolver_dos_filas` (213-260) |
| `auditoria._voraz` | `auditoria._contar` (244-315); `_mejora` ya es compartida |
| `dag.orden_topologico` / `ruta_mas_larga` | `dag.contar_orden` / `contar_ruta` |
| Un texto de la traza («gana por menor índice») | `detalle_auditoria.py`, `detalle_dag.py`, `bitacora.py` (busque el texto con `Ctrl+Shift+F`) |
| Un resultado esperado | El campo `"esperado"` del caso en `pruebas/casos/*.json` y el `assertEqual` de la prueba |

---

## 2. El recorrido de un caso

Ejemplo: `python src/main.py pruebas/casos/ejemplo_tres_etapas.json`

```
python src/main.py caso.json
 │
 └─ main.main()                                    main.py 539
     ├─ lectura.listar_casos(caso.json)            lectura.py 406   → [caso.json]
     └─ por cada archivo:
         ├─ main.expandir(ruta)                    main.py 490      → [("propio", None, ruta)]
         │    └─ bitacora.describir_formato        bitacora.py 227  (propio / monitor / lote)
         ├─ main._leer_origen(ruta)                main.py 529
         │    └─ lectura.leer_cualquiera(ruta)     lectura.py 311
         │         ├─ lectura._cargar              lectura.py 169   (json.load; si es del monitor → convertir_monitor)
         │         ├─ lectura.tipo_de_caso         lectura.py 77    → "aceleracion"
         │         └─ lectura.validar_caso         lectura.py 39    → (id, B, etapas)   ← si falla: CasoInvalido
         │
         ├─ servidor.respuesta_de(tipo, datos)     servidor.py 485  (lo mismo que recibe la página)
         │    └─ RESOLVEDORES["aceleracion"] = _resolver_aceleracion   servidor.py 673
         │         ├─ main.medir → aceleracion.resolver              main.py 118 / aceleracion.py 58
         │         │                 ├─ llenar_tabla                  aceleracion.py 11
         │         │                 └─ reconstruir                   aceleracion.py 27
         │         ├─ aceleracion.contar_por_linea                    aceleracion.py 137
         │         └─ comprobar.comprobar + comprobar.veredicto       comprobar.py 84 / 103
         │
         ├─ main.correr_validado(...)              main.py 447
         │    ├─ main.medir → aceleracion.resolver (otra vez)
         │    ├─ escribe resultados/<id>.json
         │    ├─ imprime «<id>: acelerar [...], costo .../B, duración ... -> ..., ... ms»
         │    └─ (un solo archivo ⇒ detalle) main.mostrar_detalle      main.py 73
         │         ├─ comprobar.escribir_datos        [1] DATOS
         │         ├─ tabla.formatear                 [2] TABLA Y RECONSTRUCCIÓN
         │         ├─ conteo.escribir_conteo          [3] CONTEO POR LÍNEA
         │         ├─ comprobar.comprobar             [4] FUERZA BRUTA
         │         ├─ comprobar.veredicto             [5] VEREDICTO
         │         └─ escribe resultados/comprobacion/<id>.log
         │
         └─ bitacora.registrar(...)                bitacora.py 792
              ├─ construir_informe → _informe_aceleracion   bitacora.py 269  (resolver, tabla, conteo, fuerza bruta)
              ├─ otros_datos (campos nuevos de la respuesta)  bitacora.py 772
              ├─ medir_tiempo (mediana de 7) y medir_memoria (tracemalloc)
              ├─ escribe resultados/logs/AAAAMMDD-HHMMSS_<id>.log   ← el log de entrega
              ├─ escribe resultados/logs/AAAAMMDD-HHMMSS_<id>.json
              └─ agregar_historial → resultados/historial.csv
     al final de main():
         ├─ escribe resultados/resumen.json
         ├─ imprime «Log: ...» y «Historial: ...»
         ├─ (varios casos o --entrega) bitacora.escribir_resumen  → logs/<fecha>_resumen.log
         └─ (--entrega) bitacora.empaquetar_entrega               → entrega_<fecha>/ y .zip
```

Lo importante:

- **El algoritmo se llama varias veces** (en `respuesta_de`, en
  `correr_validado` y en `bitacora.registrar`), pero siempre es la **misma
  función**. Si cambia `aceleracion.py`, el cambio sale en la terminal, en el
  log y en la página a la vez.
- Para los otros tipos el camino es igual, solo cambia la función del medio:
  auditoría → `correr_auditoria` → `voraz` / `voraz_ponderado` /
  `fuerza_bruta` / `cota`; presupuesto conjunto → `correr_combinado` →
  `combinado.comparar`; DAG → `correr_dag` → `dag_heuristica` / `dag_exacto`.
- Si un algoritmo lanza una excepción, `main` no se detiene: escribe un log
  con veredicto `ERROR` y el traceback (`bitacora.registrar_error`), sigue con
  los demás casos y termina con código 2.
- La página web hace el mismo camino desde `servidor.api_resolver` (452):
  `leer_cualquiera` → `respuesta_de` → `_registrar_log` → `bitacora.registrar`.

```
Página web ──GET /api/resolver──► servidor.api_resolver
                                     ├─ lectura.leer_cualquiera
                                     ├─ servidor.respuesta_de → RESOLVEDORES[tipo]
                                     └─ servidor._registrar_log → bitacora.registrar
```

**Consejo para no ensuciar el repositorio:** `resultados/<id>.json` y
`resultados/comprobacion/` están versionados. Al probar, use otra carpeta de
salida y bórrela después:

```
python src/main.py pruebas/casos/ejemplo_tres_etapas.json salida_prueba
```

(o deshaga con `git checkout -- resultados`).

---

## 3. Recetas de cambios probables

Cada receta se probó de verdad: se aplicó el cambio en una **copia
temporal** del proyecto, se corrieron las 155 pruebas y se anotó qué se
rompía. Los mensajes de error que aparecen abajo son los que salieron. El
repositorio no se tocó.

Pasos de siempre (no se repiten en cada receta):

1. Haga el cambio de la receta.
2. Corra la prueba que se nombra (`python -m unittest pruebas.ARCHIVO -k Nombre`).
3. Si el cambio es **a propósito** y cambia un resultado, actualice el
   `"esperado"` del caso (`pruebas/casos/*.json`) y el `assertEqual` de la
   prueba. Si la prueba falla con un error (`ERROR:`), algo se rompió: no
   cambie la prueba, arregle el código.
4. Corra `python src/verificar.py` hasta que diga `TODO BIEN ✓`.
5. Abra el caso en la web y mire la traza.

### Receta 1. Desempate del voraz de auditoría: menor índice → mayor índice

**Archivo:** `src/auditoria.py`, función `_mejora` (96-103) y el ciclo de
`_voraz` (línea 145).

**Idea:** hoy, si dos interacciones aportan las mismas categorías nuevas,
gana la primera porque se usa `>` (la segunda no la supera). Con `>=` la
segunda sí la reemplaza, así que gana la de **mayor** índice. Hace falta
`aporte > 0` para que una interacción que no aporta nada no le gane a «nadie»
(`mejor_aporte` arranca en 0).

ANTES (`_mejora`):

```python
    if not ponderado:
        return aporte > mejor_aporte
```

DESPUÉS:

```python
    if not ponderado:
        return aporte > 0 and aporte >= mejor_aporte
```

Para que la traza siga diciendo bien quién empató, en `_voraz` (línea 145):

ANTES:

```python
                if _mejora(ponderado, interacciones, j, aporte, mejor, mejor_aporte):  # línea 14
                    mejor, mejor_aporte = j, aporte  # línea 15
                    empatadas = []
                elif con_traza and _empata(ponderado, interacciones, j, aporte, mejor, mejor_aporte):
                    empatadas.append(interacciones[j]["id"])
```

DESPUÉS:

```python
                if _mejora(ponderado, interacciones, j, aporte, mejor, mejor_aporte):  # línea 14
                    if con_traza and _empata(ponderado, interacciones, j, aporte, mejor, mejor_aporte):
                        empatadas.append(interacciones[mejor]["id"])   # la anterior pierde
                    else:
                        empatadas = []
                    mejor, mejor_aporte = j, aporte  # línea 15
                elif con_traza and _empata(ponderado, interacciones, j, aporte, mejor, mejor_aporte):
                    empatadas.append(interacciones[j]["id"])
```

`_contar` (el conteo por línea) llama a la misma `_mejora`, así que no hay
que copiarlo.

**Pruebas que se rompen** (3 fallos, ningún error):

```
FAIL: test_voraz_falla_ana_beto_caro (test_auditoria.CasosDeAuditoria...)
AssertionError: Lists differ: ['Caro', 'Beto', 'Ana'] != ['Caro', 'Ana', 'Beto']
FAIL: test_esperado_de_cada_caso (...) (caso='auditoria_voraz_falla.json')
AssertionError: Lists differ: ['Caro', 'Beto', 'Ana'] != ['Caro', 'Ana', 'Beto']
FAIL: test_costos_iguales_es_el_voraz_sin_costos (test_auditoria.VariantePonderada...)
AssertionError: Lists differ: ['I3'] != ['I7']
```

- Las dos primeras son el cambio esperado: en la vuelta 2 Ana y Beto empatan
  y ahora gana Beto. Arreglo: en `pruebas/casos/auditoria_voraz_falla.json`
  cambie `"voraz"` a `["Caro", "Beto", "Ana"]`; en
  `test_voraz_falla_ana_beto_caro` cambie la lista y
  `empatadas` a `["Ana"]`.
- La tercera dice que el voraz **ponderado** (con todos los costos iguales)
  ya no coincide con el simple: el ponderado sigue con menor índice. Si la
  profesora pide el cambio «en el voraz» en general, haga también el
  ponderado: en `_mejora` cambie `<` por `<=` en
  `costo_j * mejor_aporte < costo_mejor * aporte`. Con ese cambio extra
  probado, la tercera vuelve a pasar y fallan en cambio
  `test_ponderada_ejemplo` (`['I5', 'I3', 'I2'] != ['I2', 'I3', 'I5']`),
  `test_esperado_de_los_casos_ponderados` y
  `test_monitor.Conversion.test_auditoria_ponderada`: actualice sus
  esperados.

**Textos que dicen «menor índice»** (cámbielos a «mayor índice»):
`auditoria.py` 60 y 78; `bitacora.py` 415, 421 (y 462, 468 si cambió el
ponderado); `detalle_auditoria.py` 59, 67 (y 157, 165); `web/pseudocodigo.js`;
`docs/PSEUDOCODIGO.md`; `README.md`. Búsquelos con `Ctrl+Shift+F` →
`menor índice`.

**Verificar:**

```
python -m unittest pruebas.test_auditoria -k Ana
python src/main.py pruebas/casos/auditoria_voraz_falla.json salida_prueba
python src/verificar.py
```

En la web: pestaña Auditoría → `auditoria_voraz_falla` → la vuelta 2 debe
decir «empata con Ana y gana por mayor índice».

### Receta 2. Cambiar el criterio del voraz

**Archivo:** `src/auditoria.py`, `_mejora` (96-103) y `_empata` (106-112).

**2a. Voraz con costos: «menor costo por categoría nueva» → «menor costo»**
(entre las que aportan algo).

ANTES (`_mejora`, rama ponderada):

```python
    return aporte > 0 and (
        mejor == -1
        or interacciones[j]["costo"] * mejor_aporte < interacciones[mejor]["costo"] * aporte
    )
```

DESPUÉS:

```python
    return aporte > 0 and (
        mejor == -1
        or interacciones[j]["costo"] < interacciones[mejor]["costo"]
    )
```

Y en `_empata`, la última línea:

```python
    return interacciones[j]["costo"] * mejor_aporte == interacciones[mejor]["costo"] * aporte   # ANTES
    return interacciones[j]["costo"] == interacciones[mejor]["costo"]                           # DESPUÉS
```

**Pruebas que se rompen** (15 fallos en 6 pruebas):
`test_ponderada_ejemplo` (`(['I5', 'I2', 'I3'], 5) != (['I2', 'I3', 'I5'], 5)`),
`test_ponderada_voraz_falla`, `test_esperado_de_los_casos_ponderados` (los
dos casos), `test_costos_iguales_es_el_voraz_sin_costos`,
`test_monitor.Conversion.test_auditoria_ponderada` y, lo más importante,
`test_cota_en_300_casos_con_costos`:

```
AssertionError: 4 not less than or equal to Fraction(11, 3)
```

Eso quiere decir que **se pierde la garantía H(d)**: con «menor costo» el
voraz puede gastar más que H(d) veces el óptimo. Si se lo piden, la prueba de
la cota ya no es válida para ese criterio: dígalo, y quite o cambie esa
prueba (no es un error del código).

**2b. Voraz sin costos: «más categorías nuevas» → otro criterio.** Todo
está en la rama `if not ponderado:` de `_mejora`. Por ejemplo, «más
categorías nuevas; si empatan, la que cubre más categorías en total»:

```python
    if not ponderado:
        if aporte != mejor_aporte:
            return aporte > mejor_aporte
        return aporte > 0 and len(interacciones[j]["cubre"]) > len(interacciones[mejor]["cubre"])
```

Probado: falla solo `test_costos_iguales_es_el_voraz_sin_costos`
(`['I1', 'I2', 'I3'] != ['I1', 'I3', 'I2']`), porque el ponderado sigue con
el criterio viejo. Los casos de `pruebas/casos/` no cambian. Actualice el
texto «(empate: menor índice)» de `bitacora.py` 415 y `detalle_auditoria.py`
59.

**2c. Una razón distinta** (por ejemplo, `costo / nuevas²`). Nunca divida:
compare `a/b < c/d` como `a·d < c·b` (los dos denominadores son positivos).
Para `costo_j / aporte² < costo_mejor / mejor_aporte²`:

```python
        or interacciones[j]["costo"] * mejor_aporte ** 2 < interacciones[mejor]["costo"] * aporte ** 2
```

y la misma expresión con `==` en `_empata`. Probado: 10 fallos, todos de
resultados nuevos (por ejemplo `test_ponderada_voraz_falla`:
`['X'] != ['Y', 'W']`), y también cambian el presupuesto conjunto
(`test_combinado.CasosCombinados`) y el monitor, porque usan el mismo voraz
ponderado. La prueba de la cota no falló en sus 300 casos, pero eso no
demuestra que la cota H(d) siga valiendo. Cambie también los textos de la
traza: `bitacora.py` 462, 465 y 541 («menor costo/nuevas»), `detalle_auditoria.py`
156-165 y la columna de razones en `_voraz` (línea 144:
`f"{interacciones[j]['costo']}/{aporte}"`).

**Verificar:**

```
python -m unittest pruebas.test_auditoria -k Ponderada
python src/main.py pruebas/casos/ponderada_ejemplo.json salida_prueba
python src/verificar.py
```

### Receta 3. Criterio o desempate de la heurística del DAG

**Archivo:** `src/dag.py`, `_mejor_razon` (343-363). Es la única función
que decide; `dag_heuristica` solo la llama.

**3a. Por mayor `d` en vez de mayor `d/c`.**

ANTES (cuerpo de `_mejor_razon`, después del docstring):

```python
    ci, cj, di, dj = etapas[i]["c"], etapas[j]["c"], etapas[i]["d"], etapas[j]["d"]
    if ci == 0 or cj == 0:
        if ci != cj:
            return ci == 0                     # solo una es infinita
        izquierda = derecha = 0                # las dos infinitas: empatan
    else:
        izquierda, derecha = di * cj, dj * ci
    if izquierda != derecha:
        return izquierda > derecha
    if di != dj:
        return di > dj
    return i < j
```

DESPUÉS:

```python
    di, dj = etapas[i]["d"], etapas[j]["d"]
    if di != dj:
        return di > dj                         # 1. mayor d (ya no se mira c)
    return i < j                               # 2. menor índice
```

**Pruebas que se rompen** (4 fallos):

```
FAIL: test_cadena_heuristica_falla (test_dag.CasosDag...)
AssertionError: Tuples differ: (280, 60, 50) != (280, 120, 30)
FAIL: test_esperados (test_dag.CasosDag...) (caso='dag_cadena_heuristica_falla')
AssertionError: Lists differ: ['3', '2'] != ['1', '2']
FAIL: test_orden_total_contra_definicion (test_controles_guia.Desempate...)
AssertionError: True != False
FAIL: test_costo_cero (test_controles_guia.Desempate...)
AssertionError: False is not true
```

- `dag_cadena_heuristica_falla` era el caso donde la heurística d/c perdía
  contra el exacto. Con «mayor d» la heurística elige 3 y 2 y llega a
  duración 60 con costo 50, **igual que el exacto**: el caso ya no muestra
  que la heurística falla. Actualice el `"esperado"` del caso y el
  `assertEqual` (y, si quiere seguir mostrando una falla, busque otro caso).
- `test_controles_guia.Desempate` prueba el orden de la guía (d/c, luego d,
  luego índice) contra una definición escrita aparte en la prueba: cambie
  esa definición (o esas pruebas) para que diga el orden nuevo.

**3b. Solo el último desempate: menor índice → mayor índice.** Última línea
de `_mejor_razon`: `return i < j` → `return i > j`. Se rompen 3 pruebas,
todas de `test_controles_guia.Desempate`:
`test_razon_y_d_empatan_gana_menor_indice` (`'Y' != 'X'`),
`test_orden_total_contra_definicion` y `test_costo_cero`.

**Textos:** `dag.py` 350 y 378, `bitacora.py` 662, `detalle_dag.py` 91.

**Verificar:**

```
python -m unittest pruebas.test_dag
python -m unittest pruebas.test_controles_guia -k Desempate
python src/main.py pruebas/casos/dag_cadena_heuristica_falla.json salida_prueba
python src/verificar.py
```

### Receta 4. Permitir acelerar una etapa varias veces (mochila ilimitada)

**Archivo:** `src/aceleracion.py`, `llenar_tabla` (11-24) y `reconstruir`
(27-55).

**Idea:** en la 0/1 la casilla mira la fila de **arriba**
(`dp[i - 1][b - c]`, «sin la etapa i»). En la ilimitada mira la **misma
fila** (`dp[i][b - c]`, «ya pude haber usado la etapa i»). Con `c = 0` eso
daría un ahorro infinito, así que una etapa gratis se usa una sola vez.

ANTES (`llenar_tabla`):

```python
        for b in range(presupuesto + 1):
            dp[i][b] = dp[i - 1][b]
            if c <= b and dp[i - 1][b - c] + d > dp[i][b]:
                dp[i][b] = dp[i - 1][b - c] + d
```

DESPUÉS:

```python
        fila = dp[i] if c > 0 else dp[i - 1]   # con c = 0 solo una vez (si no, ahorro infinito)
        for b in range(presupuesto + 1):
            dp[i][b] = dp[i - 1][b]
            if c <= b and fila[b - c] + d > dp[i][b]:
                dp[i][b] = fila[b - c] + d
```

En `reconstruir`, si se aceleró la etapa `i` hay que **quedarse** en `i`
(puede volver a acelerarse):

ANTES:

```python
    for i in range(len(etapas), 0, -1):
        con_i = dp[i][b]
        ...
        if acelerar:
            aceleradas.append(i)
            b -= etapas[i - 1]["c"]
        paso["presupuesto_restante"] = b
        pasos.append(paso)
```

DESPUÉS:

```python
    i = len(etapas)
    while i > 0:
        con_i = dp[i][b]
        ...
        if acelerar:
            aceleradas.append(i)
            b -= etapas[i - 1]["c"]
        if not acelerar or etapas[i - 1]["c"] == 0:
            i -= 1                             # si se aceleró, se queda en la misma etapa
        paso["presupuesto_restante"] = b
        pasos.append(paso)
```

**Qué pasa:** `ejemplo_tres_etapas` da `acelerar [3, 3]`, costo 10, ahorro 8,
duración 22 → 14. Pero `ejemplo_almuerzo` da `[1, 1, 1, 1, 1]`, ahorro 30 y
duración 28 → **−2**: una duración negativa. La regla `d <= t` ya no protege
porque se puede quitar `d` varias veces. Habría que limitar las repeticiones
de cada etapa a ⌊t/d⌋ (eso ya es una mochila *acotada*).

**Pruebas que se rompen:** 680 fallos en 23 pruebas de casi todos los
archivos (aceleración, combinado, DAG en cadena, bitácora, servidor,
robustez, monitor), por ejemplo `EjemplosDeLaGuia.test_tres_etapas`
(`Lists differ: [3, 3] != [1, 3]`), `ConteoDeOperaciones` (`594 != 87`,
porque el conteo ya no es el del Algoritmo 4) y `DosFilas` (la versión de
dos filas sigue siendo 0/1).

**Recomendación:** no cambie `llenar_tabla`. Haga una **función nueva**
`llenar_tabla_ilimitada` (copiando la de arriba con el cambio) y una prueba
nueva para ella; así todo lo demás sigue igual y las 155 pruebas pasan.

**Verificar:**

```
python -m unittest pruebas.test_aceleracion -k EjemplosDeLaGuia
python src/main.py pruebas/casos/ejemplo_tres_etapas.json salida_prueba
python src/verificar.py
```

### Receta 5. Costo mínimo para lograr un ahorro R (leer la última fila)

**Archivo:** `src/aceleracion.py` (función nueva, antes de `reconstruir`,
línea 27) y `pruebas/test_aceleracion.py` (prueba nueva).

**Idea:** `DP[n][b]` es el mayor ahorro gastando como máximo `b`, y la última
fila **nunca baja** al aumentar `b`. Entonces la primera columna con
`DP[n][b] >= R` es el costo mínimo. Se llena la tabla con
`B = suma de todos los c` (con eso cabe cualquier conjunto).

ANTES: no existe.

DESPUÉS (agregar):

```python
def costo_minimo_para_ahorro(etapas, ahorro, presupuesto=None):
    """Menor costo con el que se ahorra al menos `ahorro`; None si ni con todo se logra.

    Llena la tabla con presupuesto = suma de todos los c (o el dado) y busca, en la
    última fila, la primera columna b con DP[n][b] >= ahorro. Como la fila no
    decrece, esa b es el costo mínimo. Costo: O(n*B).
    """
    if presupuesto is None:
        presupuesto = sum(e["c"] for e in etapas)
    fila = llenar_tabla(etapas, presupuesto)[len(etapas)]
    for b, valor in enumerate(fila):
        if valor >= ahorro:
            return b
    return None
```

Prueba nueva (en `pruebas/test_aceleracion.py`, antes de `class DosFilas`):

```python
class CostoMinimo(unittest.TestCase):
    def test_tres_etapas(self):
        from aceleracion import costo_minimo_para_ahorro
        lista = etapas((8, 4, 3), (5, 3, 2), (9, 5, 4))
        self.assertEqual(costo_minimo_para_ahorro(lista, 7), 9)    # {1, 3}
        self.assertEqual(costo_minimo_para_ahorro(lista, 4), 5)    # {3}
        self.assertEqual(costo_minimo_para_ahorro(lista, 0), 0)
        self.assertIsNone(costo_minimo_para_ahorro(lista, 10))     # 3+2+4 = 9 < 10

    def test_contra_fuerza_bruta(self):
        from aceleracion import costo_minimo_para_ahorro
        rng = random.Random(11)
        for _ in range(200):
            lista, _ = caso_aleatorio(rng, max_n=8)
            meta = rng.randint(0, 30)
            costos = [sum(e["c"] for e in g) for t in range(len(lista) + 1)
                      for g in combinations(lista, t) if sum(e["d"] for e in g) >= meta]
            self.assertEqual(costo_minimo_para_ahorro(lista, meta), min(costos) if costos else None)
```

(`etapas`, `caso_aleatorio`, `random` y `combinations` ya están en ese
archivo.)

**Pruebas:** no se rompe ninguna; quedan **157 pruebas, OK**. Para saber
**cuáles** etapas, llame a `reconstruir(dp, etapas, b)` con esa `b`.

**Verificar:**

```
python -m unittest pruebas.test_aceleracion -k CostoMinimo
python src/verificar.py
```

### Receta 6. Que cada categoría se cubra al menos 2 veces

**Archivo:** `src/auditoria.py`: `factibilidad`, `_voraz`, `_contar`,
`LINEAS_VORAZ`, `formula_voraz`, `fuerza_bruta`, `fuerza_bruta_ponderada`,
`es_cobertura`. Es la receta más larga: el cambio toca a todos.

**Idea:** `falta[c]` deja de ser verdadero/falso y pasa a ser **cuántas
veces le falta** a la categoría `c`. Una interacción elegida no se puede
repetir (cada una se elige una vez), así que hacen falta 2 interacciones
distintas que cubran `c`.

1. Constante nueva (debajo de `MAX_INTERACCIONES_FUERZA_BRUTA`, línea 24):

   ```python
   MIN_VECES = 2   # cuántas interacciones elegidas distintas deben cubrir cada categoría
   ```

2. `factibilidad` (35-51): contar en lugar de marcar.

   ```python
   # ANTES                                   # DESPUÉS
   cubierta[c] = False                       veces[c] = 0
   cubierta[c] = True                        veces[c] += 1
   if not cubierta[c]:                       if veces[c] < MIN_VECES:
   ```

   (cambie también el nombre `cubierta = {}` → `veces = {}`).

3. `_voraz` (115-177):

   ```python
   faltan = len(categorias)                  →  faltan = MIN_VECES * len(categorias)
   falta[c] = True                           →  falta[c] = MIN_VECES
   falta[c] = False               # línea 19 →  falta[c] -= 1
   ```

   La línea 13 (`if falta[c]: aporte += 1`) no cambia: una categoría a la
   que le faltan 2 o 1 veces sigue contando 1 por interacción.

4. `_contar` (244-315): **las mismas tres líneas** (`faltan = r` →
   `faltan = MIN_VECES * r`, `falta[c] = True` → `falta[c] = MIN_VECES`,
   `falta[c] = False` → `falta[c] -= 1`). En `LINEAS_VORAZ` la línea 19 pasa
   de `"r", lambda n, r, q: r` a `"2r", lambda n, r, q: MIN_VECES * r`, y en
   `formula_voraz` el `3 * r` pasa a `(2 + MIN_VECES) * r`.

5. `fuerza_bruta`, `fuerza_bruta_ponderada` y `es_cobertura`: hoy unen
   máscaras de bits (`union |= mascaras[j]`, `union == todas`), y eso solo
   dice «al menos una vez». Cámbielas por una función que cuente:

   ```python
   def _cubre_veces(categorias, elegidas):
       """True si cada categoría la cubren al menos MIN_VECES de las elegidas."""
       veces = {c: 0 for c in categorias}
       for inter in elegidas:
           for c in inter["cubre"]:
               veces[c] += 1
       return all(v >= MIN_VECES for v in veces.values())
   ```

   y use `_cubre_veces(categorias, [interacciones[j] for j in grupo])` en
   lugar de `union == todas`.

**Qué pasa:** en `auditoria_ejemplo` hacen falta las 5 interacciones. Un
ejemplo chico donde se ve bien: categorías S, P, F; I1 = {S, P, F},
I2 = {S, P}, I3 = {F}, I4 = {S, P, F} → el voraz elige `['I1', 'I4']`
(óptimo 2).

**Pruebas que se rompen:** 123 fallos y 9 errores en 26 pruebas
(auditoría, combinado, bitácora, monitor, servidor). Ejemplos:

```
AssertionError: Lists differ: ['I1', 'I2', 'I3', 'I4', 'I5'] != ['I1', 'I4']
auditoria.NoFactible: nadie cubre: F, L
```

Los fallos son resultados nuevos (actualice esperados). Los **errores**
`NoFactible` vienen de casos aleatorios de las pruebas que se armaron
pensando en cubrir **una** vez; habría que cambiar `caso_aleatorio` en las
pruebas para que cada categoría esté en al menos 2 interacciones. El
presupuesto conjunto (`combinado.py`) también cambia, porque usa la misma
auditoría.

**Ojo:** la cota H(d) se demostró para cubrir una vez; para cubrir 2 veces
no la comprobamos.

**Verificar:**

```
python -m unittest pruebas.test_auditoria -k test_ejemplo
python src/main.py pruebas/casos/auditoria_ejemplo.json salida_prueba
python src/verificar.py
```

### Receta 7. Agregar un campo nuevo al JSON de entrada y validarlo

**Archivo:** `src/lectura.py`, `validar_caso` (39-65). Ejemplo: un campo
opcional `"nombre"` en cada etapa de aceleración.

ANTES (línea 63):

```python
        etapas.append({"t": t, "c": c, "d": d})
```

DESPUÉS:

```python
        nueva = {"t": t, "c": c, "d": d}
        if "nombre" in etapa:                  # campo nuevo, opcional
            nueva["nombre"] = _texto_no_vacio(etapa["nombre"], f"el nombre de la etapa {i}")
        etapas.append(nueva)
```

`_texto_no_vacio` (68-71) ya existe: lanza `CasoInvalido` si el valor no es
un texto o está vacío. Para un número use `_entero_no_negativo` (32-36).

Prueba nueva (en `pruebas/test_aceleracion.py`, clase `Validacion`):

```python
    def test_nombre_de_etapa(self):
        _, _, lista = validar_caso({"id": "x", "B": 1, "etapas": [{"t": 2, "c": 1, "d": 1, "nombre": "lavar"}]})
        self.assertEqual(lista[0]["nombre"], "lavar")
        _, _, lista = validar_caso({"id": "x", "B": 1, "etapas": [{"t": 2, "c": 1, "d": 1}]})
        self.assertNotIn("nombre", lista[0])           # sigue siendo opcional
        for malo in ("", 5, None):
            with self.assertRaises(CasoInvalido):
                validar_caso({"id": "x", "B": 1, "etapas": [{"t": 2, "c": 1, "d": 1, "nombre": malo}]})
```

**Pruebas:** no se rompe ninguna; quedan **156, OK**.

**Cuidado:**
- Si lo vuelve **obligatorio** (agregarlo a `for campo in ("t", "c", "d")`,
  línea 55), **todos** los casos de `pruebas/casos/` y `casos_demo/` dejan de
  validar: habría que agregarles el campo.
- Para un campo de **todo el caso** (no de cada etapa), valídelo antes del
  `return` y devuélvalo; pero `validar_caso` devuelve una tupla de 3 y la
  usan muchos lugares: es más seguro guardarlo dentro de cada etapa o en otro
  diccionario.
- Si viene del monitor, agregue la traducción en `_CAMPOS_ETAPA_MONITOR`
  (línea 200-208).
- Para auditoría el lugar es `validar_auditoria` (87-143); para el DAG,
  `validar_dag` (324-384).

**Verificar:**

```
python -m unittest pruebas.test_aceleracion -k Validacion
python src/verificar.py
```

En la web: suba un JSON con `"nombre": ""` y debe salir la alerta con el
mensaje de `CasoInvalido`.

### Receta 8. Cambiar el formato de salida o agregar una línea al log

**8a. Una línea nueva en el log de entrega** (`resultados/logs/*.log`).
**Archivo:** `src/bitacora.py`, `_informe_aceleracion` (269-347); el
bloque `[2] RESULTADO` está en `inf.resultado` (281-286).

ANTES:

```python
        f"Duración: Σt = {T} → {r['duracion_final']}",
    ]
```

DESPUÉS:

```python
        f"Duración: Σt = {T} → {r['duracion_final']}",
        f"Porcentaje ahorrado: {100 * r['reduccion'] / T:.1f} %" if T else "Porcentaje ahorrado: no aplica (Σt = 0)",
    ]
```

(Cuidado con dividir entre `T = 0`.) Las líneas largas las corta solas
`_envolver` a 80 columnas. Prueba nueva en `pruebas/test_bitacora.py`, clase
`FormatoDelLog`:

```python
    def test_porcentaje_ahorrado(self):
        correr(CASOS / "ejemplo_tres_etapas.json", self.salida)
        texto = self.logs()[0].read_text(encoding="utf-8")
        self.assertIn("Porcentaje ahorrado: 31.8 %", texto.split("[3] TRAZA")[0])   # 7 de 22
```

**Pruebas:** no se rompe ninguna; quedan **156, OK**. Para los otros tipos,
el bloque equivalente está en `_informe_auditoria` (380-493),
`_informe_conjunto` (496-622) y `_informe_paralelo` (625-714).

Atajo sin tocar `bitacora.py`: si agrega una clave nueva al diccionario que
devuelve el resolver (por ejemplo en `servidor._resolver_aceleracion`), sale
sola en el log bajo «Otros datos» (`otros_datos`, línea 772).

**8b. La línea que imprime la terminal.** **Archivo:** `src/main.py`,
`correr_validado` (463-468).

ANTES:

```python
        f"duración {resultado['duracion_original']} -> {resultado['duracion_final']}, "
        f"{tiempo_ms:.3f} ms"
```

DESPUÉS:

```python
        f"duración {resultado['duracion_original']} -> {resultado['duracion_final']}, "
        f"ahorro {resultado['reduccion']}, "
        f"{tiempo_ms:.3f} ms"
```

Salida: `ejemplo_tres_etapas: acelerar [1, 3], costo 9/10, duración 22 -> 15, ahorro 7, 0.006 ms`.
**Pruebas:** ninguna revisa ese texto; 155, OK. Las líneas de los otros tipos
están en `correr_auditoria`, `correr_combinado` y `correr_dag`.

**Verificar:**

```
python -m unittest pruebas.test_bitacora
python src/main.py pruebas/casos/ejemplo_tres_etapas.json salida_prueba
python src/verificar.py
```

y abra el `.log` nuevo de `salida_prueba/logs/` (o el panel «Log» de la web).

### Receta 9. Reconstruir con ≥ en vez de > (qué pasa en los empates)

**Archivo:** `src/aceleracion.py`, `reconstruir` (27-55), línea 40.

**Primero entender:** en `llenar_tabla` cambiar `>` por `>=` **no cambia
ningún número** de la tabla (si son iguales, da lo mismo cuál se guarde). Lo
que sí cambia es la **reconstrucción**: hoy se acelera la etapa `i` solo si
`DP[i][b] != DP[i-1][b]`, o sea, si acelerarla **mejora estrictamente**. En
un empate (acelerar o no da el mismo ahorro) hoy **no** se acelera.

«Con ≥» = en un empate, **sí** acelerar:

ANTES:

```python
        acelerar = con_i != sin_i
```

DESPUÉS:

```python
        c, d = etapas[i - 1]["c"], etapas[i - 1]["d"]
        acelerar = c <= b and dp[i - 1][b - c] + d >= con_i
```

(`c <= b` es obligatorio: si la etapa no cabe no se puede acelerar.)

**Ejemplo donde se nota:** etapas (t, c, d) = (5, 1, 0) y (8, 4, 3), B = 5.
Con `>` sale `[2]`, costo 4. Con `≥` sale `[1, 2]`, costo 5: gasta 1 más en
una etapa que ahorra 0. **El ahorro es el mismo** (3), pero el conjunto y el
costo cambian.

**Pruebas que se rompen** (2 pruebas, 227 sub-casos):

```
FAIL: test_igual_a_resolver_en_300_casos (test_aceleracion.DosFilas...)
    (conjuntos distintos, p. ej. [1, 2, 4, 5, 8, 10, 11] contra [1, 2, 4, 5, 6, 8, 10, 11])
FAIL: test_formula_en_500_casos_aleatorios (test_aceleracion.ConteoDeOperaciones...)
AssertionError: 3 != 4
```

- `DosFilas`: `resolver_dos_filas` guarda el bit con `>` y sigue eligiendo
  lo de antes. Cambie también su condición (línea 235):
  `if c <= b and anterior[b - c] + d > mejor:` → `... >= mejor:`.
- `ConteoDeOperaciones`: `k` (cuántas etapas se aceleran) es otro y
  `contar_por_linea` (copia aparte) sigue con `!=`. Cambie también ahí
  (línea 179):

  ```python
          if dp[i][b] != dp[i - 1][b]:                                   # ANTES
          c = etapas[i - 1]["c"]                                         # DESPUÉS
          if c <= b and dp[i - 1][b - c] + etapas[i - 1]["d"] >= dp[i][b]:
  ```

Con los **tres** cambios (`reconstruir`, `resolver_dos_filas`,
`contar_por_linea`) se probó de nuevo: **155 pruebas, OK**. Ningún caso de
`pruebas/casos/` cambia de respuesta (no tienen empates); los empates solo
salen en los casos aleatorios de las pruebas.

**9b. El error típico: escribir `acelerar = con_i >= sin_i`.** Como
`DP[i][b] >= DP[i-1][b]` **siempre** es verdad, acelera todas las etapas
(`ejemplo_tres_etapas` → `[1, 2, 3]`), el presupuesto `b` se vuelve negativo y
`dp[i][b]` con `b` negativo o lee la casilla equivocada sin avisar (Python
acepta índices negativos) o revienta con `IndexError`. Probado: 219 fallos y
231 errores. Es el error que se muestra en la sección 4.2.

**Verificar:**

```
python -m unittest pruebas.test_aceleracion -k DosFilas
python -m unittest pruebas.test_aceleracion -k ConteoDeOperaciones
python src/verificar.py
```

### Receta 10. Memoria O(B) con dos filas (y por qué se pierde la reconstrucción)

**Archivo:** `src/aceleracion.py`. Ya existe `resolver_dos_filas`
(213-260), que guarda **un bit por casilla**. La versión que guarda solo
dos filas y nada más es esta (función nueva, antes de `resolver_dos_filas`):

```python
def reduccion_dos_filas(etapas, presupuesto):
    """Solo DP[n][B] con dos filas: memoria O(B), tiempo O(n*B). No reconstruye."""
    anterior = [0] * (presupuesto + 1)
    for etapa in etapas:
        c, d = etapa["c"], etapa["d"]
        actual = anterior[:]                   # fila i empieza igual a la fila i-1
        for b in range(c, presupuesto + 1):
            if anterior[b - c] + d > actual[b]:
                actual[b] = anterior[b - c] + d
        anterior = actual                      # la fila i-1 se pierde aquí
    return anterior[presupuesto]
```

Prueba nueva (en `pruebas/test_aceleracion.py`, antes de `class Validacion`):

```python
class DosFilasSinBits(unittest.TestCase):
    def test_misma_reduccion(self):
        from aceleracion import reduccion_dos_filas
        rng = random.Random(123)
        for _ in range(300):
            lista, B = caso_aleatorio(rng, max_n=15, max_b=60)
            self.assertEqual(reduccion_dos_filas(lista, B), resolver(lista, B)["reduccion"])
```

**Pruebas:** 156, OK.

**Por qué no se puede reconstruir:** `reconstruir` necesita comparar
`DP[i][b]` con `DP[i-1][b]` para **todas** las `i`, de la última a la
primera. Con dos filas, al terminar solo queda la fila `n`; las filas
`0 … n-1` se fueron sobrescribiendo (`anterior = actual`). Sabemos **cuánto**
se ahorra, pero no **qué** etapas. Por eso `resolver_dos_filas` guarda,
además de las dos filas, un bit por casilla en `decisiones` (un `bytearray`)
= «aquí convino acelerar» (se pone en 1 cuando corre la línea 8 del
Algoritmo 4): son n·(B+1) **bits** en lugar de (n+1)·(B+1) enteros, y con
esos bits se recorre hacia atrás igual que en `reconstruir`.

**Verificar:**

```
python -m unittest pruebas.test_aceleracion -k DosFilas
python src/verificar.py
```

---

## 4. Cómo correr las pruebas y leer un error

### 4.1 Correr las pruebas

Desde la carpeta del proyecto (la que tiene `src/` y `pruebas/`):

| Qué | Comando |
|---|---|
| Todas (155 pruebas, unos 20 s) | `python -m unittest discover -s pruebas` |
| Un archivo | `python -m unittest pruebas.test_dag` |
| Las que tengan un texto en el nombre | `python -m unittest pruebas.test_dag -k ramas` |
| El mismo filtro en todos los archivos | `python -m unittest discover -s pruebas -k Desempate` |
| Una sola prueba exacta | `python -m unittest pruebas.test_auditoria.CasosDeAuditoria.test_voraz_falla_ana_beto_caro` |
| Ver el nombre de cada prueba mientras corre | agregue `-v` al final |

Cuidado: **`-k` distingue mayúsculas y minúsculas**. `-k desempate` no
encuentra la clase `Desempate` y dice `Ran 0 tests … NO TESTS RAN`; hay que
escribir `-k Desempate`. El texto se busca en `archivo.Clase.metodo`.

Qué significa el resultado:

- `OK` o `OK (skipped=10)`: todo bien. Las 10 saltadas son normales (faltan
  archivos que no están en el repositorio: el caso base del monitor y los dos
  controles de la guía).
- `FAILED (failures=2)`: dos `assert` no se cumplieron (el código corre pero
  da otro número).
- `FAILED (errors=1)`: una prueba lanzó una excepción (el código se rompió).

### 4.2 Leer un error de Python

Un error tiene dos partes. Ejemplo real (receta 9b de esta guía, aplicada a
propósito):

```
ERROR: test_casos_aleatorios (test_aceleracion.ContraFuerzaBruta.test_casos_aleatorios)
----------------------------------------------------------------------
Traceback (most recent call last):
  File "pruebas\test_aceleracion.py", line 80, in test_casos_aleatorios
    r = resolver(lista, presupuesto)
  File "src\aceleracion.py", line 61, in resolver
    aceleradas, pasos = reconstruir(dp, etapas, presupuesto)
  File "src\aceleracion.py", line 38, in reconstruir
    con_i = dp[i][b]
IndexError: list index out of range
```

- La primera línea (`ERROR: test_casos_aleatorios (...)`) dice **qué prueba**.
- El bloque `Traceback` es la cadena de llamadas, de la de afuera (la
  prueba) a la de adentro (donde reventó).
- La última línea dice **qué pasó**.

Aquí: la prueba llamó a `resolver`, `resolver` llamó a `reconstruir`, y en
la línea 38 de `aceleracion.py` el índice `b` se salió de la fila (se volvió
negativo porque se aceleraron etapas que no cabían).

Cómo leerlo, **de abajo hacia arriba**:

1. **La última línea** dice *qué* pasó: el tipo de error y el mensaje.
   - `AssertionError: Lists differ: [3, 3] != [1, 3]`: en estas pruebas
     se escribe `assertEqual(lo_que_dio_el_código, lo_esperado)`, así que
     **la izquierda es lo que dio su código y la derecha lo que se
     esperaba**. Si duda, abra la línea de la prueba que sale en el
     traceback.
   - `KeyError: 'nombre'`: se pidió `diccionario["nombre"]` y no existe.
   - `IndexError: list index out of range`: un índice fuera de la lista
     (típico: `b` negativo o `i` igual a `n`).
   - `TypeError: ... not supported between ...`: se comparó o sumó algo de
     un tipo raro (por ejemplo, `None + 1`).
   - `NameError: name 'x' is not defined`: un nombre mal escrito o una
     variable que no existe en ese lugar.
   - `CasoInvalido: ...`: no es un error del programa, es el validador de
     `lectura.py` rechazando el caso (el mensaje dice por qué).
2. **La línea `File "...", line N, in funcion`** más abajo que sea de
   `src/` dice *dónde* pasó. Ábrala en ese número.
3. **La línea `FAIL: test_x (test_y.Clase.test_x)`** dice *qué prueba*
   falló: con eso puede volver a correr solo esa (tabla de arriba).

Si el error sale en la página web, la alerta roja muestra el mensaje y las
últimas líneas de la traza; la última dice archivo, línea y error. Si sale en
`main.py`, el traceback queda en la sección `[3] TRAZA` del `.log` del caso.

### 4.3 Regla de oro

Después de **cualquier** cambio, aunque sea un texto:

```
python src/verificar.py
```

Corre las pruebas, `main.py` sobre `pruebas/casos/` y `casos_demo/`, y el
servidor. Al final debe decir `VEREDICTO: TODO BIEN ✓`. Si dice
`HAY PROBLEMAS ✗`, la lista de arriba tiene una línea `✗` por cada cosa que
falló. Tarda menos de un minuto y no escribe nada en el repositorio.

Después **abra el caso en la web**:

```
python src/servidor.py
```

→ <http://127.0.0.1:8000> → la pestaña del tipo de caso → elija el caso en
«Ejemplos y casos subidos» → revise que el resultado y las ✓ sean los que
espera. (Si el cambio rompe un resolver, la página muestra una alerta con la
traza en lugar de quedarse en blanco.)

Si cambió a propósito un resultado (por ejemplo, un desempate), es normal que
fallen las pruebas que tenían el número viejo: actualice el `"esperado"` del
caso y el `assertEqual` de la prueba, y vuelva a correr `verificar.py` hasta
que diga TODO BIEN.

---

## 5. Ejercicios de práctica (sin solución)

Para hacerse entre los integrantes: uno lee el enunciado, el otro lo hace sin
IA, con esta guía, y al final corre `python src/verificar.py`. Cronometren;
la meta es menos de 10 minutos por ejercicio.

1. **Validación.** Que un caso de aceleración con `B` mayor que 10 000 se
   rechace con el mensaje «B es demasiado grande». ¿Qué prueba agregaría?
2. **Desempate de la Parte 1.** Cuando acelerar o no acelerar la etapa `i`
   dan el mismo ahorro, que se prefiera la que **gasta menos presupuesto**.
   ¿Cambia la reducción? ¿Cambia el conjunto en algún caso de
   `pruebas/casos/`?
3. **Voraz de auditoría.** En un empate de categorías nuevas, que gane la
   interacción que cubre **más categorías en total** (no solo nuevas); si
   también empatan, la de menor índice. ¿Qué prueba se rompe y por qué?
4. **Heurística del DAG.** Que entre las candidatas solo se puedan acelerar
   etapas con `d ≥ 2`. Corra `dag_ramas` antes y después y explique la
   diferencia.
5. **Salida de la terminal.** Que la línea de un caso de aceleración muestre
   también el ahorro en porcentaje con un decimal. ¿Algún test revisa ese
   texto?
6. **Log de entrega.** Agregar al bloque `[4] EFICIENCIA` del log de un caso
   de auditoría la línea «Interacciones revisadas en total: N». ¿El log sigue
   cabiendo en 80 columnas?
7. **Formato del monitor.** Que el monitor pueda traer
   `"reduccion_tiempo_si_acelera"` con el nombre alterno `"ahorro"`. ¿Dónde
   se traduce?
8. **Presupuesto conjunto.** Que `comparar` devuelva además el porcentaje
   del presupuesto que se gasta en auditar con la exacta. ¿Dónde aparece el
   campo nuevo en el log sin tocar `bitacora.py`?
9. **Conteo.** Cambie `llenar_tabla` para que recorra `b` desde `c` hasta
   `B` (sin pasar por las columnas donde la etapa no cabe). ¿Sigue
   coincidiendo el conteo por línea? ¿Qué hay que cambiar para que sí?
10. **Exacto del DAG.** Entre subconjuntos de igual duración y costo, que el
    exacto prefiera el que acelera **menos etapas**. Encuentre un caso pequeño
    donde se note.
