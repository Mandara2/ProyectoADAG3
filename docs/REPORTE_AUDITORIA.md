# Reporte: Parte 2, cobertura mínima de auditoría

Este reporte explica en palabras simples qué se agregó al repositorio para la Parte 2 y por qué. Todos los números salen de ejecuciones reales del 3 de diciembre de 2026 (Python 3.12, Windows 11). Los tiempos cambian un poco en cada equipo; los conteos y las razones no.

## El problema en una frase

Hay `n` interacciones que se podrían auditar y `r` tipos de riesgo. Cada interacción, si se audita, cubre algunos tipos de riesgo. Queremos auditar **la menor cantidad de interacciones** que, entre todas, cubran todos los tipos. Es el problema *Set Cover*, que es NP-difícil: no se conoce un algoritmo rápido que siempre dé el mínimo.

Por eso se hacen tres cosas:

1. **Factibilidad:** revisar primero que cada tipo de riesgo lo cubra al menos una interacción. Si no, no hay solución y se avisa.
2. **Voraz:** repetir «audita la interacción que cubre más tipos que todavía faltan». Es rápido y está garantizado que no usa más de `H(d)` veces el mínimo, donde `d` es lo máximo que cubre una sola interacción y `H(d) = 1 + 1/2 + … + 1/d`.
3. **Fuerza bruta:** en casos pequeños (hasta 20 interacciones) probar todos los grupos para saber el mínimo real y comprobar que el voraz cumple la cota.

## Qué se hizo, archivo por archivo

| Archivo | Qué es | Por qué |
| --- | --- | --- |
| `docs/PSEUDOCODIGO.md` (nuevo) | Pseudocódigo numerado de la factibilidad (sección 3), el voraz de 20 líneas (sección 4) y la fuerza bruta (sección 5) | El conteo de operaciones necesita una numeración fija de líneas. Este archivo no existía en el repositorio, así que se escribió con el voraz de 20 líneas cuyo conteo da exactamente la fórmula pedida. |
| `src/lectura.py` | Ahora lee también casos con `"tipo": "auditoria"` y los valida (categorías e ids sin repetir, que cada interacción cubra categorías que existen) | Un caso sin `"tipo"` sigue siendo de aceleración. `listar_casos(carpeta)` sigue devolviendo solo casos de aceleración, para que la Parte 1 se comporte igual que antes. |
| `src/auditoria.py` (nuevo) | `factibilidad`, `voraz` (con traza por paso), `contar_voraz_por_linea` con la tabla `LINEAS_VORAZ`, `fuerza_bruta`, `armonico` y `cota` | Es la Parte 2. Cada función sigue su pseudocódigo línea por línea y su docstring dice el costo. |
| `src/detalle_auditoria.py` (nuevo) | Escribe los seis bloques del detalle de un caso | Mismo estilo que `conteo.py` y `comprobar.py` en la Parte 1. |
| `src/main.py` | Si el caso es de auditoría, corre la Parte 2: una línea de resumen, `resultados/<caso>.json` y, con detalle, los bloques [1]–[6] en pantalla y en `resultados/comprobacion/<caso>.log` | Un solo comando para las dos partes. |
| `pruebas/casos/auditoria_*.json` (4 nuevos) | Casos con su respuesta esperada | Ejemplo básico, el caso de Ana/Beto/Caro donde el voraz falla, un caso no factible y un borde. |
| `pruebas/test_auditoria.py` (nuevo) | 16 pruebas | Ver «Resultado de las pruebas». |
| `src/experimentos.py` | Nueva opción `--parte2` con E5, E6, E6b y E7 (`--e6b` corre solo E6b) | Validación experimental con las mismas reglas que `--parte1`. |
| `informe/informe.tex` | Nueva sección «Parte 2: cobertura mínima de auditoría» y Johnson (1974) y Chvátal (1979) en las referencias (Karp ya estaba) | Formalización, reducción, voraz con su conteo, teorema citado, ejemplo y experimentos. También se actualizó el «Alcance». |
| `docs/MANUAL_TECNICO.md`, `README.md` | Formato nuevo, comandos, bloques del detalle, pruebas | Para que cualquiera pueda correr la Parte 2. |

