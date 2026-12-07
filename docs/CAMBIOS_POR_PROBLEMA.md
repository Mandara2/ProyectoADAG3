# Cambios rápidos, problema por problema

Cada ficha: **archivos que se modifican**, **por qué ahí**, **ANTES**, **DESPUÉS**, **argumento**, **línea por línea**, **resultado** y **si se ve en la web**.
Comprobar: `python src/main.py pruebas/casos/ejemplo_tres_etapas.json` y luego `python src/verificar.py`. Deshacer: `git checkout -- src`.

---

## ¿Un cambio se ve en la web?

La web (`src/servidor.py`) llama a **las mismas funciones** que la terminal. Por eso:

| Tipo de cambio | ¿Se ve en la web? |
|---|---|
| Cambia **cómo se resuelve** (tabla, reconstrucción, voraz, heurística…) | **Sí**: cambian el resultado, el paso a paso y el log. |
| Una **validación nueva** en `lectura.py` | **Sí**: sale la alerta roja con su mensaje. |
| Un **dato nuevo** en el resultado (sobrante, porcentaje…) | **No por sí solo.** Hay que mostrarlo en `main.py` (terminal), `bitacora.py` (log) o en la web. |
| Una **función nueva** que nadie llama | **No.** |

**Siempre, después de cambiar código:**
1. Reiniciar el servidor: `Ctrl + C` y otra vez `python src/servidor.py`. Si no, sigue corriendo el código viejo.
2. Recargar la página con `Ctrl + F5`.

**Ojo con los textos:** algunas explicaciones de la web y del log están escritas a mano, por ejemplo «empate: menor índice». Si cambian una regla, el resultado cambia, pero ese texto puede seguir diciendo la regla vieja. Búsquenlo con `Ctrl + Shift + F` y corríjanlo si alcanza el tiempo.

---

# Etapa 1 · Acelerar (mochila)

**Ejemplo:** B = 10 y etapas (t, c, d) = (8, 4, 3), (5, 3, 2) y (9, 5, 4). Resultado actual: **{1, 3}**, costo 9, ahorro 7, **22 → 15**.

**Archivos de esta etapa:**
- `src/aceleracion.py`: `llenar_tabla` (la decisión), `reconstruir` (cuáles se eligieron) y `resolver` (lo que se reporta).
- `src/lectura.py`: `validar_caso` (qué datos se aceptan).

**Copias:** si tocan `llenar_tabla` o `reconstruir`, hagan el mismo cambio en `contar_por_linea` y `resolver_dos_filas` (también en `aceleracion.py`).

---

### M1 · «Solo se aceleran etapas que ahorren al menos 4»
**Archivos:** `src/aceleracion.py` → `llenar_tabla`, más la misma línea en `contar_por_linea` y `resolver_dos_filas`.
**Por qué ahí:** esa línea decide quién se puede acelerar.
```python
# ANTES
            if c <= b and dp[i - 1][b - c] + d > dp[i][b]:
# DESPUÉS
            if d >= 4 and c <= b and dp[i - 1][b - c] + d > dp[i][b]:
```
**Argumento:** La tabla prueba, casilla por casilla, si conviene acelerar la etapa. Con la condición nueva, una etapa que ahorra menos de 4 nunca pasa el `if`: su fila queda igual a la de arriba, como si no existiera. Las demás siguen compitiendo igual, así que la tabla sigue dando el mejor ahorro entre las etapas permitidas. La reconstrucción no se toca: compara con la fila de arriba, y en las filas prohibidas nunca encuentra diferencia.
**Línea por línea:**
- `d >= 4 and …`: se agrega al inicio del `if`. Si la etapa ahorra menos de 4, la condición es falsa y Python ni revisa el resto; la casilla se queda con lo de arriba, es decir, «no acelerar».
- El resto de la línea (`c <= b and dp[i - 1][b - c] + d > dp[i][b]`) no cambia: sigue pidiendo que la etapa quepa y que mejore.
**Resultado:** {1, 3}, 22 → 15 ⟶ **{3}**, costo 5, **22 → 18**.
**¿Se ve en la web?** Sí. Cambia el resultado en la pestaña Acelerar (la tabla y la reconstrucción).

### M2 · «Las etapas que cuestan 0 no se pueden acelerar»
**Archivos:** `src/aceleracion.py` → `llenar_tabla`, más sus copias.
**Por qué ahí:** otra regla de quién se puede acelerar.
```python
# ANTES
            if c <= b and dp[i - 1][b - c] + d > dp[i][b]:
# DESPUÉS
            if c > 0 and c <= b and dp[i - 1][b - c] + d > dp[i][b]:
```
**Argumento:** Una etapa de costo 0 es «ahorro gratis»: con cualquier plata, incluso 0, pasaba el `c <= b`. Al exigir `c > 0`, esa etapa nunca entra a la opción «acelerar» y su fila copia la de arriba. Es la misma idea que M1: una regla de quién puede se agrega como una condición más del `if`, sin tocar el resto.
**Línea por línea:**
- `c > 0 and …`: se agrega al inicio del `if`. Si la etapa cuesta 0, la condición es falsa y no se acelera.
- `c <= b and …`: igual que antes, que quepa y que mejore.
**Resultado** con `borde_costo_cero.json`: 9 → 7 ⟶ **9 → 9**.
**¿Se ve en la web?** Sí, cambia el resultado.

### M3 · «Acelerar cuesta la mitad»
**Archivos:** `src/aceleracion.py` → `resolver`.
**Por qué ahí:** el costo se usa en la tabla, en la reconstrucción y en el costo usado. Si se cambian los datos una vez al inicio, los tres quedan bien.
```python
# ANTES
def resolver(etapas, presupuesto):
    """Resuelve el caso y devuelve el resultado con su traza."""
    dp = llenar_tabla(etapas, presupuesto)
# DESPUÉS
def resolver(etapas, presupuesto):
    """Resuelve el caso y devuelve el resultado con su traza."""
    etapas = [{**e, "c": e["c"] // 2} for e in etapas]
    dp = llenar_tabla(etapas, presupuesto)
```
**Argumento:** Un descuento no cambia el problema, cambia los datos. Si se reducen los costos una sola vez, la tabla, la reconstrucción (que descuenta `c` de la plata) y el costo usado trabajan todos con el costo nuevo, y quedan coherentes entre sí. Si se cambiara el costo solo dentro de `llenar_tabla`, la reconstrucción restaría el costo completo y elegiría etapas equivocadas. Se usa `// 2` para que los costos sigan siendo enteros, porque la tabla tiene una columna por cada peso.
**Línea por línea:**
- `etapas = [ … for e in etapas]`: crea una lista nueva de etapas, una por cada etapa original.
- `{**e, …}`: copia la etapa con todos sus campos (t, c, d…), sin modificar la original.
- `"c": e["c"] // 2`: dentro de la copia reemplaza el costo por su mitad entera (`//` divide y redondea hacia abajo).
- `dp = llenar_tabla(etapas, presupuesto)`: no cambia, pero ahora recibe las etapas con el costo nuevo, y lo mismo pasa con todo lo que sigue en `resolver`.
**Resultado:** {1, 3}, 22 → 15 ⟶ **{1, 2, 3}**, costo 5, **22 → 13**.
**¿Se ve en la web?** Sí, cambia el resultado. La tabla de datos de la web sigue mostrando los costos originales del archivo.

