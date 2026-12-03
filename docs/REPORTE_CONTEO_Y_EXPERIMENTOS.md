# Reporte: conteo por línea y experimentos de la Parte 1

Todos los números de este reporte salen de ejecuciones reales:

- `python src/main.py pruebas/casos --detalle` para los registros de cada caso;
- `python -m unittest discover -s pruebas` para las pruebas;
- `python src/experimentos.py --parte1` para E1 a E4.

Los tiempos son de un solo equipo y cambian de una máquina a otra. Lo que debe repetirse en cualquier equipo es la forma de las curvas.

## (a) Por qué se hizo el cambio

Antes, la función de eficiencia $T(n)$ de la programación dinámica se contaba con constantes sueltas ($a$, $e$, $r$): «cada casilla cuesta $a$, cada paso de la reconstrucción cuesta $r$…». Eso dice que el algoritmo es $O(n \cdot B)$, pero no muestra de dónde sale cada término. Además, tenía un error: decía que la inicialización llena $(n+1)(B+1)$ casillas, cuando el algoritmo solo llena la fila 0, que tiene $B+1$ casillas.

Ahora se cuenta **línea por línea, como en clase**:

- cada línea ejecutada del Algoritmo 4 vale 1;
- la condición de un «para» que da $m$ vueltas se evalúa $m+1$ veces, porque la última evaluación es la que sale del ciclo;
- «fin para» y «fin si» no cuentan.

La suma da:

$$T(n,B) = 3nB + 9n + 2B + 9 + s + k$$

- $s$ es el número de veces que se ejecuta la línea 8, la que guarda «acelerar» en una casilla.
- $k$ es el número de etapas aceleradas.

Los dos dependen de los datos, y por eso $T$ queda entre dos cotas:

- **Mejor caso:** ninguna etapa cabe, así que $s = k = 0$. Da $3nB + 9n + 2B + 9$.
- **Peor caso:** todos los costos valen 0. Da $4nB + 11n + 2B + 9$.

Las dos cotas son $\Theta(nB)$.

Lo nuevo es que **el programa lo comprueba**. Cuenta las líneas mientras ejecuta el algoritmo y compara el total con la fórmula.

### Numeración usada del Algoritmo 4 (22 líneas)

| Línea | Instrucción | Veces |
|---:|---|---|
| 1 | para $b \gets 0$ hasta $B$ | $B+2$ |
| 2 | $DP[0][b] \gets 0$ | $B+1$ |
| 3 | fin para | — |
| 4 | para $i \gets 1$ hasta $n$ | $n+1$ |
| 5 | para $b \gets 0$ hasta $B$ | $n(B+2)$ |
| 6 | $DP[i][b] \gets DP[i-1][b]$ | $n(B+1)$ |
| 7 | si $c_i \le b$ y $DP[i-1][b-c_i]+d_i > DP[i-1][b]$ | $n(B+1)$ |
| 8 | $DP[i][b] \gets DP[i-1][b-c_i]+d_i$ | $s$ |
| 9–11 | fin si, fin para, fin para | — |
| 12 | $b \gets B$; $A^* \gets \emptyset$ | $1$ |
| 13 | para $i \gets n$ hasta $1$ descendiendo | $n+1$ |
| 14 | si $DP[i][b] \ne DP[i-1][b]$ | $n$ |
| 15 | $A^* \gets A^* \cup \{i\}$; $b \gets b-c_i$ | $k$ |
| 16–17 | fin si, fin para | — |
| 18 | $T \gets 0$ | $1$ |
| 19 | para $i \gets 1$ hasta $n$ | $n+1$ |
| 20 | $T \gets T + t_i$ | $n$ |
| 21 | fin para | — |
| 22 | devolver $(T - DP[n][B],\ A^*)$ | $1$ |

> Antes, el Algoritmo 4 del informe tenía 18 líneas y calculaba $\sum t_i$ dentro del «devolver». Ahora `informe/informe.tex` usa la versión de 22 líneas, con el ciclo explícito que suma las $t_i$ (líneas 18 a 21). Así, el informe, el código y esta tabla dicen lo mismo.

## (b) Qué se cambió, archivo por archivo

