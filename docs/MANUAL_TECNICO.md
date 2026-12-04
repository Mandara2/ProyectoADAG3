# Manual técnico

- **Proyecto:** aceleración de una cadena de etapas bajo presupuesto (Parte 1) y cobertura mínima de auditoría (Parte 2), Subproyecto 3.
- **Curso:** Análisis y Diseño de Algoritmos 2026-B, Universidad de Caldas.
- **Grupo 3:** Rafael Medina e Isabela Guerrero.
- **Repositorio:** https://github.com/Mandara2/ProyectoADAG3
- **Entrega:** viernes 6 de noviembre de 2026.

Este manual explica cómo está construida la solución, cómo se ejecuta, qué formatos usa, cómo se verificaron sus resultados y cuáles son sus límites.

**Sobre los nombres.** En este manual, *comprobación por fuerza bruta* es la verificación de la parte 1 que hace `src/comprobar.py`. La palabra *auditoría* se reserva para la segunda parte del Subproyecto 3, la cobertura mínima de auditoría (sección 12).

## 1. Qué resuelve

Una cadena tiene `n` etapas en serie. La etapa `i` dura `t_i`; acelerarla cuesta `c_i` y le quita `d_i` unidades de tiempo (`0 <= d_i <= t_i`). Con un presupuesto entero `B`, el programa elige qué etapas acelerar para que la cadena dure lo menos posible.

Como la duración sin acelerar, `Σ t_i`, es fija, el programa maximiza la reducción `Σ d_i` de las etapas elegidas, con la condición de que `Σ c_i <= B`. Es una mochila 0/1: el costo hace de peso y la reducción hace de valor.

## 2. Requisitos e instalación

- Python 3.10 o superior. Se probó con Python 3.12.10 en Windows 11.
- No usa librerías externas, así que no hay que instalar dependencias.

```bash
git clone https://github.com/Mandara2/ProyectoADAG3.git
cd ProyectoADAG3
```

Todos los comandos de este manual se ejecutan desde la raíz del repositorio.

## 3. Ejecución

| Qué se quiere | Comando |
| --- | --- |
| Correr un solo caso, con su detalle completo | `python src/main.py ruta/al/caso.json` |
| Correr todos los casos de una carpeta | `python src/main.py pruebas/casos` |
| Lo mismo, con el detalle completo de cada caso | `python src/main.py pruebas/casos --detalle` |
| Elegir dónde guardar las salidas | `python src/main.py pruebas/casos otra_carpeta` |
| Comprobar un caso o una carpeta por fuerza bruta | `python src/comprobar.py pruebas/casos` |
| Correr las pruebas automáticas | `python -m unittest discover -s pruebas` |
| Generar un caso aleatorio | `python src/generar_casos.py <n> <semilla> [carpeta]` |
| Correr un caso de auditoría con sus seis bloques | `python src/main.py pruebas/casos/auditoria_voraz_falla.json` |
| Correr un caso combinado (presupuesto conjunto) con sus siete bloques | `python src/main.py pruebas/casos/combinado_con_perdida.json` |
| Experimentos de la Parte 1 (E1–E4) | `python src/experimentos.py --parte1` |
| Correr un caso de etapas en paralelo con sus ocho bloques | `python src/main.py pruebas/casos/dag_ramas.json` |
| Experimentos de las variantes (E9–E12) | `python src/experimentos.py --variantes` |
| Solo los de etapas en paralelo (E11–E12) | `python src/experimentos.py --dag` |
| Experimentos de la Parte 2 (E5–E7) | `python src/experimentos.py --parte2` |

Por defecto las salidas se guardan en `resultados/`. Por cada caso, el programa imprime una línea en pantalla:

```text
ejemplo_tres_etapas: acelerar [1, 3], costo 9/10, duración 22 -> 15, 0.007 ms
```

Con un solo archivo, o con `--detalle`, después de esa línea se imprime el detalle del caso en cuatro bloques separados:

| Bloque | Qué muestra |
| --- | --- |
| `[1] DATOS DEL CASO` | `n`, `B`, la duración sin acelerar y `t`, `c`, `d` de cada etapa |
| `[2] PROGRAMACIÓN DINÁMICA` | La tabla DP con el camino de la reconstrucción entre corchetes, la reconstrucción paso a paso y el resultado (sección 6.4) |
| `[3] COMPROBACIÓN POR FUERZA BRUTA` | Cada combinación revisada, sin usar la DP, y las soluciones óptimas (sección 6.5) |
| `[4] VEREDICTO` | `COINCIDE`, `NO COINCIDE` o `SIN COMPROBAR` (si el caso tiene más de 20 etapas) |

Los bloques 3 y 4 también se guardan en `resultados/comprobacion/<id>.log`, y el resumen incluye el campo `coincide_con_fuerza_bruta`.

Si un caso es inválido, el programa lo reporta y sigue con los demás:

```text
roto.json: INVÁLIDO, en la etapa 1 no se cumple d <= t (3 > 2)
```

## 4. Formato de entrada

Cada caso es un archivo `.json`:

```json
{
  "id": "ejemplo_tres_etapas",
  "B": 10,
  "etapas": [
    { "t": 8, "c": 4, "d": 3 },
    { "t": 5, "c": 3, "d": 2 },
    { "t": 9, "c": 5, "d": 4 }
  ]
}
```

| Campo | Tipo | Significado |
| --- | --- | --- |
| `id` | texto | Nombre del caso. También es el nombre del archivo de salida. |
| `B` | entero `>= 0` | Presupuesto total. |
| `etapas` | lista | Una entrada por etapa, en el orden de la cadena. |
| `t` | entero `>= 0` | Duración normal de la etapa. |
| `c` | entero `>= 0` | Costo de acelerarla. |
| `d` | entero, `0 <= d <= t` | Tiempo que se reduce si se acelera. |
| `esperado` | opcional | Respuesta conocida. Solo la usan las pruebas automáticas; el programa la ignora. |

Las etapas se numeran desde 1 según su posición en la lista.

Un caso se rechaza si:
- No es JSON válido.
- Le falta `id`, `B` o `etapas`.
- `etapas` no es una lista, o una etapa no tiene `t`, `c` y `d`.
- Algún número no es un entero mayor o igual a 0.
- En alguna etapa `d > t`.

**Sobre el caso del monitor.** El monitor compartió un caso de referencia (`casos/entrada_G3_mochila_20_nodos.json`) en otro formato: trae, además de los datos de aceleración, datos de auditoría y de variantes de entregas posteriores. Como esta entrega cubre solo la aceleración, el programa usa el formato de esta sección y no lee ese archivo; si se le pasa, lo reporta como inválido.

## 5. Formato de salida

Por cada caso se crea `resultados/<id>.json`:

| Campo | Significado |
| --- | --- |
| `id`, `n` | Nombre del caso y número de etapas |
| `tiempo_ms` | Tiempo promedio de 5 ejecuciones del algoritmo, en milisegundos. No incluye la lectura del archivo. |
| `etapas_aceleradas` | Etapas elegidas, en orden |
| `costo_usado`, `presupuesto` | Lo que se gastó y lo que había |
| `reduccion` | Tiempo total quitado: `DP[n][B]` |
| `duracion_original`, `duracion_final` | Duración antes y después de acelerar |
| `traza.casillas_tabla` | Tamaño de la tabla: `(n+1)(B+1)` |
| `traza.reconstruccion` | Una fila por etapa, de la última a la primera: `etapa`, `b`, `DP[i][b]`, `DP[i-1][b]`, `decision` y `presupuesto_restante` |
| `traza.tabla` | La tabla DP completa. Solo aparece si tiene menos de 500 casillas. |

Además se crea `resultados/resumen.json`, con una fila por caso. Cuando se corre con detalle (un solo archivo o `--detalle`), cada fila incluye `coincide_con_fuerza_bruta`: `true`, `false` o `null` si el caso es demasiado grande para comprobarlo. Al correr un solo archivo, `resumen.json` queda solo con ese caso; para tenerlo completo hay que correr la carpeta.

Con detalle también se crea `resultados/comprobacion/<id>.log`, con el registro de la comprobación por fuerza bruta (sección 6.5).

**Relación con la guía de la primera entrega.** Para el G3, la guía pide entregar, por cada caso, el resultado, el tiempo y una traza con los estados y decisiones de la programación dinámica, las etapas aceleradas y los costos. Cada `resultados/<id>.json` cubre esos puntos así:

| Lo que pide la guía | Campo de la salida |
| --- | --- |
| Resultado | `etapas_aceleradas`, `reduccion`, `duracion_original`, `duracion_final` |
| Tiempo por caso | `tiempo_ms` |
| Estados y decisiones de la DP | `traza.reconstruccion` y, si es pequeña, `traza.tabla` |
| Etapas aceleradas | `etapas_aceleradas` |
| Costos | `costo_usado` y `presupuesto` |
| Traza identificada por caso | El archivo se llama igual que el `id` del caso |

La cobertura de auditoría que menciona la guía no aplica, porque esta entrega cubre solo el primer problema del Subproyecto 3. La sección 6 del informe muestra la traza del caso `ejemplo_tres_etapas` e indica dónde está la de cada caso.

## 6. Estructura del código

```text
src/
├── lectura.py        lee y valida los casos
├── aceleracion.py    algoritmo: tabla, reconstrucción y traza
├── main.py           corre los casos, mide el tiempo y escribe las salidas
├── tabla.py          dibuja en la terminal la tabla DP y la reconstrucción
├── comprobar.py      comprueba por fuerza bruta y compara con la DP
└── generar_casos.py  crea casos aleatorios reproducibles
pruebas/
├── test_aceleracion.py
└── casos/            casos propios, con respuesta esperada cuando n <= 16
resultados/
├── <id>.json         resultado, tiempo y traza de cada caso
├── resumen.json      una fila por caso
└── comprobacion/     registro de la comprobación por fuerza bruta de cada caso
casos/                caso de referencia del monitor (otro formato; ver sección 4)
docs/
├── manual_tecnico.tex este manual, en LaTeX (mismo estilo que el informe)
├── MANUAL_TECNICO.md  este manual, en Markdown
└── MANUAL_TECNICO.pdf versión en PDF
informe/
└── informe.tex       informe de la entrega
```

### 6.1 `lectura.py`

Es el único archivo que conoce el formato de entrada. Si los casos llegan en otro formato, solo cambia este archivo.

| Función | Qué hace |
| --- | --- |
| `validar_caso(datos)` | Revisa un caso ya cargado y devuelve `(id, B, etapas)`. Lanza `CasoInvalido` con un mensaje claro si algo falla. |
| `leer_caso(ruta)` | Abre el archivo, lo convierte de JSON y llama a `validar_caso`. |
| `listar_casos(ruta)` | Si `ruta` es un archivo, devuelve solo ese; si es una carpeta, devuelve sus `.json` en orden alfabético. |

### 6.2 `aceleracion.py`

| Función | Qué hace | Costo |
| --- | --- | --- |
| `llenar_tabla(etapas, B)` | Construye la tabla DP de `(n+1) x (B+1)` | `O(n·B)` |
| `reconstruir(dp, etapas, B)` | Recorre la tabla hacia atrás y decide qué etapas se aceleraron | `O(n)` |
| `resolver(etapas, B)` | Llama a las dos anteriores y arma el resultado con su traza | `O(n·B)` |

### 6.3 `main.py`

1. Recibe un archivo o una carpeta.
2. Para cada caso: lo lee con `leer_caso`, ejecuta `resolver` 5 veces midiendo con `time.perf_counter()` y promedia el tiempo.
3. Escribe `resultados/<id>.json` e imprime la línea resumen.
4. Si es un solo archivo o se pidió `--detalle`, imprime los cuatro bloques con `tabla.py` y las funciones de `comprobar.py`, y guarda el registro de la comprobación.
5. Al final escribe `resultados/resumen.json`.

### 6.4 `tabla.py`

Dibuja en la terminal lo que hizo la DP con un caso: es el bloque 2 del detalle.

- **La tabla DP**, con una fila por etapa (etiquetada con su `c` y su `d`) y una columna por presupuesto `b`. Las casillas por las que pasa la reconstrucción van entre corchetes. Solo se dibuja si tiene hasta 31 columnas (`B <= 30`) y menos de 500 casillas; si no, se avisa y se omite.
- **La reconstrucción**, de la última etapa a la primera, con la decisión de cada paso.
- **El resultado** en una línea.

```text
Etapas \ b   |  0   1   2   3   4   5   6   7   8   9  10
---------------------------------------------------------
0 ninguna    |  0  [0]  0   0   0   0   0   0   0   0   0
1 (c=4, d=3) |  0   0   0   0   3  [3]  3   3   3   3   3
2 (c=3, d=2) |  0   0   0   2   3  [3]  3   5   5   5   5
3 (c=5, d=4) |  0   0   0   2   3   4   4   5   6   7  [7]
```

### 6.5 `comprobar.py`

Comprueba la DP de forma independiente: busca el óptimo sin usar la tabla, probando todas las combinaciones.