### M4 · «Una etapa se puede acelerar varias veces»
**Archivos:** `src/aceleracion.py` → `llenar_tabla` **y** `reconstruir`.
**Por qué ahí:** en la tabla, acelerar debe mirar la **misma fila**, porque la etapa ya pudo usarse. En la reconstrucción hay que **quedarse** en la etapa si se aceleró.
```python
# ANTES (llenar_tabla)
        for b in range(presupuesto + 1):
            dp[i][b] = dp[i - 1][b]
            if c <= b and dp[i - 1][b - c] + d > dp[i][b]:
                dp[i][b] = dp[i - 1][b - c] + d
# DESPUÉS (llenar_tabla)
        fila = dp[i] if c > 0 else dp[i - 1]
        for b in range(presupuesto + 1):
            dp[i][b] = dp[i - 1][b]
            if c <= b and fila[b - c] + d > dp[i][b]:
                dp[i][b] = fila[b - c] + d
```
```python
# ANTES (reconstruir)
    for i in range(len(etapas), 0, -1):
        ...
        paso["presupuesto_restante"] = b
        pasos.append(paso)
# DESPUÉS (reconstruir)
    i = len(etapas)
    while i > 0:
        ...
        paso["presupuesto_restante"] = b
        pasos.append(paso)
        if not acelerar or etapas[i - 1]["c"] == 0:
            i -= 1
```
**Argumento:** En la mochila 0/1, «acelerar» mira la fila de arriba porque esa fila representa «sin esta etapa»: así cada etapa se usa una vez. Si se puede repetir, debe mirar su propia fila, que ya incluye la posibilidad de haberla usado antes: es la mochila ilimitada. Con costo 0 se sigue mirando arriba, porque repetir una etapa gratis daría un ahorro infinito. La reconstrucción tiene que seguir la misma lógica: si se aceleró, se queda en la misma etapa para ver si se aceleró otra vez; solo baja cuando ya no la aceleró.
**Línea por línea:**
- `fila = dp[i] if c > 0 else dp[i - 1]`: elige de qué fila leer al acelerar. Si la etapa cuesta algo, se lee la misma fila i (se puede repetir); si cuesta 0, la de arriba (una sola vez).
- `if c <= b and fila[b - c] + d > dp[i][b]:`: igual que antes, pero con `fila` en lugar de `dp[i - 1]`.
- `dp[i][b] = fila[b - c] + d`: guarda el valor de acelerar leído de esa misma fila.
- `i = len(etapas)`: la reconstrucción empieza en la última etapa. Reemplaza al `for`, porque ahora no siempre se baja de fila.
- `while i > 0:`: repite mientras queden etapas por revisar.
- `if not acelerar or etapas[i - 1]["c"] == 0:`: decide si se baja de fila. Se baja si no se aceleró (ya no hay más que sacar de esa etapa) o si cuesta 0 (se usa una sola vez).
- `i -= 1`: pasa a la etapa anterior. Si se aceleró una etapa con costo, no se ejecuta, y en la siguiente vuelta se vuelve a mirar la misma etapa.
**Resultado:** {1, 3}, 22 → 15 ⟶ **{3, 3}**, costo 10, **22 → 14**.
**¿Se ve en la web?** Sí, cambia el resultado.

### M5 · «Si acelerar o no da lo mismo, prefieran acelerar»
**Archivos:** `src/aceleracion.py` → `reconstruir`, más la misma idea en `contar_por_linea` y `resolver_dos_filas`.
**Por qué ahí:** en un empate la tabla guarda el mismo número; quién se elige lo decide la reconstrucción.
```python
# ANTES
        acelerar = con_i != sin_i
# DESPUÉS
        c, d = etapas[i - 1]["c"], etapas[i - 1]["d"]
        acelerar = c <= b and dp[i - 1][b - c] + d >= con_i
```
**Argumento:** Hoy una etapa cuenta como elegida solo si mejora estrictamente: si la casilla es igual a la de arriba, no se acelera. En un empate la tabla tiene el mismo número con las dos decisiones, así que cambiar `>` por `>=` en la tabla no cambia nada. La pregunta correcta se hace al reconstruir: ¿acelerarla da al menos lo mismo que tengo? Si sí y cabe, se acelera. El `c <= b` es obligatorio para no gastar plata que no hay.
**Línea por línea:**
- `c, d = etapas[i - 1]["c"], etapas[i - 1]["d"]`: toma el costo y el ahorro de la etapa i (en la lista empieza en 0, por eso `i - 1`).
- `c <= b`: la etapa tiene que caber en la plata que queda; si no, no se puede acelerar.
- `dp[i - 1][b - c] + d`: lo que daría acelerarla: lo mejor sin ella con la plata que sobra, más su ahorro.
- `>= con_i`: si eso da por lo menos lo mismo que la casilla actual, se acelera. El `>=` es lo que hace que en un empate se elija acelerar.
**Resultado** con B = 5, etapa 1 = (5, 1, 0) y etapa 2 = (8, 4, 3): {2}, costo 4 ⟶ **{1, 2}**, costo 5. El ahorro sigue en 3.
**¿Se ve en la web?** Sí, cambia el resultado (solo se nota en casos con empates).

