# Eficiencia y diseño: por qué cada algoritmo es así y cómo se podría mejorar

Este documento sirve para la sustentación. Para cada uno de los cinco problemas dice qué se pidió,
qué se haría «a lo bruto», qué decisión se tomó y por qué ahorra tiempo, las cotas (cada una marcada
como **TIEMPO** o **MEMORIA**), qué se podría mejorar y una frase lista para decir.

- Los números de línea son los de [`docs/PSEUDOCODIGO.md`](PSEUDOCODIGO.md). El Algoritmo 4
  (Aceleración-DP) está en el informe; sus líneas son las de `LINEAS_ALGORITMO_4` en
  `src/aceleracion.py`.
- Los números son de ejecuciones reales en este equipo, el 6 de diciembre de 2026:
  `python src/main.py pruebas/casos/<caso>.json` (tiempo = mediana de 7 corridas; memoria = pico de
  `tracemalloc` en una corrida aparte) y el botón «Comparar» de la página
  (`GET /api/comparar`, que mide igual). Cambian un poco de un equipo a otro; el orden de magnitud
  no.
- Notación: n etapas, B presupuesto, m interacciones, r categorías, k vueltas del voraz, d = máx
  |cubre[j]|, y en el grafo, m también es el número de flechas.

| Problema | Algoritmo del proyecto | TIEMPO | MEMORIA | A lo bruto |
| --- | --- | --- | --- | --- |
| Acelerar | programación dinámica (tabla) | Θ(n·B) | Θ(n·B) | Θ(n·2^n) TIEMPO |
| Auditar | voraz | O(k·m·r) | Θ(m + r) | O(2^m·m·r) TIEMPO |
| Ponderada | voraz con costos | O(k·m·r) | Θ(m + r) | O(2^m) pasos TIEMPO, Θ(2^m) MEMORIA |
| Presupuesto conjunto | exacta: a* + una sola tabla | O(2^m + n·B) | Θ(n·B + 2^m) | O(2^m·2^n) TIEMPO |
| En paralelo | heurística d/c sobre la ruta crítica | O(n·(n + m)) | Θ(n + m) | O(2^n·(n + m)) TIEMPO |

## 1. Acelerar (mochila 0/1)

**1. Qué se pidió y la alternativa ingenua.** Elegir qué etapas acelerar, sin pasar del presupuesto
B, para que la cadena dure lo menos posible. Como la cadena es en serie, ahorrar es sumar los d_i
de las elegidas: es una mochila 0/1. A lo bruto se prueban todos los subconjuntos de etapas:
**2^n combinaciones**, y cada una cuesta n sumas (`experimentos.fuerza_bruta`, Algoritmo 2 del
informe).

**2. Decisión de diseño y por qué ahorra tiempo.** Programación dinámica (Algoritmo 4). Muchos
subconjuntos comparten la misma pregunta: «¿qué es lo mejor que puedo ahorrar con las primeras i
etapas y b de presupuesto?». Esos son **subproblemas solapados**: la fuerza bruta los recalcula
miles de veces, la tabla los responde una sola vez. La casilla DP[i][b] se llena con la línea 6
(no acelerar la etapa i) y la 7–8 (acelerarla si c_i ≤ b), mirando solo la fila anterior. Hay
(n+1)·(B+1) casillas y cada una cuesta O(1): **TIEMPO Θ(n·B)**. La reconstrucción (líneas 12–15)
camina de la última fila a la primera: si DP[i][b] ≠ DP[i−1][b], la etapa i se aceleró;
**TIEMPO Θ(n)**. El conteo exacto es T(n, B) = 3nB + 9n + 2B + 9 + s + k. Funciona por el principio
de optimalidad: lo que se eligió entre las primeras i−1 etapas también es óptimo para su
presupuesto.

**3. Cotas con números reales.**

| | Programación dinámica | Fuerza bruta |
| --- | --- | --- |
| Cota | **TIEMPO Θ(n·B)**, **MEMORIA Θ(n·B)** (la tabla, para reconstruir) | **TIEMPO Θ(n·2^n)**, **MEMORIA Θ(n)** |
| `aleatorio_n15_s7` (n = 15, B = 33) | 16·34 = **544 casillas**; 0,071 ms; 8,1 KB | 2^15 = **32 768 combinaciones**; 41,6 ms; ≈ 0 KB |
| `aleatorio_n200_s1` (n = 200, B = 824) | 201·825 = **165 825 casillas**; 22,5 ms; 3 156,6 KB | 2^200 ≈ 1,6·10^60 combinaciones: **no se corre** (límite n ≤ 20) |