**Lo que no cambió:** `aceleracion.py`, `conteo.py`, `comprobar.py`, `tabla.py` y `test_aceleracion.py` están igual. Las 23 pruebas de la Parte 1 siguen pasando y sus registros en `resultados/comprobacion/` salen idénticos. Los `resultados/*.json` de la Parte 1 solo cambiaron en `tiempo_ms`, porque se volvieron a correr.

## El voraz y su conteo

Se cuenta 1 por cada línea ejecutada; la condición de un ciclo que da `m` vueltas cuenta `m + 1`. El total es

`T(n, r) = 3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S`

| Letra | Qué cuenta |
| --- | --- |
| `k` | interacciones que elige el voraz |
| `N` | interacciones no elegidas que se revisan en todas las vueltas; siempre `N = kn − k(k−1)/2` |
| `P` | categorías revisadas al calcular cuánto aporta cada interacción |
| `Q` | de esas, las que todavía faltaban |
| `U` | veces que cambia «la mejor hasta ahora» en una vuelta |
| `S` | suma de lo que cubren las interacciones elegidas |

Como el voraz elige a lo sumo `mín(n, r)` interacciones y cada vuelta cuesta `O(n·r)`, el total es `O(n·r·mín(n, r))`.

## Tabla de conteo de cada caso

Salida de `python src/main.py pruebas/casos/<caso>.json`, bloque [4]:

| Caso | n | r | k | N | P | Q | U | S | Contado | Fórmula | ¿Coincide? |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `auditoria_ejemplo` | 5 | 5 | 2 | 9 | 17 | 14 | 3 | 5 | 148 | 148 | sí |
| `auditoria_voraz_falla` | 3 | 6 | 3 | 6 | 19 | 13 | 4 | 10 | 155 | 155 | sí |
| `auditoria_borde_una_cubre_todo` | 3 | 5 | 1 | 3 | 9 | 9 | 2 | 5 | 85 | 85 | sí |
| `auditoria_no_factible` | 5 | 5 | — | — | — | — | — | — | — | — | se detiene: nadie cubre `T` |

Y lo que eligió cada uno:

| Caso | Voraz | Óptimo (fuerza bruta) | d | Razón | H(d) | Veredicto |
| --- | --- | --- | --- | --- | --- | --- |
| `auditoria_ejemplo` | I1, I4 | 2 | 3 | 1 | 1,833 | ÓPTIMO |
| `auditoria_voraz_falla` | Caro, Ana, Beto | 2 (Ana, Beto) | 4 | 1,5 | 2,083 | DENTRO DE LA COTA |
| `auditoria_borde_una_cubre_todo` | I2 | 1 | 5 | 1 | 2,283 | ÓPTIMO |
| `auditoria_no_factible` | — | — | — | — | — | NO FACTIBLE (falta `T`) |

En `auditoria_voraz_falla`, Caro cubre 4 y parece la mejor, pero deja sueltas `F` y `L`, que están en interacciones distintas; por eso el voraz necesita 3 y el óptimo es 2. En el paso 2 Ana y Beto empatan con 1 y gana Ana por tener menor índice.

## Resultado de las pruebas

`python -m unittest discover -s pruebas`:

```text
Ran 39 tests in 0.126s

OK
```

Son las 23 de la Parte 1 (sin cambios) y 16 nuevas:

- Los 4 casos `auditoria_*` dan lo de su campo `esperado` (voraz, óptimo, categoría faltante).
- La traza: los aportes del primer paso del ejemplo, lo que falta en el segundo y el empate de Ana y Beto.
- **500 casos aleatorios** (semilla 5050): el total contado es la fórmula, `N = kn − k(k−1)/2`, cada línea da lo esperado y `k <= mín(n, r)`.
- **300 casos pequeños** (semilla 3030): el voraz siempre da una cobertura válida y `voraz/óptimo <= H(d)`.
- `H(1) = 1`, `H(3) = 11/6`, `H(4) = 25/12`; un caso sin categorías; y la validación del formato (categoría desconocida, id repetido, tipo desconocido, separación de tipos al listar).