| Función | Qué hace |
| --- | --- |
| `escribir_datos(B, etapas, escribir)` | Escribe los datos del caso (bloque 1 del detalle). |
| `fuerza_bruta(etapas, B, escribir)` | Prueba los `2^n` subconjuntos y registra cada uno. Devuelve la reducción máxima y todas las soluciones óptimas. |
| `comprobar(etapas, B, escribir)` | Llama a `fuerza_bruta` y escribe el óptimo (bloque 3). Devuelve `None` si el caso tiene más de 20 etapas. |
| `veredicto(dp, fuerza, escribir)` | Compara la DP con la fuerza bruta y escribe `COINCIDE`, `NO COINCIDE` o `SIN COMPROBAR` (bloque 4). |
| `comprobar_caso(id, B, etapas, escribir)` | Hace todo lo anterior para un caso; es lo que usa el comando `python src/comprobar.py`. |

Para cada caso de hasta 20 etapas prueba los `2^n` subconjuntos en orden de tamaño. De cada uno registra:

- Qué etapas se aceleran y cuánto cuesta.
- Si cabe en el presupuesto. Si no cabe, lo anota y no lo evalúa.
- La reducción y la duración resultantes.
- Si es un nuevo mejor o empata con el mejor.

Al final lista todas las soluciones óptimas, corre la DP y escribe `COINCIDE` si la DP eligió una de ellas, o `NO COINCIDE` si no. El registro se imprime y se guarda en `resultados/comprobacion/<id>.log`. Con más de 1.024 combinaciones (más de 10 etapas) solo se escriben las que mejoran el resultado, para que el archivo no sea enorme. Termina con código 1 si algún caso no coincide.

Fragmento del registro de `ejemplo_tres_etapas`:

```text
    #  Etapas aceleradas       Costo  Cabe Reducción Duración  Nota
    6  {1, 3}                      9  sí           7       15  nuevo mejor
    7  {2, 3}                      8  sí           6       16
    8  {1, 2, 3}                  12  no           -        -  no cabe: 12 > 10

Programación dinámica: acelera {1, 3}, reducción 7, costo 9.
Resultado: COINCIDE. La DP encontró una de las soluciones óptimas.
```

### 6.6 `generar_casos.py`

Crea un caso aleatorio a partir de `n` y una semilla. La misma semilla siempre produce el mismo caso. Cada etapa tiene `t` entre 1 y 20, `d` entre 0 y `t` y `c` entre 1 y 15. El presupuesto es la mitad de la suma de los costos, para que no todas las etapas quepan.

## 7. El algoritmo, paso a paso

`DP[i][b]` es la mayor reducción que se puede lograr usando solo las primeras `i` etapas y gastando como máximo `b`.

- `DP[0][b] = 0`: sin etapas no hay reducción.
- Si `c_i > b`, la etapa `i` no cabe: `DP[i][b] = DP[i-1][b]`.
- Si `c_i <= b`, se toma la mejor opción entre no acelerarla, `DP[i-1][b]`, y acelerarla, `DP[i-1][b - c_i] + d_i`.

La respuesta es `DP[n][B]`.

**Reconstrucción.** Se empieza en `i = n`, `b = B`. Si `DP[i][b]` es distinto de `DP[i-1][b]`, la etapa `i` se usó: se acelera y `b` baja en `c_i`. Si son iguales, no se aceleró. Luego se pasa a `i - 1`.

**Ejemplo** (`ejemplo_tres_etapas`, con `B = 10` y etapas `(t, c, d)`: `(8, 4, 3)`, `(5, 3, 2)` y `(9, 5, 4)`):

| Etapa | b | DP[i][b] | DP[i-1][b] | Decisión | Presupuesto restante |
| --- | --- | --- | --- | --- | --- |
| 3 | 10 | 7 | 5 | acelerar | 5 |
| 2 | 5 | 3 | 3 | no acelerar | 5 |
| 1 | 5 | 3 | 0 | acelerar | 1 |

Se aceleran las etapas 1 y 3, con costo 9. La reducción es 7 y la duración pasa de 22 a 15.

**Por qué no hace falta guardar las decisiones.** La comparación al llenar la tabla es estricta (`>`): si acelerar empata con no acelerar, se queda el valor de no acelerar. Por eso `DP[i][b] != DP[i-1][b]` ocurre exactamente cuando la etapa `i` se aceleró, y la reconstrucción no necesita una segunda tabla.

**Memoria.** La tabla completa ocupa `O(n·B)` enteros, y la reconstrucción la necesita entera. Una variante que solo guarda dos filas de valores y un bit por casilla con la decisión reduciría la memoria sin cambiar el orden `O(n·B)`; queda para la entrega de experimentación.

## 8. Casos de prueba propios

Están en `pruebas/casos/`. La respuesta esperada se calculó por fuerza bruta, probando todos los subconjuntos, sin usar la DP.

| Caso | Qué prueba | Reducción esperada |
| --- | --- | --- |
| `ejemplo_tres_etapas` | Caso básico con traza conocida | 7 |
| `ejemplo_almuerzo` | El presupuesto se usa completo | 22 |
| `voraz_por_razon_falla` | Elegir por mejor razón `d/c` daría 160; el óptimo es 220 | 220 |
| `borde_presupuesto_cero` | `B = 0` | 0 |
| `borde_costo_cero` | Una etapa con costo 0 se acelera sin gastar | 2 |
| `borde_nada_cabe` | Ninguna etapa cabe en el presupuesto | 0 |
| `borde_todo_cabe` | Todas caben | 11 |
| `borde_sin_reduccion` | Una etapa con `d = 0` | 4 |
| `aleatorio_n15_s7` | Caso generado con 15 etapas | 87 |
| `aleatorio_n200_s1` | Caso grande: 200 etapas, `B = 824` | sin respuesta esperada; mide tiempo |

## 9. Pruebas automáticas

`python -m unittest discover -s pruebas` corre 80 pruebas: 23 de la Parte 1 (`pruebas/test_aceleracion.py`), 24 de la Parte 2 y su variante ponderada (`pruebas/test_auditoria.py`, secciones 12.5 y 13), 14 del presupuesto conjunto (`pruebas/test_combinado.py`, sección 14.4) y 19 de las etapas en paralelo (`pruebas/test_dag.py`, sección 15.4). Las de la Parte 1 son:

- Los ejemplos con resultado y traza conocidos.
- Los casos borde.
- Todos los casos de `pruebas/casos`, comparados con su campo `esperado`.
- 300 casos aleatorios con semilla fija, comparados contra fuerza bruta.
- La validación: `d > t`, presupuesto no entero, `etapas` que no es lista y JSON mal escrito.
- La comprobación por fuerza bruta: coincide con la DP en los casos propios, registra las 8 combinaciones del ejemplo y no intenta comprobar casos de más de 20 etapas.
- La vista de la tabla: marca con corchetes el camino de la reconstrucción y no dibuja tablas de más de 31 columnas.

## 10. Resultados verificados

Estos son los resultados de la versión entregada. Se obtienen con `python src/main.py pruebas/casos --detalle`, y cada uno se verificó de tres formas: contra su respuesta esperada, contra la comprobación por fuerza bruta del programa y contra una fuerza bruta escrita aparte.