Con n = 15 la tabla es unas 500 veces más rápida. Con n = 20 la fuerza bruta ya revisaría
2^20 = 1 048 576 combinaciones contra 21·(B+1) casillas. La fuerza bruta casi no usa memoria; la
tabla sí. Ese es el precio del tiempo. En un caso muy chico (`ejemplo_tres_etapas`, n = 3: 8
combinaciones contra 44 casillas) la fuerza bruta incluso es un poco más rápida: la ventaja de la
DP aparece cuando n crece.

**4. Cómo se podría hacer más eficiente y si vale la pena.**

- **Una o dos filas, MEMORIA Θ(B).** Cada fila solo usa la anterior. Con dos filas (o una sola,
  recorriendo b de B hacia 0) la MEMORIA baja a Θ(B) y el TIEMPO sigue en Θ(n·B). Lo que se
  pierde es la reconstrucción: sin la tabla no se sabe qué etapas se aceleraron. Hay dos
  arreglos:
  - **1 bit por casilla** (ya está en el proyecto: `resolver_dos_filas`). Guarda solo si la línea
    8 se ejecutó. Queda en MEMORIA Θ(B) enteros + n·(B+1) bits. En el experimento E4 (n = 200,
    B = 16 000) bajó de 103,89 MiB a 1,60 MiB, unas 65 veces menos, a cambio de ser un poco más
    lenta.
  - **Hirschberg** (dividir y vencer). Reconstruye con MEMORIA Θ(B) de verdad, pero hace el
    trabajo unas dos veces más (TIEMPO sigue siendo Θ(n·B)) y el código es bastante más difícil.
- **No se puede ser polinomial en log B.** El tamaño de la entrada es n números y el número B,
  que ocupa log B bits. Θ(n·B) es **pseudo-polinomial**: crece con el valor de B, no con sus bits.
  Un algoritmo polinomial en n y log B resolvería la mochila, que es NP-difícil, así que no existe
  salvo que P = NP.
- **¿Vale la pena aquí?** Con los casos del curso (B de cientos) la tabla completa cabe sin
  problema (3 MB para n = 200) y deja dibujar la tabla y la reconstrucción paso a paso en la página
  y en el log. La variante de bits ya está hecha para cuando B sea muy grande. Hirschberg no vale el
  riesgo.

**5. Frase para la sustentación.** «Lo hicimos con programación dinámica porque la fuerza bruta
repite los mismos subproblemas y prueba 2^n combinaciones; la tabla responde cada subproblema una
vez, en Θ(n·B) de TIEMPO. Si quisiéramos menos MEMORIA usaríamos dos filas y un bit por casilla,
que ya está en el proyecto y en n = 200, B = 16 000 baja de 104 MiB a 1,6 MiB; más rápido que
Θ(n·B) no se puede sin probar que P = NP.»

## 2. Auditar (cobertura mínima, voraz)

**1. Qué se pidió y la alternativa ingenua.** Elegir el menor número de interacciones que cubran
todas las categorías de riesgo. Es Cobertura de Conjuntos, NP-difícil. A lo bruto se revisan los
subconjuntos de interacciones: hasta **2^m**. La fuerza bruta del proyecto (`auditoria.fuerza_bruta`)
los recorre por tamaño y para en el primero que cubre todo.

**2. Decisión de diseño y por qué ahorra tiempo.** Un voraz (sección 4 de PSEUDOCODIGO.md): en
cada vuelta (líneas 6–19) elige la interacción que cubre más categorías que aún faltan (líneas
8–15) y las tacha (17–19). En vez de 2^m subconjuntos hace k vueltas de m interacciones: **TIEMPO
O(k·m·r) ⊆ O(m·r·mín(m, r))**. No siempre da el óptimo, pero tiene garantía: a lo sumo H(d) veces
el óptimo (Johnson 1974, Chvátal 1979). Antes, Factibilidad (sección 3) revisa que ninguna categoría
quede sin cubrir; si no, el voraz nunca terminaría (la línea 6 no se volvería falsa).

**3. Cotas con números reales.**

| | Voraz | Fuerza bruta |
| --- | --- | --- |
| Cota | **TIEMPO O(k·m·r)**, **MEMORIA Θ(m + r)** | **TIEMPO O(2^m·m·r)**, **MEMORIA Θ(m)** (máscaras de bits) |
| `monitor_g3_variante_1` como auditoría (m = 10, r = 8) | k = 3 vueltas × 10 = **30 evaluaciones**; 0,011 ms; 0,4 KB; elige 3 | 78 de 2^10 = **1 024 subconjuntos** revisados; 0,013 ms; 0,5 KB; mínimo 3 |
| `auditoria_voraz_falla` (m = 3) | elige 3 | mínimo 2 (el voraz no es óptimo) |

