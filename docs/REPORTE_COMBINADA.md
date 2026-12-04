# Reporte: variante 2, presupuesto conjunto

Este reporte explica en palabras simples qué se agregó para la segunda variante (enunciado §4.4, viñeta 2) y por qué. Todos los números salen de ejecuciones reales del 3 de diciembre de 2026 (Python 3.12, Windows 11). Los tiempos cambian un poco en cada equipo; los costos, las reducciones y las pérdidas no, porque las semillas son fijas.

## El problema en una frase

Antes había un presupuesto para acelerar etapas y la auditoría iba aparte. Ahora hay **un solo presupuesto `B` para las dos cosas**. La auditoría es obligatoria (tiene que cubrir todas las categorías de riesgo) y **lo que sobra se usa para acelerar**. Así, cada unidad que se gasta de más en auditar es una unidad menos para acelerar.

Notación: `n` etapas, `m` interacciones (cada una con su costo), `r` categorías, `d` = la mayor cantidad de categorías que cubre una sola interacción.

## La idea, paso a paso

1. **Auditar lo más barato posible.** Se calcula `a*`, el costo mínimo de una auditoría que cubre todo. Es la cobertura ponderada de la variante 1, resuelta por fuerza bruta (por eso solo sirve con hasta 20 interacciones). Si `a* > B`, no hay forma de cubrir todo: el caso es **infactible**.
2. **Acelerar con lo que sobra.** Quedan `B − a*` para acelerar. Se usa la misma tabla de programación dinámica de la Parte 1.
3. **La versión rápida.** En lugar de la fuerza bruta se usa el voraz ponderado, que audita con un costo `a_v`. Chvátal (1979) prueba que `a_v ≤ H(d)·a*`. Si `a_v > B`, el resultado es **«infactible con el voraz»** (puede pasar aunque `a*` sí quepa). Si cabe, se acelera con `B − a_v`.

### Por qué basta llenar la tabla una sola vez

La casilla `DP[i][b]` guarda la mejor reducción usando las primeras `i` etapas y gastando **como máximo** `b`. Para llenarla solo se miran casillas de la fila anterior con presupuesto `b` o menor. Entonces, si la tabla se llena con presupuesto `B`, ya trae la respuesta para **todos** los presupuestos de 0 a `B`. Para acelerar con `B − a*` basta con empezar la reconstrucción en la columna `B − a*`; para el voraz, en la columna `B − a_v` de la misma tabla.

### Por qué la solución exacta es la mejor posible

- **`DP[n][b]` no decrece en `b`:** con más presupuesto se puede hacer todo lo que se hacía con menos, y quizá algo mejor.
- **Cualquier solución gasta al menos `a*` en auditar**, porque `a*` es lo mínimo que cuesta cubrir todo. Así que le quedan a lo sumo `B − a*` para acelerar, y su reducción no puede pasar de `DP[n][B − a*]`.
- La solución exacta logra justo `DP[n][B − a*]`. Nadie puede hacerlo mejor.

### Cuánto se pierde por usar el voraz

- **Pérdida real:** `DP[n][B − a*] − DP[n][B − a_v]`. Es la diferencia entre lo que se reduce con la auditoría óptima y con la del voraz.
- **Pérdida máxima teórica:** como `a_v ≤ H(d)·a*` y `a_v` es entero, el voraz nunca gasta más que `tope = mín(B, ⌊H(d)·a*⌋)`. Como la fila no decrece, la pérdida nunca pasa de `DP[n][B − a*] − DP[n][B − tope]`.

Las dos se leen directamente de la **última fila** de la tabla, que ya tiene la mejor reducción para cada presupuesto. No hay que resolver nada más.

## Qué se hizo, archivo por archivo