### M6 · «Reporten cuánta plata sobró»
**Archivos:** `src/aceleracion.py` → `resolver`.
**Por qué ahí:** es un dato nuevo del resultado; el algoritmo no cambia.
```python
# ANTES
        "costo_usado": costo_usado,
# DESPUÉS
        "costo_usado": costo_usado,
        "sobrante": presupuesto - costo_usado,
```
**Argumento:** El algoritmo ya sabe lo que costó lo elegido (`costo_usado`) y cuánto había (`presupuesto`). El sobrante es la resta y no requiere tocar la tabla. Es la misma plata que queda al final de la reconstrucción.
**Línea por línea:**
- `"sobrante": presupuesto - costo_usado,`: agrega una clave nueva al diccionario del resultado. Vale lo que había menos lo que se gastó en las etapas elegidas.
**Resultado:** aparece `sobrante` = **1**.
**¿Se ve en la web?** No por sí solo: el dato se calcula, pero la terminal, el log y la web solo muestran lo que sus vistas leen. Para verlo hay que agregarlo en `main.py`, `bitacora.py` o la web (Receta 8 de `GUIA_CAMBIOS.md`).

### M7 · «Reporten el porcentaje de tiempo ahorrado»
**Archivos:** `src/aceleracion.py` → `resolver`.
**Por qué ahí:** dato nuevo del resultado.
```python
# ANTES
        "duracion_final": duracion_original - reduccion,
# DESPUÉS
        "duracion_final": duracion_original - reduccion,
        "porcentaje_ahorro": round(100 * reduccion / duracion_original, 1) if duracion_original else 0,
```
**Argumento:** Es una cuenta sobre datos que el resultado ya tiene: lo ahorrado y la duración original. Se protege la división para cuando la duración original es 0. No cambia ninguna decisión, solo se reporta.
**Línea por línea:**
- `"porcentaje_ahorro":`: clave nueva del resultado.
- `round(100 * reduccion / duracion_original, 1)`: lo ahorrado como porcentaje de la duración original, redondeado a 1 decimal.
- `if duracion_original else 0`: si la duración original es 0, devuelve 0 para no dividir entre cero.
**Resultado:** aparece `porcentaje_ahorro` = **31,8** (7 de 22).
**¿Se ve en la web?** No por sí solo (igual que M6).

### M8 · «Muestren cuánto dura cada etapa al final»
**Archivos:** `src/aceleracion.py` → `resolver`.
**Por qué ahí:** dato nuevo, calculado con las etapas aceleradas.
```python
# ANTES
        "duracion_final": duracion_original - reduccion,
# DESPUÉS
        "duracion_final": duracion_original - reduccion,
        "duraciones_finales": [e["t"] - e["d"] if (k + 1) in aceleradas else e["t"]
                               for k, e in enumerate(etapas)],
```
**Argumento:** La reconstrucción ya dio qué etapas se aceleraron. Una etapa acelerada dura t − d y una no acelerada dura t. La suma de esta lista es la duración final, así que sirve de comprobación.
**Línea por línea:**
- `"duraciones_finales":`: clave nueva del resultado.
- `for k, e in enumerate(etapas)`: recorre las etapas; `k` es su posición desde 0 y `e` la etapa.
- `(k + 1) in aceleradas`: las etapas aceleradas están numeradas desde 1, por eso se suma 1.
- `e["t"] - e["d"] if … else e["t"]`: si se aceleró dura t − d; si no, sigue durando t.
**Resultado:** aparece `duraciones_finales` = **[5, 5, 5]**, que suman 15.
**¿Se ve en la web?** No por sí solo (igual que M6).

### M9 · «Reservar siempre 2 pesos que no se pueden gastar»
**Archivos:** `src/aceleracion.py` → `resolver`.
**Por qué ahí:** el algoritmo no cambia; cambia con cuánta plata se llena y se lee la tabla.
```python
# ANTES
    dp = llenar_tabla(etapas, presupuesto)
    aceleradas, pasos = reconstruir(dp, etapas, presupuesto)
    ...
    reduccion = dp[len(etapas)][presupuesto]
# DESPUÉS
    disponible = max(presupuesto - 2, 0)
    dp = llenar_tabla(etapas, disponible)
    aceleradas, pasos = reconstruir(dp, etapas, disponible)
    ...
    reduccion = dp[len(etapas)][disponible]
```
**Argumento:** La reserva no cambia cómo se decide, solo cuánta plata hay para decidir. Por eso se llena la tabla con la plata disponible y se lee y reconstruye en esa misma columna. Si se llenara con todo el presupuesto pero se leyera en otra columna, el ahorro y las etapas no cuadrarían. El `max(…, 0)` evita una plata negativa.
**Línea por línea:**
- `disponible = max(presupuesto - 2, 0)`: la plata que se puede usar es el presupuesto menos la reserva, y nunca menos de 0.
- `dp = llenar_tabla(etapas, disponible)`: la tabla se llena solo hasta la plata disponible.
- `reconstruir(dp, etapas, disponible)`: se reconstruye desde esa misma columna.
- `reduccion = dp[len(etapas)][disponible]`: el ahorro se lee en la última fila y en esa columna. Si se dejara `[presupuesto]`, se saldría de la tabla, que ahora es más corta.
**Resultado:** {1, 3}, 22 → 15 ⟶ **{2, 3}**, costo 8, **22 → 16**.
**¿Se ve en la web?** Sí, cambia el resultado.

### M10 · «El costo mínimo para ahorrar al menos R»
**Archivos:** `src/aceleracion.py` → función **nueva**, debajo de `llenar_tabla`.
**Por qué así:** la última fila ya dice cuánto se ahorra con cada plata, y nunca baja. La primera columna que llega a R es el mínimo.
```python
# ANTES
(no existe)
# DESPUÉS
def costo_minimo_para_ahorro(etapas, ahorro):
    presupuesto = sum(e["c"] for e in etapas)
    fila = llenar_tabla(etapas, presupuesto)[len(etapas)]
    for b, valor in enumerate(fila):
        if valor >= ahorro:
            return b
    return None
```
**Argumento:** Cada casilla de la última fila responde «con b pesos, ¿cuánto es lo máximo que ahorro?», y esa fila nunca baja al tener más plata. Entonces la primera columna que llega a R es la plata mínima para lograrlo: con un peso menos no se alcanzaba. Se llena con la suma de todos los costos, que alcanza para acelerar todo, así que si ni ahí se llega, es imposible.
**Línea por línea:**
- `def costo_minimo_para_ahorro(etapas, ahorro):`: función nueva; recibe las etapas y el ahorro que se quiere lograr (R).
- `presupuesto = sum(e["c"] for e in etapas)`: suma todos los costos; con esa plata se puede acelerar todo.
- `fila = llenar_tabla(etapas, presupuesto)[len(etapas)]`: llena la tabla y se queda con la última fila (todas las etapas).
- `for b, valor in enumerate(fila):`: recorre la fila de izquierda a derecha; `b` es la plata y `valor` el mejor ahorro con esa plata.
- `if valor >= ahorro: return b`: la primera columna que llega a R es la plata mínima.
- `return None`: si ninguna columna llega, ni acelerando todo se logra.
**Resultado:** R = 4 → **5** · R = 7 → **9** · R = 10 → **None**.
**¿Se ve en la web?** No: es una función nueva que nadie llama todavía. Se prueba desde Python o con una prueba nueva.