Aquí la fuerza bruta tiene suerte: el óptimo es chico (3) y para en el subconjunto 78. Si el óptimo
fuera grande revisaría casi los 2^m; con m = 30 serían 2^30 ≈ 10^9 subconjuntos contra unas
30·30·r evaluaciones del voraz.

**4. Cómo se podría hacer más eficiente y si vale la pena.**

- **Conjuntos como bits.** Guardar cubre[j] y falta como enteros de r bits: el aporte de la línea
  10–13 es `popcount(cubre[j] & falta)`, una operación en vez de un ciclo de |cubre[j]| pasos.
  El TIEMPO baja más o menos r/64 veces en la práctica. La fuerza bruta del proyecto ya usa
  máscaras.
- **Cola de prioridad con evaluación perezosa (lazy greedy).** El aporte de una interacción solo
  baja de una vuelta a otra. Se guardan las interacciones en un heap por aporte; se saca la de
  arriba, se recalcula su aporte y, si sigue siendo la mayor, se elige sin mirar las demás. En la
  práctica evalúa muchas menos interacciones por vuelta; con contadores por categoría el total
  queda en O(Σ|cubre[j]|·log m) de TIEMPO. El costo: el desempate por menor índice (línea 14) hay
  que cuidarlo en el heap y el conteo por línea del informe ya no serviría.
- **¿Vale la pena aquí?** No: con m ≤ cientos el voraz tarda centésimas de milisegundo y el código
  simple deja contar cada línea contra la fórmula, que es lo que pide el curso.

**5. Frase para la sustentación.** «Usamos el voraz porque el óptimo exige revisar hasta 2^m
subconjuntos y el voraz hace k vueltas de m interacciones, O(k·m·r) de TIEMPO, con garantía de
quedar a lo sumo H(d) veces del óptimo; si quisiéramos más velocidad guardaríamos los conjuntos
como bits y usaríamos una cola de prioridad con evaluación perezosa.»

## 3. Ponderada (cobertura con costos)

**1. Qué se pidió y la alternativa ingenua.** Lo mismo, pero cada interacción tiene un costo y se
busca cubrir todo con el menor costo total. A lo bruto: los **2^m** subconjuntos, y aquí no se
puede parar en el primero que cubre (uno más grande puede ser más barato).

**2. Decisión de diseño y por qué ahorra tiempo.** El mismo voraz con **una sola línea distinta**,
la 14 (sección 6): elige la menor razón costo / categorías nuevas, comparada con productos cruzados
(a[j]·maxNuevas < a[mejor]·nuevas) para no usar decimales. Sigue en **TIEMPO O(k·m·r)**, con
garantía H(d) (Chvátal 1979). La fuerza bruta ponderada (sección 7) calcula la unión y el costo de
cada subconjunto a partir del mismo subconjunto sin su interacción de menor índice: un OR y una
suma, **TIEMPO O(2^m) pasos** en vez de O(2^m·m·r), pero a cambio de **MEMORIA Θ(2^m)**.

**3. Cotas con números reales.**

| | Voraz con costos | Fuerza bruta ponderada |
| --- | --- | --- |
| Cota | **TIEMPO O(k·m·r)**, **MEMORIA Θ(m + r)** | **TIEMPO O(2^m)** pasos, **MEMORIA Θ(2^m)** |
| `monitor_g3_variante_1` (m = 10, r = 8) | k = 4 × 10 = **40 evaluaciones**; 0,017 ms; 0,5 KB; costo 14 | **1 024 subconjuntos** (2^10); 0,237 ms; 24,4 KB; costo mínimo 13 |

El voraz es unas 14 veces más rápido y usa 50 veces menos memoria, y queda a 14/13 ≈ 1,08 del
óptimo (la cota permite hasta H(3) ≈ 1,83). Con m = 20 la fuerza bruta ya guarda 2^20 ≈ 10^6
uniones.

**4. Cómo se podría hacer más eficiente y si vale la pena.** Lo mismo que en Auditar: conjuntos
como bits y cola de prioridad perezosa por razón (la razón de una interacción solo sube de una
vuelta a otra, así que la evaluación perezosa también es correcta). Para el exacto, ramificación y
poda (branch and bound): cortar un subconjunto en cuanto su costo pase del mejor encontrado,
empezando con el costo del voraz como cota; no cambia el peor caso O(2^m), pero en la práctica
revisa muchos menos. No vale la pena con m ≤ 20, que es el límite del proyecto.