| Caso | n | B | Reducción | Esperada | Comprobación por fuerza bruta |
| --- | --- | --- | --- | --- | --- |
| `ejemplo_tres_etapas` | 3 | 10 | 7 | 7 | COINCIDE |
| `ejemplo_almuerzo` | 3 | 5 | 22 | 22 | COINCIDE |
| `voraz_por_razon_falla` | 3 | 50 | 220 | 220 | COINCIDE |
| `borde_presupuesto_cero` | 2 | 0 | 0 | 0 | COINCIDE |
| `borde_costo_cero` | 2 | 0 | 2 | 2 | COINCIDE |
| `borde_nada_cabe` | 2 | 2 | 0 | 0 | COINCIDE |
| `borde_todo_cabe` | 3 | 100 | 11 | 11 | COINCIDE |
| `borde_sin_reduccion` | 2 | 5 | 4 | 4 | COINCIDE (hay 2 soluciones óptimas) |
| `aleatorio_n15_s7` | 15 | 33 | 87 | 87 | COINCIDE (32.768 combinaciones) |
| `aleatorio_n200_s1` | 200 | 824 | 942 | — | SIN COMPROBAR (`2^200` combinaciones) |

El caso de 200 etapas no se puede comprobar por fuerza bruta. Su resultado se verificó con una programación dinámica distinta, de una sola fila, que también da 942.

Para repetir la verificación:

```bash
python -m unittest discover -s pruebas
python src/main.py pruebas/casos --detalle
```

El primer comando debe terminar con `Ran 47 tests` y `OK`. El segundo debe mostrar, para la Parte 1, 9 veces `Resultado: COINCIDE` y 1 vez `Resultado: SIN COMPROBAR`; para la Parte 2, los resultados de la sección 12.6.

## 11. Limitaciones

- **Pseudo-polinomial:** el tiempo y la memoria crecen con el valor de `B`. Con un `B` de millones, la tabla tiene millones de casillas por etapa y puede no caber en memoria.
- Solo acepta valores enteros. Un `B` con decimales se rechaza.
- Si hay varias soluciones óptimas, devuelve una sola. Por cómo funciona la reconstrucción, cuando hay empate prefiere no acelerar la etapa de número mayor.
- La tabla completa solo se guarda en la traza si tiene menos de 500 casillas, para que los archivos de salida no sean enormes.
- La comprobación por fuerza bruta solo alcanza casos de hasta 20 etapas.
- No lee el formato del caso de referencia del monitor (sección 4).
- La fuerza bruta de la auditoría solo alcanza casos de hasta 20 interacciones; con más, el voraz se corre pero no se compara con el óptimo.
- En el presupuesto conjunto, `combinada_exacta` usa esa fuerza bruta (hasta 20 interacciones); `combinada_voraz` no tiene ese límite. La fuerza bruta conjunta del veredicto solo corre con `m + n <= 22`.
- En las etapas en paralelo, `dag_exacto` solo corre con `n <= 18`; con más etapas solo se corre la heurística.

## 12. Parte 2: cobertura mínima de auditoría

Hay `n` interacciones candidatas a auditar y `r` categorías de riesgo. Cada interacción, si se audita, cubre un subconjunto de categorías. Se busca el menor número de interacciones que cubra todas las categorías. Es *Set Cover*, NP-difícil, así que se resuelve con un voraz que usa a lo sumo `H(d)` veces el óptimo, y en casos pequeños se compara con el óptimo real calculado por fuerza bruta. El pseudocódigo con la numeración de líneas está en [`docs/PSEUDOCODIGO.md`](PSEUDOCODIGO.md) (secciones 3, 4 y 5).

### 12.1 Formato de entrada

```json
{
  "id": "auditoria_voraz_falla",
  "tipo": "auditoria",
  "categorias": ["S", "P", "F", "A", "T", "L"],
  "interacciones": [
    { "id": "Ana",  "cubre": ["S", "P", "F"] },
    { "id": "Beto", "cubre": ["A", "T", "L"] },
    { "id": "Caro", "cubre": ["S", "P", "A", "T"] }
  ],
  "esperado": { "factible": true, "voraz": ["Caro", "Ana", "Beto"], "optimo": 2 }
}
```

| Campo | Significado |
| --- | --- |
| `tipo` | Debe ser `"auditoria"`. Un caso sin `tipo` (o con `"aceleracion"`) es de la Parte 1. |
| `categorias` | Nombres de las `r` categorías, sin repetir. |
| `interacciones` | Una entrada por interacción, con `id` (texto, sin repetir) y `cubre` (lista de categorías, sin repetir). |
| `esperado` | Opcional; solo lo usan las pruebas. |

Un caso se rechaza (INVÁLIDO) si le falta un campo, si una categoría o un `id` está repetido, o si una interacción cubre una categoría que no está en `categorias`. Un caso donde nadie cubre alguna categoría **no** es inválido: se lee bien y el programa reporta que no es factible.

`src/lectura.py` decide el tipo con `tipo_de_caso`. `leer_caso` sigue leyendo solo casos de aceleración, `leer_auditoria` lee los de auditoría y `leer_cualquiera` lee ambos. `listar_casos(carpeta)` devuelve solo los de aceleración (como antes); `main.py` usa `listar_casos(carpeta, incluir_auditoria=True)`.

### 12.2 Ejecución y salida

```bash
python src/main.py pruebas/casos/auditoria_voraz_falla.json
```

En la línea de resumen se ve la selección del voraz, el óptimo y la razón:

```text
auditoria_voraz_falla: auditar ['Caro', 'Ana', 'Beto'] (3 de 3), óptimo 2, razón 1.500 <= H(4) = 2.083, 0.004 ms
```

Con un solo archivo, o con `--detalle`, se imprimen seis bloques, que también quedan en `resultados/comprobacion/<id>.log`:

| Bloque | Qué muestra |
| --- | --- |
| `[1] DATOS DEL CASO` | `n`, `r` y lo que cubre cada interacción |
| `[2] FACTIBILIDAD` | Si alguna categoría no la cubre nadie, dice cuál y se salta al veredicto |
| `[3] VORAZ PASO A PASO` | En cada paso: categorías que faltan, aporte de cada interacción no elegida, la elegida y si hubo empate |
| `[4] CONTEO POR LÍNEA` | Veces esperadas y contadas de cada línea 1–20, las cantidades `k, N, P, Q, U, S`, el total contra `3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S` y la comprobación de `N = kn − k(k−1)/2` |
| `[5] FUERZA BRUTA` | Óptimo real (solo `n <= 20`), `d`, `H(d)` y la razón voraz/óptimo |
| `[6] VEREDICTO` | `ÓPTIMO`, `DENTRO DE LA COTA`, `NO FACTIBLE`, `SIN COMPARAR` o `FALLA` |

