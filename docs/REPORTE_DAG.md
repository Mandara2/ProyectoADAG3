# Reporte: variante 3, etapas en paralelo

Este reporte explica en palabras simples qué se agregó para la tercera variante (enunciado §4.4, viñeta 3) y por qué. Todos los números salen de ejecuciones reales del 4 de diciembre de 2026 (Python 3.12, Windows 11). Los tiempos cambian un poco en cada equipo; las duraciones, los conteos y las razones no, porque las semillas son fijas.

## El problema en una frase

Antes las etapas iban **una detrás de otra**. Ahora algunas pueden ir **al mismo tiempo**: una etapa empieza cuando terminan todas las que tiene antes. El flujo es un grafo sin ciclos (un DAG) con `n` etapas y `m` flechas de precedencia, y termina cuando termina su **camino más largo**, la *ruta crítica*.

Eso cambia todo a la hora de acelerar:

- Acelerar una etapa que **no** está en la ruta crítica no adelanta el final.
- Acelerar una que **sí** está puede hacer que **otra** ruta pase a ser la crítica.
- Por eso ya no es una mochila: el ahorro de acelerar dos etapas no es la suma de los ahorros de cada una. El problema es **fuertemente NP-difícil** (De, Dunne, Ghosh y Wells, 1997): ni siquiera hay un algoritmo pseudo-polinomial como el de la Parte 1, salvo que P = NP.

## La idea, paso a paso

1. **Ordenar las etapas** (orden topológico, algoritmo de Kahn). Se empieza por las etapas que no esperan a nadie; cada vez que se saca una, sus sucesoras «esperan a una menos», y la que ya no espera a nadie entra a la cola. Si al final faltan etapas, es que había un ciclo.
2. **Calcular la duración** (ruta más larga). Se recorren las etapas en ese orden. Cuando se llega a una etapa, todas las que tiene antes ya se calcularon, así que su momento de inicio es el mayor de sus finales. Es programación dinámica sobre el orden.
3. **Exacto:** probar los `2^n` grupos de etapas que caben en el presupuesto y quedarse con el que deja la menor duración.
4. **Heurística:** mirar la ruta crítica de ahora, acelerar la etapa de esa ruta con mejor `d/c` que todavía quepa, y repetir hasta que ninguna quepa.

### Cuánto cuesta calcular la duración: `Θ(n + m)`

Se contó cada línea de los dos pseudocódigos (secciones 9 y 10 de `docs/PSEUDOCODIGO.md`):

- **Orden topológico:** `8n + 5m + 7` líneas. Cada etapa entra a la cola exactamente una vez y cada flecha se mira dos veces (una para contar cuántas esperan, otra para restar).
- **Ruta más larga:** `5n + 2m + 3 + w + y` líneas, donde `w` cuenta cuántas veces mejoró el inicio de una etapa (entre 0 y `m`) e `y` cuántas veces mejoró la duración (entre 1 y `n`).
- **Total:** entre `13n + 7m + 10` y `14n + 8m + 10`. Es decir, proporcional a `n + m`.

El programa tiene un contador por línea y lo compara con estas fórmulas en el detalle de cada caso.

### Cuánto cuestan el exacto y la heurística

- **Exacto:** `2^n` grupos, y para cada uno se calcula la duración en `Θ(n + m)`: **`O(2^n · (n + m))`**. Solo se corre con hasta 18 etapas.
- **Heurística:** cada paso cuesta `Θ(n + m)` y acelera una etapa distinta, así que hay a lo sumo `n + 1` pasos: **`O(n · (n + m))`**.

## Qué se hizo, archivo por archivo

| Archivo | Qué es | Por qué |
| --- | --- | --- |
| `docs/PSEUDOCODIGO.md` | Secciones nuevas 9 (orden topológico con su tabla de veces por línea), 10 (ruta más larga con su tabla) y 11 (exacto y heurística con sus costos) | El archivo llegaba hasta la sección 8; la variante necesitaba su referencia y el conteo sale de esa numeración. |
| `src/lectura.py` | Nuevo tipo `"dag"` y función `validar_dag` / `leer_dag` | Revisa ids, números, aristas (que existan, sin lazos ni repetidas) y que **no haya ciclos**, con un mensaje que dice qué etapas quedaron en el ciclo. |
| `src/dag.py` (nuevo) | `orden_topologico`, `ruta_mas_larga`, sus versiones con contador, `contar_por_linea`, `dag_exacto`, `dag_heuristica` (con traza por paso), `ruta_exhaustiva` y `es_cadena` | Sigue línea por línea el pseudocódigo. Las versiones con contador están aparte para que medir el tiempo no pague los contadores. |
| `src/detalle_dag.py` (nuevo) | Los bloques [1]–[8] del detalle | Mismo estilo que los otros detalles. |
| `src/main.py` | Si el caso es `dag`: una línea en el resumen, `resultados/<id>.json`, los ocho bloques y el registro en `resultados/comprobacion/<id>.log` | Un solo comando para todo. |
| `pruebas/casos/dag_*.json` (3 nuevos) | Cadena donde la heurística falla, grafo con ramas donde falla y una cadena igual a la Parte 1 | Ver la tabla de abajo. |
| `pruebas/test_dag.py` (nuevo) | 19 pruebas | Ver «Resultado de las pruebas». |
| `pruebas/test_auditoria.py` | 1 prueba ajustada | Ver abajo. |
| `src/experimentos.py` | E11 y E12 con `--dag`; también dentro de `--variantes` | Validación experimental. |
| `informe/informe.tex` | Subsección «Variante: etapas en paralelo», una frase en el alcance y la referencia de De et al. (1997) | Formalización, conteo, cita, pseudocódigos, costos, las dos instancias donde falla, E11 y E12. |
| `docs/MANUAL_TECNICO.md`, `README.md` | Sección 15 del manual y sección nueva del README | Para poder correr la variante. |