**5. Frase para la sustentación.** «El ponderado es el mismo voraz con una línea distinta, la 14,
que compara costo por categoría nueva con productos cruzados; cuesta O(k·m·r) de TIEMPO contra 2^m
subconjuntos, y en la variante 1 del monitor quedó en 14 contra 13 del óptimo; para más velocidad
usaríamos bits y una cola de prioridad perezosa, y para el exacto, poda con la cota del voraz.»

## 4. Presupuesto conjunto (auditar y acelerar con un solo B)

**1. Qué se pidió y la alternativa ingenua.** Un solo presupuesto B paga primero la auditoría y lo
que sobra se usa para acelerar. A lo bruto: cada auditoría que cubre todo (hasta **2^m**) por cada
subconjunto de etapas (hasta **2^n**): hasta **2^m·2^n pares**
(`combinado.fuerza_bruta_conjunta`, **TIEMPO O(2^m·(m + 2^n) + 2^n·n)**).

**2. Decisión de diseño y por qué ahorra tiempo.** Dos ideas (sección 8):

- **Auditar lo más barato es siempre lo mejor.** Gastar más en auditar deja menos para acelerar,
  y DP[n][b] no decrece en b. Así que basta la auditoría de costo mínimo a* (línea 1, fuerza bruta
  ponderada) y no hay que combinar cada auditoría con cada aceleración.
- **Una sola tabla.** La tabla de la mochila se llena **una vez** con presupuesto B (línea 5) y
  sirve para cualquier b ≤ B, porque la casilla (i, b) solo usa columnas b' ≤ b. Se reconstruye
  desde la columna B − a* (líneas 6–9). La versión voraz lee la **misma** tabla en B − a_v, y la
  pérdida es DP[n][B − a*] − DP[n][B − a_v], sin volver a llenar nada.

Queda **TIEMPO O(2^m + n·B)** para la exacta y **O(k·m·r + n·B)** para la voraz, en vez de
2^m·2^n.

**3. Cotas con números reales.**

| | Exacta | Voraz | Fuerza bruta conjunta |
| --- | --- | --- | --- |
| Cota | **TIEMPO O(2^m + n·B)**, **MEMORIA Θ(n·B + 2^m)** | **TIEMPO O(k·m·r + n·B)**, **MEMORIA Θ(n·B + m + r)** | **TIEMPO O(2^m·(m + 2^n) + 2^n·n)**, **MEMORIA Θ(2^n)** |
| `monitor_g3_variante_2` (n = 10, m = 10, B = 30) | 1 024 subconjuntos + 11·31 = **341 casillas**; 0,261 ms; 24,4 KB; a* = 7, ahorro 31 | 341 casillas; 0,057 ms; 5,7 KB; a_v = 10, ahorro 27 | **594 944 pares**; 47,4 ms; 31,6 KB; ahorro 31 |

La exacta da lo mismo que la fuerza bruta conjunta y es unas 180 veces más rápida. `main.py`
reporta para este caso 0,270 ms y 24,4 KB (`comparar` completo).

**4. Cómo se podría hacer más eficiente y si vale la pena.** La parte de la mochila ya se reutiliza
(una sola tabla para la exacta y la voraz); en MEMORIA se podría usar la variante de dos filas
y bits de Acelerar, pero entonces hay que reconstruir dos veces desde columnas distintas con la
misma tabla de bits, que sí se puede. Lo caro es a*, que es Cobertura de Conjuntos ponderada
(NP-difícil): se podría acelerar con ramificación y poda (cortar en cuanto el costo pase de B o del
mejor encontrado) o con programación lineal entera, pero el peor caso sigue siendo exponencial. Con
m ≤ 20 no vale la pena; para m grande ya está la versión voraz, con su pérdida acotada.

**5. Frase para la sustentación.** «No combinamos cada auditoría con cada aceleración, que son
2^m·2^n pares: auditamos con la más barata, porque gastar más en auditar nunca deja más para
acelerar, y llenamos una sola tabla con B que leemos en la columna B − a*; si quisiéramos más
velocidad para a* usaríamos poda, y para m grande ya está el voraz.»

## 5. En paralelo (grafo acíclico)