### M11 · «Si una etapa cuesta más que el presupuesto, el caso es inválido»
**Archivos:** `src/lectura.py` → `validar_caso`.
**Por qué ahí:** es una regla de qué datos se aceptan. El mensaje es el que ve el usuario.
```python
# ANTES
        if d > t:
            raise CasoInvalido(f"en la etapa {i} no se cumple d <= t ({d} > {t})")
        etapas.append({"t": t, "c": c, "d": d})
# DESPUÉS
        if d > t:
            raise CasoInvalido(f"en la etapa {i} no se cumple d <= t ({d} > {t})")
        if c > presupuesto:
            raise CasoInvalido(f"en la etapa {i} el costo {c} es mayor que B = {presupuesto}")
        etapas.append({"t": t, "c": c, "d": d})
```
**Argumento:** Validar no es resolver: el caso se rechaza antes de llegar al algoritmo, con un mensaje claro. Se pone en `lectura.py` porque es el único archivo que conoce los datos de entrada; así aplica igual en la terminal, en la web y en los lotes. Va después de leer `c`, que es cuando ya se puede comparar con B.
**Línea por línea:**
- `if c > presupuesto:`: revisa si la etapa cuesta más que todo el presupuesto. Va aquí porque `c` y `presupuesto` ya se leyeron y validaron.
- `raise CasoInvalido(f"…")`: detiene la lectura del caso y manda el mensaje. La terminal y la web lo muestran como INVÁLIDO. La `f` permite meter los valores `{i}`, `{c}` y `{presupuesto}` en el texto.
**Resultado** con `borde_nada_cabe.json`: 9 → 9 ⟶ **INVÁLIDO**, «en la etapa 1 el costo 3 es mayor que B = 2».
**¿Se ve en la web?** Sí: la web muestra la alerta roja con ese mensaje al subir o ingresar el caso.

### M12 · «El presupuesto no puede ser 0»
**Archivos:** `src/lectura.py` → `validar_caso`.
**Por qué ahí:** otra regla de qué datos se aceptan.
```python
# ANTES
    presupuesto = _entero_no_negativo(datos["B"], "B")
# DESPUÉS
    presupuesto = _entero_no_negativo(datos["B"], "B")
    if presupuesto == 0:
        raise CasoInvalido("el presupuesto B debe ser mayor que 0")
```
**Argumento:** Igual que M11: es una regla sobre los datos, y va justo después de leer B, que es cuando ya se puede revisar. El mensaje que se escribe es el que ve el usuario.
**Línea por línea:**
- `if presupuesto == 0:`: revisa B justo después de leerlo.
- `raise CasoInvalido("…")`: rechaza el caso con ese mensaje.
**Resultado** con `borde_presupuesto_cero.json`: 9 → 9 ⟶ **INVÁLIDO**.
**¿Se ve en la web?** Sí, la alerta roja con el mensaje.

---

## ¿Dónde va un cambio de Acelerar que no está aquí?

| El cambio es sobre… | Archivo → función |
|---|---|
| qué datos se aceptan | `lectura.py` → `validar_caso` |
| los datos antes de resolver (descuentos, reservas) | `aceleracion.py` → inicio de `resolver` |
| quién se puede acelerar | `aceleracion.py` → `llenar_tabla` (el `if`) |
| cuánto vale acelerar, o si se repite | `aceleracion.py` → `llenar_tabla` (la suma) |
| cuáles se eligen, o los empates | `aceleracion.py` → `reconstruir` (`acelerar = …`) |
| un dato nuevo en el resultado | `aceleracion.py` → `return` de `resolver` |
| una pregunta nueva sobre la misma tabla | `aceleracion.py` → función nueva |

«Máximo k etapas aceleradas» **no** es un cambio de una línea: la tabla necesita otra dimensión, DP[i][b][j], con TIEMPO n·B·k.

---

# Etapa 2 · Auditar (voraz de cobertura)

**Ejemplo (`auditoria_voraz_falla.json`):** categorías S, P, F, A, T y L. Ana cubre S, P, F; Beto cubre A, T, L; Caro cubre S, P, A, T.
Resultado actual: el voraz elige **Caro, Ana, Beto** (3); el mínimo es 2 (Ana y Beto).

**Archivo de esta etapa:** `src/auditoria.py`.
- `_mejora`: **quién gana** en cada vuelta (criterio y desempate).
- `_voraz`: el ciclo (qué falta, qué se elige, qué se marca) y lo que devuelve.
- `factibilidad`: si cada categoría la cubre alguien.

**Copias:** si cambian el ciclo de `_voraz`, hagan el mismo cambio en `_contar`. Si solo cambian `_mejora`, no hace falta, porque las dos la usan.

Comprobar: `python src/main.py pruebas/casos/auditoria_voraz_falla.json`.

### A1 · «Si dos interacciones empatan, gana la de mayor índice»
**Archivos:** `src/auditoria.py` → `_mejora`.
**Por qué ahí:** `_mejora` decide quién gana. Hoy, con `>` estricto y recorriendo de la primera a la última, en un empate se queda la primera.
```python
# ANTES
    if not ponderado:
        return aporte > mejor_aporte
# DESPUÉS
    if not ponderado:
        return aporte >= mejor_aporte and aporte > 0
```
**Argumento:** con `>=`, una interacción que empata reemplaza a la mejor actual. Como se recorre de la primera a la última, la que queda al final es la de mayor índice. El criterio principal no cambia: sigue ganando la que cubre más categorías nuevas. Solo cambia quién gana cuando empatan.
**Línea por línea:**
- `aporte >= mejor_aporte`: gana si cubre **igual o más** categorías nuevas que la mejor actual. El `=` hace que la última de las empatadas sea la que se quede.
- `and aporte > 0`: no deja elegir una interacción que no aporta nada nuevo.
**Resultado:** Caro, Ana, Beto ⟶ **Caro, Beto, Ana**. En la vuelta 2 Ana y Beto empatan (1 nueva cada una) y ahora gana Beto. Lo comprobamos.
**¿Se ve en la web?** Sí, cambian el resultado y el paso a paso. El texto «empate: menor índice» de la traza puede seguir con la regla vieja.

