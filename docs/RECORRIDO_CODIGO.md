# Recorrido del código: lo que hay que saber antes de hacer un cambio en vivo

Este documento es el **paseo guiado**. `docs/GUIA_CAMBIOS.md` es el **manual de recetas**: el código ANTES y DESPUÉS de cada cambio.
Primero se lee esto, para entender, y luego se usa la guía para cambiar.

Para encontrar cualquier función en VS Code: `Ctrl + Shift + F` y escriban `def nombre`. No dependan de los números de línea.

---

## Parte A. Cómo está armado (las 4 capas)

```
 1. ENTRADA      src/lectura.py       lee el .json, detecta el formato y lo valida
                        │
 2. ALGORITMOS   src/aceleracion.py   Acelerar (mochila, PD)
                 src/auditoria.py     Auditar y Ponderada (voraz + fuerza bruta)
                 src/combinado.py     Presupuesto conjunto (usa los dos de arriba)
                 src/dag.py           En paralelo (Kahn, ruta más larga, heurística, exacto)
                        │
 3. REGISTRO     src/bitacora.py      el .log [1]–[6], el .json y historial.csv
                        │
 4. SALIDA       src/main.py          terminal (y --entrega)
                 src/servidor.py      web  →  web/*.js dibuja
```

**La regla más importante:** los cambios de «cómo se resuelve» van en la **capa 2**. Las capas 3 y 4 solo muestran lo que la capa 2 devuelve.

### Cómo se ven los datos por dentro

Hay que tenerlo claro para no confundirse con los índices.

| Problema | Cómo llega cada cosa |
|---|---|
| Acelerar | `etapas` es una lista de `{"t": 8, "c": 4, "d": 3}`. En la lista la primera etapa es la posición **0**, pero en los resultados se numera desde **1** (por eso aparece `etapas[i - 1]`). |
| Auditar / Ponderada | `categorias` = `["S", "P", …]`. `interacciones` = lista de `{"id": "Ana", "cubre": ["S", "P", "F"]}`, y `"costo": 44` si es ponderada. |
| Conjunto | `B`, las `etapas` de Acelerar, y las `categorias` e `interacciones` con costo. |
| En paralelo | `etapas` = lista de `{"id": "A", "t": 3, "c": 1, "d": 2}`. `aristas` = `[["A", "C"], …]`. Por dentro se convierte en `suc[v]`: para cada etapa (por posición), la lista de las que van después. |

---

## Parte B. Las 7 paradas importantes

Cada parada tiene cuatro cosas: el código real (recortado), cómo leerlo en palabras, **las palancas** (qué línea tocar si les piden algo) y las trampas.

---

### Parada 1 · La tabla de la mochila — `aceleracion.llenar_tabla`

```python
def llenar_tabla(etapas, presupuesto):
    n = len(etapas)
    dp = [[0] * (presupuesto + 1) for _ in range(n + 1)]   # tabla (n+1) x (B+1) en ceros

    for i in range(1, n + 1):                 # cada etapa
        c = etapas[i - 1]["c"]
        d = etapas[i - 1]["d"]
        for b in range(presupuesto + 1):      # cada cantidad de plata
            dp[i][b] = dp[i - 1][b]           # opción 1: NO acelerar
            if c <= b and dp[i - 1][b - c] + d > dp[i][b]:
                dp[i][b] = dp[i - 1][b - c] + d   # opción 2: acelerar, si cabe y mejora
    return dp
```

**Léalo así:** se crea la tabla llena de ceros, y la fila 0 queda en ceros (el caso base). Para cada etapa y cada cantidad de plata, primero se copia lo de arriba (no acelerar). Si la etapa cabe (`c <= b`) y acelerarla da más, se guarda lo de arriba con menos plata más su ahorro.

#### Palanca 1A · «Que una etapa se pueda acelerar varias veces» (Receta 4)

Hay que cambiar **dos lugares**. En la tabla, la opción 2 lee de la **misma fila**, porque la etapa i ya pudo haberse usado:

```python
# ANTES (llenar_tabla)
        for b in range(presupuesto + 1):
            dp[i][b] = dp[i - 1][b]
            if c <= b and dp[i - 1][b - c] + d > dp[i][b]:
                dp[i][b] = dp[i - 1][b - c] + d

# DESPUÉS
        fila = dp[i] if c > 0 else dp[i - 1]   # con c = 0, una sola vez (si no, ahorro infinito)
        for b in range(presupuesto + 1):
            dp[i][b] = dp[i - 1][b]
            if c <= b and fila[b - c] + d > dp[i][b]:
                dp[i][b] = fila[b - c] + d
```

Y en la reconstrucción, si se aceleró la etapa i hay que **quedarse en i**, porque puede volver a acelerarse:

```python
# ANTES (reconstruir)
    for i in range(len(etapas), 0, -1):
        ...
# DESPUÉS
    i = len(etapas)
    while i > 0:
        ...                                    # (el cuerpo igual)
        if not acelerar or etapas[i - 1]["c"] == 0:
            i -= 1                             # solo baja de fila si NO se aceleró
```

**Ejemplo resuelto** con `ejemplo_tres_etapas` (B = 10; costos 4, 3, 5; ahorros 3, 2, 4):
- Antes: acelera {1, 3}, costo 9, ahorro 7, 22 → 15.
- Después: acelera **{3, 3}**, costo 10, ahorro **8**, 22 → **14**. La etapa 3 ahorra 4 por 5 pesos; dos veces dan 8 por 10, y eso supera a 3 + 4 = 7.
- **Lo comprobé:** si solo cambian la tabla y no la reconstrucción, sale «acelerar [1, 3]» con duración 22 → 14. La lista y la duración no cuadran.
- **Ojo:** la regla d ≤ t ya no protege, porque se puede ahorrar d varias veces y la duración podría quedar negativa. Díganlo.

#### Palanca 1B · «El costo mínimo para lograr un ahorro R» (Receta 5)

La tabla **no se cambia**. Se agrega una función que lee la última fila, que nunca baja. La primera columna que llega a R es el costo mínimo:

```python
def costo_minimo_para_ahorro(etapas, ahorro, presupuesto=None):
    if presupuesto is None:
        presupuesto = sum(e["c"] for e in etapas)      # con esto cabe cualquier combinación
    fila = llenar_tabla(etapas, presupuesto)[len(etapas)]
    for b, valor in enumerate(fila):
        if valor >= ahorro:
            return b                                    # primera columna que logra el ahorro
    return None                                         # ni con todo se logra
```

**Ejemplo resuelto** (mismas tres etapas):
- **R = 7:** costo **9**, acelerando {1, 3}.
- **R = 4:** costo **5**, acelerando solo la etapa 3.
- **R = 10:** None, porque 3 + 2 + 4 = 9 < 10.

#### Palanca 1C · «Que no se puedan acelerar etapas con costo 0» (o cualquier regla de quién cabe)

```python
# ANTES
            if c <= b and dp[i - 1][b - c] + d > dp[i][b]:
# DESPUÉS
            if c > 0 and c <= b and dp[i - 1][b - c] + d > dp[i][b]:
```

**Ejemplo resuelto** con `borde_costo_cero` (B = 0; etapa 1 con t = 5, c = 0, d = 2; etapa 2 con t = 4, c = 1, d = 4):
- Antes: acelera {1} gratis, 9 → 7.
- Después: no acelera nada, 9 → **9**. Lo comprobé.
- **Ojo:** cambien la misma condición en `contar_por_linea` y en `resolver_dos_filas`, que son copias.

**Trampa de esta parada:** cambiar `>` por `>=` aquí **no cambia ningún número**. Si los dos lados son iguales, da igual cuál se guarde. El empate se decide en la reconstrucción (Parada 2).

---

### Parada 2 · Saber qué etapas se aceleraron — `aceleracion.reconstruir`