**Lo que no cambió:** ninguna función que ya existía cambió su comportamiento. Las 61 pruebas anteriores siguen pasando, y los registros de `resultados/comprobacion/` que ya estaban en el repositorio salen idénticos (git no les ve cambios después de volver a correr todo con `--detalle`).

**La prueba que se ajustó:** `test_listar_separa_los_tipos` comprueba que `listar_casos` deje fuera exactamente los casos que no son de aceleración. Ahora también cuenta los de tipo `"dag"`. Revisa lo mismo con el tipo nuevo.

**Un detalle de la traza:** las comparaciones de la ruta más larga son estrictas, así que una etapa que quedó en duración 0 al principio de la ruta no se «engancha» a ella. Por eso, en `dag_cadena_heuristica_falla`, después de acelerar la etapa 1 (que queda en 0) la ruta crítica se muestra como `2 -> 3` en vez de `1 -> 2 -> 3`. La duración es la misma (220).

## Los tres casos

| Caso | Duración inicial | Heurística | Exacto |
| --- | --- | --- | --- |
| `dag_cadena_heuristica_falla` | 280 | acelera 1 y 2 → **120** | acelera 2 y 3 → **60** |
| `dag_ramas` | 11 | acelera B y luego A → **8** | acelera B y D → **7** |
| `dag_cadena_igual_parte1` | 22 | acelera 3 y 1 → 15 | acelera 1 y 3 → **15** (igual que la DP de la Parte 1) |

**La cadena donde falla.** Cadena 1 → 2 → 3 con `(t, c, d)` = (60, 10, 60), (100, 20, 100), (120, 30, 120) y `B = 50`. Las razones `d/c` son 6, 5 y 4. La heurística acelera la 1 (quedan 40), luego la 2 (quedan 20), y la 3 cuesta 30: ya no cabe. Termina en 120. El exacto gasta los 50 en la 2 y la 3 y termina en 60. Es la misma trampa de la mochila: elegir por razón deja presupuesto sin usar.

**El grafo con ramas donde falla.** A(3, 1, 2), B(5, 2, 3), C(2, 3, 1), D(4, 2, 2), flechas A → C, B → C, C → D, presupuesto 4.

1. Ruta crítica B-C-D = 11. Candidatas B (3/2), C (1/3), D (2/2): acelera **B**, quedan 2.
2. Ahora la crítica es A-C-D = 9. Candidatas A (2/1) y D (2/2): acelera **A**, queda 1.
3. La crítica vuelve a ser B-C-D = 8. Con 1 no cabe nada: termina en **8**.

El exacto acelera **B y D**: D está en las **dos** rutas, así que las baja a las dos a la vez, y la duración queda en **7**. La heurística no lo ve porque solo mira la ruta crítica de cada momento.

En los tres casos el conteo coincide con las fórmulas: 68, 90 y 68 líneas en total.

## Resultado de las pruebas

`python -m unittest discover -s pruebas`: **80 pruebas, todas pasan** (61 que ya existían y 19 nuevas).

Las 19 nuevas revisan:

- Los tres casos contra su `esperado`, con los pasos de la heurística.
- La ruta más larga contra una **búsqueda exhaustiva de todos los caminos** en 300 grafos aleatorios.
- Que la ruta crítica suma la duración y que sus etapas están unidas por flechas del grafo.
- Que el orden topológico respeta todas las flechas.
- El conteo contra `8n + 5m + 7` y `5n + 2m + 3 + w + y`, y el total entre las dos cotas, en 500 grafos aleatorios.
- Que las versiones con contador dan exactamente lo mismo que las normales.
- El exacto contra **todos** los subconjuntos en 300 grafos pequeños (ninguno que quepa es mejor); en esos grafos la heurística falla en algunos.
- Que la heurística **nunca pasa del presupuesto** (500 grafos).
- 200 cadenas aleatorias donde el exacto da lo mismo que la programación dinámica de la Parte 1.
- La lectura: ciclo con mensaje claro, lazo, etapa que no existe, flecha repetida, `d > t`.