### A2 · «Reporten cuántas categorías nuevas aportó cada interacción elegida»
**Archivos:** `src/auditoria.py` → `_voraz`.
**Por qué ahí:** en cada vuelta el ciclo ya calcula `mejor_aporte`, que es lo que aportó la elegida. Solo hay que guardarlo y devolverlo.
```python
# ANTES
    elegidas = []
    ...
        elegida[mejor] = True                  # línea 16
        elegidas.append(mejor)
    ...
    return {                                   # línea 20
        "elegidas": [interacciones[j]["id"] for j in elegidas],
# DESPUÉS
    elegidas = []
    aportes_elegidas = []
    ...
        elegida[mejor] = True                  # línea 16
        elegidas.append(mejor)
        aportes_elegidas.append(mejor_aporte)
    ...
    return {                                   # línea 20
        "elegidas": [interacciones[j]["id"] for j in elegidas],
        "aportes": aportes_elegidas,
```
**Argumento:** el voraz decide por el aporte, así que reportarlo muestra **por qué** eligió en ese orden. Los aportes van bajando, porque cada vez quedan menos categorías por cubrir, y siempre suman el total de categorías.
**Línea por línea:**
- `aportes_elegidas = []`: lista vacía donde se guarda el aporte de cada elegida.
- `aportes_elegidas.append(mejor_aporte)`: en cada vuelta guarda cuántas categorías nuevas cubrió la elegida.
- `"aportes": aportes_elegidas,`: devuelve esa lista en el resultado.
**Resultado:** aparece `aportes` = **[4, 1, 1]**: Caro cubre 4 nuevas, Ana 1 (F) y Beto 1 (L). Suman 6, las 6 categorías.
**¿Se ve en la web?** No por sí solo, porque es un dato nuevo. Hay que mostrarlo en `bitacora.py` o en la web.

### A3 · «Cada categoría tiene que quedar cubierta por 2 interacciones distintas»
**Archivos:** `src/auditoria.py` → `factibilidad`, `_voraz`, `_contar` y las fuerzas brutas (Receta 6 de `GUIA_CAMBIOS.md`, que es la más larga).
**Por qué ahí:** hoy cada categoría está «falta / no falta». Ahora hay que contar **cuántas veces le falta**.
```python
# ANTES (_voraz)
    faltan = len(categorias)                   # línea 1
    ...
        falta[c] = True                        # líneas 2-3
    ...
                falta[c] = False               # línea 19
# DESPUÉS (_voraz, y lo mismo en _contar)
    faltan = 2 * len(categorias)
    ...
        falta[c] = 2
    ...
                falta[c] -= 1
```
```python
# ANTES (factibilidad)
        cubierta[c] = False
    ...
            cubierta[c] = True
    ...
        if not cubierta[c]:
# DESPUÉS (factibilidad)
        cubierta[c] = 0
    ...
            cubierta[c] += 1
    ...
        if cubierta[c] < 2:
```
**Argumento:** el voraz sigue igual (la que más aporta), pero «cubrir» ahora significa bajar un contador de 2 a 0. La línea `if falta[c]: aporte += 1` no cambia: una categoría que todavía necesita 1 o 2 coberturas sigue sumando 1. Factibilidad también cuenta, porque si una categoría solo la cubre una interacción, no hay solución. Las fuerzas brutas comprueban «cubre todo» con un OR de bits, que solo dice «al menos una vez»; por eso también se cambian (Receta 6).
**Línea por línea:**
- `faltan = 2 * len(categorias)`: el total de coberturas pendientes; cada categoría necesita 2.
- `falta[c] = 2`: cada categoría empieza necesitando 2 coberturas.
- `falta[c] -= 1`: al elegir una interacción que la cubre, le falta una menos. Cuando llega a 0, ya no cuenta como nueva.
- `cubierta[c] = 0` y `cubierta[c] += 1`: factibilidad cuenta cuántas interacciones cubren cada categoría.
- `if cubierta[c] < 2:`: si menos de 2 la cubren, esa categoría queda en la lista de faltantes y el caso no es factible.
**Resultado:** categorías S, P, F; I1 = {S, P, F}, I2 = {S, P}, I3 = {F}, I4 = {S, P, F}.
- Vuelta 1: I1 aporta 3.
- Vuelta 2: I4 aporta 3, I2 aporta 2 e I3 aporta 1.
- Resultado: **I1, I4**.
**¿Se ve en la web?** Sí, cambia el resultado. Los casos donde alguna categoría la cubre una sola interacción pasan a NO FACTIBLE.

---

# Etapa 3 · Ponderada (voraz con costos)

**Ejemplo (`ponderada_voraz_falla.json`):** categorías S, P, F, A. X cubre las 4 y cuesta 44; Y cubre S, P, F y cuesta 30; W cubre A y cuesta 15.
Resultado actual: **Y, W**, que cuesta 45 (Y va primero porque 30/3 = 10 < 44/4 = 11). El mínimo es X, por 44.

**Archivo:** `src/auditoria.py` → `_mejora` (la rama con costos) y `_empata`, que solo afecta el texto de la traza.
Comprobar: `python src/main.py pruebas/casos/ponderada_voraz_falla.json`.