`resultados/<id>.json` guarda `tipo`, `n`, `r`, `factible`, `faltantes`, `voraz`, `tamano_voraz`, `tiempo_ms` (promedio de 5 ejecuciones), y si `n <= 20` también `optimo`, `optimo_elegidas`, `d`, `H_d`, `razon` y `cumple_cota`. El campo `traza` tiene un elemento por paso del voraz.

### 12.3 Código

| Archivo | Qué hace |
| --- | --- |
| `src/auditoria.py` | `factibilidad` (O(n·r)), `voraz` (con traza; `con_traza=False` para medir), `contar_voraz_por_linea` y la tabla `LINEAS_VORAZ`, `formula_voraz`, `fuerza_bruta` (máscaras de bits, `n <= 20`), `armonico`, `cota` y `es_cobertura` |
| `src/detalle_auditoria.py` | Escribe los seis bloques del detalle |
| `src/main.py` | Si el caso es de auditoría, llama a `correr_auditoria` y `mostrar_detalle_auditoria` |
| `src/experimentos.py` | `--parte2`: E5, E6 y E7 |

### 12.4 Función de eficiencia del voraz

Contando una unidad por línea ejecutada (la condición de un ciclo de `m` vueltas cuenta `m + 1`):

`T(n, r) = 3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S`

donde `k` son las interacciones elegidas, `N = kn − k(k−1)/2` las interacciones no elegidas revisadas, `P` las categorías revisadas al calcular aportes, `Q` las que todavía faltaban, `U` las veces que cambia la mejor de una vuelta y `S` la suma de `|cubre|` de las elegidas. Como `k <= mín(n, r)` y cada vuelta cuesta `O(n·r)`, `T(n, r) = O(n·r·mín(n, r))`.

### 12.5 Casos y pruebas

| Caso | Qué prueba | Voraz | Óptimo |
| --- | --- | --- | --- |
| `auditoria_ejemplo` | Caso básico: elige `I1` y luego `I4` | 2 | 2 |
| `auditoria_voraz_falla` | Ana, Beto y Caro: el voraz no es óptimo, `3/2 <= H(4)` | 3 | 2 |
| `auditoria_no_factible` | Nadie cubre `T` | — | — |
| `auditoria_borde_una_cubre_todo` | Una interacción cubre todo | 1 | 1 |

`pruebas/test_auditoria.py` revisa esos casos y su `esperado`; 500 casos aleatorios (semilla 5050) donde el conteo coincide con la fórmula y `N = kn − k(k−1)/2`; 300 casos pequeños (semilla 3030) donde el voraz siempre da una cobertura válida y `voraz/óptimo <= H(d)`; `H(d)`, y la validación del formato.

### 12.6 Resultados verificados

| Caso | n | r | Voraz | Óptimo | Conteo = fórmula | Veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| `auditoria_ejemplo` | 5 | 5 | I1, I4 | 2 | 148 = 148 | ÓPTIMO |
| `auditoria_voraz_falla` | 3 | 6 | Caro, Ana, Beto | 2 | 155 = 155 | DENTRO DE LA COTA |
| `auditoria_no_factible` | 5 | 5 | — | — | — | NO FACTIBLE (falta `T`) |
| `auditoria_borde_una_cubre_todo` | 3 | 5 | I2 | 1 | 85 = 85 | ÓPTIMO |

### 12.7 Experimentos (`python src/experimentos.py --parte2`)

Mismas reglas que la Parte 1: semillas fijas, generación fuera del tiempo, `gc` desactivado, 1 calentamiento + 7 repeticiones, mediana, mínimo y máximo. Salen `resultados/experimentos/E5_voraz_vs_n.csv`, `E6_voraz_vs_r.csv`, `E7_razon_voraz_optimo.csv` y en `figuras/` las gráficas `E5_*.png`, `E6_*.png` (tiempo, cociente, log-log y operaciones) y `E7_razon.png`.

- **E5:** `n` = 200, 400, 800, 1600, 3200 con `r = 50`.
- **E6:** `r` = 25, 50, 100, 200, 400 con `n = 500`.
- **E6b:** los mismos `r` con `n = 500` en una familia de peor caso (`generar_peor_caso`): `k = r/2 + 1` elecciones con interacciones de unas `r/2` categorías, que alcanza el orden de `n·r·mín(n, r)`. Se corre sola con `python src/experimentos.py --e6b` (compara con el CSV de E6 ya guardado). Salen `E6b_voraz_peor_caso.csv` y `figuras/E6b_*.png`.
- **E7:** 300 casos con `n <= 18`: razón voraz/óptimo contra `H(d)`.

Los números y su lectura están en el informe (sección de la Parte 2) y en [`docs/REPORTE_AUDITORIA.md`](REPORTE_AUDITORIA.md).

## 13. Variante 1: cobertura ponderada

Auditar la interacción `j` cuesta `a_j` (entero ≥ 0) y se busca cubrir todas las categorías con **costo total mínimo**. El voraz ponderado es el mismo voraz de la sección 12 con una sola línea distinta, la 14:

`si nuevas > 0 y (mejor = 0 o a[j]·maxNuevas < a[mejor]·nuevas)`

Elige la interacción de menor costo por categoría nueva (productos cruzados, sin decimales; en un empate, la de menor índice). Usa a lo sumo `H(d)` veces el costo óptimo (Chvátal, 1979). Pseudocódigo: secciones 6 y 7 de [`docs/PSEUDOCODIGO.md`](PSEUDOCODIGO.md).

### 13.1 Formato

Cada interacción trae `"costo"`. Si una lo trae, todas deben traerlo; un costo negativo o no entero se rechaza.

```json
{
  "id": "ponderada_voraz_falla",
  "tipo": "auditoria",
  "categorias": ["S", "P", "F", "A"],
  "interacciones": [
    { "id": "X", "cubre": ["S", "P", "F", "A"], "costo": 44 },
    { "id": "Y", "cubre": ["S", "P", "F"], "costo": 30 },
    { "id": "W", "cubre": ["A"], "costo": 15 }
  ]
}
```

### 13.2 Ejecución y salida

```bash
python src/main.py pruebas/casos/ponderada_voraz_falla.json
```

```text
ponderada_voraz_falla: auditar ['X'] (1 de 3), óptimo 1, razón 1.000 <= H(4) = 2.083, 0.003 ms
ponderada_voraz_falla (ponderado): auditar ['Y', 'W'], costo 45, óptimo 44, razón 1.023 <= H(4) = 2.083, 0.005 ms
```

Con costos, el detalle tiene nueve bloques: los [1]–[5] de la sección 12.2 (el [1] muestra el costo de cada interacción), y además:

| Bloque | Qué muestra |
| --- | --- |
| `[6] VORAZ PONDERADO PASO A PASO` | En cada paso: lo que falta, `costo/nuevas` de cada candidata (`-` si no aporta), la elegida con su costo y si hubo empate; al final el costo total y lo que costaría la selección del voraz sin costos |
| `[7] CONTEO POR LÍNEA` | Igual que el [4], para el ponderado (misma fórmula) |
| `[8] FUERZA BRUTA PONDERADA` | Costo óptimo real (los `2^n` subconjuntos, solo `n <= 20`), `d`, `H(d)` y `costo(voraz)/costo(óptimo)` |
| `[9] VEREDICTO` | El de la versión sin costos y el de la ponderada |

`resultados/<id>.json` agrega `"ponderado"` con `voraz`, `costo_voraz`, `tiempo_ms`, `traza` y, si `n <= 20`, `costo_optimo`, `optimo_elegidas`, `d`, `H_d`, `razon` y `cumple_cota`.

### 13.3 Código

| Función (`src/auditoria.py`) | Qué hace |
| --- | --- |
| `voraz_ponderado` | Voraz con la línea 14 ponderada; devuelve además `costo_total` y la traza con `razones` |
| `contar_ponderado_por_linea` | Conteo línea por línea; misma fórmula que el voraz |
| `fuerza_bruta_ponderada` | Costo mínimo revisando los `2^n` subconjuntos en `O(2^n)`; `n <= 20` |
| `cota_ponderada` | `costo(voraz)/costo(óptimo)` contra `H(d)` |

`voraz` y `voraz_ponderado` comparten el cuerpo (`_voraz`); solo la línea 14 (`_mejora`) depende de la variante. Lo mismo `contar_voraz_por_linea` y `contar_ponderado_por_linea` (`_contar`).

### 13.4 Casos, pruebas y resultados

| Caso | Voraz sin costos | Voraz ponderado | Costo | Óptimo | Conteo | Veredicto ponderado |
| --- | --- | --- | --- | --- | --- | --- |
| `ponderada_ejemplo` | I1, I4 (costaría 11) | I2, I3, I5 | 5 | 5 | 193 = 193 | ÓPTIMO |
| `ponderada_voraz_falla` | X | Y, W | 45 | 44 | 108 = 108 | DENTRO DE LA COTA (45/44 ≤ H(4)) |

Pruebas (clase `VariantePonderada`): los dos casos y su `esperado`; 300 casos aleatorios con costos (semilla 6060) con cobertura válida y `costo(voraz) <= H(d)·óptimo`; 500 casos (semilla 7070) donde el conteo coincide con la fórmula; costos iguales dan lo mismo que el voraz sin costos; la fuerza bruta ponderada contra una enumeración aparte; y la validación del costo.

### 13.5 Experimento E8

`python src/experimentos.py --e8` (o `--parte2`). Tiempo del voraz ponderado con `n` = 200, 400, 800, 1600, 3200 y `r = 50` (costos entre 1 y 100), y razón `costo(voraz)/costo(óptimo)` contra `H(d)` en 300 casos con `n <= 18` (costos entre 1 y 20). Salen `resultados/experimentos/E8_ponderado_vs_n.csv`, `E8_razon_ponderada.csv` y `figuras/E8_*.png`. Los números están en el informe y en [`docs/REPORTE_PONDERADA.md`](REPORTE_PONDERADA.md).

## 14. Variante 2: presupuesto conjunto

Hay un único presupuesto `B` para auditar interacciones y acelerar etapas (enunciado §4.4, viñeta 2). La auditoría debe cubrir **todas** las categorías y lo que sobra se usa para acelerar. Notación: `n` etapas, `m` interacciones (cada una con costo), `r` categorías, `d` = máximo de categorías de una interacción. Pseudocódigo: sección 8 de [`docs/PSEUDOCODIGO.md`](PSEUDOCODIGO.md).

- **Exacta:** `a*` = costo mínimo de una cobertura (fuerza bruta ponderada, sección 13). Si `a* > B`, el caso es `infactible`. Si no, se llena la tabla DP **una sola vez** con presupuesto `B` y se reconstruye desde la columna `B − a*`.
- **Voraz:** `a_v` = costo del voraz ponderado (`a_v <= H(d)·a*`). Si `a_v > B`, el estado es `infactible con el voraz` (puede pasar aunque `a* <= B`). Se reconstruye desde `B − a_v` en la **misma** tabla.
- **Pérdida real:** `DP[n][B − a*] − DP[n][B − a_v]`. **Pérdida máxima teórica:** `DP[n][B − a*] − DP[n][B − mín(B, ⌊H(d)·a*⌋)]`. Las dos se leen de la última fila de la tabla, que ya tiene la mejor reducción para todos los presupuestos `0..B`.

Por qué la exacta es óptima: `DP[n][b]` no decrece en `b`, y cualquier solución gasta al menos `a*` en auditar, así que le quedan a lo sumo `B − a*` para acelerar y su reducción es a lo sumo `DP[n][B − a*]`, que es justo lo que logra la exacta.

### 14.1 Formato

```json
{
  "id": "combinado_con_perdida",
  "tipo": "combinado",
  "B": 50,
  "etapas": [{ "t": 10, "c": 6, "d": 6 }, { "t": 8, "c": 5, "d": 4 }, { "t": 7, "c": 1, "d": 1 }],
  "categorias": ["S", "P", "F", "A"],
  "interacciones": [
    { "id": "X", "cubre": ["S", "P", "F", "A"], "costo": 44 },
    { "id": "Y", "cubre": ["S", "P", "F"], "costo": 30 },
    { "id": "W", "cubre": ["A"], "costo": 15 }
  ]
}
```

Las etapas se validan como en un caso de aceleración (sección 4) y las interacciones como en uno de auditoría (sección 12.1); además todas deben traer `"costo"`. Lo valida `lectura.validar_combinado`. `listar_casos` sin `incluir_auditoria` no devuelve los casos combinados (igual que los de auditoría), así `comprobar.py` sigue viendo solo los de aceleración.

### 14.2 Ejecución y salida

```bash
python src/main.py pruebas/casos/combinado_con_perdida.json
```

```text
combinado_con_perdida: exacta a* = 44, acelerar [1], duración 25 -> 19; voraz a_v = 45, acelerar [2], duración 25 -> 21; pérdida 2 (máx. teórica 6), 0.042 ms
```