| Archivo | Cambio |
|---|---|
| `src/aceleracion.py` | Se agregan tres funciones, sin tocar `llenar_tabla`, `reconstruir` ni `resolver`. **`contar_por_linea`** ejecuta el mismo algoritmo con un contador por línea. **`contar_operaciones`** devuelve `(ops, s, k)`. **`resolver_dos_filas`** guarda solo dos filas de enteros y 1 bit de decisión por casilla en un `bytearray`. También se agregan la tabla `LINEAS_ALGORITMO_4`, con la fórmula de cada línea, y `formula_operaciones`. |
| `src/conteo.py` | Nuevo. Escribe el bloque «Conteo por línea» con la línea, la instrucción, la fórmula, las veces esperadas, las veces contadas y si coinciden. Al final escribe $s$, $k$, el total contado, el valor de la fórmula y el veredicto. |
| `src/main.py` | El detalle de un caso pasa de cuatro a cinco bloques. El nuevo bloque 3, «Conteo por línea», va justo después de la programación dinámica. También se guarda en `resultados/comprobacion/<caso>.log`. |
| `src/experimentos.py` | Nuevo. Corre E1 a E4 con semillas fijas y genera los casos fuera del tiempo medido. Mide con `perf_counter`, con el recolector de basura desactivado, 1 calentamiento y 7 repeticiones, y guarda mediana, mínimo y máximo. La memoria pico se mide con `tracemalloc` en una ejecución aparte. Deja los CSV en `resultados/experimentos/` y los PNG en `figuras/`. |
| `pruebas/test_aceleracion.py` | Cuatro pruebas nuevas, en las clases `ConteoDeOperaciones` y `DosFilas`. |
| `resultados/comprobacion/*.log` | Se regeneraron los 10 registros y ahora incluyen el conteo. Los `resultados/*.json` solo cambian en `tiempo_ms`. |
| `requirements.txt` | Nuevo. Pide `matplotlib`, que solo se usa para las gráficas. Todo lo demás usa la biblioteca estándar. |
| `README.md` | Explica los cinco bloques, el comando de los experimentos, las 23 pruebas y las carpetas nuevas. |
| `informe/informe.tex` | El Algoritmo 4 pasa a 22 líneas. La función de eficiencia de la PD se cuenta línea por línea: tabla de veces por línea, suma por bloques, mejor y peor caso, y el ejemplo que da 165. El resumen de eficiencias suma la variante de dos filas. Se agregan dos subsecciones nuevas: «Conteo de operaciones en cada caso» y «Validación experimental», esta última con la tabla de E1–E4 y una figura de 4 gráficas. Ahora menciona 23 pruebas en lugar de 19. |

## (c) Resultados obtenidos

### Conteo en cada caso de `pruebas/casos/`

| Caso | $n$ | $B$ | $s$ | $k$ | Total contado | $3nB+9n+2B+9+s+k$ | ¿Coincide? |
|---|---:|---:|---:|---:|---:|---:|---|
| aleatorio_n15_s7 | 15 | 33 | 325 | 11 | 2031 | 2031 | sí |
| aleatorio_n200_s1 | 200 | 824 | 82797 | 113 | 580767 | 580767 | sí |
| borde_costo_cero | 2 | 0 | 1 | 1 | 29 | 29 | sí |
| borde_nada_cabe | 2 | 2 | 0 | 0 | 43 | 43 | sí |
| borde_presupuesto_cero | 2 | 0 | 0 | 0 | 27 | 27 | sí |
| borde_sin_reduccion | 2 | 5 | 4 | 1 | 72 | 72 | sí |
| borde_todo_cabe | 3 | 100 | 296 | 3 | 1435 | 1435 | sí |
| ejemplo_almuerzo | 3 | 5 | 11 | 2 | 104 | 104 | sí |
| ejemplo_tres_etapas | 3 | 10 | 17 | 2 | 165 | 165 | sí |
| voraz_por_razon_falla | 3 | 50 | 83 | 2 | 671 | 671 | sí |