| Archivo | Qué es | Por qué |
| --- | --- | --- |
| `docs/PSEUDOCODIGO.md` | Sección nueva 8: `Combinada-Exacta`, qué cambia en `Combinada-Voraz`, `Pérdida`, por qué basta una tabla, por qué es exacta y los costos | El archivo llegaba hasta la sección 7; la variante necesitaba su referencia. |
| `src/lectura.py` | Nuevo tipo `"combinado"` y función `validar_combinado` / `leer_combinado`. Las etapas se validan como en la Parte 1 y las interacciones como en la auditoría; todas deben traer `"costo"` | Solo este archivo conoce el formato. `listar_casos` sin `incluir_auditoria` no devuelve los combinados, así `comprobar.py` y las pruebas de la Parte 1 siguen viendo solo casos de aceleración. |
| `src/combinado.py` (nuevo) | `combinada_exacta`, `combinada_voraz`, `comparar` (las dos sobre la misma tabla, más la pérdida), `tope_teorico`, `no_decrece`, `fuerza_bruta_conjunta` y `es_valida` | Usa sin cambiarlas `llenar_tabla` y `reconstruir` de `aceleracion.py` y `fuerza_bruta_ponderada` y `voraz_ponderado` de `auditoria.py`. |
| `src/detalle_combinado.py` (nuevo) | Los bloques [1]–[7] del detalle | Mismo estilo que `detalle_auditoria.py`. |
| `src/main.py` | Si el caso es combinado: una línea en el resumen, `resultados/<id>.json`, los siete bloques y el registro en `resultados/comprobacion/<id>.log` | Un solo comando para todo. |
| `pruebas/casos/combinado_*.json` (3 nuevos) | Sin pérdida, con pérdida e infactible | Ver la tabla de abajo. |
| `pruebas/test_combinado.py` (nuevo) | 14 pruebas | Ver «Resultado de las pruebas». |
| `pruebas/test_auditoria.py` | 1 prueba ajustada | Ver abajo. |
| `src/experimentos.py` | E9 y E10 con `--variantes` | Validación experimental. |
| `informe/informe.tex` | Subsección «Variante: presupuesto conjunto» y una frase en el alcance | Formulación, demostración, pseudocódigo, costos, ejemplo con pérdida, E9 y E10. |
| `docs/MANUAL_TECNICO.md`, `README.md` | Sección 14 del manual y sección nueva del README | Para poder correr la variante. |

**Lo que no cambió:** ninguna función que ya existía cambió su comportamiento; las 47 pruebas anteriores siguen pasando y los registros de `resultados/comprobacion/` que ya estaban en el repositorio salen idénticos (git no les ve cambios después de volver a correr todo con `--detalle`).

**La prueba que se ajustó:** `test_listar_separa_los_tipos` comprueba que `listar_casos` sin `incluir_auditoria` deje fuera exactamente los casos que no son de aceleración. Antes los contaba con `"tipo": "auditoria"`; ahora cuenta `"auditoria"` o `"combinado"`. Revisa lo mismo con el tipo nuevo.

## El formato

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

## Qué se ve al correr un caso

```bash
python src/main.py pruebas/casos/combinado_con_perdida.json
```

1. **Datos:** `B`, las etapas y las interacciones con su costo.
2. **Auditoría exacta:** la cobertura más barata y `a*` (con cuántos subconjuntos revisó).
3. **Auditoría voraz:** el voraz ponderado paso a paso, `a_v` y `a_v / a*` contra `H(d)`.
4. **Presupuesto que sobra:** `B − a*` y `B − a_v`.
5. **Aceleración:** el tamaño de la única tabla, la reconstrucción de cada versión desde su columna, las etapas aceleradas y la duración final.
6. **Pérdida:** la última fila de la tabla, el tope, la pérdida máxima teórica y la real.
7. **Veredicto:** que las dos soluciones cubren todo y caben en `B`, que `0 ≤ pérdida ≤ máxima teórica` y que la exacta coincide con la **fuerza bruta conjunta**.

La fuerza bruta conjunta no usa la tabla ni la cobertura mínima: prueba **todas** las auditorías que cubren todo (no solo la más barata) y, para cada una, todos los subconjuntos de etapas que caben con ella en `B`. Si la exacta coincide con ella, la idea de «auditar lo más barato y acelerar con lo que sobra» está bien.

## Los tres casos

Los tres usan las etapas `(t, c, d)` = (10, 6, 6), (8, 5, 4) y (7, 1, 1). Sin acelerar, la cadena dura 25.

| Caso | Auditoría | `B` | `a*` | `a_v` | Exacta | Voraz | Pérdida | Máx. teórica |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `combinado_sin_perdida` | la de `ponderada_ejemplo` | 15 | 5 | 5 | acelera 1 y 3: 25 → 18 | igual: 25 → 18 | 0 | 1 |
| `combinado_con_perdida` | la de `ponderada_voraz_falla` | 50 | 44 | 45 | acelera 1: 25 → 19 | acelera 2: 25 → 21 | 2 | 6 |
| `combinado_infactible` | la de `ponderada_voraz_falla` | 40 | 44 | 45 | infactible | infactible con el voraz | — | — |

**El caso con pérdida, en detalle.** La última fila de la tabla (reducción máxima para cada presupuesto `b = 0, 1, 2, …`) empieza así: 0, 1, 1, 1, 1, **4**, **6**, 7, 7, 7, 7, 10, y desde `b = 12` vale 11.

