# Reporte: variante 1, cobertura ponderada

Este reporte explica en palabras simples qué se agregó para la primera variante de la auditoría (enunciado §4.4, viñeta 1) y por qué. Todos los números salen de ejecuciones reales del 3 de diciembre de 2026 (Python 3.12, Windows 11). Los tiempos cambian un poco en cada equipo; los conteos, los costos y las razones no.

## El problema en una frase

Es la misma auditoría de antes, pero ahora **auditar cada interacción tiene un costo** `a_j` (por ejemplo, según su longitud, como dice el enunciado en §4.4) y lo que se quiere es cubrir todas las categorías de riesgo **gastando lo menos posible**, no auditando la menor cantidad.

Se hace lo mismo que en la Parte 2, con un cambio:

1. **Factibilidad:** igual que antes.
2. **Voraz ponderado:** repetir «audita la interacción que cubre categorías nuevas más barato por categoría», es decir, la de menor `costo / nuevas`. Chvátal (1979) prueba que nunca gasta más de `H(d)` veces el costo mínimo.
3. **Fuerza bruta ponderada:** en casos pequeños (hasta 20 interacciones) probar todos los grupos para saber el costo mínimo real.

## Qué se hizo, archivo por archivo

| Archivo | Qué es | Por qué |
| --- | --- | --- |
| `docs/PSEUDOCODIGO.md` | Secciones nuevas 6 (voraz ponderado: la línea 14 que cambia y por qué el conteo es igual) y 7 (fuerza bruta ponderada) | El archivo solo llegaba hasta la sección 5; la variante necesitaba su referencia. |
| `src/lectura.py` | Cada interacción puede traer `"costo"` (entero ≥ 0). Si una lo trae, todas deben traerlo. Nueva función `tiene_costos` | Un caso con costos es ponderado; uno sin costos sigue siendo el de antes. |
| `src/auditoria.py` | `voraz_ponderado`, `contar_ponderado_por_linea`, `fuerza_bruta_ponderada` y `cota_ponderada` | El voraz y su conteo comparten el cuerpo con la versión sin costos; solo la línea 14 depende de la variante, así que de verdad es «el mismo algoritmo con una línea distinta». |
| `src/detalle_auditoria.py` | Bloques [6] voraz ponderado (con `costo/nuevas` de cada candidata), [7] conteo y [8] fuerza bruta ponderada; los datos muestran el costo | Mismo estilo de los bloques de la Parte 2. |
| `src/main.py` | Si el caso trae costos, corre también la variante: una línea más en el resumen, `"ponderado"` en `resultados/<caso>.json` y los bloques [6]–[8]; el veredicto pasa a [9] | Un solo comando para todo. Los casos sin costos siguen mostrando [1]–[6] igual que antes. |
| `pruebas/casos/ponderada_*.json` (2 nuevos) | `ponderada_ejemplo` y `ponderada_voraz_falla` | Un caso donde los costos cambian la respuesta y uno donde el voraz ponderado no es óptimo. |
| `pruebas/test_auditoria.py` | 8 pruebas nuevas y 1 ajustada | Ver «Resultado de las pruebas». |
| `src/experimentos.py` | E8 dentro de `--parte2`; `--e8` lo corre solo | Validación experimental de la variante. |
| `informe/informe.tex` | Subsección «Variante: cobertura ponderada» | Formalización, línea que cambia, costo, cita de Chvátal, los dos ejemplos y E8. |
| `docs/MANUAL_TECNICO.md`, `README.md` | Formato con `costo`, bloques nuevos, E8 | Para poder correr la variante. |

**Lo que no cambió:** los resultados de `voraz` y `contar_voraz_por_linea` sin costos son los mismos (las 39 pruebas anteriores pasan), y los registros de todos los casos anteriores en `resultados/comprobacion/` salen idénticos byte por byte. El tiempo del voraz sin costos sigue en el rango medido en E5 (0,000241 s con n = 200 contra 0,000240 s documentado; 0,00363 s con n = 3200 contra 0,00339 s, un 7 % que está dentro del ruido de E5).