```python
    b = presupuesto
    for i in range(len(etapas), 0, -1):       # de la última etapa a la primera
        con_i = dp[i][b]
        sin_i = dp[i - 1][b]
        acelerar = con_i != sin_i             # si cambió respecto a la fila de arriba, se aceleró
        ...
        if acelerar:
            aceleradas.append(i)
            b -= etapas[i - 1]["c"]           # descuenta su costo
    aceleradas.reverse()
```

**Léalo así:** se parte de la última casilla y se sube. Si la casilla es distinta a la de arriba, la etapa se aceleró y se descuenta su costo. Al final se da vuelta a la lista para que quede de menor a mayor.

#### Palanca 2A · «En un empate, preferir acelerar» (Receta 9)

```python
# ANTES
        acelerar = con_i != sin_i
# DESPUÉS
        c, d = etapas[i - 1]["c"], etapas[i - 1]["d"]
        acelerar = c <= b and dp[i - 1][b - c] + d >= con_i
```

Ahora se acelera si cabe y si acelerar da **por lo menos** lo mismo. El `c <= b` es obligatorio: sin él, `b` puede quedar negativo.

**Ejemplo resuelto** con B = 5, etapa 1 (t = 5, c = 1, d = 0) y etapa 2 (t = 8, c = 4, d = 3):
- Antes: acelera {2}, costo 4, ahorro 3.
- Después: acelera **{1, 2}**, costo **5**, ahorro 3. La etapa 1 no ahorra nada, pero «empata», así que ahora se acelera.
- El **ahorro es el mismo**; cambian el conjunto y el costo.
- **Ojo:** el error típico es escribir `acelerar = con_i >= sin_i`. Eso siempre es verdad, así que acelera todo y `b` se vuelve negativo. Cambien también la condición en `resolver_dos_filas` y en `contar_por_linea`. Ningún caso de `pruebas/casos/` cambia, porque no tienen empates.

#### Palanca 2B · «Mostrar también cuánto dinero sobró»

En `resolver`, agregar una clave al resultado:

```python
# ANTES
        "costo_usado": costo_usado,
# DESPUÉS
        "costo_usado": costo_usado,
        "sobrante": presupuesto - costo_usado,
```

**Ejemplo resuelto** con `ejemplo_tres_etapas`: costo 9 de 10, así que `sobrante` = **1**.
**Ojo:** que aparezca en la terminal o en el log es otro cambio, en `main.py` o `bitacora.py` (Receta 8). La capa 2 solo lo calcula.

**Lo que el resultado devuelve** (`resolver`, la función que llama a las dos anteriores): `etapas_aceleradas`, `costo_usado`, `reduccion`, `duracion_original`, `duracion_final` y `traza`. Si cambian el nombre de una de estas claves, se rompen la terminal y la web.

---

### Parada 3 · El voraz de auditoría — `auditoria._voraz` y `auditoria._mejora`

El ciclo, recortado (los comentarios `# línea N` del archivo son los del pseudocódigo):

```python
    while faltan > 0:                          # mientras falten categorías
        mejor, mejor_aporte = -1, 0            # todavía no hay mejor
        for j in range(n):                     # revisar cada interacción
            if not elegida[j]:                 # que no esté ya elegida
                aporte = 0
                for c in interacciones[j]["cubre"]:
                    if falta[c]:
                        aporte += 1            # cuántas categorías NUEVAS cubre
                if _mejora(ponderado, interacciones, j, aporte, mejor, mejor_aporte):
                    mejor, mejor_aporte = j, aporte
        elegida[mejor] = True                  # tomar la mejor
        elegidas.append(mejor)
        for c in interacciones[mejor]["cubre"]:
            if falta[c]:
                falta[c] = False               # marcar sus categorías como cubiertas
                faltan -= 1
```

Y la decisión de quién gana, que está aparte:

```python
def _mejora(ponderado, interacciones, j, aporte, mejor, mejor_aporte):
    if not ponderado:
        return aporte > mejor_aporte           # Auditar: gana la que cubre MÁS nuevas
    return aporte > 0 and (                    # Ponderada: gana la de MENOR costo/nuevas
        mejor == -1
        or interacciones[j]["costo"] * mejor_aporte < interacciones[mejor]["costo"] * aporte
    )
```

**Léalo así:** mientras falten categorías, se cuenta cuántas nuevas cubre cada interacción y se toma la mejor según `_mejora`. Se usa `>` estricto y se recorre de la primera a la última, así que **en un empate gana la primera** (menor índice). La ponderada no divide: compara `costo_j / aporte_j < costo_mejor / aporte_mejor` multiplicando en cruz, para no usar decimales.

**Palancas:** casi todo cambio del voraz va en `_mejora`.
| Si piden… | Toque |
|---|---|
| Desempate, criterio, cubrir 2 veces | Ver las palancas 3A, 3B y 3C abajo. |

#### Palanca 3A · «En un empate, que gane la de mayor índice» (Receta 1)

```python
# ANTES (_mejora, sin costos)
        return aporte > mejor_aporte
# DESPUÉS
        return aporte >= mejor_aporte and aporte > 0
```

Con `>=`, una interacción que empata **reemplaza** a la anterior. Como se recorre de la primera a la última, gana la última, la de mayor índice. El `aporte > 0` evita elegir una interacción que no cubre nada nuevo.

**Ejemplo resuelto** con `auditoria_voraz_falla`:
- Vuelta 1: Caro cubre 4, sin empate.
- Vuelta 2: faltan F y L. Ana cubre 1 y Beto cubre 1, así que empatan.
  - Antes: gana **Ana**, la de menor índice. Resultado: Caro, Ana, Beto.
  - Después: gana **Beto**, la de mayor índice. Resultado: **Caro, Beto, Ana**.
- Siguen siendo 3 interacciones contra un mínimo de 2. Lo comprobé.

#### Palanca 3B · «Que la ponderada elija la más barata, sin dividir por las nuevas» (Receta 2a)

```python
# ANTES (_mejora, con costos)
        or interacciones[j]["costo"] * mejor_aporte < interacciones[mejor]["costo"] * aporte
# DESPUÉS
        or interacciones[j]["costo"] < interacciones[mejor]["costo"]
```

(Y la misma idea con `==` en `_empata`, que solo afecta los textos de la traza.)

**Ejemplo resuelto** con `ponderada_voraz_falla` (X = 44 cubre 4, Y = 30 cubre 3, W = 15 cubre 1):
- Antes: elige Y (30 / 3 = 10 < 44 / 4 = 11) y después W. Orden **Y, W**, total 45.
- Después: elige la más barata que aporte algo, **W** (15), y después Y (30). Orden **W, Y**, total 45. Lo comprobé.
- En `ponderada_ejemplo` el costo no cambia (5), pero el orden pasa de I2, I3, I5 a **I5, I2, I3**.
- **Ojo:** con este criterio **se pierde la garantía H(d)**. La prueba de la cota en 300 casos falla («4 not less than or equal to 11/3»). Si lo piden, hay que decirlo.

#### Palanca 3C · «Cada categoría debe quedar cubierta por 2 interacciones distintas» (Receta 6)

`falta[c]` deja de ser sí/no y pasa a ser **cuántas veces le falta**:

```python
# ANTES (_voraz)                          # DESPUÉS
faltan = len(categorias)                  faltan = 2 * len(categorias)
falta[c] = True                           falta[c] = 2
falta[c] = False      # línea 19          falta[c] -= 1
```

También cambian `factibilidad`, que pasa a contar en vez de marcar (`if veces[c] < 2`), y las fuerzas brutas. Es la receta más larga.

**Ejemplo resuelto:** categorías S, P y F, con I1 = {S, P, F}, I2 = {S, P}, I3 = {F} e I4 = {S, P, F}.
- Vuelta 1: I1 cubre 3, así que se elige. A cada categoría le falta ahora 1 vez.
- Vuelta 2: I4 aporta 3, I2 aporta 2 e I3 aporta 1. Se elige **I4**. Resultado: **I1, I4**, que es el óptimo de 2.

