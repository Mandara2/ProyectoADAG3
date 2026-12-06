# Aceleración de una cadena bajo presupuesto y cobertura mínima de auditoría

Proyecto semestral de **Análisis y Diseño de Algoritmos (2026-B)**, Universidad de Caldas, Grupo 3.

**Integrantes:** Rafael Medina e Isabela Guerrero.

**Parte 1.** Dada una cadena de etapas en serie, el programa elige cuáles acelerar, sin pasarse de un presupuesto, para que la cadena termine lo antes posible. Lo resuelve de forma exacta con programación dinámica y entrega, por cada caso, el resultado, el tiempo y una traza de las decisiones.

**Parte 2.** Dadas unas interacciones candidatas a auditar y las categorías de riesgo que cubre cada una, el programa elige pocas interacciones que cubran todas las categorías, con un voraz que usa a lo sumo $H(d)$ veces el óptimo, y lo compara con el óptimo real por fuerza bruta en casos pequeños. Ver [Parte 2: auditoría](#parte-2-cobertura-mínima-de-auditoría).

**Variante: presupuesto conjunto.** Con un solo presupuesto $B$ para auditar y acelerar, el programa audita primero (todas las categorías) y acelera con lo que sobra; compara la auditoría de costo mínimo con la del voraz y mide cuánta reducción se pierde. Ver [Variante: presupuesto conjunto](#variante-presupuesto-conjunto).

**Variante: etapas en paralelo.** El flujo es un grafo acíclico: la duración es la de la ruta más larga, calculada en $\Theta(n+m)$. El programa compara un exacto por enumeración con una heurística que acelera, en cada paso, la etapa de mejor $d/c$ de la ruta crítica. Ver [Variante: etapas en paralelo](#variante-etapas-en-paralelo).

## Contenido

- [El problema](#el-problema)
- [El algoritmo](#el-algoritmo)
- [Instalación](#instalación)
- [Uso](#uso)
- [Casos de control de la guía](#casos-de-control-de-la-guía)
- [Logs con formato de entrega](#logs-con-formato-de-entrega)
- [Sustentación: ejecutar datos nuevos](#sustentación-ejecutar-datos-nuevos)
- [Casos y resultados esperados](#casos-y-resultados-esperados)
- [Comprobar todo con un comando](#comprobar-todo-con-un-comando)
- [Después de cambiar el código](#después-de-cambiar-el-código)
- [Formato de entrada](#formato-de-entrada)
- [Formato de salida](#formato-de-salida)
- [Pruebas](#pruebas)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Parte 2: cobertura mínima de auditoría](#parte-2-cobertura-mínima-de-auditoría)
- [Variante: presupuesto conjunto](#variante-presupuesto-conjunto)
- [Variante: etapas en paralelo](#variante-etapas-en-paralelo)
- [Visualización](#visualización)
- [Limitaciones](#limitaciones)

## El problema

Una cadena tiene $n$ etapas en serie. Cada etapa $i$ dura $t_i$ y se puede acelerar pagando $c_i$, lo que le quita $d_i$ unidades de tiempo, con $0 \le d_i \le t_i$. Hay un presupuesto total $B$, entero.

Se busca el conjunto de etapas aceleradas $A$ que minimiza la duración total:

$$\min_{A} \; \sum_{i=1}^{n} t_i - \sum_{i \in A} d_i \qquad \text{sujeto a} \qquad \sum_{i \in A} c_i \le B$$

Como $\sum t_i$ es fijo, equivale a maximizar $\sum_{i \in A} d_i$. Es una mochila 0/1 donde el costo es el peso y la reducción es el valor.

**Alcance:** este repositorio cubre la Parte 1 (este problema) y la Parte 2 (cobertura mínima de auditoría) del Subproyecto 3.

## El algoritmo

$DP[i][b]$ es la mayor reducción posible usando las primeras $i$ etapas y gastando como máximo $b$:

$$
DP[i][b] =
\begin{cases}
\max\big(DP[i-1][b],\; DP[i-1][b-c_i] + d_i\big) & \text{si } c_i \le b \\
DP[i-1][b] & \text{si } c_i > b
\end{cases}
\qquad DP[0][b] = 0
$$

La respuesta es $DP[n][B]$. Para saber qué etapas se aceleraron se recorre la tabla hacia atrás: si $DP[i][b] \ne DP[i-1][b]$, la etapa $i$ se acelera y $b$ baja en $c_i$.

| Paso | Costo |
| --- | --- |
| Llenar la tabla de $(n+1)(B+1)$ casillas | $O(n \cdot B)$ |
| Reconstruir las etapas aceleradas | $O(n)$ |

El costo es **pseudo-polinomial**: depende del valor de $B$, así que es exponencial en la cantidad de bits con que se escribe $B$.

## Instalación

Requiere Python 3.10 o superior. El programa, las pruebas y la comprobación solo usan la biblioteca estándar. Las gráficas de los experimentos necesitan `matplotlib`, que está en `requirements.txt`.

```bash
git clone <url-de-este-repositorio>
cd <carpeta-del-repositorio>
pip install -r requirements.txt   # solo para src/experimentos.py
```

## Uso

Correr todos los casos propios:

```bash
python src/main.py pruebas/casos
```

Correr un solo caso:

```bash
python src/main.py pruebas/casos/ejemplo_tres_etapas.json
```

Con un solo archivo, la terminal muestra además el detalle del caso en cinco bloques separados:

1. **Datos del caso.**
2. **Programación dinámica:** la tabla DP, con las casillas de la reconstrucción entre corchetes, y la reconstrucción paso a paso. La tabla se dibuja si tiene hasta 31 columnas (B ≤ 30).
3. **Conteo por línea:** cuántas veces se ejecutó cada línea del Algoritmo 4 del informe, comparado con su fórmula, y el total comparado con $T(n,B) = 3nB + 9n + 2B + 9 + s + k$.
4. **Comprobación por fuerza bruta:** cada combinación revisada, independiente de la DP. Solo con hasta 20 etapas.
5. **Veredicto:** `COINCIDE` si la DP eligió una solución óptima, `NO COINCIDE` si no, o `SIN COMPROBAR` si el caso es demasiado grande.

Los bloques 1, 3, 4 y 5 también se guardan en `resultados/comprobacion/<id>.log`. Con una carpeta, el detalle solo aparece si se agrega `--detalle`:

```bash
python src/main.py pruebas/casos --detalle
```

Por defecto las salidas van a `resultados/`. Se puede indicar otra carpeta como segundo argumento:

```bash
python src/main.py pruebas/casos otra_carpeta
```

Comprobar un caso por fuerza bruta: prueba todas las combinaciones de etapas, deja un registro de cada una y compara el óptimo con el de la DP. El registro se guarda en `resultados/comprobacion/<id>.log`. Solo comprueba casos de hasta 20 etapas:

```bash
python src/comprobar.py pruebas/casos/ejemplo_tres_etapas.json
```

Generar un caso aleatorio reproducible con `n` etapas y una semilla:

```bash
python src/generar_casos.py 50 3
```

Correr la validación experimental (E1–E4: tiempo contra $n$, contra $B$, fuerza bruta contra DP y tabla completa contra dos filas). Deja los CSV en `resultados/experimentos/` y las gráficas en `figuras/`:

```bash
python src/experimentos.py --parte1
```

Ejemplo de salida en pantalla (el tiempo varía según el equipo):

```text
ejemplo_tres_etapas: acelerar [1, 3], costo 9/10, duración 22 -> 15, 0.007 ms
voraz_por_razon_falla: acelerar [2, 3], costo 50/50, duración 280 -> 60, 0.011 ms
```

## Casos de control de la guía

La guía de la segunda entrega fija tres controles. El total, el subconjunto y la duración deben salir de los algoritmos tal como están: el desempate no se ajusta para forzar un número. Cada control se comprueba en la sección `[5] VERIFICACIÓN` de su log (`Control de la guía: ✓/✗`), en la columna `coincide_control` de `resultados/historial.csv` y en `pruebas/test_controles_guia.py`.

| Control | Comando | Resultado esperado (guía) |
| --- | --- | --- |
| Variante 3, paralelo sin cruce: A→B, A→C, B→C, C→D, $B = 4$ | `python src/main.py pruebas/casos/control_v3_paralelo.json` | heurística $\{B\}$, duración 35; óptimo $\{C\}$, duración 28 |
| Variante 4, ramas que se cruzan: A→B, A→C, B→D, C→E, B→E, C→D, E→F, D→F, $B = 7$ | `python src/main.py pruebas/casos/control_v4_cruces.json` | heurística $\{B, F\}$, duración 22, ruta final A→C→E→F; óptimo $\{A, E, F\}$, costo 7, duración 15, ruta final A→B→E→F |
| Cadena = mochila de la Parte 1 | `python src/main.py pruebas/casos/dag_cadena_igual_parte1.json` | exacto $\{1, 3\}$, costo 9, duración 22 → 15, lo mismo que `python src/main.py pruebas/casos/ejemplo_tres_etapas.json` |

> **Pendiente:** `control_v3_paralelo.json` y `control_v4_cruces.json` todavía no están en `pruebas/casos/`: la guía da las aristas y los resultados, pero no los $t, c, d$ de cada etapa, y no se inventaron. Hay que copiarlos con los datos de la guía en formato `dag` (ver [el formato](#variante-etapas-en-paralelo)), con `"id"` igual al nombre del archivo sin `.json`. Mientras falten, sus dos pruebas se saltan con un mensaje que lo dice. Si están pero las aristas o $B$ no son los de la guía, el control da ✗.

Reglas de la guía que ya aplica el código (`src/dag.py`):

- **Desempate de la heurística** (variantes 3 y 4): mayor $d_i/c_i$ (productos cruzados; $c_i = 0$ cuenta como razón infinita); si empatan, mayor $d_i$; si también, menor índice de etapa.
- **Ruta crítica:** si hay varias de duración máxima, se reporta la lexicográficamente menor (comparando la secuencia de ids). La arma `ruta_critica` en una pasada aparte, $\Theta(n+m)$; la duración y el conteo por línea de `ruta_mas_larga` no cambian.
- **Ponderada:** el log cita $H(d)$ (Chvátal, 1979) y guarda la traza de cada elección (`traza` en el `.json`).
- **Presupuesto conjunto:** con la última fila de la DP se reporta la pérdida $DP[n][B-a^*] - DP[n][B-a_v]$ y su tope teórico.
- **Solución base de la primera entrega:** `python src/main.py pruebas/casos/ejemplo_tres_etapas.json` sigue corriendo igual.

## Logs con formato de entrega

Cada vez que se corre un caso, con `python src/main.py <archivo o carpeta>` o desde la página web, se escribe en `resultados/logs/`:

- `AAAAMMDD-HHMMSS_<id>.log`: texto en español, ancho 80, con cabecera (caso, tipo, archivo, formato, versión de git, Python, semilla) y seis secciones: `[1] ENTRADA`, `[2] RESULTADO`, `[3] TRAZA`, `[4] EFICIENCIA` (ecuación $T(\dots)$ con sus cantidades, operaciones contadas contra la fórmula ✓/✗, cotas de tiempo y memoria, tiempo medido como mediana de 7 repeticiones y memoria pico con `tracemalloc`), `[5] VERIFICACIÓN` (fuerza bruta, garantía $H(d)$, control de la guía) y `[6] VEREDICTO`.
- `AAAAMMDD-HHMMSS_<id>.json`: lo mismo, para máquina.

y se agrega una línea a `resultados/historial.csv` (`fecha, archivo, id, tipo, resultado, tiempo_ms, memoria_kb, coincide_formula, coincide_control`). Con una carpeta o un lote se escribe además `resultados/logs/<fecha>_resumen.log` con una fila por caso. El tiempo y la memoria se miden en corridas aparte de la que da el resultado y de la que cuenta las operaciones, así que no alteran ni el conteo ni el tiempo. Lo hace `src/bitacora.py`; los logs no se versionan (`.gitignore`).

Tipos: Aceleración, Auditoría, Ponderada, Presupuesto conjunto, Paralelo sin cruce y Paralelo con cruces. Un caso del monitor toma el tipo de su `parametros.variante`; en un caso propio de grafo se llama «con cruces» si dos etapas comparten dos o más sucesoras.

## Sustentación: ejecutar datos nuevos

1. Copiar el JSON nuevo en `casos/` (o en cualquier carpeta). Se acepta:
   - **formato propio** (`{"id", "B", "etapas"}` o con `"tipo"`: `auditoria`, `combinado`, `dag`);
   - **monitor con variante** (`parametros.variante` = `auditoria_ponderada`, `presupuesto_conjunto`, `paralelo_sin_cruce` o `paralelo_con_cruces`);
   - **monitor completo** (sin `parametros.variante`): da un caso por problema, igual que la página web; el primero es el de aceleración de la primera entrega;
   - **lote**: `[caso, caso, ...]` o `{"casos": [...]}`, cada uno en cualquiera de los formatos anteriores.
2. Correr, con un archivo o con la carpeta:

   ```bash
   python src/main.py casos/archivo_nuevo.json --entrega
   ```

   La terminal muestra el detalle de cada caso, la ruta de cada log y al final la carpeta `resultados/entrega_<fecha>/` (los `.log`, los `.json`, el resumen y `historial.csv`) y el `.zip` de esa carpeta, con su tamaño.
3. Enviar el `.zip` (`resultados/entrega_<fecha>.zip`).

Un caso inválido (por ejemplo $d > t$ o un ciclo) se informa en pantalla, queda en el historial como `inválido` y no detiene los demás.

## Casos y resultados esperados

Cada archivo de `pruebas/casos/` y de `casos_demo/`, el comando que lo corre y lo que debe salir (columna `resultado` de `resultados/historial.csv`; la terminal muestra lo mismo con más detalle). En Aceleración, «acelera {…}, D₀→D» son las etapas aceleradas y la duración antes y después; en Auditoría, el tamaño del voraz y el mínimo; en Ponderada, el costo del voraz y el mínimo; en Presupuesto conjunto, $a^*$, $a_v$ y la pérdida; en Paralelo, las etapas y la duración final de la heurística y del exacto. Todos los casos válidos deben terminar con veredicto `CORRECTO` y «contado = fórmula ✓» en su log (salvo `auditoria_no_factible`, donde el conteo no aplica). Si un número cambia después de tocar el código, `python src/verificar.py` lo marca.

**`pruebas/casos/`** (casos propios con respuesta conocida):

| Caso | Comando | Resultado esperado |
| --- | --- | --- |
| `aleatorio_n15_s7.json` | `python src/main.py pruebas/casos/aleatorio_n15_s7.json` | Aceleración: acelera {11 etapas}, 156→69 |
| `aleatorio_n200_s1.json` | `python src/main.py pruebas/casos/aleatorio_n200_s1.json` | Aceleración: acelera {113 etapas}, 2130→1188 |
| `auditoria_borde_una_cubre_todo.json` | `python src/main.py pruebas/casos/auditoria_borde_una_cubre_todo.json` | Auditoría: voraz 1, mínimo 1 |
| `auditoria_ejemplo.json` | `python src/main.py pruebas/casos/auditoria_ejemplo.json` | Auditoría: voraz 2, mínimo 2 |
| `auditoria_no_factible.json` | `python src/main.py pruebas/casos/auditoria_no_factible.json` | Auditoría: no factible (falta {T}) |
| `auditoria_voraz_falla.json` | `python src/main.py pruebas/casos/auditoria_voraz_falla.json` | Auditoría: voraz 3, mínimo 2 |
| `borde_costo_cero.json` | `python src/main.py pruebas/casos/borde_costo_cero.json` | Aceleración: acelera {1}, 9→7 |
| `borde_nada_cabe.json` | `python src/main.py pruebas/casos/borde_nada_cabe.json` | Aceleración: acelera {}, 9→9 |
| `borde_presupuesto_cero.json` | `python src/main.py pruebas/casos/borde_presupuesto_cero.json` | Aceleración: acelera {}, 9→9 |
| `borde_sin_reduccion.json` | `python src/main.py pruebas/casos/borde_sin_reduccion.json` | Aceleración: acelera {2}, 9→5 |
| `borde_todo_cabe.json` | `python src/main.py pruebas/casos/borde_todo_cabe.json` | Aceleración: acelera {1, 2, 3}, 16→5 |
| `combinado_con_perdida.json` | `python src/main.py pruebas/casos/combinado_con_perdida.json` | Presupuesto conjunto: a*=44, aᵥ=45, pérdida 2 |
| `combinado_infactible.json` | `python src/main.py pruebas/casos/combinado_infactible.json` | Presupuesto conjunto: a*=44, aᵥ=45, pérdida - |
| `combinado_sin_perdida.json` | `python src/main.py pruebas/casos/combinado_sin_perdida.json` | Presupuesto conjunto: a*=5, aᵥ=5, pérdida 0 |
| `dag_cadena_heuristica_falla.json` | `python src/main.py pruebas/casos/dag_cadena_heuristica_falla.json` | Paralelo sin cruce: heur {1, 2} 120; exacto {2, 3} 60 (control ✓) |
| `dag_cadena_igual_parte1.json` | `python src/main.py pruebas/casos/dag_cadena_igual_parte1.json` | Paralelo sin cruce: heur {1, 3} 15; exacto {1, 3} 15 (control ✓) |
| `dag_ramas.json` | `python src/main.py pruebas/casos/dag_ramas.json` | Paralelo sin cruce: heur {A, B} 8; exacto {B, D} 7 |
| `ejemplo_almuerzo.json` | `python src/main.py pruebas/casos/ejemplo_almuerzo.json` | Aceleración: acelera {2, 3}, 28→6 |
| `ejemplo_tres_etapas.json` | `python src/main.py pruebas/casos/ejemplo_tres_etapas.json` | Aceleración: acelera {1, 3}, 22→15 |
| `monitor_g3_variante_1.json` | `python src/main.py pruebas/casos/monitor_g3_variante_1.json` | Ponderada: costo 14, mínimo 13 |
| `monitor_g3_variante_2.json` | `python src/main.py pruebas/casos/monitor_g3_variante_2.json` | Presupuesto conjunto: a*=7, aᵥ=10, pérdida 4 |
| `monitor_g3_variante_3.json` | `python src/main.py pruebas/casos/monitor_g3_variante_3.json` | Paralelo sin cruce: heur {E02, E03, E06, E07} 57; exacto {E01, E02, E07, E10} 48 |
| `monitor_g3_variante_4.json` | `python src/main.py pruebas/casos/monitor_g3_variante_4.json` | Paralelo con cruces: heur {E01, E02, E07, E08, E09, E10} 52; exacto {E01, E05, E07, E09, E10} 49 |
| `ponderada_ejemplo.json` | `python src/main.py pruebas/casos/ponderada_ejemplo.json` | Ponderada: costo 5, mínimo 5 |
| `ponderada_voraz_falla.json` | `python src/main.py pruebas/casos/ponderada_voraz_falla.json` | Ponderada: costo 45, mínimo 44 |
| `voraz_por_razon_falla.json` | `python src/main.py pruebas/casos/voraz_por_razon_falla.json` | Aceleración: acelera {2, 3}, 280→60 |

**`casos_demo/`** (formatos de entrada y archivos que deben rechazarse; un lote da una línea por caso):

| Caso | Comando | Resultado esperado |
| --- | --- | --- |
| `lote_con_un_error.json` | `python src/main.py casos_demo/lote_con_un_error.json` | lote_aceleracion → Aceleración: acelera {1, 2}, 18→13<br>lote_auditoria → Auditoría: voraz 2, mínimo 2<br>inválido: en la etapa 1 no se cumple d <= t (5 > 3)<br>lote_combinado → Presupuesto conjunto: a*=4, aᵥ=4, pérdida 0<br>lote_dag → Paralelo sin cruce: heur {A, C} 6; exacto {A, C} 6 |
| `lote_mixto_demo.json` | `python src/main.py casos_demo/lote_mixto_demo.json` | mixto_aceleracion → Aceleración: acelera {2, 4}, 28→20<br>mixto_auditoria → Auditoría: voraz 2, mínimo 2<br>mixto_ponderada → Ponderada: costo 8, mínimo 8<br>mixto_combinado → Presupuesto conjunto: a*=7, aᵥ=7, pérdida 0<br>mixto_dag → Paralelo sin cruce: heur {A, B} 10; exacto {A, B} 10 |
| `mal_categoria_inexistente.json` | `python src/main.py casos_demo/mal_categoria_inexistente.json` | inválido: I2 cubre 'Z', que no está en 'categorias' |
| `mal_ciclo.json` | `python src/main.py casos_demo/mal_ciclo.json` | inválido: el grafo tiene un ciclo: no se pueden ordenar las etapas A, B, C |
| `mal_d_mayor_t.json` | `python src/main.py casos_demo/mal_d_mayor_t.json` | inválido: en la etapa 2 no se cumple d <= t (4 > 3) |
| `mal_falta_campo.json` | `python src/main.py casos_demo/mal_falta_campo.json` | inválido: a la etapa 2 le falta 'c' |
| `mal_flujo_no_cadena_conjunto.json` | `python src/main.py casos_demo/mal_flujo_no_cadena_conjunto.json` | inválido: (formato del monitor) el flujo no es la cadena de las etapas en orden; para etapas en paralelo use la variante 'paralelo_sin_cruce' o 'paralelo_con_cruces' |
| `mal_json_roto.json` | `python src/main.py casos_demo/mal_json_roto.json` | inválido: el archivo no es JSON válido (Expecting ',' delimiter: line 6 column 5 (char 84)) |
| `mal_variante.json` | `python src/main.py casos_demo/mal_variante.json` | inválido: (formato del monitor) variante desconocida 'paralelo_rapido'; se conocen 'auditoria_ponderada', 'presupuesto_conjunto', 'paralelo_sin_cruce', 'paralelo_con_cruces' |
| `monitor_completo_demo.json` | `python src/main.py casos_demo/monitor_completo_demo.json` | monitor_completo_demo_aceleracion → Aceleración: acelera {1, 3, 5}, 65→51<br>monitor_completo_demo_auditoria → Auditoría: voraz 2, mínimo 2<br>monitor_completo_demo_ponderada → Ponderada: costo 13, mínimo 13<br>monitor_completo_demo_conjunto → Presupuesto conjunto: a*=13, aᵥ=13, pérdida 0<br>monitor_completo_demo_dag → Paralelo con cruces: heur {E01, E02, E06} 52; exacto {E01, E03, E05} 51 (control ✓) |
| `monitor_variantes_demo.json` | `python src/main.py casos_demo/monitor_variantes_demo.json` | demo_auditoria_ponderada → Ponderada: costo 6, mínimo 6<br>demo_presupuesto_conjunto → Presupuesto conjunto: a*=7, aᵥ=7, pérdida 0<br>demo_paralelo_sin_cruce → Paralelo sin cruce: heur {E02, E04} 15; exacto {E01, E03, E05} 13<br>demo_paralelo_con_cruces → Paralelo con cruces: heur {E02, E04, E05} 16; exacto {E01, E02, E04} 16 |

Los `mal_*.json` deben salir como `inválido` con ese mensaje, sin detener los demás casos; en `lote_con_un_error.json` el tercer caso es el inválido y los otros cuatro se resuelven.

Otros comandos:

| Qué | Comando | Qué debe pasar |
| --- | --- | --- |
| Todos los casos propios | `python src/main.py pruebas/casos` | una línea por caso, los logs en `resultados/logs/` y una fila por caso en `resultados/historial.csv` |
| Los casos de demostración | `python src/main.py casos_demo` | los válidos se resuelven y los `mal_*` salen como `inválido` |
| Entrega en `.zip` | `python src/main.py pruebas/casos --entrega` | además, `resultados/entrega_<fecha>/` y `resultados/entrega_<fecha>.zip` con los `.log`, los `.json`, el resumen y `historial.csv` |
| Página web | `python src/servidor.py` (o `python src/servidor.py 8765` para otro puerto) | abre en <http://127.0.0.1:8000> (o el puerto elegido) |
| Pruebas | `python -m unittest discover -s pruebas` | `OK (skipped=10)` |
| Todo de una vez | `python src/verificar.py` | `VEREDICTO: TODO BIEN ✓` en menos de un minuto |

## Comprobar todo con un comando

```bash
python src/verificar.py
```

Corre, en este orden: (1) todas las pruebas; (2) `src/main.py` sobre `pruebas/casos/` y sobre `casos_demo/`, y revisa caso por caso el historial y el `.json` de cada log (los casos buenos deben dar `CORRECTO` y «contado = fórmula»; los `mal_*` deben rechazarse); (3) levanta el servidor en un puerto libre y llama `/api/casos` y `/api/resolver` para cada caso (los ejemplos y los de `casos_demo/` subidos como en la página), revisando que la respuesta traiga las claves mínimas (`tipo`, `entrada`, `resultado`, `conteo`, `verificacion`, `veredicto`, `log_nombre`, `medicion`), y prueba además `/api/log`, `/api/historial`, `/api/entrega`, la descarga del `.zip` y `/api/comparar` (una pestaña de cada tipo y un caso grande). Imprime una línea ✓/✗ por comprobación y al final `VEREDICTO: TODO BIEN ✓` (código de salida 0) o `VEREDICTO: HAY PROBLEMAS ✗` (código 1). No escribe nada en el repositorio: usa carpetas temporales.

## Después de cambiar el código

Si en la sustentación se cambia un algoritmo o un resolver:

1. Correr `python src/verificar.py`.
2. Si dice `TODO BIEN ✓`, listo: la terminal, los logs y la página siguen de acuerdo.
3. Si hay un ✗, mirar en qué parte está:
   - **Parte 1 (pruebas):** correr `python -m unittest discover -s pruebas` y leer el bloque `FAIL` o `ERROR`: dice qué prueba falló, el archivo y la línea. Un `FAIL` con números distintos quiere decir que el algoritmo ahora da otro resultado que el esperado.
   - **Parte 2 (main.py):** correr `python src/main.py <archivo>` sobre el caso con ✗. Si el algoritmo lanzó una excepción, la terminal dice `<caso>: ERROR, Tipo: mensaje`, los demás casos siguen y el programa termina con código 2; el traceback completo queda en el `.log` del caso (sección `[3] TRAZA`) y en el historial la fila dice `ERROR: …`.
   - **Parte 3 (servidor):** abrir la página en el caso con ✗. Si el resolver lanzó una excepción, el servidor responde 500 y la página muestra una alerta con el mensaje y las últimas líneas de la traza; la última dice archivo, línea y error. El servidor sigue funcionando para los demás casos.

La página está hecha para no romperse con los cambios: el log y la página se arman con la misma respuesta del resolver (`servidor.respuesta_de`); si a la respuesta le falta un campo o lo trae con otra forma, la sección que lo usa muestra «No se pudo dibujar esta parte; se muestran los datos crudos» con el JSON de esa parte y el resto se dibuja igual; un campo nuevo aparece al final en «Otros datos» (clave → valor) y en el log, en `[2] RESULTADO`, como «Otros datos del resultado».

## Formato de entrada

Un archivo `.json` por caso:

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

| Campo | Significado |
| --- | --- |
| `id` | Nombre del caso; también nombra el archivo de salida |
| `B` | Presupuesto total |
| `t` | Duración normal de la etapa |
| `c` | Costo de acelerarla |
| `d` | Tiempo que se reduce al acelerarla |

Todos los números son enteros mayores o iguales a 0 y debe cumplirse `d <= t`. Un caso inválido se reporta en pantalla y no detiene los demás. El campo opcional `esperado` guarda la respuesta conocida y solo lo usan las pruebas.

## Formato de salida

Por cada caso se crea `resultados/<id>.json`, y además `resultados/resumen.json` con una fila por caso.

| Campo | Significado |
| --- | --- |
| `etapas_aceleradas` | Etapas elegidas, numeradas desde 1 |
| `costo_usado` | Suma de los costos de esas etapas |
| `reduccion` | Tiempo total que se quita |
| `duracion_original`, `duracion_final` | Duración antes y después de acelerar |
| `tiempo_ms` | Promedio de 5 ejecuciones, en milisegundos |
| `traza.reconstruccion` | Una fila por etapa con `b`, `DP[i][b]`, `DP[i-1][b]`, la decisión y el presupuesto restante |
| `traza.tabla` | Tabla completa, solo si tiene menos de 500 casillas |

## Pruebas

```bash
python -m unittest discover -s pruebas
```

Hoy son 163 pruebas. Se saltan 10 cuando faltan archivos que no están en el repositorio: 8 necesitan el caso base del monitor (`casos/entrada_G3_mochila_20_nodos.json`; 7 de `test_lote.py` y 1 de `test_monitor.py`, que ya se saltaba) y 2 los controles de la guía de las variantes 3 y 4. Además de las que siguen están `pruebas/test_controles_guia.py` (controles, desempate y ruta lexicográfica contra fuerza bruta), `pruebas/test_bitacora.py` (formato de los logs, historial, resumen y `--entrega`), `pruebas/test_monitor.py`, `pruebas/test_lote.py`, `pruebas/test_servidor.py` `pruebas/test_comparar.py` (el botón «Comparar»: una prueba por pestaña y un caso grande que no corre la fuerza bruta) y `pruebas/test_robustez.py` (un resolver que lanza una excepción, un campo nuevo y uno que falta: el servidor responde, el log queda escrito y `main.py` sigue con los demás casos; y las rutas del log, el historial y la entrega). Las primeras 80: 23 de la Parte 1 (`pruebas/test_aceleracion.py`), 24 de la Parte 2 y su variante ponderada (`pruebas/test_auditoria.py`, ver [Parte 2](#parte-2-cobertura-mínima-de-auditoría)) 14 del presupuesto conjunto (`pruebas/test_combinado.py`, ver [la variante](#variante-presupuesto-conjunto)) y 19 de las etapas en paralelo (`pruebas/test_dag.py`, ver [la variante](#variante-etapas-en-paralelo)). Las de la Parte 1 cubren:

- Los ejemplos con respuesta conocida.
- Los casos borde: presupuesto 0, sin etapas, costo mayor que el presupuesto y costo 0.
- Los 10 casos propios de `pruebas/casos`, comparados con su respuesta esperada, que se calculó por fuerza bruta.
- La validación de casos inválidos, incluido un JSON mal escrito.
- 300 casos aleatorios con semilla fija, comparados contra fuerza bruta.
- La comprobación por fuerza bruta: coincide con la DP en los casos propios y registra cada combinación.
- La vista de la tabla en la terminal: marca el camino de la reconstrucción y no dibuja tablas demasiado anchas.
- El conteo de operaciones: en 500 casos aleatorios el total contado es $3nB + 9n + 2B + 9 + s + k$; con todos los costos en 0 da $4nB + 11n + 2B + 9$ y con ningún costo que quepa da $3nB + 9n + 2B + 9$.
- La variante de dos filas: da la misma reducción y las mismas etapas que la tabla completa en 300 casos aleatorios.

La lista de casos propios y qué prueba cada uno está en el [manual técnico](docs/MANUAL_TECNICO.md#8-casos-de-prueba-propios).

## Estructura del repositorio

```text
├── src/
│   ├── lectura.py       lee y valida los casos
│   ├── aceleracion.py   tabla DP, reconstrucción, traza, conteo por línea y variante de dos filas
│   ├── auditoria.py     Parte 2: factibilidad, voraz con traza, conteo por línea, fuerza bruta y cota H(d)
│   ├── detalle_auditoria.py bloques [1]-[6] del detalle de un caso de auditoría
│   ├── combinado.py     variante presupuesto conjunto: exacta, voraz, pérdida y fuerza bruta conjunta
│   ├── dag.py           variante etapas en paralelo: orden topológico, ruta más larga, conteo, exacto y heurística
│   ├── detalle_dag.py   bloques [1]-[8] del detalle de un caso dag
│   ├── detalle_combinado.py bloques [1]-[7] del detalle de un caso combinado
│   ├── main.py          corre los casos, mide el tiempo y guarda las salidas
│   ├── bitacora.py      logs de entrega (.log y .json), historial.csv, resumen y --entrega
│   ├── servidor.py      servidor de la página web (solo biblioteca estándar)
│   ├── verificar.py     comprueba todo con un comando: pruebas, main.py y servidor
│   ├── comparar.py      botón «Comparar»: algoritmo del proyecto vs fuerza bruta, con tiempo y memoria
│   ├── tabla.py         dibuja en la terminal la tabla DP y la reconstrucción
│   ├── conteo.py        bloque «Conteo por línea» del detalle de cada caso
│   ├── comprobar.py     comprueba por fuerza bruta y compara con la DP
│   ├── experimentos.py  validación experimental E1–E4 (--parte1), E5–E8 (--parte2) y E9–E12 (--variantes)
│   └── generar_casos.py crea casos aleatorios reproducibles
├── pruebas/
│   ├── test_aceleracion.py
│   ├── test_auditoria.py
│   ├── test_combinado.py
│   ├── test_dag.py
│   └── casos/           casos propios con respuesta conocida (auditoria_*.json y ponderada_*.json son de la Parte 2;
│                        combinado_*.json, del presupuesto conjunto; dag_*.json, de las etapas en paralelo)
├── casos/               caso base que entregue el monitor
├── resultados/          salidas del programa; comprobacion/ guarda los registros de conteo y fuerza bruta,
│                        experimentos/ los CSV de E1–E12
├── figuras/             gráficas de los experimentos
├── requirements.txt     matplotlib, solo para las gráficas
├── docs/
│   ├── PSEUDOCODIGO.md  pseudocódigo numerado de los algoritmos (referencia del conteo)
│   ├── EFICIENCIA_Y_DISENO.md por qué cada algoritmo es así, sus cotas y cómo mejorarlo
│   ├── REPORTE_CONTEO_Y_EXPERIMENTOS.md qué cambió con el conteo por línea y los experimentos
│   ├── REPORTE_AUDITORIA.md qué se hizo en la Parte 2, en palabras simples
│   ├── REPORTE_PONDERADA.md qué se hizo en la variante ponderada, en palabras simples
│   ├── REPORTE_COMBINADA.md qué se hizo en el presupuesto conjunto, en palabras simples
│   ├── REPORTE_DAG.md   qué se hizo en las etapas en paralelo, en palabras simples
│   ├── manual_tecnico.tex manual técnico en LaTeX (mismo estilo que el informe)
│   ├── MANUAL_TECNICO.md  manual técnico en Markdown
│   └── MANUAL_TECNICO.pdf manual técnico en PDF
└── informe/
    └── informe.tex      informe de la entrega, en LaTeX
```

Solo `src/lectura.py` conoce el formato de entrada. Si los casos llegan en otro formato, ese es el único archivo que cambia.

## Parte 2: cobertura mínima de auditoría

Hay $n$ interacciones candidatas y $r$ categorías de riesgo. Cada interacción, si se audita, cubre un subconjunto de categorías. Se busca el menor número de interacciones que cubra todas. Es *Set Cover* (NP-difícil), así que:

1. Se verifica la **factibilidad** en $O(n \cdot r)$: si alguna categoría no la cubre nadie, se reporta y se detiene.
2. Se corre el **voraz**: mientras falten categorías, se audita la interacción que cubre más categorías que todavía faltan (en un empate gana la de menor índice). Cuesta $O(n \cdot r \cdot \min(n, r))$ y usa a lo sumo $H(d) = 1 + \tfrac12 + \dots + \tfrac1d$ veces el óptimo, con $d$ el máximo de categorías de una interacción (Johnson, 1974; Chvátal, 1979).
3. Si $n \le 20$, se calcula el **óptimo real** por fuerza bruta y se compara la razón voraz/óptimo con $H(d)$.

El pseudocódigo numerado está en [`docs/PSEUDOCODIGO.md`](docs/PSEUDOCODIGO.md). El conteo línea por línea da $T(n,r) = 3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S$, con $N = kn - k(k-1)/2$.

**Formato de un caso de auditoría** (un caso sin `"tipo"` sigue siendo de aceleración):

```json
{
  "id": "auditoria_voraz_falla",
  "tipo": "auditoria",
  "categorias": ["S", "P", "F", "A", "T", "L"],
  "interacciones": [
    { "id": "Ana",  "cubre": ["S", "P", "F"] },
    { "id": "Beto", "cubre": ["A", "T", "L"] },
    { "id": "Caro", "cubre": ["S", "P", "A", "T"] }
  ]
}
```

**Correr un caso** (muestra seis bloques: datos, factibilidad, voraz paso a paso, conteo por línea, fuerza bruta con la cota $H(d)$ y veredicto; también los guarda en `resultados/comprobacion/<id>.log` y el resultado en `resultados/<id>.json`):

```bash
python src/main.py pruebas/casos/auditoria_voraz_falla.json
```

```text
auditoria_voraz_falla: auditar ['Caro', 'Ana', 'Beto'] (3 de 3), óptimo 2, razón 1.500 <= H(4) = 2.083, 0.004 ms
```

**Experimentos E5–E7** (tiempo contra $n$ con $r = 50$; tiempo contra $r$ con $n = 500$, con datos aleatorios en E6 y en una familia de peor caso en E6b; y razón voraz/óptimo en 300 casos con $n \le 18$):

```bash
python src/experimentos.py --parte2
```

Las pruebas de la Parte 2 revisan los cuatro casos `auditoria_*`, 500 casos aleatorios donde el conteo coincide con la fórmula, y 300 casos pequeños donde el voraz da una cobertura válida y voraz/óptimo $\le H(d)$. Más detalles en el [manual técnico, sección 12](docs/MANUAL_TECNICO.md#12-parte-2-cobertura-mínima-de-auditoría) y en [`docs/REPORTE_AUDITORIA.md`](docs/REPORTE_AUDITORIA.md).

### Variante: cobertura ponderada

Si cada interacción trae `"costo"` (entero ≥ 0; todas o ninguna), el programa corre también el **voraz ponderado**: el mismo voraz, pero la línea 14 elige la interacción de menor costo por categoría nueva, `a[j]·maxNuevas < a[mejor]·nuevas` (sin decimales). El conteo es la misma fórmula, el costo sigue siendo $O(n \cdot r \cdot \min(n, r))$ y gasta a lo sumo $H(d)$ veces el costo mínimo (Chvátal, 1979). Con $n \le 20$ se compara con el costo mínimo real por fuerza bruta.

```json
{ "id": "X", "cubre": ["S", "P", "F", "A"], "costo": 44 }
```

```bash
python src/main.py pruebas/casos/ponderada_voraz_falla.json
python src/experimentos.py --e8
```

```text
ponderada_voraz_falla (ponderado): auditar ['Y', 'W'], costo 45, óptimo 44, razón 1.023 <= H(4) = 2.083, 0.005 ms
```

El detalle agrega los bloques [6] voraz ponderado, [7] conteo y [8] fuerza bruta ponderada, y el veredicto pasa a [9]. E8 mide el tiempo con $n$ creciente ($r = 50$) y la razón costo(voraz)/costo(óptimo) contra $H(d)$ en 300 casos con $n \le 18$. Más detalles en el [manual técnico, sección 13](docs/MANUAL_TECNICO.md#13-variante-1-cobertura-ponderada) y en [`docs/REPORTE_PONDERADA.md`](docs/REPORTE_PONDERADA.md).

## Variante: presupuesto conjunto

Hay un único presupuesto $B$ para auditar interacciones y acelerar etapas (enunciado §4.4, viñeta 2). La auditoría debe cubrir todas las categorías y lo que sobra se usa para acelerar. Notación: $n$ etapas, $m$ interacciones con costo, $r$ categorías.

- **Exacta** (`combinada_exacta` en `src/combinado.py`): $a^*$ = costo mínimo de una cobertura (fuerza bruta ponderada); si $a^* > B$ el caso es `infactible`. Si no, llena la tabla DP **una vez** con presupuesto $B$ y reconstruye desde la columna $B - a^*$. Es óptima porque $DP[n][b]$ no decrece en $b$ y toda solución gasta al menos $a^*$ en auditar. Costo $O(2^m + m \cdot r + n \cdot B)$, solo con $m \le 20$.
- **Voraz** (`combinada_voraz`): $a_v$ = costo del voraz ponderado ($a_v \le H(d) \cdot a^*$); si $a_v > B$, `infactible con el voraz`. Reconstruye desde $B - a_v$ en la misma tabla. Costo $O(m \cdot r \cdot \min(m, r) + n \cdot B)$.
- **Pérdida**: real $= DP[n][B-a^*] - DP[n][B-a_v]$; máxima teórica $= DP[n][B-a^*] - DP[n][B - \min(B, \lfloor H(d)\,a^* \rfloor)]$. Las dos se leen de la última fila de la tabla.

**Formato de un caso combinado:**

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

**Correr un caso** (siete bloques: datos, auditoría exacta, auditoría voraz, presupuesto que sobra, etapas aceleradas y duración final, pérdida real contra máxima teórica, y veredicto con fuerza bruta conjunta; se guardan en `resultados/comprobacion/<id>.log`):

```bash
python src/main.py pruebas/casos/combinado_con_perdida.json
```

```text
combinado_con_perdida: exacta a* = 44, acelerar [1], duración 25 -> 19; voraz a_v = 45, acelerar [2], duración 25 -> 21; pérdida 2 (máx. teórica 6), 0.042 ms
```

**Experimentos E9–E10** (pérdida real y máxima teórica con $n$ creciente en 200 casos por $n$; tiempo de `combinada_voraz` contra $n$):

```bash
python src/experimentos.py --variantes
```

Las pruebas revisan los tres casos `combinado_*` (sin pérdida, con pérdida 2 e infactible), que la última fila $DP[n][\cdot]$ no decrece, y 200 casos aleatorios pequeños donde la exacta coincide con una fuerza bruta conjunta que prueba todas las coberturas y todos los subconjuntos de etapas que caben con ellas. Más detalles en el [manual técnico, sección 14](docs/MANUAL_TECNICO.md#14-variante-2-presupuesto-conjunto) y en [`docs/REPORTE_COMBINADA.md`](docs/REPORTE_COMBINADA.md).

## Variante: etapas en paralelo

El flujo es un grafo acíclico dirigido con $n$ etapas y $m$ aristas de precedencia (enunciado §4.4, viñeta 3): una etapa empieza cuando terminan todas sus predecesoras y la duración del flujo es la de la **ruta más larga** (la ruta crítica).

- **Duración** (`orden_topologico` y `ruta_mas_larga` en `src/dag.py`): orden topológico de Kahn y programación dinámica sobre ese orden. El conteo línea por línea da $8n + 5m + 7$ para el orden y $5n + 2m + 3 + w + y$ para la ruta, en total entre $13n + 7m + 10$ y $14n + 8m + 10$: $\Theta(n + m)$.
- **Exacto** (`dag_exacto`): revisa los $2^n$ subconjuntos de etapas que caben en $B$ y se queda con el de menor duración. $O(2^n (n+m))$, solo con $n \le 18$.
- **Heurística** (`dag_heuristica`): en cada paso recalcula la ruta crítica (la lexicográficamente menor si hay varias) y acelera, entre sus etapas que caben en el presupuesto restante, la de mayor $d/c$; si empatan, la de mayor $d$, y luego la de menor índice. $O(n (n+m))$. No es óptima: el problema es fuertemente NP-difícil (De et al., 1997).

**Formato de un caso dag** (el programa rechaza un grafo con ciclos y dice qué etapas quedaron en el ciclo):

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

**Correr un caso** (ocho bloques: datos, orden topológico, ruta crítica inicial, conteo por línea, heurística paso a paso, exacto, comparación y veredicto; se guardan en `resultados/comprobacion/<id>.log`):

```bash
python src/main.py pruebas/casos/dag_ramas.json
```

```text
dag_ramas: heurística acelera ['B', 'A'], duración 11 -> 8; exacto acelera ['B', 'D'], duración 7; 0.012 ms la heurística
```

**Experimentos E11–E12** (duración con $n + m$ creciente; exacto contra heurística con $n$ de 8 a 18):

```bash
python src/experimentos.py --dag
```

Las pruebas revisan los tres casos `dag_*` (la cadena donde la heurística falla, el grafo con ramas donde falla y una cadena que da lo mismo que la Parte 1), la ruta más larga contra una búsqueda exhaustiva de caminos en 300 grafos aleatorios, el conteo contra las fórmulas en 500, el exacto contra todos los subconjuntos en 300, que la heurística nunca pasa del presupuesto y la lectura (ciclos, lazos, aristas repetidas). Más detalles en el [manual técnico, sección 15](docs/MANUAL_TECNICO.md#15-variante-3-etapas-en-paralelo) y en [`docs/REPORTE_DAG.md`](docs/REPORTE_DAG.md).

## Visualización

La carpeta `web/` tiene una página para ver los resultados con tablas, cajitas con flechas y tarjetas. No usa internet ni hay que instalar nada:

```bash
python src/servidor.py
```

y abrir <http://127.0.0.1:8000> en el navegador (`python src/servidor.py 8765` usa otro puerto). Hay una pestaña por variante: Acelerar, Auditar, Ponderada, Presupuesto conjunto y En paralelo.

- **Ver un ejemplo:** elegirlo en el desplegable «Ejemplos y casos subidos» de la franja de resultado (muestra los casos de `pruebas/casos/` de esa pestaña).
- **Subir un caso:** con los botones de la cabecera «Subir archivo» o «Pegar JSON», o arrastrando el archivo sobre la página. Se acepta el formato propio, el del monitor (con o sin variante: un archivo completo del monitor da un caso por problema) y lotes de casos. El servidor valida cada caso con `src/lectura.py`; si tiene un error (por ejemplo $d > t$), se muestra una alerta roja con «Cómo arreglarlo». Los casos válidos se guardan en `casos_web/` y aparecen primero en el desplegable, con su fecha. Cada caso se abre en la pestaña que le corresponde.
- **Paso a paso o Ver todo:** el paso a paso muestra cada parte del algoritmo con una frase que explica qué pasó, todo en una sola pantalla y sin scroll de página; «Ver todo» muestra el informe completo.
- **Paneles:** «Pseudocódigo» (el del informe y de `docs/PSEUDOCODIGO.md`, con las veces que corrió cada línea y las líneas del paso actual resaltadas), «Claves» (lo esencial para la sustentación) y «Datos completos» (el JSON y las tablas enteras). Se cierran con Esc o con la ✕.
- **Casos de demostración:** en la caja «Pegar JSON», los archivos de `casos_demo/` (lotes, monitor completo y archivos que deben fallar).
- **Ingresar a mano:** botón de la cabecera. Abre un formulario con tablas editables para la pestaña elegida (agregar y quitar filas): B y etapas $(t, c, d)$ en Acelerar; categorías e interacciones con una casilla por categoría en Auditar (más el costo en Ponderada); B, etapas e interacciones con costo en Presupuesto conjunto; B, etapas y flechas origen → destino en En paralelo, con el botón «Cargar control de la guía» (aristas y $B$ del control; los $t, c, d$ se escriben a mano porque la guía no los da). Valida mientras se escribe, con el mensaje al lado del dato (vacío, negativo, $d > t$, categoría sin cubrir, flecha a una etapa que no existe) y no deja enviar mientras haya errores. «Enviar y abrir» guarda el caso en `casos_web/` y lo abre; «Ver JSON» muestra y copia el JSON en formato propio.
- **Log:** panel con el `.log` del caso abierto, igual que en `resultados/logs/`, con las secciones [1]–[6] plegables y los botones «Copiar», «Descargar .log» y «Descargar .json». La franja de resultado muestra el tiempo medido, la memoria pico y «contado = fórmula ✓» de ese log.
- **Historial:** panel con `resultados/historial.csv` como tabla (fecha, caso, tipo, resultado, tiempo, ✓), un filtro por tipo y casillas para elegir casos; «Descargar entrega (.zip)» arma lo mismo que `--entrega` con los casos elegidos.
- **Comparar:** panel que corre en el caso abierto el algoritmo del proyecto contra la fuerza bruta (y la voraz, en Presupuesto conjunto) que ya están en el proyecto, medidos igual que el log (mediana de 7 corridas y pico de `tracemalloc`): tabla con resultado, operaciones o combinaciones, tiempo, memoria y cotas de TIEMPO y MEMORIA, dos barras y una conclusión. Si el caso es más grande que el límite de la fuerza bruta, la fila dice «no se corre: 2^n = … combinaciones». Lo calcula `src/comparar.py` (`GET /api/comparar?origen=…&archivo=…`). Por qué cada algoritmo es así y cómo mejorarlo: [`docs/EFICIENCIA_Y_DISENO.md`](docs/EFICIENCIA_Y_DISENO.md).

Más detalles, con un ejemplo de cada formato, en [`docs/GUIA_WEB.md`](docs/GUIA_WEB.md).

La página no tiene algoritmos propios: todo lo que muestra (tabla DP, reconstrucción, vueltas del voraz, rutas críticas, conteos, fuerza bruta) lo calcula `src/servidor.py` con las mismas funciones de `src/main.py`, y la página solo lo dibuja.

## Limitaciones

- Con un $B$ muy grande la tabla no cabe en memoria o tarda demasiado.
- Solo acepta valores enteros.
- Cuando hay varias soluciones óptimas, devuelve una sola.
- En la auditoría, la fuerza bruta solo compara casos de hasta 20 interacciones.
- En el presupuesto conjunto, la solución exacta necesita la fuerza bruta ponderada (hasta 20 interacciones); con más, solo corre la versión voraz. La fuerza bruta conjunta del veredicto solo corre con $m + n \le 22$.
- En las etapas en paralelo, el exacto solo corre con hasta 18 etapas; con más, solo la heurística.

Más detalles en el [manual técnico](docs/MANUAL_TECNICO.md), que también está en LaTeX (`docs/manual_tecnico.tex`) y en PDF (`docs/MANUAL_TECNICO.pdf`).