**La prueba que se ajustó:** `test_listar_separa_los_tipos` comprobaba que en `pruebas/casos` hubiera exactamente 4 casos de auditoría. Con los 2 casos `ponderada_*` hay 6, así que ahora cuenta los casos con `"tipo": "auditoria"` de la carpeta en vez de un 4 fijo. Sigue revisando lo mismo: que `listar_casos` separe los dos tipos.

## El voraz ponderado y su conteo

La única línea distinta es la 14:

`si nuevas > 0 y (mejor = 0 o a[j]·maxNuevas < a[mejor]·nuevas)`

- `a[j]·maxNuevas < a[mejor]·nuevas` es lo mismo que `a[j]/nuevas < a[mejor]/maxNuevas`, pero sin decimales.
- `nuevas > 0` evita elegir una interacción que ya no aporta nada.
- Como es `<` y no `≤`, en un empate gana la de menor índice.

La línea 14 se sigue ejecutando una vez por interacción revisada y tarda lo mismo (dos multiplicaciones), así que **el conteo es la misma fórmula**:

`T(n, r) = 3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S`, con `N = kn − k(k−1)/2`.

Cada elección tacha al menos una categoría nueva, así que hay a lo sumo `mín(n, r)` elecciones de costo `O(n·r)`: `T(n, r) = O(n·r·mín(n, r))`.

## Tabla de conteo de cada caso

Salida de `python src/main.py pruebas/casos/<caso>.json`, bloque [7]:

| Caso | n | r | k | N | P | Q | U | S | Contado | Fórmula | ¿Coincide? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `ponderada_ejemplo` | 5 | 5 | 3 | 12 | 24 | 18 | 6 | 5 | 193 | 193 | sí |
| `ponderada_voraz_falla` | 3 | 4 | 2 | 5 | 13 | 10 | 4 | 4 | 108 | 108 | sí |

Y lo que eligió cada uno:

| Caso | Voraz sin costos | Voraz ponderado | Costo voraz | Costo óptimo | d | Razón | H(d) | Veredicto |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `ponderada_ejemplo` | I1, I4 (costaría 11) | I2, I3, I5 | 5 | 5 (I2, I3, I5) | 3 | 1 | 1,833 | ÓPTIMO |
| `ponderada_voraz_falla` | X | Y, W | 45 | 44 (X) | 4 | 1,023 | 2,083 | DENTRO DE LA COTA |

En `ponderada_ejemplo`, en el paso 1 empatan I2, I3 e I5 a 1 por categoría y gana I2; en el paso 2 empatan I3 e I5 y gana I3; al final queda S y se elige I5. En `ponderada_voraz_falla`, Y parece la mejor (30/3 = 10 contra 44/4 = 11), pero después hay que pagar W por la A que faltaba: 30 + 15 = 45, cuando X sola costaba 44.

## Resultado de las pruebas

`python -m unittest discover -s pruebas`:

```text
Ran 47 tests in 0.186s

OK
```

Son las 39 anteriores (una ajustada, ver arriba) y 8 nuevas:

- Los 2 casos `ponderada_*`: elegidas, costo, razones `costo/nuevas` de la traza, empates, óptimo y que sin costos I1 + I4 costaría 11.
- **300 casos aleatorios con costos** (semilla 6060): el voraz ponderado siempre da una cobertura válida y `costo(voraz) ≤ H(d)·costo(óptimo)`.
- **500 casos aleatorios con costos** (semilla 7070): el conteo coincide con la fórmula y `N = kn − k(k−1)/2`.
- Con todos los costos iguales, el voraz ponderado elige exactamente lo mismo que el voraz sin costos (200 casos).
- La fuerza bruta ponderada da el mismo costo mínimo que una enumeración aparte con `itertools.combinations` (100 casos).
- Validación: costo negativo, y unas interacciones con costo y otras sin costo, se rechazan.

## Experimento E8

