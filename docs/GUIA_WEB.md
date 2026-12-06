# Guía de la página web

La carpeta `web/` tiene una página para ver, paso a paso, lo que hacen los algoritmos del proyecto. **La página no calcula nada**: todo (tabla DP, reconstrucción, vueltas del voraz, rutas críticas, conteos, fuerza bruta) lo calcula `src/servidor.py` con las mismas funciones de `src/main.py`. La página solo decide qué mostrar en cada paso.

## 1. Cómo abrirla

No hace falta internet ni instalar nada (solo Python 3):

```bash
python src/servidor.py
```

y abrir <http://127.0.0.1:8000> en el navegador. Para otro puerto: `python src/servidor.py 8001`.

## 2. Cómo se usa

### Cabecera

Una sola cabecera fija arriba:

- a la izquierda, **Proyecto Ruta** y las 5 pestañas: **Acelerar · Auditar · Ponderada · Presupuesto conjunto · En paralelo**;
- a la derecha, tres botones que sirven para todas las pestañas: **Subir archivo**, **Pegar JSON** y **Formatos aceptados**.

Lo que se sube (o se arrastra sobre cualquier parte de la página, o se pega) **se abre en la pestaña que le corresponde**, aunque se haya subido desde otra. La caja de **Pegar JSON** también trae el desplegable **Casos de demostración** (los archivos de `casos_demo/`).

### Franja de resultado

Debajo de la cabecera, en cada pestaña, está la franja con:

- el desplegable **Ejemplos y casos subidos** (solo los de esa pestaña);
- el título del caso, el resultado **hasta el paso actual** (por ejemplo, mientras se llena la tabla: «fila 2 de 3 · mejor ahorro 5») y las comprobaciones ✓;
- el cambio de modo **Paso a paso** (por defecto) / **Ver todo**.

### Paso a paso: todo en una pantalla

En una pantalla de 1366×768 o más grande, la página ocupa exactamente el alto de la ventana y **no hace scroll de página**:

```
┌───────────────────────────────────────────────────────────────────────────────┐
│ Proyecto Ruta  Acelerar Auditar …          Subir archivo  Pegar JSON  Formatos │
├───────────────────────────────────────────────────────────────────────────────┤
│ [Ejemplos ▾]  Título · duración 22 → 15 · acelerar [1, 3]  Conteo ✓ FB ✓  Paso│Todo │
├──────────────────────────┬────────────────────────────────────────────────────┤
│ Enunciado (3 líneas)     │ Paso 4/11 · Tabla DP   [Pseudocódigo][Claves][Datos]│
│   ver más                │                                                    │
│ Datos (tablas compactas) │        visualización del paso actual               │
│ 1 Datos · 2 Tabla · …    │        (tabla DP, grafo, barras…)                  │
│ ← Anterior ▶ Siguiente → │                                                    │
│ ┌ frase del paso ──────┐ │                                                    │
│ └──────────────────────┘ │                                                    │
└──────────────────────────┴────────────────────────────────────────────────────┘
```

- **Columna izquierda (≈ 35 %)**: enunciado resumido (con «ver más»), datos en tablas compactas, chips de secciones, controles y la frase del paso. Si no cabe, solo esta columna hace scroll.
- **Columna derecha (≈ 65 %)**: la visualización del paso. Si no cabe, la fuente se achica sola; si aun así no cabe (casos grandes), hay scroll dentro del lienzo, nunca de la página.
- Se avanza con **Siguiente / Anterior / Reproducir** o con las flechas **← →** del teclado.
- **Ver todo** muestra el informe completo en tarjetas, con scroll normal.
- En pantallas de menos de 1000 px las columnas se apilan (controles, frase, visualización, enunciado, datos) y la página sí hace scroll.

### Paneles desplegables

Arriba de la columna derecha hay seis botones (Pseudocódigo, Claves, Datos completos, Log, Historial y Comparar) que abren un panel sobre la derecha (no empuja el contenido). Dentro del panel se puede pasar de uno a otro, y se cierra con **Esc** o con la **✕**.