**1. Qué se pidió y la alternativa ingenua.** Las etapas forman un grafo acíclico (una etapa
empieza cuando terminan las que la preceden). La duración es la ruta más larga. Hay que elegir qué
acelerar con presupuesto B para que el flujo dure lo menos posible. Ya no es una mochila: acelerar
una etapa puede cambiar la ruta crítica, y el problema es fuertemente NP-difícil (De et al., 1997),
así que ni siquiera hay pseudo-polinomial salvo P = NP. A lo bruto: los **2^n** subconjuntos y, en
cada uno, la ruta más larga (`dag.dag_exacto`, sección 11).

**2. Decisión de diseño y por qué ahorra tiempo.**

- **Orden de Kahn + ruta más larga.** El orden topológico (sección 9) se calcula una vez en
  **TIEMPO Θ(n + m)**. Con ese orden, la ruta más larga (sección 10) es una programación dinámica de
  una sola pasada: cuando se llega a una etapa ya están listas todas sus predecesoras (líneas 7–9),
  **TIEMPO Θ(n + m)**. La ruta crítica lexicográficamente menor la arma Ruta-Crítica en otra pasada,
  también Θ(n + m).
- **Heurística (sección 11).** En cada ronda recalcula la ruta crítica (línea 3), toma las etapas de
  esa ruta que caben y que ahorran algo (línea 4) y acelera la de mayor d/c (línea 6), con el
  desempate de la guía: mayor d/c → mayor d → menor índice. Cada ronda cuesta Θ(n + m) y acelera una
  etapa distinta, así que hay a lo sumo n + 1 rondas: **TIEMPO O(n·(n + m))** contra
  **O(2^n·(n + m))** del exacto. No siempre es óptima.

**3. Cotas con números reales.**

| | Heurística | Exacto |
| --- | --- | --- |
| Cota | **TIEMPO O(n·(n + m))**, **MEMORIA Θ(n + m)** | **TIEMPO O(2^n·(n + m))**, **MEMORIA Θ(n + m)** por subconjunto |
| `monitor_g3_variante_4` (n = 10, m = 16, B = 24) | 7 rondas × 26 = **182 pasos**; 0,056 ms; 2,2 KB; duración 75 → 52 | 2^10 = **1 024 combinaciones**, 734 caben; 2,55 ms; 9,9 KB; duración 49 |
| `dag_ramas` (n = 4) | duración 11 → 8 | 2^4 = 16 combinaciones; duración 7 |

Con n = 10 la heurística es unas 45 veces más rápida y queda a 52/49 del óptimo. Con n = 18 (límite
del exacto) serían 262 144 subconjuntos; con n = 30, más de mil millones. `main.py` reporta para
`monitor_g3_variante_4` 0,060 ms y 2,2 KB.

**4. Cómo se podría hacer más eficiente y si vale la pena.**

- **Recalcular la ruta solo desde la etapa acelerada.** Al acelerar la etapa i solo cambian ini y
  fin de i y de las que vienen después en el orden. Se podría recorrer el orden desde la posición de
  i (o solo los descendientes de i) en vez de todo el grafo. El peor caso sigue en O(n·(n + m))
  TIEMPO (si i es la primera, todo cambia), pero en promedio ahorra. El costo: más código y el
  conteo por línea del informe ya no sería el mismo.
- **Exacto con poda (branch and bound).** Recorrer los subconjuntos como árbol y cortar una rama
  cuando su costo pase de B o cuando, aun acelerando todo lo que queda, no pueda bajar de la mejor
  duración encontrada; empezar con la duración de la heurística como cota. El peor caso sigue
  siendo 2^n, pero en la práctica revisa muchos menos.
- **DP sobre el presupuesto.** Para grafos en serie-paralelo (que se arman solo con «en serie» y
  «en paralelo») hay programación dinámica pseudo-polinomial combinando tablas por presupuesto, como
  en la mochila. Para un grafo cualquiera no sirve: el problema es fuertemente NP-difícil.
- **¿Vale la pena aquí?** Con n ≤ 18 el exacto tarda milisegundos y sirve para medir qué tan lejos
  queda la heurística; la heurística es la que escala. La poda sería lo primero que haríamos si
  hiciera falta el exacto con más etapas.

**5. Frase para la sustentación.** «Calculamos el orden de Kahn una vez y la ruta más larga en una
pasada, Θ(n + m) de TIEMPO, y la heurística acelera en cada ronda la etapa de mayor d/c de la ruta
crítica (empate: mayor d, luego menor índice), O(n·(n + m)) contra 2^n del exacto; si quisiéramos
más velocidad recalcularíamos la ruta solo desde la etapa acelerada y, para el exacto, podaríamos
con la cota de la heurística.»