| Bloque | Qué muestra |
| --- | --- |
| `[1] DATOS DEL CASO` | `B`, las etapas con `t`, `c`, `d` y las interacciones con lo que cubren y su costo |
| `[2] AUDITORÍA EXACTA` | La cobertura de costo mínimo, `a*` y los subconjuntos revisados; o por qué es infactible |
| `[3] AUDITORÍA VORAZ` | El voraz ponderado paso a paso (`costo/nuevas` de cada candidata), `a_v` y `a_v/a*` contra `H(d)` |
| `[4] PRESUPUESTO QUE SOBRA` | `B − a*` y `B − a_v` |
| `[5] ACELERACIÓN` | El tamaño de la única tabla, la reconstrucción de cada versión desde su columna, las etapas aceleradas, la reducción, la duración final y el gasto total |
| `[6] PÉRDIDA` | La última fila `DP[n][0..B]` (si tiene hasta 80 casillas), si no decrece, el tope `mín(B, ⌊H(d)·a*⌋)`, la pérdida máxima teórica y la real |
| `[7] VEREDICTO` | Que las dos soluciones cubren todo y caben en `B`, `0 <= pérdida <= máxima teórica` y la comparación con la fuerza bruta conjunta (si `m + n <= 22`) |

Todo se guarda en `resultados/comprobacion/<id>.log`. `resultados/<id>.json` trae `exacta` y `voraz` (estado, `a`, `auditar`, `presupuesto_aceleracion`, `etapas_aceleradas`, `costo_aceleracion`, `gasto_total`, `reduccion`, `duracion_original`, `duracion_final`, `reconstruccion`), `d`, `H_d`, `tope`, `perdida`, `perdida_teorica_max` y `tiempo_ms`.

### 14.3 Código

| Función (`src/combinado.py`) | Qué hace | Costo |
| --- | --- | --- |
| `combinada_exacta(caso, dp=None)` | `a*` por fuerza bruta ponderada; si cabe, la tabla con `B` y la reconstrucción desde `B − a*` | `O(2^m + m·r + n·B)`, `m <= 20` |
| `combinada_voraz(caso, dp=None)` | `a_v` por el voraz ponderado; reconstrucción desde `B − a_v` | `O(m·r·mín(m, r) + n·B)` |
| `comparar(caso)` | Las dos sobre la misma tabla (se llena una vez), la pérdida real y la máxima teórica | la suma de las dos, con una sola tabla |
| `tope_teorico(B, a*, d)` | `mín(B, ⌊H(d)·a*⌋)`, exacto con fracciones | `O(d)` |
| `no_decrece(fila)` | Comprueba que `DP[n][b] <= DP[n][b+1]` | `O(B)` |
| `fuerza_bruta_conjunta(caso)` | Todas las coberturas (no solo la más barata) por todos los subconjuntos de etapas que caben con ellas; no usa la DP | `O(2^m·(m + 2^n) + 2^n·n)` |
| `es_valida(caso, resultado)` | La solución cubre todo, cabe en `B` y su reducción es la suma de sus `d` | `O(m·r + n)` |

Si se pasa `dp` (una tabla ya llenada con presupuesto `B`), las dos primeras la reutilizan. Los bloques del detalle están en `src/detalle_combinado.py`.

### 14.4 Casos, pruebas y resultados

Los tres casos usan las etapas `(t, c, d)` = (10, 6, 6), (8, 5, 4), (7, 1, 1), con duración sin acelerar 25.

| Caso | Auditoría | `B` | `a*` / `a_v` | Exacta | Voraz | Pérdida (máx. teórica) |
| --- | --- | --- | --- | --- | --- | --- |
| `combinado_sin_perdida` | la de `ponderada_ejemplo` | 15 | 5 / 5 | acelera {1, 3}, 25 → 18 | acelera {1, 3}, 25 → 18 | 0 (1) |
| `combinado_con_perdida` | la de `ponderada_voraz_falla` | 50 | 44 / 45 | acelera {1}, 25 → 19 | acelera {2}, 25 → 21 | 2 (6) |
| `combinado_infactible` | la de `ponderada_voraz_falla` | 40 | 44 / 45 | infactible | infactible con el voraz | — |

Pruebas (`pruebas/test_combinado.py`): los tres casos contra su `esperado`; el caso con `B = 44`, donde la exacta cabe sin acelerar nada y el voraz no; una categoría sin cubrir; que pasar la misma tabla da lo mismo; el tope teórico; 200 casos aleatorios pequeños (semilla 2026, hasta 6 etapas y 6 interacciones) donde la exacta coincide con la fuerza bruta conjunta, las dos soluciones son válidas, `DP[n][·]` no decrece y `0 <= pérdida <= máxima teórica`; 200 tablas aleatorias cuyas filas no decrecen; y la lectura del nuevo tipo.

### 14.5 Experimentos E9 y E10

`python src/experimentos.py --variantes`.

- **E9:** para `n` = 5, 10, 20, 40, 80, 160 etapas, 200 casos aleatorios cada uno (6 a 14 interacciones con costos de 1 a 30, 4 a 10 categorías, `B = a_v + Σc/2`). Guarda la pérdida real y la máxima teórica de cada caso (`E9_perdida_casos.csv`), su promedio y máximo por `n` (`E9_perdida_vs_n.csv`) y `figuras/E9_perdida.png`.
- **E10:** tiempo de `combinada_voraz` con `n` = 100, 200, 400, 800, 1600 (n etapas, n interacciones, `r = 50`), dividido entre las líneas contadas por los contadores ya validados: `T_DP(n, B)` del Algoritmo 4 más `T_voraz` del voraz ponderado. Sale `E10_combinada_voraz_vs_n.csv` y `figuras/E10_*.png`.

Los números están en el informe y en [`docs/REPORTE_COMBINADA.md`](REPORTE_COMBINADA.md).

## 15. Variante 3: etapas en paralelo

El flujo es un grafo acíclico dirigido con `n` etapas y `m` aristas de precedencia (enunciado §4.4, viñeta 3). La arista `[u, v]` dice que `v` empieza cuando termina `u`. La duración del flujo es la de la **ruta más larga** (la ruta crítica). Acelerar una etapa cuesta `c` y le quita `d`, como en la Parte 1. Pseudocódigo: secciones 9, 10 y 11 de [`docs/PSEUDOCODIGO.md`](PSEUDOCODIGO.md).

- **Duración:** orden topológico (Kahn) y programación dinámica sobre ese orden: `fin[v] = t[v] + máx fin[u]` sobre las predecesoras `u`. Conteo línea por línea: `8n + 5m + 7` para el orden y `5n + 2m + 3 + w + y` para la ruta (`w` = veces que mejora un inicio, `y` = veces que mejora la duración); en total entre `13n + 7m + 10` y `14n + 8m + 10`, es decir `Θ(n + m)`.
- **Exacto:** revisa los `2^n` subconjuntos que caben en `B` y se queda con el de menor duración (empate: menor costo). `O(2^n·(n + m))`, solo con `n <= 18`.
- **Heurística:** en cada paso recalcula la ruta crítica y acelera, entre sus etapas no aceleradas con `d > 0` que caben en el presupuesto restante, la de mayor `d/c` (empate: la primera en la ruta). `O(n·(n + m))`. Nunca pasa del presupuesto, pero no siempre es óptima: el problema es fuertemente NP-difícil (De et al., 1997).