### P1 · «Que elija la más barata, sin dividir por las categorías nuevas»
**Archivos:** `src/auditoria.py` → `_mejora` y `_empata`.
**Por qué ahí:** el criterio con costos está en esa línea.
```python
# ANTES (_mejora)
        or interacciones[j]["costo"] * mejor_aporte < interacciones[mejor]["costo"] * aporte
# DESPUÉS (_mejora)
        or interacciones[j]["costo"] < interacciones[mejor]["costo"]
```
```python
# ANTES (_empata, última línea)
    return interacciones[j]["costo"] * mejor_aporte == interacciones[mejor]["costo"] * aporte
# DESPUÉS
    return interacciones[j]["costo"] == interacciones[mejor]["costo"]
```
**Argumento:** antes se comparaba el precio por categoría nueva, como el precio por kilo. Ahora se compara el precio total, entre las que aportan algo; el `aporte > 0` que ya está en la función evita elegir una inútil. Hay que decir que **se pierde la garantía H(d)**: la prueba de la cota en 300 casos falla con «4 not less than or equal to 11/3». Ese fallo es esperado, porque la garantía se demostró para costo/nuevas.
**Línea por línea:**
- `interacciones[j]["costo"] < interacciones[mejor]["costo"]`: gana la interacción j si es más barata que la mejor actual; ya no se mira cuántas cubre.
- En `_empata`, `==` con los costos: marca empate cuando cuestan lo mismo (solo para el texto de la traza).
**Resultado:** Y, W ⟶ **W, Y**. Primero la más barata que aporta (W, 15) y luego Y (30). El total sigue en 45. Lo comprobamos. En `ponderada_ejemplo` el orden pasa de I2, I3, I5 a I5, I2, I3, con el mismo costo, 5.
**¿Se ve en la web?** Sí, cambian el orden y el paso a paso.

### P2 · «Que penalice más a las que cubren poco: costo ÷ nuevas²»
**Archivos:** `src/auditoria.py` → `_mejora` y `_empata`.
**Por qué ahí:** es otra razón dentro del mismo criterio.
```python
# ANTES
        or interacciones[j]["costo"] * mejor_aporte < interacciones[mejor]["costo"] * aporte
# DESPUÉS
        or interacciones[j]["costo"] * mejor_aporte ** 2 < interacciones[mejor]["costo"] * aporte ** 2
```
(Y la misma expresión con `==` en `_empata`.)
**Argumento:** se quiere comparar `costo_j / aporte_j²` contra `costo_mejor / aporte_mejor²`. Nunca dividimos: multiplicamos en cruz, que da lo mismo porque los denominadores son positivos, y así no hay decimales. Elevar al cuadrado premia mucho a las que cubren varias categorías a la vez.
**Línea por línea:**
- `interacciones[j]["costo"] * mejor_aporte ** 2`: el costo de j por el cuadrado del aporte de la mejor actual (multiplicar en cruz).
- `< interacciones[mejor]["costo"] * aporte ** 2`: contra el costo de la mejor por el cuadrado del aporte de j. Si la izquierda es menor, j tiene menor costo/nuevas² y gana.
**Resultado:** X: 44/16 = 2,75. Y: 30/9 ≈ 3,33. Ahora gana **X**: auditoría X, costo **44**, que es el óptimo.
**¿Se ve en la web?** Sí. También cambia el **Presupuesto conjunto**, porque usa este mismo voraz.

### P3 · «Si dos empatan en costo/nuevas, gana la de mayor índice»
**Archivos:** `src/auditoria.py` → `_mejora`.
**Por qué ahí:** igual que A1, pero en la rama con costos.
```python
# ANTES
        or interacciones[j]["costo"] * mejor_aporte < interacciones[mejor]["costo"] * aporte
# DESPUÉS
        or interacciones[j]["costo"] * mejor_aporte <= interacciones[mejor]["costo"] * aporte
```
**Argumento:** con `<=`, la que empata reemplaza a la anterior, así que se queda la última, la de mayor índice. Sigue protegido el `aporte > 0` de la misma línea.
**Línea por línea:**
- `<=` en vez de `<`: si j tiene la misma razón costo/nuevas que la mejor, ahora también gana.
**Resultado:** categorías S, P; I1 = {S} cuesta 2; I2 = {P} cuesta 2. Las dos tienen razón 2/1.
- Antes: I1, I2.
- Después: **I2, I1**. El costo es el mismo, 4.
**¿Se ve en la web?** Sí, en casos con empates.

---

# Etapa 4 · Presupuesto conjunto

**Ejemplo (`combinado_con_perdida.json`):** B = 50; la auditoría de la Etapa 3; etapas (t, c, d) = (10, 6, 6), (8, 5, 4) y (7, 1, 1).
Resultado actual:
- **Exacta:** audita por 44, sobran 6, acelera {1}, 25 → 19.
- **Voraz:** audita por 45, sobran 5, acelera {2}, 25 → 21.
- **Pérdida 2.**

**Archivo:** `src/combinado.py`.
- `_exacta` y `_voraz`: cómo se audita y si cabe.
- `_aceleracion`: cuánto sobra y la mochila con eso.
- `comparar`: la pérdida.

**Recuerden:** esta pestaña reutiliza la mochila y el voraz ponderado. Un cambio en las Etapas 1 o 3 también cambia esta.
Comprobar: `python src/main.py pruebas/casos/combinado_con_perdida.json`.

### C1 · «Dejen siempre una reserva de 1 peso sin gastar»
**Archivos:** `src/combinado.py` → arriba del archivo, `_aceleracion`, `_exacta`, `_voraz` y `comparar`.
**Por qué ahí:** lo que sobra se calcula en `_aceleracion`, la condición de «cabe» está en `_exacta` y `_voraz`, y la pérdida se calcula aparte en `comparar`.
```python
# ANTES (arriba de _aceleracion)
(no existe)
# DESPUÉS
RESERVA = 1
```
```python
# ANTES (_aceleracion)
    sobra = caso["B"] - gasto_auditoria
# DESPUÉS
    sobra = caso["B"] - gasto_auditoria - RESERVA
```
```python
# ANTES (en _exacta y en _voraz)
    if a > caso["B"]:
# DESPUÉS
    if a + RESERVA > caso["B"]:
```
```python
# ANTES (comparar)
        salida["perdida"] = fila[B - a] - fila[B - voraz["a"]]
# DESPUÉS
        salida["perdida"] = exacta["reduccion"] - voraz["reduccion"]
```
**Argumento:** la reserva es plata que no se puede usar, así que se resta de lo que sobra para acelerar. Si la auditoría más la reserva no caben en B, el caso es infactible, porque si no, lo que sobra quedaría negativo. La pérdida se calculaba leyendo la tabla con B − a, sin la reserva. Por eso se cambia a la diferencia de ahorros que ya calcularon `_exacta` y `_voraz`, que sí la tienen en cuenta.
**Línea por línea:**
- `RESERVA = 1`: una constante con el valor de la reserva; si la cambian, cambia en todos lados.
- `sobra = caso["B"] - gasto_auditoria - RESERVA`: lo que queda para acelerar descuenta también la reserva.
- `if a + RESERVA > caso["B"]:`: si la auditoría más la reserva superan B, el caso es infactible.
- `salida["perdida"] = exacta["reduccion"] - voraz["reduccion"]`: la pérdida es lo que ahorra la exacta menos lo que ahorra la voraz.
**Resultado** (lo comprobamos):