**Trampa:** `_voraz` tiene una copia con contadores, `_contar`, que produce la sección [4] del log. Si cambian el ciclo de `_voraz`, cambien `_contar` igual. Si solo cambian `_mejora`, no hace falta, porque las dos la usan.

---

### Parada 4 · ¿Se puede cubrir todo? — `auditoria.factibilidad`

```python
    cubierta = {}
    for c in categorias:
        cubierta[c] = False                    # todas empiezan sin cubrir
    for inter in interacciones:
        for c in inter["cubre"]:
            cubierta[c] = True                 # alguna interacción la cubre
    faltantes = [c for c in categorias if not cubierta[c]]
    return faltantes                           # vacía = sí se puede
```

**Léalo así:** se marca toda categoría que aparezca en alguna interacción. Las que quedan sin marcar no las cubre nadie. Si esta lista no está vacía, el voraz ni arranca y el resultado dice «NO FACTIBLE, falta cubrir {…}».

---

### Parada 5 · Presupuesto conjunto — `combinado._exacta`, `_voraz` y `_aceleracion`

```python
def _exacta(caso, dp=None):
    fb = fuerza_bruta_ponderada(caso["categorias"], caso["interacciones"])   # la auditoría más barata
    if fb is None: ...                         # nadie cubre alguna categoría → infactible
    a = fb["costo_optimo"]                     # a*
    if a > caso["B"]: ...                      # ni la más barata cabe → infactible
    if dp is None:
        dp = llenar_tabla(caso["etapas"], caso["B"])   # la tabla de la Parada 1, UNA vez
    return {..., **_aceleracion(caso, dp, a)}, dp

def _aceleracion(caso, dp, gasto_auditoria):
    sobra = caso["B"] - gasto_auditoria                      # lo que queda para acelerar
    aceleradas, pasos = reconstruir(dp, etapas, sobra)       # la reconstrucción de la Parada 2
    reduccion = dp[n][sobra]                                 # se lee en la columna de lo que sobra
```

**Léalo así:** se busca la auditoría más barata, se resta del presupuesto y, con lo que sobra, se lee la tabla de la mochila en esa columna. `_voraz` hace lo mismo con la auditoría del voraz ponderado. `comparar` corre los dos sobre **la misma tabla** y calcula la pérdida.

**Esto no es código nuevo:** reutiliza la Parada 1, la Parada 2 y la fuerza bruta ponderada. Por eso un cambio en la mochila o en el voraz ponderado **también cambia los resultados de esta pestaña**.

#### Palanca 5A · «Dejar siempre una reserva de 1 peso sin gastar»

Son **cuatro** lugares en `combinado.py`:

```python
RESERVA = 1                                  # nuevo, arriba de _aceleracion

# _aceleracion — ANTES / DESPUÉS
    sobra = caso["B"] - gasto_auditoria
    sobra = caso["B"] - gasto_auditoria - RESERVA

# _exacta y _voraz — ANTES / DESPUÉS (en las dos funciones)
    if a > caso["B"]:
    if a + RESERVA > caso["B"]:              # si no, sobra quedaría negativo

# comparar — ANTES / DESPUÉS
        salida["perdida"] = fila[B - a] - fila[B - voraz["a"]]
        salida["perdida"] = exacta["reduccion"] - voraz["reduccion"]
```

**Ejemplo resuelto** con `combinado_con_perdida` (B = 50; etapas con costo y ahorro 6/6, 5/4 y 1/1):

| | Antes: sobra | Acelera | Duración | Después: sobra | Acelera | Duración |
|---|---|---|---|---|---|---|
| Exacta (44) | 6 | {1} | 19 | **5** | **{2}** | **21** |
| Voraz (45) | 5 | {2} | 21 | **4** | **{3}** | **24** |
| Pérdida | | | **2** | | | **3** |

