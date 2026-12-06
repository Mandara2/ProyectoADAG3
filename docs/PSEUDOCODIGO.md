# Pseudocódigo de los algoritmos

Este archivo es la referencia de los algoritmos del proyecto. El código de `src/` sigue estos
pseudocódigos línea por línea, y los contadores de operaciones usan esta numeración.

## 1. Convenciones para contar operaciones

- Cada línea ejecutada cuenta 1.
- La condición de un **para** o un **mientras** que da m vueltas se evalúa m + 1 veces: la última
  evaluación es la que sale del ciclo.
- Un **para cada c en X** da |X| vueltas y su condición se evalúa |X| + 1 veces.
- Las líneas **fin** no se escriben ni cuentan.

## 2. Parte 1: Aceleración-DP

Está en el informe (Algoritmo 4) y en `src/aceleracion.py` (`LINEAS_ALGORITMO_4`). Su conteo es
T(n, B) = 3nB + 9n + 2B + 9 + s + k.

## 3. Parte 2: factibilidad de la auditoría

Entrada: las r categorías y, para cada interacción j = 1..n, el conjunto `cubre[j]`.
Salida: las categorías que ninguna interacción cubre (vacío si el caso es factible).

```
Factibilidad(categorias, cubre[1..n], r)
 1  para c <- 1 hasta r
 2      cubierta[c] <- falso
 3  para j <- 1 hasta n
 4      para cada c en cubre[j]
 5          cubierta[c] <- verdadero
 6  F <- lista vacía
 7  para c <- 1 hasta r
 8      si no cubierta[c]
 9          agregar c a F
10  devolver F
```

Costo: el ciclo de las líneas 3–5 hace Σ|cubre[j]| ≤ n·r pasos y los de las líneas 1–2 y 7–9
hacen r cada uno. Total O(n·r) (O(n + r + Σ|cubre[j]|) con más precisión).

## 4. Parte 2: voraz de cobertura

Precondición: el caso es factible (sección 3). Si no lo fuera, la línea 6 nunca se volvería falsa.

```
Voraz-Auditoría(cubre[1..n], r)
 1  faltan <- r;  E <- lista vacía
 2  para c <- 1 hasta r
 3      falta[c] <- verdadero
 4  para j <- 1 hasta n
 5      elegida[j] <- falso
 6  mientras faltan > 0
 7      mejor <- 0;  mejor_aporte <- 0
 8      para j <- 1 hasta n
 9          si no elegida[j]
10              aporte <- 0
11              para cada c en cubre[j]
12                  si falta[c]
13                      aporte <- aporte + 1
14              si aporte > mejor_aporte
15                  mejor <- j;  mejor_aporte <- aporte
16      elegida[mejor] <- verdadero;  agregar mejor a E
17      para cada c en cubre[mejor]
18          si falta[c]
19              falta[c] <- falso;  faltan <- faltan - 1
20  devolver E
```

La comparación de la línea 14 es estricta: en un empate se queda la interacción de menor índice.

### Cantidades que dependen de los datos

| Símbolo | Qué cuenta | Línea |
| --- | --- | --- |
| k | interacciones elegidas (vueltas del mientras) | 16 |
| N | interacciones no elegidas revisadas, sumando todas las vueltas | 10 |
| P | categorías revisadas al calcular aportes | 12 |
| Q | de esas, las que todavía faltaban | 13 |
| U | veces que cambia la mejor interacción de la vuelta | 15 |
| S | categorías de las interacciones elegidas, Σ_{j∈E} \|cubre[j]\| | 18 |

En la vuelta t (t = 0, 1, …, k−1) ya hay t elegidas, así que se revisan n − t:
N = Σ_{t=0}^{k−1} (n − t) = kn − k(k−1)/2.

### Veces por línea

| Línea | Veces |
| --- | --- |
| 1 | 1 |
| 2 | r + 1 |
| 3 | r |
| 4 | n + 1 |
| 5 | n |
| 6 | k + 1 |
| 7 | k |
| 8 | k(n + 1) |
| 9 | kn |
| 10 | N |
| 11 | P + N |
| 12 | P |
| 13 | Q |
| 14 | N |
| 15 | U |
| 16 | k |
| 17 | S + k |
| 18 | S |
| 19 | r (cada categoría se tacha una sola vez) |
| 20 | 1 |

