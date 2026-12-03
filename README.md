# Aceleración de una cadena de etapas bajo presupuesto

Proyecto semestral de **Análisis y Diseño de Algoritmos (2026-B)**, Universidad de Caldas, Grupo 3.

**Integrantes:** Rafael Medina e Isabela Guerrero.

Dada una cadena de etapas en serie, el programa elige cuáles acelerar, sin pasarse de un presupuesto, para que la cadena termine lo antes posible. Lo resuelve de forma exacta con programación dinámica y entrega, por cada caso, el resultado, el tiempo y una traza de las decisiones.

## Contenido

- [El problema](#el-problema)
- [El algoritmo](#el-algoritmo)
- [Instalación](#instalación)
- [Uso](#uso)
- [Formato de entrada](#formato-de-entrada)
- [Formato de salida](#formato-de-salida)
- [Pruebas](#pruebas)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Limitaciones](#limitaciones)

## El problema

Una cadena tiene $n$ etapas en serie. Cada etapa $i$ dura $t_i$ y se puede acelerar pagando $c_i$, lo que le quita $d_i$ unidades de tiempo, con $0 \le d_i \le t_i$. Hay un presupuesto total $B$, entero.

Se busca el conjunto de etapas aceleradas $A$ que minimiza la duración total:

$$\min_{A} \; \sum_{i=1}^{n} t_i - \sum_{i \in A} d_i \qquad \text{sujeto a} \qquad \sum_{i \in A} c_i \le B$$

Como $\sum t_i$ es fijo, equivale a maximizar $\sum_{i \in A} d_i$. Es una mochila 0/1 donde el costo es el peso y la reducción es el valor.

**Alcance:** este repositorio cubre solo este problema. La cobertura mínima de auditoría del Subproyecto 3 queda por fuera, por indicación de la profesora.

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

Las 23 pruebas cubren:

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
│   ├── main.py          corre los casos, mide el tiempo y guarda las salidas
│   ├── tabla.py         dibuja en la terminal la tabla DP y la reconstrucción
│   ├── conteo.py        bloque «Conteo por línea» del detalle de cada caso
│   ├── comprobar.py     comprueba por fuerza bruta y compara con la DP
│   ├── experimentos.py  validación experimental E1–E4 (CSV y gráficas)
│   └── generar_casos.py crea casos aleatorios reproducibles
├── pruebas/
│   ├── test_aceleracion.py
│   └── casos/           casos propios con respuesta conocida
├── casos/               caso base que entregue el monitor
├── resultados/          salidas del programa; comprobacion/ guarda los registros de conteo y fuerza bruta,
│                        experimentos/ los CSV de E1–E4
├── figuras/             gráficas de los experimentos
├── requirements.txt     matplotlib, solo para las gráficas
├── docs/
│   ├── REPORTE_CONTEO_Y_EXPERIMENTOS.md qué cambió con el conteo por línea y los experimentos
│   ├── manual_tecnico.tex manual técnico en LaTeX (mismo estilo que el informe)
│   ├── MANUAL_TECNICO.md  manual técnico en Markdown
│   └── MANUAL_TECNICO.pdf manual técnico en PDF
└── informe/
    └── informe.tex      informe de la entrega, en LaTeX
```

Solo `src/lectura.py` conoce el formato de entrada. Si los casos llegan en otro formato, ese es el único archivo que cambia.

## Limitaciones

- Con un $B$ muy grande la tabla no cabe en memoria o tarda demasiado.
- Solo acepta valores enteros.
- Cuando hay varias soluciones óptimas, devuelve una sola.

Más detalles en el [manual técnico](docs/MANUAL_TECNICO.md), que también está en LaTeX (`docs/manual_tecnico.tex`) y en PDF (`docs/MANUAL_TECNICO.pdf`).