En los 10 casos coinciden todas las líneas y también el total. Además, 9 casos dan `COINCIDE` contra la fuerza bruta. El de $n = 200$ queda `SIN COMPROBAR`, porque es demasiado grande para la fuerza bruta.

Ejemplo de cómo se lee: en `ejemplo_tres_etapas`,

$$3 \cdot 3 \cdot 10 + 9 \cdot 3 + 2 \cdot 10 + 9 + 17 + 2 = 90 + 27 + 20 + 9 + 17 + 2 = 165.$$

### Pruebas

Pasaron las 23 pruebas (`Ran 23 tests … OK`): las 19 anteriores y 4 nuevas.

| Prueba nueva | Qué comprueba |
|---|---|
| `test_formula_en_500_casos_aleatorios` | En 500 casos con semilla fija, `ops` es igual a $3nB+9n+2B+9+s+k$ y $k$ es igual al número de etapas que da `resolver`. |
| `test_todos_los_costos_cero` | Con todos los $c = 0$ y $d \ge 1$, $s = n(B+1)$, $k = n$ y el total es $4nB+11n+2B+9$, en 50 casos. |
| `test_ningun_costo_cabe` | Con todos los $c > B$, $s = k = 0$ y el total es $3nB+9n+2B+9$, en 50 casos. |
| `test_igual_a_resolver_en_300_casos` | En 300 casos, `resolver_dos_filas` da la misma reducción, las mismas etapas y el mismo costo que `resolver`. |

### Experimentos

El cociente se calcula como mediana del tiempo dividida por la función teórica, en nanosegundos. Si la $T$ teórica es correcta, el cociente debe quedar más o menos constante.

**E1: DP con $B = 1000$ y $n$ creciente.** Función teórica: $n \cdot B$.

| $n$ | Mediana (s) | Tiempo / $(nB)$ (ns) | Operaciones contadas = fórmula |
|---:|---:|---:|---:|
| 50 | 0.003770 | 75.39 | 178642 |
| 100 | 0.007242 | 72.42 | 346015 |
| 200 | 0.014373 | 71.87 | 663423 |
| 400 | 0.028776 | 71.94 | 1294942 |
| 800 | 0.058414 | 73.02 | 2523841 |

- `E1_tiempo.png`: el tiempo crece en línea recta con $n$.
- `E1_cociente.png`: el cociente se queda casi plano, entre 72 y 75 ns por casilla.
- `E1_loglog.png`: la pendiente es **0.99**, es decir, lineal en $n$.
- `E1_operaciones.png`: las operaciones contadas caen exactamente sobre la fórmula, en los 5 tamaños, y quedan dentro de la franja entre el mejor y el peor caso.

**E2: DP con $n = 200$ y $B$ creciente.** Función teórica: $n \cdot B$.

| $B$ | Mediana (s) | Tiempo / $(nB)$ (ns) |
|---:|---:|---:|
| 250 | 0.002554 | 51.07 |
| 500 | 0.005934 | 59.34 |
| 1000 | 0.013917 | 69.58 |
| 2000 | 0.030834 | 77.08 |
| 4000 | 0.066706 | 83.38 |

- `E2_tiempo.png`: el tiempo crece con $B$.
- `E2_loglog.png`: la pendiente es **1.18**.
- `E2_cociente.png`: el cociente sube un poco, de 51 a 83 ns.

La causa probable es el uso de memoria de Python: con $B$ más grande cada fila es más larga y los valores de la tabla crecen, así que hay más enteros que crear y peor uso de la caché. No hay un factor extra en el algoritmo, porque las operaciones contadas siguen la fórmula exacta. La forma sigue siendo casi lineal en $B$, que es lo que dice $O(nB)$.

**E3: fuerza bruta contra DP, con $B$ igual a la mitad de la suma de los costos.** Funciones teóricas: $n \cdot 2^n$ para la fuerza bruta y $n \cdot B$ para la DP.