- **Lo comprobé, y encontré la trampa:** si solo cambian `_aceleracion`, las duraciones salen bien pero la pérdida sigue diciendo 2, porque `comparar` la calcula por su cuenta con B − a. Por eso hay que cambiar también esa línea.
- La «pérdida máxima teórica» de `comparar` también usa B − a. Si la piden exacta, apliquen ahí la misma reserva.

#### Palanca 5B · «Reportar cuánto pagó de más el voraz en la auditoría»

```python
# en comparar, después de  if voraz["estado"] == "ok":
        salida["sobrecosto"] = voraz["a"] - exacta["a"]
```

**Ejemplo resuelto:** en `combinado_con_perdida` da 45 − 44 = **1**. Ese único peso de más es el que hace que no quepa la etapa 1.

---

### Parada 6 · Duración en el grafo — `dag.orden_topologico` y `dag.ruta_mas_larga`

```python
def orden_topologico(n, suc):
    grado = [0] * n                            # cuántas etapas espera cada una
    for v in range(n):
        for u in suc[v]:
            grado[u] += 1
    q = deque([v for v in range(n) if grado[v] == 0])   # las que no esperan a nadie
    orden = []
    while q:
        v = q.popleft(); orden.append(v)
        for u in suc[v]:
            grado[u] -= 1                      # v ya terminó: u espera una menos
            if grado[u] == 0:
                q.append(u)
    if len(orden) < n:
        raise HayCiclo(...)                    # quedaron etapas esperando: hay ciclo
    return orden
```

```python
def ruta_mas_larga(orden, suc, t):
    ini = [0] * n; fin = [0] * n; mejor = 0
    for v in orden:                            # en orden: las anteriores ya están calculadas
        fin[v] = ini[v] + t[v]                 # termina = empieza + dura
        if fin[v] > mejor: mejor = fin[v]      # la que termina más tarde = duración total
        for u in suc[v]:
            if fin[v] > ini[u]:
                ini[u] = fin[v]                # u no puede empezar antes de que termine v
    return mejor, ...
```

(Arriba está simplificado. En el archivo también se guardan `prev` y `ultima`, y los comentarios `# línea N`.)

**Léalo así:**
- **Kahn:** se cuenta a cuántas etapas espera cada una. Se empieza por las que no esperan a nadie y, al sacar una, a sus siguientes les baja la espera en 1. Si al final quedan etapas sin sacar, hay un ciclo.
- **Ruta más larga:** se recorre ese orden. Cada etapa termina en su inicio más su duración, y empuja el inicio de las siguientes. La que termina más tarde da la duración total. **Esta es la segunda PD del proyecto.**
- `ruta_critica` arma aparte el camino de esa duración. Si hay empate entre caminos, toma el alfabéticamente menor.

#### Palanca 6A · «Entre una etapa y la siguiente hay 1 unidad de espera»

```python
# ANTES (ruta_mas_larga, líneas 8-9)
            if fin[v] > ini[u]:
                ini[u] = fin[v]; prev[u] = v
# DESPUÉS
            if fin[v] + 1 > ini[u]:
                ini[u] = fin[v] + 1; prev[u] = v
```

**Ejemplo resuelto** con `dag_ramas` (B = 4; A→C, B→C, C→D):
- Sin acelerar, antes: B (0–5), C (5–7), D (7–11) → **11**.
- Sin acelerar, después: B (0–5), espera, C (6–8), espera, D (9–13) → **13**.
- La heurística acelera {B, A}: antes quedaba en 8, ahora en **10**.
- El exacto acelera {B, D}: antes quedaba en 7, ahora en **9**. Lo comprobé.
- Todo sube 2 porque la ruta crítica tiene 2 flechas.
- **Ojo:** cambien la misma línea en `contar_ruta`, que es una copia, y si `ruta_critica` arma el camino sumando tiempos, revísenla también.

#### Palanca 6B · «Mostrar cuándo empieza y cuándo termina cada etapa»