Sumando:

T(n, r) = 3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S.

Cotas: k ≤ mín(n, r) porque cada elección tacha al menos una categoría nueva y es una interacción
distinta; P ≤ N·r ≤ k·n·r; Q, U ≤ P y N; S ≤ k·r. Entonces T(n, r) = O(n·r·mín(n, r)).

## 5. Parte 2: fuerza bruta (óptimo real)

```
Auditoría-FB(cubre[1..n], r)
 1  para t <- 0 hasta n
 2      para cada subconjunto X de {1..n} con |X| = t
 3          si la unión de cubre[j], j en X, tiene r categorías
 4              devolver X
 5  devolver "no factible"
```

Revisa los subconjuntos por tamaño creciente, así que el primero que cubre todo es mínimo. En el
peor caso revisa los 2^n subconjuntos y cada revisión cuesta O(n·r): O(2^n · n · r). Solo se usa
con n ≤ 20.

## 6. Variante 1: voraz de cobertura ponderada

Cada interacción j tiene un costo a[j] ≥ 0. Se busca cubrir todo con costo total mínimo. El voraz
elige en cada vuelta la interacción con la menor razón a[j] / nuevas, donde nuevas es cuántas
categorías que faltan cubriría. Para no usar decimales, a[j] / nuevas < a[mejor] / maxNuevas se
compara con productos cruzados: a[j]·maxNuevas < a[mejor]·nuevas.

Es el Voraz-Auditoría de la sección 4 con **una sola línea distinta**, la 14 (aporte = nuevas y
mejor_aporte = maxNuevas):

```
14              si nuevas > 0 y (mejor = 0 o a[j]·maxNuevas < a[mejor]·nuevas)
```

- `nuevas > 0`: una interacción que no aporta nada nunca se elige (su razón sería infinita).
- `mejor = 0`: la primera que aporta algo se toma como mejor provisional.
- La comparación es estricta: en un empate se queda la de menor índice.
- Al final, el costo total es Σ_{j∈E} a[j].

**Conteo.** La línea 14 sigue ejecutándose una vez por interacción revisada y en O(1) (dos
multiplicaciones), así que la tabla de veces por línea es la misma de la sección 4 y

T(n, r) = 3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S,  N = kn − k(k−1)/2.

Lo que cambia son los valores de k, N, P, Q, U y S en cada caso, no la fórmula. Como cada vuelta
tacha al menos una categoría nueva (solo se elige con nuevas > 0) y elige una interacción distinta,
k ≤ mín(n, r), y otra vez T(n, r) = O(n·r·mín(n, r)).

**Cota.** Chvátal (1979): costo(voraz) ≤ H(d) · costo(óptimo), con d = máx |cubre[j]|.

## 7. Variante 1: fuerza bruta ponderada

```
Auditoría-Ponderada-FB(cubre[1..n], a[1..n], r)
 1  mejor <- ninguno
 2  para cada subconjunto X de {1..n}, en orden de máscara
 3      si la unión de cubre[j], j en X, tiene r categorías
 4          si mejor = ninguno
                o costo(X) < costo(mejor)
                o (costo(X) = costo(mejor) y |X| < |mejor|)
 5              mejor <- X
 6  devolver mejor        (ninguno = no factible)
```

donde costo(X) = Σ_{j∈X} a[j].

- A diferencia de la sección 5, no puede parar en el primer subconjunto que cubre: uno más grande
  puede ser más barato. Revisa los 2^n subconjuntos.
- **Desempate:** entre subconjuntos del mismo costo se queda el de menos interacciones; si también
  empatan en tamaño, el primero en orden de máscara (la condición de la línea 4 es estricta).
- **Costo del pseudocódigo tal como está escrito:** revisa cada subconjunto por separado; armar su
  unión (línea 3) y sumar su costo (línea 4) toma O(n·r), así que el total es O(2^n · n · r).