### 15.1 Formato

```json
{
  "id": "dag_ramas",
  "tipo": "dag",
  "B": 4,
  "etapas": [
    { "id": "A", "t": 3, "c": 1, "d": 2 },
    { "id": "B", "t": 5, "c": 2, "d": 3 },
    { "id": "C", "t": 2, "c": 3, "d": 1 },
    { "id": "D", "t": 4, "c": 2, "d": 2 }
  ],
  "aristas": [["A", "C"], ["B", "C"], ["C", "D"]]
}
```

`lectura.validar_dag` revisa: ids de etapa distintos; `t`, `c`, `d` enteros `>= 0` con `d <= t`; cada arista es un par de ids que existen, sin lazos (`["A", "A"]`) ni aristas repetidas; y que no haya ciclos. Un ciclo se rechaza con un mensaje que nombra las etapas que quedaron en él, por ejemplo `el grafo tiene un ciclo: no se pueden ordenar las etapas A, B`. Como los de auditoría, los casos `dag` no aparecen en `listar_casos` sin `incluir_auditoria`.

### 15.2 Ejecución y salida

```bash
python src/main.py pruebas/casos/dag_ramas.json
```

```text
dag_ramas: heurística acelera ['B', 'A'], duración 11 -> 8; exacto acelera ['B', 'D'], duración 7; 0.012 ms la heurística
```

| Bloque | Qué muestra |
| --- | --- |
| `[1] DATOS DEL CASO` | `n`, `m`, `B`, cada etapa con `t`, `c`, `d` y las aristas |
| `[2] ORDEN TOPOLÓGICO` | El orden de Kahn |
| `[3] RUTA CRÍTICA INICIAL` | Cuándo termina cada etapa y de cuál viene, la ruta crítica y la duración sin acelerar |
| `[4] CONTEO POR LÍNEA` | Veces de cada línea del orden y de la ruta contra su fórmula, `z`, `w`, `y`, los dos totales contra `8n + 5m + 7` y `5n + 2m + 3 + w + y`, y el total entre las dos cotas |
| `[5] HEURÍSTICA PASO A PASO` | En cada paso: la ruta crítica, su duración, las candidatas con su `d/c`, la elegida y el presupuesto restante |
| `[6] EXACTO` | Cuántos subconjuntos revisó y cuántos caben, las etapas aceleradas, la duración y la ruta crítica final |
| `[7] COMPARACIÓN` | Duración heurística contra exacta y su razón |
| `[8] VEREDICTO` | Heurística dentro del presupuesto, exacto no peor, ruta más larga igual a la búsqueda exhaustiva de caminos y, si el grafo es una cadena, exacto igual a la DP de la Parte 1 |

`resultados/<id>.json` trae `heuristica` (con `pasos`), `exacto`, `tiempo_heuristica_ms` y `tiempo_exacto_ms`.

### 15.3 Código

| Función (`src/dag.py`) | Qué hace | Costo |
| --- | --- | --- |
| `orden_topologico(n, suc)` | Kahn; lanza `HayCiclo` | `Θ(n + m)` |
| `ruta_mas_larga(orden, suc, t)` | Duración, última etapa de la ruta crítica, `prev` y `fin` | `Θ(n + m)` |
| `ruta_critica(prev, ultima)` | La ruta crítica como lista | `O(n)` |
| `contar_orden`, `contar_ruta`, `contar_por_linea` | Las mismas funciones con un contador por línea, y la comparación con las fórmulas | `Θ(n + m)` |
| `dag_exacto(caso)` | Enumeración de los `2^n` subconjuntos | `O(2^n·(n + m))`, `n <= 18` |
| `dag_heuristica(caso)` | Heurística de la ruta crítica, con traza por paso | `O(n·(n + m))` |
| `ruta_exhaustiva(caso, aceleradas)` | Prueba todos los caminos sin usar el orden (solo para comprobar) | exponencial |
| `es_cadena(caso)` | Si las aristas forman la cadena `e1 -> e2 -> ... -> en` | `O(n + m)` |

Los bloques del detalle están en `src/detalle_dag.py`.

### 15.4 Casos, pruebas y resultados

| Caso | Duración inicial | Heurística | Exacto |
| --- | --- | --- | --- |
| `dag_cadena_heuristica_falla` (cadena 1 → 2 → 3, `B = 50`) | 280 | acelera 1 y 2: 120 | acelera 2 y 3: 60 |
| `dag_ramas` (`B = 4`) | 11 (ruta B-C-D) | acelera B y luego A: 8 | acelera B y D: 7 |
| `dag_cadena_igual_parte1` (`ejemplo_tres_etapas` como cadena, `B = 10`) | 22 | acelera 3 y 1: 15 | acelera 1 y 3: 15 (igual que la DP de la Parte 1) |

En los tres casos el conteo coincide con las fórmulas (68 = 68, 90 = 90 y 68 = 68 líneas en total).

Pruebas (`pruebas/test_dag.py`, 19): los tres casos contra su `esperado` y su traza; la ruta más larga contra una búsqueda exhaustiva de caminos en 300 grafos aleatorios (semilla 1111); que la ruta crítica suma la duración y usa aristas del grafo; que el orden respeta las aristas; el conteo contra las fórmulas en 500 grafos (semilla 4444); que las funciones con contador dan lo mismo que las normales; el exacto contra todos los subconjuntos en 300 grafos (semilla 6666), donde además la heurística falla en algunos; que la heurística nunca pasa del presupuesto en 500 grafos; 200 cadenas aleatorias donde el exacto da lo mismo que la Parte 1; y la lectura (ciclo con mensaje claro, lazo, etapa inexistente, arista repetida, `d > t`).

### 15.5 Experimentos E11 y E12

`python src/experimentos.py --dag` (o `--variantes`, que corre E9 a E12).

- **E11:** orden topológico más ruta más larga en grafos aleatorios con `m = 2n` y `n` = 20 000, 40 000, 80 000, 160 000 y 320 000. Guarda el tiempo, el cociente tiempo/`(n + m)` y las líneas contadas contra las fórmulas en `E11_ruta_mas_larga.csv`, y `figuras/E11_*.png`.
- **E12:** con `n` = 8, 10, 12, 14, 16, 18 y `m = 2n`, el tiempo del exacto (contra `2^n·(n + m)`) y de la heurística (contra `n·(n + m)`) en un caso por `n` (`E12_exacto_vs_heuristica.csv`), y la razón duración heurística/duración exacta en 50 casos por `n` (`E12_razon_heuristica.csv`). Gráfica en `figuras/E12_exacto_vs_heuristica.png`.

Los números están en el informe y en [`docs/REPORTE_DAG.md`](REPORTE_DAG.md).