`ruta_mas_larga` ya devuelve `fin`, porque tiene `return mejor, ultima, prev, fin`. El inicio es `fin[v] − t[v]`. No hay que tocar el algoritmo, solo mostrarlo.

**Ejemplo resuelto** con `dag_ramas` sin acelerar:

| Etapa | Empieza | Termina |
|---|---|---|
| A | 0 | 3 |
| B | 0 | 5 |
| C | 5 (espera a B, que termina después que A) | 7 |
| D | 7 | 11 |

**Trampa de esta parada:** las dos funciones tienen copias con contadores, `contar_orden` y `contar_ruta`.

---

### Parada 7 · La heurística del grafo — `dag.dag_heuristica` y `dag._mejor_razon`

```python
    while True:
        dur = ruta_mas_larga(orden, suc, tt)[0]            # duración actual
        ruta = ruta_critica(orden, suc, tt, ids)           # camino más largo actual
        candidatas = [i for i in ruta                      # de ese camino, las que:
                      if i not in elegida_set              #   no se han acelerado
                      and etapas[i]["d"] > 0               #   ahorran algo
                      and etapas[i]["c"] <= resto]         #   caben en la plata que queda
        mejor = None
        for i in candidatas:
            if mejor is None or _mejor_razon(etapas, i, mejor):
                mejor = i
        if mejor is None:
            break                                          # nada cabe: se termina
        resto -= etapas[mejor]["c"]                        # pagar
        tt[mejor] = etapas[mejor]["t"] - etapas[mejor]["d"]   # la etapa ahora dura menos
```

```python
def _mejor_razon(etapas, i, j):          # ¿la etapa i le gana a la j?
    ...
    izquierda, derecha = di * cj, dj * ci      # d_i/c_i contra d_j/c_j, multiplicando en cruz
    if izquierda != derecha:
        return izquierda > derecha             # 1. mayor ahorro por peso
    if di != dj:
        return di > dj                         # 2. empate: mayor ahorro
    return i < j                               # 3. empate: menor índice
```

**Léalo así:** se calcula el camino más largo y, entre sus etapas que todavía se pueden acelerar y caben, se toma la de mayor d/c. Se paga, se acorta su duración y se repite. Termina cuando ya no cabe nada. Si c = 0, cuenta como razón infinita (siempre conviene).

#### Palanca 7A · «Que la heurística elija por mayor ahorro d, no por d/c» (Receta 3a)

```python
# ANTES (cuerpo de _mejor_razon)
    ci, cj, di, dj = ...
    ...                                        # (manejo de c = 0)
    if izquierda != derecha:
        return izquierda > derecha
    if di != dj:
        return di > dj
    return i < j
# DESPUÉS
    di, dj = etapas[i]["d"], etapas[j]["d"]
    if di != dj:
        return di > dj                         # 1. mayor d (ya no se mira c)
    return i < j                               # 2. menor índice
```

**Ejemplo resuelto:**
- En `dag_ramas` **no cambia**: sigue {B, A} con duración 8. B ya era el de mayor d (3). En el segundo paso A y D empatan en d = 2, y gana A por índice.
- En `dag_cadena_heuristica_falla` **sí cambia**:
  - Antes, la heurística aceleraba {1, 2} y quedaba en 120, contra el exacto {2, 3} con 60.
  - Después elige **{3, 2}** y llega a **60** con costo 50, **igual que el exacto**. Ese caso ya no sirve para mostrar que la heurística falla.

#### Palanca 7B · «En un empate total, que gane la de mayor índice» (Receta 3b)

```python
# ANTES (última línea de _mejor_razon)
    return i < j
# DESPUÉS
    return i > j
```

**Ejemplo resuelto** (lo armé y lo corrí): X → Y en fila, las dos con t = 5, c = 2, d = 2, y B = 2.
- Las dos tienen el mismo d/c (1) y el mismo d (2): empate total.
- Antes acelera **X**; después acelera **Y**. En los dos casos la duración pasa de 10 a 8.

#### Palanca 7C · «Que pueda acelerar etapas que no están en la ruta crítica»