- La exacta audita solo `X` (44) y le sobran 6: `DP[3][6] = 6`. Acelera la etapa 1 y la cadena baja de 25 a 19.
- El voraz audita `Y` y `W` (30 + 15 = 45) y le sobran 5: `DP[3][5] = 4`. Acelera la etapa 2 y la cadena queda en 21.
- **Una sola unidad de más en la auditoría cuesta 2 de reducción**, porque la fila salta de 4 a 6 justo entre `b = 5` y `b = 6`.
- Tope teórico: `d = 4`, `H(4) = 25/12 ≈ 2,083`, `⌊2,083 · 44⌋ = 91`, que pasa de `B = 50`, así que el tope es 50 y la pérdida máxima teórica es `DP[3][6] − DP[3][0] = 6 − 0 = 6`.
- La fuerza bruta conjunta revisó 40 pares (auditoría, etapas) y también encontró reducción 6 con `X` y la etapa 1.

## Resultado de las pruebas

`python -m unittest discover -s pruebas`: **61 pruebas, todas pasan** (47 que ya existían y 14 nuevas).

Las 14 nuevas revisan:

- Los tres casos contra su campo `esperado`.
- `combinado_con_perdida` con `B = 44`: la exacta cabe pero no le sobra nada para acelerar (reducción 0) y el voraz ya no cabe.
- Una categoría que ninguna interacción cubre da «infactible» en las dos versiones.
- Pasar una tabla ya llenada da exactamente lo mismo que dejar que cada función la llene.
- El tope: `mín(15, ⌊11/6 · 5⌋) = 9`, `mín(50, ⌊25/12 · 44⌋) = 50`.
- **200 casos aleatorios pequeños** (semilla 2026; hasta 6 etapas, 6 interacciones y 5 categorías; a veces infactibles): la exacta coincide con la fuerza bruta conjunta, las dos soluciones cubren todo y caben en `B`, la última fila no decrece y `0 ≤ pérdida ≤ máxima teórica`.
- 200 tablas aleatorias donde ninguna fila decrece.
- La lectura del tipo nuevo (falta de `costo`, etapa con `d > t`, que no se mezcla con los casos de aceleración).

## E9: cuánto se pierde de verdad

`python src/experimentos.py --variantes`. Para cada `n` (número de etapas) se generaron 200 casos: entre 6 y 14 interacciones con costos de 1 a 30, entre 4 y 10 categorías, y `B = a_v + (suma de los c)/2`, para que el voraz siempre quepa y no todo se pueda acelerar.

| `n` | Voraz más caro que el óptimo | Casos con pérdida | Pérdida promedio | Pérdida máxima | Teórica promedio | Teórica máxima | Pérdida / reducción |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5 | 97 | 40 | 2,83 | 47 | 63,81 | 200 | 2,35 % |
| 10 | 80 | 39 | 1,75 | 35 | 57,19 | 263 | 0,82 % |
| 20 | 95 | 62 | 2,43 | 29 | 48,21 | 348 | 0,53 % |
| 40 | 93 | 80 | 2,72 | 27 | 40,49 | 204 | 0,31 % |
| 80 | 92 | 86 | 2,65 | 23 | 36,71 | 157 | 0,15 % |
| 160 | 101 | 97 | 2,67 | 26 | 34,91 | 136 | 0,07 % |

Qué dicen los números:

- En los **1200 casos** la pérdida real quedó entre 0 y la máxima teórica, y la última fila nunca decreció.
- El voraz auditó más caro que el óptimo en **558** casos (en promedio 5,3 de más; como mucho 27), pero solo en **404** eso se tradujo en perder reducción. Si la fila es plana entre `B − a_v` y `B − a*`, pagar un poco más no cambia qué etapas se aceleran.
- Con más etapas, la fila tiene escalones casi en cada columna, y por eso **cada vez más casos pierden algo** (de 40 a 97 de 200). Pero lo que se pierde se queda en 2 a 3 unidades en promedio, mientras la reducción total crece (98 en promedio con `n = 5`, 3545 con `n = 160`). Por eso la pérdida relativa baja de 2,35 % a 0,07 %.
- **La cota teórica es holgada:** en los casos con pérdida, la real fue en promedio el 21 % de la máxima teórica, y solo en 6 de los 404 llegó a ella. En 76 casos `⌊H(d)·a*⌋` pasó de `B` y el tope fue `B` completo.

Archivos: `resultados/experimentos/E9_perdida_casos.csv` (un renglón por caso), `E9_perdida_vs_n.csv` (la tabla de arriba) y `figuras/E9_perdida.png`.