| | Sobra antes | Acelera | Duración | Sobra después | Acelera | Duración |
|---|---|---|---|---|---|---|
| Exacta (44) | 6 | {1} | 19 | **5** | **{2}** | **21** |
| Voraz (45) | 5 | {2} | 21 | **4** | **{3}** | **24** |
| Pérdida | | | 2 | | | **3** |

Si solo cambian `_aceleracion`, las duraciones salen bien pero la pérdida sigue diciendo 2.
**¿Se ve en la web?** Sí. La «pérdida máxima teórica» de `comparar` también usa B − a; si la piden exacta, apliquen ahí la misma reserva.

### C2 · «Reporten cuánto pagó de más el voraz en la auditoría»
**Archivos:** `src/combinado.py` → `comparar`.
**Por qué ahí:** `comparar` es la función que tiene las dos auditorías, la exacta y la voraz.
```python
# ANTES
    if voraz["estado"] == "ok":
        salida["perdida"] = fila[B - a] - fila[B - voraz["a"]]
# DESPUÉS
    if voraz["estado"] == "ok":
        salida["perdida"] = fila[B - a] - fila[B - voraz["a"]]
        salida["sobrecosto"] = voraz["a"] - exacta["a"]
```
**Argumento:** la pérdida existe **porque** el voraz audita más caro. Reportar ese sobrecosto explica de dónde sale. Solo se calcula cuando el voraz pudo auditar (`estado == "ok"`).
**Línea por línea:**
- `salida["sobrecosto"] = voraz["a"] - exacta["a"]`: lo que costó la auditoría del voraz menos lo que costó la más barata.
**Resultado:** `sobrecosto` = **1** (45 − 44). Ese peso de más es el que hace que la etapa 1 ya no quepa.
**¿Se ve en la web?** No por sí solo; es un dato nuevo.

### C3 · «Que el camino voraz audite con el voraz sin costos (el que cubre más)»
**Archivos:** `src/combinado.py` → `_voraz`.
**Por qué ahí:** `_voraz` decide con qué método se audita en el camino voraz.
```python
# ANTES
    v = voraz_ponderado(caso["categorias"], caso["interacciones"], con_traza=False)
    a = v["costo_total"]
# DESPUÉS
    from auditoria import voraz
    v = voraz(caso["categorias"], caso["interacciones"], con_traza=False)
    costo_de = {i["id"]: i["costo"] for i in caso["interacciones"]}
    a = sum(costo_de[x] for x in v["elegidas"])
```
**Argumento:** el voraz sin costos elige por cuántas categorías nuevas cubre, no por precio. Como no devuelve un costo total, hay que sumar los costos de las interacciones que eligió. El resto del camino (qué sobra y la mochila) no cambia.
**Línea por línea:**
- `from auditoria import voraz`: trae la función del voraz sin costos.
- `v = voraz(...)`: audita eligiendo la que cubre más categorías nuevas.
- `costo_de = {…}`: un diccionario con el costo de cada interacción por su nombre.
- `a = sum(costo_de[x] for x in v["elegidas"])`: el costo de la auditoría es la suma de los costos de las elegidas.
**Resultado:** el voraz sin costos elige X, que cubre 4, y paga **44**, lo mismo que la exacta. Las dos aceleran {1} y llegan a 19. **Pérdida 0.**
**¿Se ve en la web?** Sí, cambian el resultado del camino voraz y la pérdida.

---

# Etapa 5 · En paralelo (grafo)

**Ejemplo (`dag_ramas.json`):** B = 4; A = (3, 1, 2), B = (5, 2, 3), C = (2, 3, 1), D = (4, 2, 2); flechas A→C, B→C, C→D.
Resultado actual:
- Dura **11** (ruta B → C → D).
- La heurística acelera **{B, A}** y queda en **8**.
- El exacto acelera **{B, D}** y queda en **7**.

**Archivo:** `src/dag.py`.
- `_mejor_razon`: **quién gana** en la heurística.
- `dag_heuristica`: el ciclo (candidatas, pagar, acortar) y lo que devuelve.
- `ruta_mas_larga`: cómo se calcula la duración.

**Copias:** si cambian `ruta_mas_larga` u `orden_topologico`, hagan el mismo cambio en `contar_ruta` / `contar_orden`.
Comprobar: `python src/main.py pruebas/casos/dag_ramas.json`.

### D1 · «Que la heurística elija por mayor ahorro d, no por d/c»
**Archivos:** `src/dag.py` → `_mejor_razon`.
**Por qué ahí:** es la única función que decide quién gana; `dag_heuristica` solo la llama.
```python
# ANTES (cuerpo de _mejor_razon)
    ci, cj, di, dj = etapas[i]["c"], etapas[j]["c"], etapas[i]["d"], etapas[j]["d"]
    if ci == 0 or cj == 0:
        if ci != cj:
            return ci == 0
        izquierda = derecha = 0
    else:
        izquierda, derecha = di * cj, dj * ci
    if izquierda != derecha:
        return izquierda > derecha
    if di != dj:
        return di > dj
    return i < j
# DESPUÉS
    di, dj = etapas[i]["d"], etapas[j]["d"]
    if di != dj:
        return di > dj
    return i < j
```
**Argumento:** antes se buscaba lo más eficiente por peso (d/c). Ahora se busca lo que más tiempo quita, sin importar el costo. Como ya no se mira c, desaparece todo el manejo de razones y de c = 0. El desempate por índice se mantiene.
**Línea por línea:**
- `di, dj = …`: el ahorro de cada una de las dos etapas que se comparan.
- `if di != dj: return di > dj`: si ahorran distinto, gana la que ahorra más.
- `return i < j`: si ahorran igual, gana la de menor índice.
**Resultado:**
- En `dag_ramas` **no cambia** ({B, A}, 8): B ya era la de mayor d, y luego A y D empatan en d = 2 y gana A por índice.
- En `dag_cadena_heuristica_falla` sí cambia: antes {1, 2} con 120; después **{3, 2} con 60**, igual que el exacto.
**¿Se ve en la web?** Sí. Las explicaciones escritas que dicen «mayor d/c» quedan desactualizadas.