- **Costo del programa (`fuerza_bruta_ponderada`):** lo baja a O(2^n) pasos, más O(n·r) para armar
  las máscaras de bits, con O(2^n) de memoria. Recorre las máscaras en orden creciente y calcula la
  unión y el costo de X a partir del mismo X sin su interacción de menor índice, que es una máscara
  menor y ya se calculó: una operación OR y una suma por subconjunto. Guarda también |X| de la misma
  forma para el desempate.
- Solo se usa con n ≤ 20.

## 8. Variante 2: presupuesto conjunto (auditar y acelerar con un solo B)

Hay un único presupuesto B. Primero hay que auditar (cubrir las r categorías con las m
interacciones, cada una con costo a[j]) y lo que sobra se usa para acelerar las n etapas. Notación:
n etapas, m interacciones, r categorías, d = máx |cubre[j]|.

```
Combinada-Exacta(t, c, d, B, n, cubre[1..m], a[1..m], r)
 1  X* <- Auditoría-Ponderada-FB(cubre, a, r)              (sección 7)
 2  si X* = ninguno  devolver "infactible: hay categorías sin cubrir"
 3  a* <- costo(X*)
 4  si a* > B  devolver "infactible: la auditoría mínima no cabe en B"
 5  llenar DP con las líneas 1–11 del Algoritmo 4, con presupuesto B   (UNA vez)
 6  b <- B − a*;  A <- {}
 7  para i <- n hasta 1 descendiendo
 8      si DP[i][b] ≠ DP[i−1][b]
 9          A <- A ∪ {i};  b <- b − c_i
10  devolver (X*, A, Σ t_i − DP[n][B − a*])
```

**Combinada-Voraz** es el mismo algoritmo con dos cambios: la línea 1 usa Voraz-Auditoría
ponderado (sección 6), precedido de Factibilidad (sección 3) para la línea 2, y su costo se llama
a_v; si a_v > B, la línea 4 devuelve "infactible con el voraz". Se reconstruye desde B − a_v en la
**misma** tabla.

```
Pérdida(DP, n, B, a*, a_v, d)
 1  real    <- DP[n][B − a*] − DP[n][B − a_v]
 2  tope    <- mín(B, ⌊H(d)·a*⌋)
 3  teórica <- DP[n][B − a*] − DP[n][B − tope]
 4  devolver (real, teórica)
```