## Experimentos E5–E7

`python src/experimentos.py --parte2` (tarda unos 2 segundos). Reglas: semillas fijas, casos generados antes de medir, recolector de basura apagado, 1 calentamiento + 7 repeticiones, mediana. Cada interacción cubre entre 1 y `r/5` categorías al azar (y se completa para que el caso sea factible). La función teórica es `n·r·mín(n, r)`.

### E5: tiempo contra n (r = 50)

| n | k | Mediana (s) | Tiempo / (n·r·mín(n,r)) (ns) | Operaciones contadas = fórmula | ns por operación |
| --- | --- | --- | --- | --- | --- |
| 200 | 7 | 0,000240 | 0,48 | 26 870 | 8,92 |
| 400 | 7 | 0,000472 | 0,47 | 54 035 | 8,74 |
| 800 | 8 | 0,001065 | 0,53 | 118 689 | 8,97 |
| 1600 | 7 | 0,001661 | 0,42 | 208 569 | 7,96 |
| 3200 | 7 | 0,003387 | 0,42 | 420 515 | 8,05 |

Pendiente log-log: **0,95**.

### E6: tiempo contra r (n = 500)

| r | k | Mediana (s) | Tiempo / (n·r·mín(n,r)) (ns) | Operaciones contadas = fórmula | ns por operación |
| --- | --- | --- | --- | --- | --- |
| 25 | 6 | 0,000325 | 1,04 | 39 371 | 8,25 |
| 50 | 8 | 0,000639 | 0,51 | 73 883 | 8,65 |
| 100 | 10 | 0,001075 | 0,22 | 146 091 | 7,36 |
| 200 | 12 | 0,002283 | 0,11 | 316 807 | 7,20 |
| 400 | 15 | 0,004738 | 0,06 | 659 359 | 7,19 |

Pendiente log-log: **0,96**.

### E6b: el peor caso (n = 500, sin azar)

Familia construida para que el voraz trabaje lo máximo posible: la interacción 1 cubre la mitad de las categorías (C1) y cada una de las demás cubre todo C1 menos una categoría, más una categoría de la otra mitad (C2). En la primera vuelta todas aportan lo mismo y gana la 1; después cada vuelta tacha exactamente una categoría de C2. Resultado: `k = r/2 + 1` elecciones revisando interacciones de unas `r/2` categorías.

¿Por qué no `k = r`? En la primera vuelta faltan todas las categorías, así que lo que aporta cada interacción es su tamaño. Para que cada vuelta tache solo una, todas tendrían que cubrir una sola categoría, y entonces cada revisión sería barata y el trabajo total apenas `n·r`. El trabajo es máximo cuando las vueltas y el tamaño son ambos cerca de `r/2`.

| r | k | Mediana (s) | Tiempo / (n·r·mín(n,r)) (ns) | Operaciones contadas = fórmula | Operaciones / (n·r·mín(n,r)) |
| --- | --- | --- | --- | --- | --- |
| 25 | 13 | 0,001284 | 4,11 | 210 460 | 0,67 |
| 50 | 26 | 0,004497 | 3,60 | 719 361 | 0,58 |
| 100 | 51 | 0,013801 | 2,76 | 2 590 586 | 0,52 |
| 200 | 101 | 0,046248 | 2,31 | 9 424 911 | 0,47 |
| 400 | 201 | 0,158476 | 1,98 | 32 831 161 | 0,41 |

Pendiente log-log: **1,73** (E6: 0,96).

**En una o dos frases:** `n·r·mín(n, r)` es la cota del peor caso. E6, con datos aleatorios, queda muy por debajo porque `k` es pequeño (sus operaciones / `n·r·mín` bajan de 0,13 a 0,008), mientras que E6b alcanza el orden de la cota (ese cociente se queda entre 0,41 y 0,67); baja un poco porque `N = kn − k(k−1)/2` resta más cuando `k` se acerca a `n` y porque con `r` pequeño pesan los términos de orden menor.

### E7: calidad del voraz (300 casos, 4 ≤ n ≤ 18, 4 ≤ r ≤ 12)