### D2 · «En un empate total, que gane la etapa de mayor índice»
**Archivos:** `src/dag.py` → `_mejor_razon`.
**Por qué ahí:** el último desempate es la última línea de esa función.
```python
# ANTES
    return i < j
# DESPUÉS
    return i > j
```
**Argumento:** esa línea solo se alcanza cuando las dos etapas empatan en d/c y en d. Invertir la comparación hace que gane la de mayor índice. Nada más cambia.
**Línea por línea:**
- `return i > j`: «i le gana a j» si i está más abajo en el archivo.
**Resultado:** X → Y en fila, las dos con t = 5, c = 2, d = 2, y B = 2. Antes acelera **X**; después acelera **Y**. La duración pasa de 10 a 8 en los dos casos. Lo comprobamos.
**¿Se ve en la web?** Sí, en casos con empate.

### D3 · «Que pueda acelerar etapas que no están en la ruta crítica»
**Archivos:** `src/dag.py` → `dag_heuristica`.
**Por qué ahí:** la lista `candidatas` dice entre cuáles se puede elegir.
```python
# ANTES
        candidatas = [i for i in ruta
                      if i not in elegida_set and etapas[i]["d"] > 0 and etapas[i]["c"] <= resto]
# DESPUÉS
        candidatas = [i for i in range(n)
                      if i not in elegida_set and etapas[i]["d"] > 0 and etapas[i]["c"] <= resto]
```
**Argumento:** antes solo competían las etapas del camino más largo, porque son las únicas que adelantan el final. Ahora compiten todas. Sirve para mostrar **por qué** la heurística original mira la ruta crítica: acelerar fuera de ella gasta plata sin ganar tiempo.
**Línea por línea:**
- `for i in range(n)`: recorre todas las etapas, no solo las de la ruta crítica. El resto de la condición sigue igual: que no esté acelerada, que ahorre algo y que quepa.
**Resultado:**
- **Paso 1:** A tiene el mejor d/c (2) y se acelera. **La duración sigue en 11**, porque A no está en la ruta crítica.
- **Paso 2:** se acelera B y queda en 8. No cabe nada más.
- Resultado **{A, B}**, 8. Lo comprobamos.
**¿Se ve en la web?** Sí.

### D4 · «Entre una etapa y la siguiente hay 1 unidad de espera»
**Archivos:** `src/dag.py` → `ruta_mas_larga`, más la misma línea en `contar_ruta`.
**Por qué ahí:** ahí se decide cuándo empieza cada etapa: cuando termina la anterior.
```python
# ANTES
            if fin[v] > ini[u]:                            # línea 8
                ini[u] = fin[v]; prev[u] = v               # línea 9
# DESPUÉS
            if fin[v] + 1 > ini[u]:                        # línea 8
                ini[u] = fin[v] + 1; prev[u] = v           # línea 9
```
**Argumento:** una etapa ya no empieza cuando termina la anterior, sino una unidad después. Como la heurística, el exacto y la duración usan esta función, todo queda con la espera incluida.
**Línea por línea:**
- `if fin[v] + 1 > ini[u]:`: la siguiente etapa u podría empezar en el fin de v más 1; si eso es más tarde que lo que se tenía, se actualiza.
- `ini[u] = fin[v] + 1; prev[u] = v`: u empieza una unidad después de que termina v, y se recuerda que vino de v.
**Resultado:** B (0–5), espera, C (6–8), espera, D (9–13).
- Sin acelerar: 11 ⟶ **13**.
- Heurística {B, A}: 8 ⟶ **10**.
- Exacto {B, D}: 7 ⟶ **9**.
- Todo sube 2 porque la ruta tiene 2 flechas. Lo comprobamos.
**¿Se ve en la web?** Sí.

### D5 · «Muestren cuándo empieza y termina cada etapa al final»
**Archivos:** `src/dag.py` → `dag_heuristica`, en su `return`.
**Por qué ahí:** al final del ciclo, `tt` tiene las duraciones ya aceleradas, y `ruta_mas_larga` devuelve en cuarto lugar el `fin` de cada etapa.
```python
# ANTES
        "duracion": dur,
# DESPUÉS
        "duracion": dur,
        "horario": {ids[v]: (f - tt[v], f) for v, f in enumerate(ruta_mas_larga(orden, suc, tt)[3])},
```
**Argumento:** no se toca el algoritmo; se reporta lo que ya se calcula. El inicio de cada etapa es su fin menos su duración.
**Línea por línea:**
- `ruta_mas_larga(orden, suc, tt)[3]`: la lista `fin` con las duraciones finales (el índice 3 es el cuarto valor que devuelve).
- `enumerate(…)`: recorre esa lista con `v`, la posición de la etapa, y `f`, su fin.
- `ids[v]: (f - tt[v], f)`: para cada etapa, por su nombre, guarda la pareja (inicio, fin).
**Resultado** (después de acelerar B y A): A (0, 1), B (0, 2), C (2, 4), D (4, 8). La última termina en 8, la duración final.
**¿Se ve en la web?** No por sí solo; es un dato nuevo.

---

## ¿Dónde va un cambio que no está aquí?

| El cambio es sobre… | Archivo → función |
|---|---|
| qué datos se aceptan | `lectura.py` → `validar_caso`, `validar_auditoria` o `validar_dag` |
| Acelerar: quién se puede acelerar, cuánto vale | `aceleracion.py` → `llenar_tabla` |
| Acelerar: cuáles se eligen, empates | `aceleracion.py` → `reconstruir` |
| Auditar y Ponderada: quién gana en cada vuelta | `auditoria.py` → `_mejora` |
| Auditar y Ponderada: el ciclo, qué se marca | `auditoria.py` → `_voraz` (y su copia `_contar`) |
| Conjunto: cuánto sobra, cómo se audita | `combinado.py` → `_aceleracion`, `_exacta`, `_voraz` |
| Conjunto: la pérdida | `combinado.py` → `comparar` |
| Paralelo: quién gana en la heurística | `dag.py` → `_mejor_razon` |
| Paralelo: candidatas, cuándo para | `dag.py` → `dag_heuristica` |
| Paralelo: cómo se calcula la duración | `dag.py` → `ruta_mas_larga` (y su copia `contar_ruta`) |
| un dato nuevo en el resultado | el `return` de la función principal de ese problema |