`python src/experimentos.py --e8` (o todo con `--parte2`). Mismas reglas: semillas fijas, generación fuera del tiempo, recolector de basura apagado, 1 calentamiento + 7 repeticiones, mediana. Los casos son como los de E5 con costos al azar entre 1 y 100.

### Tiempo contra n (r = 50)

| n | k | Mediana (s) | Tiempo / (n·r·mín(n,r)) (ns) | Operaciones contadas = fórmula | ns por operación |
| --- | --- | --- | --- | --- | --- |
| 200 | 12 | 0,000467 | 0,93 | 42 432 | 11,01 |
| 400 | 14 | 0,001071 | 1,07 | 99 830 | 10,73 |
| 800 | 13 | 0,002015 | 1,01 | 190 247 | 10,59 |
| 1600 | 14 | 0,004554 | 1,14 | 404 575 | 11,26 |
| 3200 | 12 | 0,007984 | 1,00 | 696 840 | 11,46 |

Pendiente log-log: **1,03**.

### Calidad (300 casos, 4 ≤ n ≤ 18, 4 ≤ r ≤ 12, costos entre 1 y 20)

| Razón costo(voraz)/costo(óptimo) | Casos |
| --- | --- |
| 1 (óptimo) | 174 |
| entre 1 y 1,1 | 61 |
| entre 1,1 y 1,2 | 43 |
| entre 1,2 y 1,3 | 13 |
| entre 1,3 y 1,4 | 7 |
| 1,4 o más (la peor: 1,522) | 2 |

Los 300 cumplen razón ≤ H(d) y en todos el voraz dio una cobertura válida. El caso más cercano a su cota quedó 0,20 por debajo; el peor (razón 1,522) tiene d = 5, cuya cota es H(5) ≈ 2,28. Con costos el voraz se equivoca más seguido que sin costos (126 de 300, contra 46 de 300 en E7), pero por poco.

### Una frase por gráfica (en `figuras/`)

- `E8_tiempo.png`: el tiempo sube en línea recta con `n`, de 0,47 ms a 8,0 ms.
- `E8_cociente.png`: el cociente se queda entre 0,93 y 1,14 ns, casi plano, como predice `n·r·mín(n, r)` con `r` fijo.
- `E8_loglog.png`: la pendiente 1,03 dice que el tiempo crece como `n¹`.
- `E8_operaciones.png`: las operaciones contadas y la fórmula son la misma curva en los 5 tamaños.
- `E8_razon.png`: a la izquierda, 174 de 300 casos en razón exactamente 1 y el resto amontonado cerca de 1; a la derecha, todos los puntos quedan por debajo de la cota `H(d)` de su `d`.

**Comparado con E5** (mismo `r = 50` sin costos): el ponderado hace más elecciones (12 a 14 contra 7 u 8), porque a veces conviene una interacción barata que cubre poco, y cada operación cuesta un poco más (10,6 a 11,5 ns contra 8,0 a 9,0 ns) por las multiplicaciones de la línea 14. El orden de crecimiento es el mismo.

## Qué decir en la sustentación

1. «La variante ponderada es el mismo voraz con una sola línea distinta, la 14: en vez de quedarse con la que cubre más categorías nuevas, se queda con la de menor costo por categoría nueva, comparando a[j]·maxNuevas < a[mejor]·nuevas para no usar decimales.»
2. «Como esa línea se ejecuta las mismas veces y sigue siendo de costo constante, el conteo es la misma fórmula, 3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S, y el costo sigue siendo O(n·r·mín(n, r)); el programa lo comprueba en cada caso y en E8.»
3. «Chvátal (1979) prueba que el voraz ponderado gasta a lo sumo H(d) veces el costo mínimo. Nuestro ejemplo lo muestra: elige Y por 30 (10 por categoría) y luego W por 15, gasta 45, cuando X sola costaba 44; 45/44 ≤ H(4).»
4. «En 300 casos con costos, 174 dieron el costo óptimo, el peor fue 1,52 y ninguno pasó su cota H(d).»