| Razón voraz/óptimo | Casos |
| --- | --- |
| 1 (óptimo) | 254 |
| 1,143 | 1 |
| 1,167 | 2 |
| 1,2 | 13 |
| 1,25 | 12 |
| 1,333 | 13 |
| 1,5 | 5 |

Los 300 cumplen razón ≤ H(d) y en todos el voraz dio una cobertura válida. En 4 casos con `d = 2` la razón fue exactamente `1,5 = H(2)`: la cota se alcanza.

### Una frase por gráfica (en `figuras/`)

- `E5_tiempo.png`: el tiempo sube en línea recta con `n`, de 0,24 ms a 3,4 ms.
- `E5_cociente.png`: el cociente se queda entre 0,42 y 0,53 ns, casi plano, porque con `r` fijo la teoría también es lineal en `n`.
- `E5_loglog.png`: la pendiente 0,95 dice que el tiempo crece como `n¹`.
- `E5_operaciones.png`: las operaciones contadas y la fórmula son la misma curva en los 5 tamaños.
- `E6_tiempo.png`: el tiempo sube casi en línea recta con `r`, de 0,33 ms a 4,7 ms.
- `E6_cociente.png`: el cociente baja de 1,04 a 0,06 ns porque la cota supone `k = mín(n, r)` elecciones y el voraz solo necesitó entre 6 y 15; la cota es de peor caso.
- `E6_loglog.png`: la pendiente 0,96 queda lejos del 2 de la cota por esa misma razón.
- `E6b_tiempo.png`: en el peor caso el tiempo se curva hacia arriba, de 1,3 ms a 158 ms, mientras E6 apenas se mueve.
- `E6b_cociente.png`: el cociente de E6b se queda entre 4,1 y 2,0 ns (mismo orden), contra el de E6 que cae de 1,04 a 0,06 ns.
- `E6b_loglog.png`: pendiente 1,73 en el peor caso contra 0,96 con datos aleatorios.
- `E6b_operaciones.png`: contadas y fórmula coinciden en los 5 tamaños.
- `E6_operaciones.png`: de nuevo, contadas y fórmula coinciden en los 5 tamaños.
- `E7_razon.png`: a la izquierda, 254 de 300 casos en razón 1 y el peor en 1,5; a la derecha, todos los puntos quedan debajo de la cota `H(d)` de su `d`.

**Lectura conjunta de E5 y E6:** el tiempo dividido entre las operaciones contadas se mantiene entre 7,2 y 9,0 ns, así que la fórmula exacta sí describe el trabajo real. Lo holgado es la cota `O(n·r·mín(n, r))` en estos casos, porque `k` queda muy por debajo de `mín(n, r)`.

## Qué decir en la sustentación

1. «La auditoría es Set Cover: lo reducimos desde Cobertura de Vértices haciendo que cada arista sea una categoría y cada vértice una interacción que cubre sus aristas; un vértice toca una arista exactamente cuando la interacción cubre esa categoría, así que hay cobertura de vértices de tamaño k si y solo si hay auditoría de tamaño k.»
2. «Antes de todo verificamos la factibilidad en O(n·r); después el voraz elige a lo sumo mín(n, r) veces y cada elección revisa las n interacciones en O(r), por eso es O(n·r·mín(n, r)). Contado línea por línea da 3r + 2n + 5 + 2kn + 5k + 3N + 2P + Q + U + 2S, y el programa lo comprueba en cada caso. Con datos aleatorios el tiempo queda muy por debajo de la cota porque k es pequeño, pero en nuestra familia de peor caso (E6b) las operaciones son entre 0,41 y 0,67 veces n·r·mín(n, r).»
3. «El voraz no siempre es óptimo: con Ana, Beto y Caro elige 3 cuando bastan 2, porque Caro cubre más al principio. Pero Johnson (1974) y Chvátal (1979) prueban que nunca pasa de H(d) veces el óptimo, y aquí 3/2 ≤ H(4) ≈ 2,08.»
4. «Lo comprobamos con fuerza bruta en 300 casos: 254 salieron óptimos, el peor fue 1,5 y ninguno pasó la cota; en 4 casos la razón fue exactamente H(2) = 1,5.»