- **Por qué basta una tabla.** DP[i][b] es la mejor reducción con las primeras i etapas gastando
  *como máximo* b, y la casilla (i, b) solo usa casillas (i−1, b') con b' ≤ b. La tabla llenada con
  B tiene la respuesta para todo b ≤ B; reconstruir desde la columna b da la solución para ese b.
- **Por qué es exacta.** DP[n][b] no decrece en b (con más presupuesto el conjunto de soluciones
  posibles crece). Cualquier solución conjunta (X, A) gasta costo(X) ≥ a* en auditar, así que
  costo(A) ≤ B − costo(X) ≤ B − a* y su reducción es ≤ DP[n][B − costo(X)] ≤ DP[n][B − a*]. La
  solución (X*, A) de las líneas 6–9 alcanza DP[n][B − a*].
- **Tope.** Por Chvátal, a_v ≤ H(d)·a*, y como a_v es entero, a_v ≤ ⌊H(d)·a*⌋; si a_v ≤ B,
  también a_v ≤ tope. Como DP[n][·] no decrece, 0 ≤ real ≤ teórica.
- **Costos.** Exacta: O(2^m + m·r) de la fuerza bruta ponderada + O(n·B) de la tabla + O(n) de la
  reconstrucción; solo con m ≤ 20. Voraz: O(m·r·mín(m, r)) + O(n·B) + O(n). Pérdida: O(d) para
  H(d) y O(1) para leer la última fila. Memoria: O(n·B) de la tabla (O(2^m) más en la exacta).

## 9. Variante 3: orden topológico (Kahn)

El flujo es un grafo acíclico dirigido con n etapas y m aristas de precedencia: la arista (u, v)
dice que v empieza cuando termina u. suc[v] es la lista de sucesoras de v (Σ |suc[v]| = m).

```
Orden-Topológico(n, suc)
 1  crear grado[1..n] en 0
 2  Q <- cola vacía;  L <- lista vacía
 3  para v <- 1 hasta n
 4      para cada u en suc[v]
 5          grado[u] <- grado[u] + 1
 6  para v <- 1 hasta n
 7      si grado[v] = 0
 8          agregar v al final de Q
 9  mientras Q no esté vacía
10      v <- sacar el primero de Q;  agregar v al final de L
11      para cada u en suc[v]
12          grado[u] <- grado[u] − 1
13          si grado[u] = 0
14              agregar u al final de Q
15  si |L| < n  devolver "hay un ciclo"
16  devolver L
```

La línea 1 crea el arreglo de una vez y, como cualquier línea, cuenta 1 (en Python es
`[0] * n`); su costo real O(n) queda dentro de Θ(n + m). Si el grafo tiene un ciclo, las etapas
del ciclo nunca llegan a grado 0 y la línea 15 lo detecta.

### Veces por línea (grafo sin ciclos)

Sea z el número de fuentes (etapas sin predecesoras). Cada etapa entra a Q exactamente una vez:
z veces por la línea 8 y n − z por la línea 14. Por eso el mientras da n vueltas.

| Línea | Veces | Línea | Veces |
| --- | --- | --- | --- |
| 1 | 1 | 9 | n + 1 |
| 2 | 1 | 10 | n |
| 3 | n + 1 | 11 | m + n (Σ (\|suc[v]\| + 1)) |
| 4 | m + n | 12 | m |
| 5 | m | 13 | m |
| 6 | n + 1 | 14 | n − z |
| 7 | n | 15 | 1 |
| 8 | z | 16 | 1 |

Sumando: T_orden(n, m) = 8n + 5m + 7 (z se cancela: z + (n − z) = n).

## 10. Variante 3: ruta más larga (programación dinámica sobre el orden)

ini[v] es el momento más temprano en que v puede empezar y fin[v] = ini[v] + t[v]. Recorriendo
las etapas en orden topológico, cuando se llega a v ya se procesaron todas sus predecesoras, así
que ini[v] es definitivo: ini[v] = máx { fin[u] : (u, v) arista } (0 si no tiene predecesoras).

```
Ruta-Más-Larga(L, suc, t, n)
 1  crear ini[1..n], prev[1..n], fin[1..n] en 0;  mejor <- 0;  u* <- ninguna
 2  para k <- 1 hasta n
 3      v <- L[k]
 4      fin[v] <- ini[v] + t[v]
 5      si u* = ninguna o fin[v] > mejor
 6          mejor <- fin[v];  u* <- v
 7      para cada u en suc[v]
 8          si fin[v] > ini[u]
 9              ini[u] <- fin[v];  prev[u] <- v
10  devolver (mejor, u*, prev)
```

La duración del flujo es mejor = máx fin[v]. La ruta crítica se lee siguiendo prev desde u*
hasta llegar a una etapa sin prev (O(n), aparte). Las comparaciones son estrictas: en un empate
se queda la primera etapa en el orden. Esa ruta sirve para el conteo, pero no es la que se reporta:
si hay varias rutas de duración máxima, la guía pide la **lexicográficamente menor**, y «la primera
en el orden» no siempre lo es. Por eso la ruta crítica la arma Ruta-Crítica, una pasada aparte que
no cambia esta función ni su conteo por línea.

```
Ruta-Crítica(L, suc, t, id, n)
 1  crear cola[1..n] en 0, sig[1..n] en ninguna, tiene_pred[1..n] en falso
 2  para k <- n hasta 1 descendiendo
 3      v <- L[k];  mejor <- ninguna
 4      para cada u en suc[v]
 5          tiene_pred[u] <- verdadero
 6          si mejor = ninguna o cola[u] > cola[mejor] o (cola[u] = cola[mejor] y id[u] < id[mejor])
 7              mejor <- u
 8      sig[v] <- mejor;  cola[v] <- t[v] + (cola[mejor] si mejor ≠ ninguna, si no 0)
 9  s <- la etapa sin predecesoras de mayor cola (empate: menor id)
10  devolver s, sig[s], sig[sig[s]], ... hasta ninguna
```

cola[v] es la ruta más larga que empieza en v. Cuando varias sucesoras empatan se elige la de menor
id: dos sucesoras distintas tienen ids distintos, así que la comparación lexicográfica de sus colas
se decide en el primer elemento, y por inducción la cola elegida es la lexicográficamente menor.
Cada arista se mira una vez y cada etapa un número fijo de veces: Θ(n + m). La duración no cambia
(máx cola = máx fin, porque t ≥ 0) y la ruta siempre va de una etapa sin predecesoras a una sin
sucesoras.

### Veces por línea

| Línea | Veces | Línea | Veces |
| --- | --- | --- | --- |
| 1 | 1 | 6 | y |
| 2 | n + 1 | 7 | m + n |
| 3 | n | 8 | m |
| 4 | n | 9 | w |
| 5 | n | 10 | 1 |

w = veces que mejora ini[u] (0 ≤ w ≤ m), y = veces que mejora la duración (1 ≤ y ≤ n si n ≥ 1).

T_ruta(n, m) = 5n + 2m + 3 + w + y.

**Total para calcular la duración de un grafo:** T(n, m) = T_orden + T_ruta = 13n + 7m + 10 + w + y,
y como 0 ≤ w ≤ m y 0 ≤ y ≤ n:

13n + 7m + 10 ≤ T(n, m) ≤ 14n + 8m + 10,  es decir, T(n, m) = Θ(n + m).

## 11. Variante 3: qué acelerar (exacto y heurística)

Acelerar el conjunto S cambia las duraciones a t'[i] = t[i] − d[i] si i ∈ S y t[i] si no, y la
duración del flujo es Ruta-Más-Larga con t'. Ya no es una mochila: al acelerar una etapa puede
cambiar la ruta crítica, y acelerar etapas fuera de ella no sirve. El problema es fuertemente
NP-difícil (De et al., 1997).

```
DAG-Exacto(t, c, d, B, suc, n)
 1  L <- Orden-Topológico(n, suc)
 2  S* <- ninguno
 3  para cada subconjunto S de {1..n}, en orden de máscara
 4      si costo(S) ≤ B
 5          D <- Ruta-Más-Larga(L, suc, t', n).mejor          (t' con d restado en S)
 6          si S* = ninguno o D < D* o (D = D* y costo(S) < costo(S*))
 7              S* <- S;  D* <- D
 8  devolver (S*, D*)
```

Costo: el orden se calcula una vez (Θ(n + m)); cada uno de los 2^n subconjuntos cuesta O(n) para
armar t' y Θ(n + m) para la ruta: O(2^n · (n + m)). El costo de S se obtiene del de S sin su
etapa de menor índice con una suma. Solo se usa con n ≤ 18.

```
DAG-Heurística(t, c, d, B, suc, n)
 1  L <- Orden-Topológico(n, suc);  t' <- t;  resto <- B;  S <- {}
 2  repetir
 3      D <- Ruta-Más-Larga(L, suc, t', n).mejor;  R <- Ruta-Crítica(L, suc, t', id, n)
 4      C <- { i ∈ R : i ∉ S, d[i] > 0, c[i] ≤ resto }
 5      si C está vacío  devolver (S, D)
 6      i <- la etapa de C con mayor d[i] / c[i]   (empate: mayor d[i]; luego menor índice)
 7      S <- S ∪ {i};  resto <- resto − c[i];  t'[i] <- t[i] − d[i]
```

- d[i] / c[i] se compara con productos cruzados (d[i]·c[j] > d[j]·c[i]); c[i] = 0 cuenta como
  razón infinita (dos razones infinitas empatan). Desempate de la guía: si las razones empatan,
  gana la de mayor d[i]; si también empatan, la de menor índice de etapa.
- R es la ruta crítica lexicográficamente menor (Ruta-Crítica, sección 10).
- d[i] > 0: acelerar una etapa que no reduce nada no cambia la duración.
- Costo: cada vuelta cuesta Θ(n + m) (ruta, ruta crítica y candidatas) y acelera una etapa
  distinta, así que hay a lo sumo n + 1 vueltas: O(n · (n + m)).
- No es óptima: mira solo la ruta crítica de este momento y elige por d/c, sin prever cómo
  quedará el presupuesto ni qué ruta pasará a ser crítica.