## E11: la duración se calcula en tiempo proporcional a `n + m`

`python src/experimentos.py --dag`. Grafos aleatorios con `m = 2n`. Mediana de 7 repeticiones de orden topológico más ruta más larga.

| `n` | `m` | Mediana (s) | Tiempo / (n + m) | Líneas contadas | ns por línea |
| --- | --- | --- | --- | --- | --- |
| 20 000 | 40 000 | 0,008225 | 137,09 ns | 573 085 | 14,35 |
| 40 000 | 80 000 | 0,017557 | 146,31 ns | 1 145 877 | 15,32 |
| 80 000 | 160 000 | 0,037195 | 154,98 ns | 2 292 119 | 16,23 |
| 160 000 | 320 000 | 0,077515 | 161,49 ns | 4 583 351 | 16,91 |
| 320 000 | 640 000 | 0,177598 | 185,00 ns | 9 167 738 | 19,37 |

- En los cinco tamaños las líneas contadas son **exactamente** las de las fórmulas (por ejemplo, con `n = 20 000`: orden 360 007 = 8n + 5m + 7 y ruta 213 078 = 5n + 2m + 3 + w + y).
- El tiempo crece casi en proporción a `n + m`: la pendiente log-log es 1,10.
- El cociente sube de 137 a 185 ns al multiplicar el tamaño por 16. Las líneas por unidad de `n + m` son casi fijas (unas 9,55), así que lo que sube es lo que tarda cada línea; probablemente es el acceso a arreglos y listas cada vez más grandes.

Archivos: `resultados/experimentos/E11_ruta_mas_larga.csv` y `figuras/E11_tiempo.png`, `E11_cociente.png`, `E11_loglog.png`.

## E12: exacto contra heurística

Para cada `n` con `m = 2n`: el tiempo de un caso (mediana de 7) y la calidad en 50 casos más.

| `n` | Exacto (s) | ns por 2^n(n+m) | Heurística (s) | ns por n(n+m) | Pasos | Heurística óptima | Peor razón |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 8 | 0,000196 | 31,97 | 0,000012 | 65,10 | 5 | 42 de 50 | 1,227 |
| 10 | 0,000954 | 31,04 | 0,000020 | 67,33 | 7 | 42 de 50 | 1,165 |
| 12 | 0,004135 | 28,04 | 0,000020 | 46,53 | 8 | 37 de 50 | 1,069 |
| 14 | 0,019388 | 28,18 | 0,000027 | 45,75 | 9 | 43 de 50 | 1,145 |
| 16 | 0,084772 | 26,95 | 0,000024 | 31,51 | 7 | 39 de 50 | 1,109 |
| 18 | 0,369281 | 26,09 | 0,000031 | 31,79 | 9 | 40 de 50 | 1,077 |

Qué dicen los números:

- **El exacto crece como `2^n · (n + m)`:** su cociente se queda entre 26 y 32 ns. Cada vez que `n` sube en 2, su tiempo se multiplica por entre 4,3 y 4,9 (la fórmula predice entre 4,5 y 5). Con 18 etapas ya tarda 0,37 s; con 30 tardaría miles de veces más.
- **La heurística tarda microsegundos.** Su cociente con `n · (n + m)` baja porque da menos pasos que `n` (entre 5 y 9: se queda sin presupuesto antes), así que `n · (n + m)` es una cota, no el tiempo exacto.
- **Calidad:** la heurística dio la duración óptima en **243 de 300** casos. En los otros 57 terminó en promedio un 4,1 % después que el exacto; el peor caso fue un 22,7 % después (con `n = 8`). Sobre los 300, la razón promedio fue 1,008.
- En 36 casos la heurística gastó **menos** que el exacto: se detuvo porque nada de la ruta crítica cabía en lo que le quedaba, aunque sí cabían etapas de otras rutas.

Archivos: `resultados/experimentos/E12_exacto_vs_heuristica.csv`, `E12_razon_heuristica.csv` (un renglón por caso) y `figuras/E12_exacto_vs_heuristica.png`.

## Lo que queda pendiente

- El informe no se compiló en este equipo porque no hay LaTeX instalado; hay que compilarlo para revisar que las tablas nuevas (sobre todo la del conteo, que tiene dos columnas de pseudocódigo) quepan en el margen.
- `docs/manual_tecnico.tex` y su PDF siguen siendo los de la primera entrega; el manual al día es `docs/MANUAL_TECNICO.md`.