## E9b: cuando el voraz ni siquiera cabe

En E9 el presupuesto siempre alcanzaba para el voraz. E9b (`python src/experimentos.py --e9b`, también dentro de `--variantes`) mira el otro lado: para los mismos `n` se generan 200 casos más; cuando el voraz audita más caro que el óptimo (`a_v > a*`) se elige `B` al azar entre `a*` y `a_v − 1`, y cuando cuestan lo mismo el caso se salta, porque no hay ningún `B` que los separe.

Por cómo se elige `B`, la exacta debería caber y el voraz no. La corrida lo confirma en **los 538 casos usados de 1200**. En esos casos el voraz pierde **toda** la reducción, porque ni siquiera alcanza a hacer la auditoría obligatoria:

| `n` | Usados (de 200) | Exacta cabe y voraz infactible | Reducción de la exacta, promedio | Reducción de la exacta, máximo |
| --- | --- | --- | --- | --- |
| 5 | 102 | 102 | 7,92 | 78 |
| 10 | 87 | 87 | 14,97 | 91 |
| 20 | 84 | 84 | 20,07 | 159 |
| 40 | 91 | 91 | 35,87 | 177 |
| 80 | 83 | 83 | 70,12 | 284 |
| 160 | 91 | 91 | 79,09 | 461 |

La reducción es mucho menor que en E9 porque aquí a la exacta le sobra muy poco para acelerar: en los 538 casos, `a_v − a*` fue 5,17 en promedio y `B − a*` solo 2,26. En 271 de los 538 casos lo que sobraba no alcanzó para acelerar nada (reducción 0): ahí la exacta y el voraz terminan con la misma duración, pero el voraz ni siquiera da una auditoría que quepa.

Archivos: `resultados/experimentos/E9b_voraz_infactible_casos.csv` (un renglón por caso usado) y `E9b_voraz_infactible.csv` (la tabla de arriba).

## E10: cuánto tarda la versión voraz

`n` etapas y `n` interacciones, `r = 50`, costos de etapa hasta 20 y de auditoría hasta 100. Mediana de 7 repeticiones. El tiempo se divide entre las líneas que cuentan los contadores ya validados de la Parte 1 (`T(n, B)`) y del voraz ponderado.

| `n` | `B` | Interacciones elegidas | Mediana (s) | Líneas de la tabla | Líneas del voraz | ns por línea |
| --- | --- | --- | --- | --- | --- | --- |
| 100 | 769 | 14 | 0,006359 | 285 574 | 23 717 | 20,56 |
| 200 | 1159 | 17 | 0,019122 | 846 830 | 58 515 | 21,12 |
| 400 | 2179 | 15 | 0,076628 | 3 150 925 | 109 933 | 23,50 |
| 800 | 4286 | 14 | 0,315254 | 12 361 264 | 200 806 | 25,10 |
| 1600 | 8422 | 14 | 1,265508 | 48 533 224 | 397 594 | 25,86 |

- Como `B` crece con `n`, la tabla crece como `n²` y **es la que manda**: la pendiente log-log del tiempo es 1,93 (cerca de 2).
- El voraz pone menos del 8 % de las líneas (menos del 1 % con `n = 1600`), porque elige solo 14 a 17 interacciones, muy por debajo de su peor caso `mín(m, r) = 50`.
- El tiempo por línea queda entre 20,6 y 25,9 ns. Sube un poco con `n`, probablemente porque una tabla más grande hace más lento el acceso a memoria.
- Un primer intento dividió el tiempo entre la cota `n·B + n·r·mín(n,r)` y el cociente subía de 19 a 72 ns. No era que el programa fuera más lento de lo esperado: esa cota no lleva el 3 de `3nB` y supone que el voraz hace 50 elecciones cuando hace unas 15. Por eso se cambió a líneas contadas; la cota quedó en el CSV como columna aparte (`cota_asintotica`, `cociente_cota_ns`).

Archivos: `resultados/experimentos/E10_combinada_voraz_vs_n.csv` y `figuras/E10_tiempo.png`, `E10_cociente.png`, `E10_loglog.png`.

## Lo que queda pendiente

- El informe (`informe/informe.tex`) no se compiló en este equipo porque no hay LaTeX instalado; hay que compilarlo para revisar que las tablas y las figuras nuevas queden bien.
- `docs/manual_tecnico.tex` y `docs/MANUAL_TECNICO.pdf` son de la primera entrega y no tienen la Parte 2 ni sus variantes; el manual al día es `docs/MANUAL_TECNICO.md`.