- **Pseudocódigo**: el pseudocódigo exacto del proyecto con su numeración de líneas (`web/pseudocodigo.js`). Los algoritmos del informe se copian como salen en `informe/informe.tex`; Auditoría-FB, Auditoría-Ponderada-FB, Pérdida, Orden-Topológico y Ruta-Más-Larga, como salen en `docs/PSEUDOCODIGO.md`. Si el caso trae conteo, al lado de cada línea aparece la columna **veces** (lo que contó el servidor) con su fórmula y el total. En el paso a paso se resaltan las líneas del paso actual (por ejemplo, llenar una fila de la tabla = líneas 6–8; reconstruir = 14–15; una vuelta del voraz = 8–19).

  | Pestaña | Algoritmos (plegado = se abre con un clic) |
  |---|---|
  | Acelerar | Aceleración-DP; plegado: Aceleración-FB |
  | Auditar | Factibilidad, Voraz-Auditoría; plegado: Auditoría-FB |
  | Ponderada | líneas 14–15 del voraz ponderado, Auditoría-Ponderada-FB; plegado: Voraz-Auditoría completo |
  | Presupuesto conjunto | Combinada-Exacta, Pérdida; plegados: Aceleración-DP y el voraz ponderado, con sus veces |
  | En paralelo | Orden-Topológico, Ruta-Más-Larga, DAG-Heurística, DAG-Exacto |

- **Claves**: lo esencial para la sustentación de cada pestaña (qué resuelve, modelo, tiempo, garantías), con una línea verde que lo aplica al caso abierto (`web/claves.js`).
- **Datos completos**: el JSON del caso (con botón para copiarlo) y sus tablas enteras, para cuando la columna izquierda solo muestra un resumen.
- **Log** y **Historial**: el `.log` del caso abierto y `resultados/historial.csv`, con la descarga de la entrega en `.zip`.
- **Comparar** (`web/comparar.js`, servidor `GET /api/comparar`, lógica en `src/comparar.py`): corre en el caso abierto el algoritmo del proyecto y las otras formas de resolverlo que ya están en el proyecto, y los mide igual que el log (tiempo = mediana de 7 corridas, 1 si la fuerza bruta es grande; memoria = pico de `tracemalloc` en una corrida aparte). Muestra una tabla (algoritmo, resultado, operaciones o combinaciones, tiempo, memoria, cota de TIEMPO y de MEMORIA), dos barras (tiempo y memoria) y una conclusión, por ejemplo «DP del proyecto tardó 0,071 ms contra 41,6 ms de fuerza bruta: 500 veces más rápido».

  | Pestaña | Qué compara |
  |---|---|
  | Acelerar | DP del proyecto vs fuerza bruta (2^n); no hay fuerza bruta recursiva en el proyecto |
  | Auditar | voraz vs fuerza bruta (2^m subconjuntos) |
  | Ponderada | voraz con costos vs fuerza bruta ponderada (2^m) |
  | Presupuesto conjunto | exacta vs voraz vs fuerza bruta conjunta (2^m·2^n pares) |
  | En paralelo | heurística vs exacto (2^n) |

  Si el caso pasa del límite que el proyecto ya usa para esa fuerza bruta (n ≤ 20 en Acelerar, m ≤ 20 en Auditar y Ponderada, m + n ≤ 22 en Presupuesto conjunto, n ≤ 18 en En paralelo), la fila dice «no se corre: 2^n = … combinaciones» y no trae tiempo. Por qué cada algoritmo es así y cómo se podría mejorar: [`docs/EFICIENCIA_Y_DISENO.md`](EFICIENCIA_Y_DISENO.md).

**Por qué esta distribución.** En un portátil o un proyector de 1366×768 se ve todo sin bajar: la franja con el resultado, la frase que explica el paso y el dibujo, grande, a la derecha. Lo que se consulta de vez en cuando (pseudocódigo, claves, datos completos) va en paneles que se abren encima y no quitan espacio.

## 3. Formatos aceptados

El servidor detecta el formato solo. Cada caso que sale se valida por separado con `src/lectura.py` y se guarda en `casos_web/` con un nombre que dice de dónde vino: `AAAAMMDD-HHMMSS_<archivo>_<problema>.json` (en un lote, `<archivo>_<n.º de caso>_<problema>`).

### a) Formato propio

Aceleración (pestaña Acelerar; sin `tipo`):

```json
{"id": "mi_cadena", "B": 10, "etapas": [{"t": 8, "c": 4, "d": 3}, {"t": 5, "c": 3, "d": 2}]}
```

Auditoría (pestaña Auditar). Si todas las interacciones traen `costo`, va a la pestaña Ponderada:

```json
{"id": "mi_auditoria", "tipo": "auditoria", "categorias": ["S", "P", "F"],
 "interacciones": [{"id": "I1", "cubre": ["S", "P"]}, {"id": "I2", "cubre": ["F"]}]}
```

Presupuesto conjunto:

```json
{"id": "mi_combinado", "tipo": "combinado", "B": 16,
 "etapas": [{"t": 9, "c": 4, "d": 4}, {"t": 7, "c": 3, "d": 2}],
 "categorias": ["S", "P"],
 "interacciones": [{"id": "I1", "cubre": ["S", "P"], "costo": 8}, {"id": "I2", "cubre": ["S"], "costo": 3},
                   {"id": "I3", "cubre": ["P"], "costo": 3}]}
```

En paralelo:

```json
{"id": "mi_grafo", "tipo": "dag", "B": 4,
 "etapas": [{"id": "A", "t": 3, "c": 1, "d": 2}, {"id": "B", "t": 5, "c": 2, "d": 3}, {"id": "C", "t": 2, "c": 3, "d": 1}],
 "aristas": [["A", "C"], ["B", "C"]]}
```

### b) Monitor con variante

`parametros.variante` es `auditoria_ponderada`, `presupuesto_conjunto`, `paralelo_sin_cruce` o `paralelo_con_cruces`. Sale un solo caso.

```json
{"caso": "mi_variante",
 "parametros": {"variante": "paralelo_sin_cruce", "presupuesto_aceleracion_B": 3},
 "flujo": [{"origen": "E01", "destino": "E02"}],
 "etapas": [{"id": "E01", "duracion_normal": 4, "costo_aceleracion": 1, "reduccion_tiempo_si_acelera": 2},
            {"id": "E02", "duracion_normal": 6, "costo_aceleracion": 2, "reduccion_tiempo_si_acelera": 3}]}
```

### c) Monitor completo (sin variante)

Como `casos/entrada_G3_mochila_20_nodos.json`. De un solo archivo salen hasta 5 casos:

| Problema | Cómo se arma | Pestaña |
|---|---|---|
| aceleración | B = `presupuesto_aceleracion_B`; solo si el flujo es la cadena en orden | Acelerar |
| auditoría | cada etapa es una interacción que cubre `riesgos_cubiertos_auditoria_completa` | Auditar |
| ponderada | igual, con costo = `costo_auditoria` o, si falta, el de la variación `"completa"` | Ponderada |
| presupuesto conjunto | solo si existe `presupuesto_conjunto_aceleracion_y_auditoria` | Presupuesto conjunto |
| en paralelo | B = `presupuesto_aceleracion_B`, aristas = `flujo` | En paralelo |

Las variaciones `"parcial"` se ignoran (la respuesta lo dice en una nota). El servidor no repite la conversión: arma copias del JSON con `parametros.variante` puesta y llama a `lectura.convertir_monitor`.

```json
{"caso": "mi_monitor",
 "parametros": {"presupuesto_aceleracion_B": 5, "presupuesto_conjunto_aceleracion_y_auditoria": 12},
 "flujo": [{"origen": "E01", "destino": "E02"}],
 "categorias_riesgo": [{"id": "R1", "categoria": "privacidad", "importancia": 1},
                       {"id": "R2", "categoria": "sesgo", "importancia": 1}],
 "etapas": [
   {"id": "E01", "duracion_normal": 8, "costo_aceleracion": 3, "reduccion_tiempo_si_acelera": 3,
    "riesgos_cubiertos_auditoria_completa": ["R1"],
    "variaciones_auditoria": [{"id": "completa", "costo": 2, "riesgos_cubiertos": ["R1"]}]},
   {"id": "E02", "duracion_normal": 6, "costo_aceleracion": 2, "reduccion_tiempo_si_acelera": 2,
    "riesgos_cubiertos_auditoria_completa": ["R1", "R2"],
    "variaciones_auditoria": [{"id": "parcial", "costo": 2, "riesgos_cubiertos": ["R2"]},
                              {"id": "completa", "costo": 4, "riesgos_cubiertos": ["R1", "R2"]}]}]}
```

### d) Lote

Una lista `[caso, caso, …]` o `{"casos": [...]}`. Cada elemento puede estar en cualquiera de los formatos a), b) o c).

```json
{"casos": [
  {"id": "lote_a", "B": 3, "etapas": [{"t": 5, "c": 2, "d": 2}]},
  {"id": "lote_b", "tipo": "auditoria", "categorias": ["S"], "interacciones": [{"id": "I1", "cubre": ["S"]}]}
]}
```

## 4. Cómo subir un lote y qué responde