```python
# ANTES
        candidatas = [i for i in ruta
# DESPUÉS
        candidatas = [i for i in range(n)
```

**Ejemplo resuelto** con `dag_ramas` (B = 4; el camino más largo es B → C → D = 11):
- **Paso 1:** ahora A también es candidata y tiene el mejor d/c (2). Se acelera A y quedan 3 pesos. **La duración sigue en 11**, porque A no estaba en la ruta crítica.
- **Paso 2:** se acelera B (d/c = 1,5) y queda 1 peso. Ahora dura **8**.
- **Paso 3:** C cuesta 3 y D cuesta 2. No cabe nada.
- Resultado **{A, B}** con duración **8**. Lo comprobé. Gastó plata en A sin ganar nada en ese momento: por eso la heurística original solo mira la ruta crítica.

**El exacto** (`dag_exacto`) prueba todos los subconjuntos como números binarios (`for s in range(1 << n)`). Para cada uno que cabe calcula la duración con `ruta_mas_larga`, y en un empate se queda con el más barato.

---

### Parada extra · Validación de la entrada — `lectura.validar_caso` (y `validar_auditoria`, `validar_dag`)

```python
    for campo in ("t", "c", "d"):
        if campo not in etapa:
            raise CasoInvalido(f"a la etapa {i} le falta '{campo}'")
    t = _entero_no_negativo(etapa["t"], ...)   # entero >= 0
    ...
    if d > t:
        raise CasoInvalido(f"en la etapa {i} no se cumple d <= t ({d} > {t})")
```

#### Palanca V · «Que ninguna etapa pueda costar más que el presupuesto»

```python
# DESPUÉS de las líneas de d > t, agregar:
        if c > presupuesto:
            raise CasoInvalido(f"en la etapa {i} el costo {c} es mayor que B = {presupuesto}")
```

**Ejemplo resuelto** con `borde_nada_cabe` (B = 2; costos 3 y 5):
- Antes: lo acepta y responde «acelerar [], 9 → 9».
- Después: **INVÁLIDO**, «en la etapa 1 el costo 3 es mayor que B = 2». Lo comprobé.
- El mensaje que escriban es el que aparece en la terminal y en la web. Para un campo nuevo completo, vean la Receta 7.

---

## Parte C. Protocolo para un cambio en vivo (cada vez, en este orden)

1. **Entender qué piden** y decirlo en voz alta: «esto cambia el criterio del voraz, o sea `_mejora`».
2. **Ubicar** con `Ctrl + Shift + F` → `def _mejora`, o la función de la parada que corresponda.
3. **Cambiar lo mínimo**: una o dos líneas. Guardar con `Ctrl + S`.
4. **Probar**, en este orden:
   - un caso pequeño, en la terminal y con el detalle, por ejemplo `python src/main.py pruebas/casos/auditoria_voraz_falla.json`;
   - `python src/verificar.py`;
   - la web: **reiniciar** el servidor (`Ctrl + C` y otra vez `python src/servidor.py`) y recargar con `Ctrl + F5`.
5. **Explicar lo que cambió**: «antes elegía Caro, Ana, Beto; ahora Caro, Beto, Ana, porque en el empate gana la de mayor índice».

**Qué esperar de `verificar.py` después de un cambio:** si el cambio altera resultados, **sí van a salir ✗** en los casos cuyo resultado esperado cambió. Eso **no** es un error del programa: los resultados esperados eran los del algoritmo original. Lo importante es:
- que salgan ✗ **solo** en los casos que deberían cambiar;
- que el programa **no se caiga**;
- que el ✗ de **conteo** («contado ≠ fórmula») aparezca solo si cambiaron el ciclo y no su copia con contadores.

**Para deshacer todo:** `git checkout -- src` (o `git restore src`).

**En sus ramas** (`rafael` / `isabela`), si el cambio quedó bien:

```
git add -A
git commit -m "Cambio en vivo: <qué se cambió>"
git push
```