| $n$ | $B$ | Fuerza bruta (s) | FB / $(n 2^n)$ (ns) | DP (s) | DP / $(nB)$ (ns) |
|---:|---:|---:|---:|---:|---:|
| 10 | 282 | 0.000394 | 38.50 | 0.000158 | 56.13 |
| 12 | 299 | 0.001914 | 38.94 | 0.000217 | 60.56 |
| 14 | 360 | 0.009144 | 39.86 | 0.000314 | 62.26 |
| 16 | 314 | 0.040545 | 38.67 | 0.000319 | 63.46 |
| 18 | 507 | 0.184455 | 39.09 | 0.000613 | 67.14 |
| 20 | 482 | 0.808671 | 38.56 | 0.000666 | 69.04 |

- `E3_tiempo.png` (eje del tiempo en escala logarítmica): la fuerza bruta se multiplica por un poco más de 4 cada vez que $n$ sube en 2. La DP casi no se mueve.
- `E3_cociente.png`: el cociente de la fuerza bruta es casi constante, alrededor de 39 ns, así que $n \cdot 2^n$ describe muy bien su crecimiento.
- `E3_loglog.png`: la pendiente de la fuerza bruta es **10.97**. Una recta no la describe porque el crecimiento es exponencial, no polinomial. La pendiente de la DP es **2.12** porque aquí $B$ también crece con $n$, ya que es la mitad de la suma de los costos, y entonces $n \cdot B$ crece más o menos como $n^2$.
- Con $n = 20$, la DP tarda 0.000666 s y la fuerza bruta 0.808671 s, unas 1200 veces más.

**E4: tabla completa contra dos filas, con $n = 200$ y $B$ creciente.** Función teórica: $n \cdot B$.

| $B$ | Tabla (s) | Tabla / $(nB)$ (ns) | Tabla, memoria pico (MiB) | Dos filas (s) | Dos filas / $(nB)$ (ns) | Dos filas, memoria pico (MiB) |
|---:|---:|---:|---:|---:|---:|---:|
| 1000 | 0.013869 | 69.35 | 3.18 | 0.013834 | 69.17 | 0.10 |
| 2000 | 0.030013 | 75.03 | 7.44 | 0.032119 | 80.30 | 0.20 |
| 4000 | 0.066106 | 82.63 | 19.45 | 0.074102 | 92.63 | 0.40 |
| 8000 | 0.139724 | 87.33 | 44.54 | 0.166493 | 104.06 | 0.80 |
| 16000 | 0.292684 | 91.46 | 103.89 | 0.375333 | 117.29 | 1.60 |

- `E4_tiempo.png` y `E4_loglog.png`: las dos variantes crecen casi en línea recta con $B$. Las pendientes son **1.10** para la tabla y **1.19** para las dos filas. Las dos filas tardan un poco más, porque además marcan un bit por casilla.
- `E4_cociente.png`: los cocientes suben levemente, igual que en E2.
- `E4_memoria.png`: con $B = 16000$, la tabla completa usa 103.89 MiB y las dos filas 1.60 MiB, unas 65 veces menos. La pendiente de la memoria es **1.00** para las dos filas, es decir, crece exactamente con $B$. Para la tabla es **1.26**, porque además de la tabla de $(n+1)(B+1)$ casillas se crean más objetos de enteros grandes cuando $B$ crece.

## (d) Qué significa esto para la sustentación

1. Ya no decimos solo que «el algoritmo es $O(nB)$». Podemos deducir $T(n,B) = 3nB + 9n + 2B + 9 + s + k$ línea por línea, explicar qué son $s$ y $k$, y dar el mejor y el peor caso. El programa muestra para cada caso que el conteo coincide con la fórmula.
2. La parte experimental confirma la teoría. El tiempo de la DP crece linealmente con $n$ (pendiente 0.99) y casi linealmente con $B$ (pendiente 1.18). La fuerza bruta sigue a $n \cdot 2^n$ con un cociente casi constante.
3. Si preguntan por la memoria, ya está medida. La tabla completa es la que permite mostrar y reconstruir la solución con facilidad, pero con dos filas y 1 bit por casilla se obtiene la misma respuesta con unas 65 veces menos memoria cuando $B = 16000$, en casi el mismo tiempo.
4. Lo que hay que saber defender: el crecimiento depende del **valor** de $B$, no de cuántos bits ocupa. Por eso el algoritmo es pseudo-polinomial y no contradice que el problema sea NP-difícil.