1. Desde cualquier pestaña, **Subir archivo** en la cabecera (o arrastrarlo sobre la página, o **Pegar JSON** → **Correr**).
2. Aparece una tarjeta con el formato detectado y una tabla con ✓ o ✗ por cada caso. Para los que cargaron hay un botón **Abrir en «pestaña»**. Para los que fallaron se muestran el mensaje del servidor y una línea **«Cómo arreglarlo»**.
3. Se guardan los buenos aunque alguno falle. El servidor responde 201 si guardó al menos uno y 400 si no guardó ninguno.

Un archivo con un solo caso se abre directamente en su pestaña. Si no carga, sale una tarjeta roja con el archivo, el formato detectado, el mensaje del servidor y «Cómo arreglarlo». Si el JSON está mal escrito, dice la línea y la columna.

La API (por si se quiere usar sin la página): `POST /api/casos` con `{"nombre": "x.json", "texto": "<archivo tal cual>"}` (o `"contenido": <objeto JSON>`). Responde `{"formato", "guardados": [...], "fallidos": [...], "notas": [...]}`.

## 5. Casos de demostración (`casos_demo/`)

Están en el desplegable «Casos de demostración» de la caja **Pegar JSON**; al elegir uno se sube como si fuera un archivo.

| Archivo | Qué pasa al subirlo |
|---|---|
| `monitor_completo_demo.json` | monitor completo → 5 casos, uno por pestaña (con nota sobre las variaciones «parcial») |
| `monitor_variantes_demo.json` | lote de 4 casos del monitor → Ponderada, Presupuesto conjunto y 2 en En paralelo |
| `lote_mixto_demo.json` | lote de 5 casos propios → uno en cada pestaña |
| `lote_con_un_error.json` | 4 ✓ y 1 ✗ (el caso 3: `d <= t`) |
| `mal_falta_campo.json` | alerta: a la etapa 2 le falta "c" |
| `mal_d_mayor_t.json` | alerta: una etapa no puede ahorrar más de lo que dura |
| `mal_ciclo.json` | alerta: el flujo tiene un ciclo (A, B, C) |
| `mal_variante.json` | alerta: variante desconocida, con la lista de las que se aceptan |
| `mal_json_roto.json` | alerta: JSON mal escrito en la línea 6, columna 5 |
| `mal_categoria_inexistente.json` | alerta: I2 cubre "Z", que no está en categorias |
| `mal_flujo_no_cadena_conjunto.json` | alerta: el flujo no es una cadena (usar una variante en paralelo) |

## 6. Qué probar en cada pestaña

Cada ejemplo muestra su enunciado en la columna izquierda (completo con «ver más»): la situación, qué muestra el caso y qué se debería ver. Estos son los ejemplos recomendados para una demostración:

| Pestaña | Ejemplo | Qué se debe ver |
|---|---|---|
| Acelerar | `ejemplo_tres_etapas` | La tabla DP se llena fila por fila; la reconstrucción marca ↖ en las etapas 3 y 1. Resultado: acelerar [1, 3], costo 9 de 10, duración 22 → 15. |
| Acelerar | `voraz_por_razon_falla` | Acelerar [2, 3]: 280 → 60 (elegir por ahorro por peso daría peor). |
| Auditar | `auditoria_voraz_falla` | Vuelta 1: gana Caro (cubre 4). El voraz usa 3 (Caro, Ana, Beto) y el mínimo es 2 (Ana, Beto); 3/2 = 1,5 ≤ H(4) ≈ 2,083. |
| Auditar | `auditoria_no_factible` | Tarjeta roja «Nadie cubre: T». |
| Ponderada | `ponderada_voraz_falla` | Vuelta 1: gana Y (30 ÷ 3 = 10 < 44 ÷ 4 = 11). El voraz cuesta 45 (Y, W) y el mínimo 44 (X). |
| Presupuesto conjunto | `combinado_con_perdida` | a* = 44 y aᵥ = 45; sobran 6 y 5; DP[n][6] = 6 y DP[n][5] = 4. Pérdida 2, tope teórico 6. |
| Presupuesto conjunto | `combinado_infactible` | Tarjetas rojas: 44 > 40 y 45 > 40. |
| En paralelo | `dag_ramas` | Ruta crítica B → C → D (11). La heurística acelera B y A: 11 → 8. El exacto acelera B y D: 11 → 7. |
| En paralelo | `monitor_g3_variante_4` | Con cruces: heurística 52 contra exacto 49. |

Los enunciados están en `web/descripciones.js`, el pseudocódigo en `web/pseudocodigo.js` y las claves en `web/claves.js`. Un caso subido sin descripción muestra un resumen automático (cuántas etapas, B, categorías…).
