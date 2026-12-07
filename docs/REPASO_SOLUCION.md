# Repaso para la sustentación: cómo explicar nuestra solución

Este documento no es sobre el código, es sobre **cómo explicarlo hablando**. Para cada problema responde siempre lo mismo:

1. **El problema en una frase.**
2. **¿A qué se parece?** El modelo clásico que hay detrás.
3. **¿Por qué es difícil?** NP-difícil, en palabras simples.
4. **¿Qué enfoque usamos y por qué?**
5. **¿Cómo lo hicimos?** Qué guardamos y cómo lo usamos, sin código.
6. **Un ejemplo a mano.**
7. **Qué tan rápido es y cuánta memoria usa.**
8. **¿Contra qué lo comparamos?**
9. **Preguntas probables y cómo responderlas.**

---

## Antes de empezar: tres ideas que sirven para todo

**¿Qué significa NP-difícil?**
Que nadie conoce una forma rápida de resolverlo siempre. Si alguien encontrara una, resolvería rápido miles de problemas famosos a la vez, y eso se cree imposible (P ≠ NP).
Para probar que un problema es NP-difícil **no lo resolvemos**. Mostramos que un problema famoso y difícil se puede **disfrazar** como el nuestro. A ese disfraz se le llama **reducción**. Si el famoso es difícil, el nuestro también.

**Los tres enfoques que usamos**
- **Fuerza bruta:** probar todas las combinaciones posibles. Siempre da la mejor respuesta, pero con n elementos hay 2ⁿ combinaciones: con 30 ya son más de mil millones.
- **Programación dinámica (PD):** partir el problema en preguntas pequeñas que **se repiten**, responder cada una **una sola vez** y guardar la respuesta en una tabla. Da la mejor respuesta, y mucho más rápido.
- **Voraz:** en cada paso tomar lo que se ve mejor **en ese momento**, sin mirar atrás ni arrepentirse. Es muy rápido, pero no siempre da la mejor respuesta. Por eso se acompaña de una **garantía** que dice cuánto se puede equivocar como máximo.

**TIEMPO y MEMORIA**
Siempre decimos dos cosas por separado: cuánto **trabajo** hace el algoritmo (TIEMPO) y cuánto tiene que **guardar** (MEMORIA).

---

## 1. Acelerar

**1. El problema.** Hay etapas en fila, una detrás de otra. Acelerar una etapa cuesta plata y ahorra tiempo. Con un presupuesto B, ¿cuáles aceleramos para terminar lo antes posible?

**2. ¿A qué se parece?** A la **mochila 0/1**. Cada etapa es un objeto que se mete o no se mete en la mochila:
- lo que **cuesta** acelerarla es el **peso** del objeto;
- lo que **ahorra** es el **valor** del objeto;
- el **presupuesto** es la **capacidad** de la mochila.

Como las etapas van en fila, el tiempo total es la suma de todas. Así que terminar lo antes posible es lo mismo que **ahorrar lo máximo** sin pasarse del presupuesto: llenar la mochila con el mayor valor sin pasarse de peso.

**3. ¿Por qué es difícil?** Porque la mochila es un problema famoso y difícil, y la convertimos en el nuestro sin esfuerzo: cada objeto pasa a ser una etapa, su peso pasa a ser el costo, su valor pasa a ser el ahorro y la capacidad pasa a ser el presupuesto. Si supiéramos resolver lo nuestro rápido, sabríamos resolver la mochila rápido.
Es difícil en sentido **débil**: existe un método que es rápido **mientras el presupuesto sea un número pequeño**. Ese método es el que usamos.

**4. Enfoque: programación dinámica.**
¿Por qué no fuerza bruta? Con n etapas hay 2ⁿ combinaciones, y casi todas repiten las mismas preguntas. Por ejemplo, «¿qué es lo mejor que puedo hacer con las dos primeras etapas y 5 pesos?» aparece en muchísimas combinaciones. La PD responde esa pregunta **una sola vez** y la guarda.

**5. ¿Cómo lo hicimos?**
- Armamos una **tabla**. Cada **fila** dice cuántas etapas hemos considerado: 0, 1, 2… hasta n. Cada **columna** dice cuánta plata tenemos: 0, 1, 2… hasta B.
- En cada casilla guardamos **el mayor ahorro posible** con esas etapas y esa plata.
- La **fila 0** es toda ceros: sin etapas no se ahorra nada.
- Cada casilla se llena mirando **solo la fila de arriba**, con una decisión de dos opciones:
  - **no acelerar** esta etapa: me quedo con lo que había arriba, con la misma plata;
  - **acelerarla**, si alcanza la plata: pago su costo, miro arriba con la plata que me queda y le sumo su ahorro.
  - Me quedo con la mejor de las dos.
- La respuesta está en la **última casilla**: todas las etapas y todo el presupuesto.
- **Para saber cuáles se aceleraron** recorremos la tabla de abajo hacia arriba. Si una casilla es **distinta** a la de arriba, esa etapa se aceleró: la anotamos, descontamos su costo y seguimos. Si es **igual**, no se aceleró. Por esto se guarda la tabla completa.
- Si acelerar y no acelerar dan lo mismo, elegimos **no acelerar**. Por eso cuando hay empate damos *una* de las soluciones óptimas.

**6. Ejemplo a mano.** Tres etapas, con presupuesto 10:

| Etapa | Cuesta | Ahorra |
|---|---|---|
| 1 | 4 | 3 |
| 2 | 3 | 2 |
| 3 | 5 | 4 |

- La última casilla da **7**: el mayor ahorro posible con las tres etapas y 10 pesos.
- **Etapa 3:** la casilla de arriba (dos etapas, 10 pesos) dice 5. Como 7 es distinto de 5, la etapa 3 se aceleró. Quedan 10 − 5 = 5 pesos.
- **Etapa 2:** con 5 pesos, la casilla de dos etapas y la de una etapa dicen lo mismo (3). La etapa 2 no se aceleró.
- **Etapa 1:** con 5 pesos, la casilla de una etapa dice 3 y la de cero etapas dice 0. Son distintas, así que la etapa 1 se aceleró.

Resultado: se aceleran **1 y 3**, se gastan 9 de 10, se ahorran 7 y el proceso pasa de durar **22 a 15**.

**7. Rapidez y memoria.**
- TIEMPO **proporcional a n·B**, el tamaño de la tabla. Cada casilla es una sola comparación.
- MEMORIA **proporcional a n·B**: guardamos la tabla completa para poder reconstruir.
- Por eso se llama **pseudo-polinomial**: depende del **valor** del presupuesto. Si B fuera un número gigante, la tabla también lo sería.

**8. ¿Contra qué lo comparamos?** Contra la fuerza bruta, que prueba las 2ⁿ combinaciones. Siempre dan el mismo ahorro.
En casos diminutos gana la fuerza bruta: con 3 etapas son 8 combinaciones contra 44 casillas. Pero 2ⁿ se **duplica** con cada etapa nueva. Con 15 etapas la PD ya es unas 500 veces más rápida, y con 200 etapas la fuerza bruta no terminaría nunca.

**9. Preguntas probables.**
- *«¿Es recursivo?»* La idea sí: cada casilla depende de casillas más pequeñas. Pero la llenamos **de abajo hacia arriba con ciclos**, fila por fila, sin llamadas recursivas. Así no hay riesgo de que Python se quede sin pila ni se pierde tiempo en llamadas.
- *«¿Y la versión recursiva con memoria (memoización)?»* Hace lo mismo pero de arriba hacia abajo, guardando lo que ya calculó. Tiene el mismo TIEMPO. Preferimos la tabla porque es más directa y deja dibujar el paso a paso.
- *«¿Se puede usar menos memoria?»* Sí. Cada fila solo usa la de arriba, así que bastan **dos filas**. El problema es que se pierde la reconstrucción. Lo arreglamos guardando **un solo bit por casilla** que dice «aquí se aceleró o no». Esa versión también está hecha.
- *«¿Hay algo más rápido?»* No sin demostrar que P = NP. La mochila es NP-difícil.

---

## 2. Auditar

**1. El problema.** Hay categorías de riesgo que hay que revisar todas. Cada interacción revisa algunas. ¿Cuál es el **menor número de interacciones** que revisa todas las categorías?

**2. ¿A qué se parece?** A la **cobertura de conjuntos** (Set Cover). Es como contratar el menor número de personas de modo que, entre todas, sepan hacer todas las tareas.

**3. ¿Por qué es difícil?** La disfrazamos desde la **cobertura de vértices**: en un grafo, elegir el menor número de puntos que toquen todas las líneas. Cada **línea** pasa a ser una categoría y cada **punto** pasa a ser una interacción que cubre las líneas que toca. Elegir pocos puntos que toquen todo es lo mismo que elegir pocas interacciones que cubran todo.

**4. Enfoque: voraz.** En cada paso tomamos la interacción que cubre **más categorías que todavía faltan**. Es muy rápido. No siempre da el mínimo, pero tiene una **garantía** de cuánto se puede pasar.

**5. ¿Cómo lo hicimos?**
- Primero revisamos que **cada categoría la cubra al menos una interacción**. Si alguna no la cubre nadie, no hay solución y lo decimos: «falta cubrir tal categoría».
- Llevamos una lista de **categorías que faltan**.
- En cada vuelta contamos, para cada interacción, cuántas categorías **nuevas** cubriría. Tomamos la que más cubre; si empatan, la que aparece primero en la lista. Marcamos sus categorías como cubiertas.
- Repetimos hasta que no falte ninguna. **Nunca devolvemos una interacción ya elegida.**

**6. Ejemplo a mano.** Hay 6 categorías: S, P, F, A, T, L.

| Interacción | Cubre |
|---|---|
| Ana | S, P, F |
| Beto | A, T, L |
| Caro | S, P, A, T |

- **Vuelta 1:** Caro cubre 4 categorías y las otras cubren 3. El voraz toma a **Caro**. Faltan F y L.
- **Vuelta 2:** Ana cubre 1 de las que faltan (F) y Beto cubre 1 (L). Empatan, así que toma la primera de la lista: **Ana**.
- **Vuelta 3:** solo falta L, así que toma a **Beto**.

El voraz usa **3** interacciones, pero el mínimo real es **2**: Ana y Beto. El voraz se dejó llevar por Caro, que en ese momento parecía la mejor.

**7. Rapidez y memoria.**
- TIEMPO: hay como mucho tantas vueltas como el menor entre interacciones y categorías. En cada vuelta se revisan todas las interacciones con todas sus categorías. Queda **interacciones × categorías × vueltas**, que es polinomial.
- MEMORIA: solo guardamos qué categorías faltan y qué interacciones elegimos. Es **proporcional a interacciones + categorías**.

**8. ¿Contra qué lo comparamos?**
- Contra el **mínimo real**, por fuerza bruta. Prueba primero todos los grupos de 1 interacción, luego todos los de 2, y así. El primer grupo que cubre todo es el mínimo.
- Contra la **garantía H(d)**. d es el máximo de categorías que cubre una sola interacción, y H(d) = 1 + 1/2 + … + 1/d. El voraz nunca usa más de H(d) veces el mínimo. En el ejemplo, 3 / 2 = 1,5 y H(4) ≈ 2,08, así que se cumple.

**9. Preguntas probables.**
- *«¿Por qué no siempre la fuerza bruta?»* Con n interacciones hay 2ⁿ grupos posibles. Con 50 interacciones no terminaría.
- *«¿Por qué esa garantía?»* Cada vez que el voraz cubre una categoría, «paga» por ella una fracción. Al sumar esos pagos sobre lo que cubre cada interacción del óptimo, salen 1 + 1/2 + … + 1/d.

---

## 3. Ponderada

**1. El problema.** Igual que Auditar, pero cada interacción **tiene un precio**. Queremos cubrir todo **gastando lo menos posible**.

**2. ¿A qué se parece?** A la cobertura de conjuntos **con costos**. Ahora no importa cuántas personas contratamos, sino cuánto pagamos en total.

**3. ¿Por qué es difícil?** Porque contiene a Auditar: si todas las interacciones cuestan 1, gastar lo menos posible es lo mismo que usar la menor cantidad.

**4. Enfoque: voraz con precio por unidad.** Elegimos la que cubre más barato **por cada categoría nueva**, es decir, el precio dividido entre las categorías nuevas que cubre. Es como comprar en el supermercado mirando el precio por kilo.

**5. ¿Cómo lo hicimos?** Igual que en Auditar, con la lista de categorías que faltan. Lo único que cambia es la regla para elegir: el menor precio por categoría nueva.

**6. Ejemplo a mano.** Hay que cubrir S, P, F y A.

| Interacción | Cubre | Cuesta | Precio por categoría |
|---|---|---|---|
| X | S, P, F, A | 44 | 44 / 4 = **11** |
| Y | S, P, F | 30 | 30 / 3 = **10** |
| W | A | 15 | — |

- El voraz toma **Y**, porque 10 es menor que 11.
- Falta A, y la única que la cubre es W: paga **15**.
- Total del voraz: 30 + 15 = **45**. Lo mejor era tomar X sola, por **44**.

**7. Rapidez y memoria.** Igual que Auditar: TIEMPO polinomial y MEMORIA proporcional a interacciones + categorías.

**8. ¿Contra qué lo comparamos?** Contra la fuerza bruta, que prueba todos los grupos y se queda con el más barato. Y contra la garantía: el voraz nunca paga más de H(d) veces el mínimo. Aquí 45 / 44 ≈ 1,02, muy por debajo.

**9. Pregunta probable.** *«¿Por qué falló el voraz?»* Porque mira solo el paso actual. Y parecía más barato por unidad, pero después obligó a pagar W completa por una sola categoría.

---

## 4. Presupuesto conjunto

**1. El problema.** Hay **una sola bolsa de plata**. Con ella hay que pagar **primero la auditoría**, que es obligatoria, y **con lo que sobre** acelerar etapas.

**2. ¿A qué se parece?** Es la Ponderada seguida de la mochila: primero cubrir todo pagando poco, y después una mochila con la plata restante.

**3. ¿Por qué es difícil?** Contiene a Acelerar: si la auditoría costara 0, sería exactamente la mochila.

**4. Enfoque.** La idea clave es que **la auditoría más barata deja más plata para acelerar**. Calculamos dos caminos:
- **Exacto:** encontramos la auditoría más barata posible, por fuerza bruta, y aceleramos con lo que sobra.
- **Voraz:** auditamos con el voraz de la Ponderada, que es más rápido pero puede salir más caro, y aceleramos con lo que sobra.

**5. ¿Cómo lo hicimos?**
- Llenamos **una sola vez** la tabla de la mochila hasta el presupuesto completo.
- La última fila de esa tabla ya dice el mejor ahorro **para cualquier cantidad de plata**: 0, 1, 2… hasta B.
- Basta con **ir a la columna de lo que sobra** en cada camino. No hay que resolver otra mochila.
- La **pérdida** es cuánto ahorro se pierde por haber auditado con el voraz. Es la diferencia entre dos columnas de la misma fila.
- Si ni la auditoría más barata cabe en el presupuesto, el caso es **infactible** y lo decimos.

**6. Ejemplo a mano.** Presupuesto 50, con la auditoría del ejemplo anterior (X = 44, o el voraz con Y + W = 45).

| Etapa | Dura | Cuesta | Ahorra |
|---|---|---|---|
| 1 | 10 | 6 | 6 |
| 2 | 8 | 5 | 4 |
| 3 | 7 | 1 | 1 |

| | Auditoría | Sobra | Acelera | Duración |
|---|---|---|---|---|
| **Exacto** | 44 | 50 − 44 = 6 | la etapa 1 (ahorra 6) | 25 → **19** |
| **Voraz** | 45 | 50 − 45 = 5 | la etapa 2 (ahorra 4) | 25 → **21** |

**Pérdida = 6 − 4 = 2.** Un solo peso de diferencia en la auditoría hizo que la etapa 1 ya no cupiera.

**7. Rapidez y memoria.** La tabla se llena una vez: TIEMPO y MEMORIA proporcionales a n·B. El camino exacto suma la fuerza bruta de la auditoría, que es exponencial en el número de interacciones. El voraz es polinomial.

**8. ¿Contra qué lo comparamos?** El exacto contra el voraz, midiendo la pérdida. También contra una fuerza bruta que prueba toda auditoría con toda combinación de etapas, para confirmar que el exacto es correcto.

**9. Pregunta probable.** *«¿Por qué no resuelven una mochila para cada auditoría?»* Porque no hace falta: la última fila ya tiene la respuesta para cualquier cantidad de plata, y además nunca baja cuando hay más plata.

---

## 5. En paralelo

**1. El problema.** Ahora algunas etapas pueden ir **al mismo tiempo**. Una etapa empieza cuando terminan **todas** las que van antes de ella. ¿Cuáles aceleramos, con presupuesto B, para terminar antes?

**2. ¿A qué se parece?** A planear un proyecto o una obra con tareas que dependen unas de otras: el método de la **ruta crítica**. El proceso dura lo que dure el **camino más largo**, y acelerar algo que no está en ese camino **no sirve de nada**.

**3. ¿Por qué es difícil, y más que la mochila?** Aquí los ahorros **no se suman**. Si acelero una etapa, otro camino puede pasar a ser el más largo. Es **fuertemente** NP-difícil: ni siquiera existe un método rápido para presupuestos pequeños, como sí existía en Acelerar. Por eso no hay PD para decidir qué acelerar.

**4. Enfoque: dos métodos.**
- **Heurística voraz:** acelerar, dentro del camino más largo, la etapa que **más ahorra por cada peso** (ahorro ÷ costo). Luego recalcular el camino y repetir.
- **Exacto:** probar todas las combinaciones de etapas que quepan en el presupuesto. Sirve solo para pocas etapas, como referencia.

**5. ¿Cómo lo hicimos?**
- Guardamos el grafo como una **lista de «quién va después de quién»**: para cada etapa, cuáles dependen de ella.
- **Ordenamos las etapas** de modo que ninguna aparezca antes que una de la que depende (el método de Kahn): tomamos las que no esperan a nadie, las quitamos y repetimos. Si en algún momento todas las que quedan esperan a alguien, **hay un ciclo** y avisamos.
- Recorremos ese orden calculando **cuándo empieza y cuándo termina cada etapa**: empieza cuando termina la última de sus anteriores. Esto es una **programación dinámica sobre el orden**, la segunda PD del proyecto. La que termina más tarde marca la duración, y desde ella se reconstruye el camino más largo.
- Si hay dos caminos igual de largos, elegimos el que va primero en orden alfabético.
- **Heurística:** entre las etapas del camino más largo que todavía caben en la plata, aceleramos la de mayor ahorro por peso. Si empatan, la que más ahorra; si siguen empatadas, la primera. Recalculamos y repetimos hasta que no quepa nada más.
- **Exacto:** cada combinación de etapas se representa como un número en binario, donde cada bit dice si una etapa se acelera o no. Para cada combinación que cabe en el presupuesto calculamos la duración y nos quedamos con la menor.

**6. Ejemplo a mano.** Presupuesto 4. Las flechas son A → C, B → C y C → D.

| Etapa | Dura | Cuesta | Ahorra | Ahorro por peso |
|---|---|---|---|---|
| A | 3 | 1 | 2 | 2 |
| B | 5 | 2 | 3 | 1,5 |
| C | 2 | 3 | 1 | 0,33 |
| D | 4 | 2 | 2 | 1 |

- **Sin acelerar:** el camino más largo es B → C → D = 5 + 2 + 4 = **11**.
- **Heurística, paso 1:** en ese camino, B tiene el mejor ahorro por peso (1,5). Acelera B: quedan 2 pesos y B pasa a durar 2. Ahora el camino más largo es A → C → D = **9**.
- **Heurística, paso 2:** en el nuevo camino, A tiene el mejor ahorro por peso (2). Acelera A: queda 1 peso. Ahora el más largo vuelve a ser B → C → D = **8**.
- **Heurística, fin:** C cuesta 3 y D cuesta 2, y solo queda 1 peso. No cabe nada más. **La heurística termina en 8.**
- **Exacto:** acelerar B y D cuesta 4 y deja todo en **7**. La heurística gastó plata en A, que ayudó poco.

**7. Rapidez y memoria.**
- Calcular la duración es TIEMPO **proporcional a etapas + flechas**: cada etapa y cada flecha se miran una vez.
- La heurística repite eso como mucho una vez por etapa: TIEMPO **etapas × (etapas + flechas)**.
- El exacto prueba 2ⁿ combinaciones: TIEMPO **exponencial**. Solo lo usamos hasta 18 etapas.
- MEMORIA **proporcional a etapas + flechas**.

**8. ¿Contra qué lo comparamos?** La heurística contra el exacto. Y un control: si las etapas forman una sola fila, el problema vuelve a ser la mochila y da lo mismo que Acelerar.

**9. Preguntas probables.**
- *«¿Por qué no usan la PD de la mochila aquí?»* Porque la mochila supone que los ahorros se suman, y aquí no se suman: acelerar una etapa puede hacer que otro camino pase a ser el más largo.
- *«¿Por qué ahorro ÷ costo?»* Porque es lo más eficiente por cada peso, igual que en la Ponderada. No garantiza el óptimo, y eso lo mostramos con el ejemplo.

---

## 6. Si preguntan «¿qué es recursivo en su proyecto?»

- **Las ideas sí son recursivas:**
  - la tabla de la mochila (cada casilla depende de casillas más pequeñas);
  - la fuerza bruta, que se puede pensar como «meto o no meto este objeto, y resuelvo el resto», lo que da 2ⁿ;
  - la duración en el grafo (una etapa termina después de que terminan sus anteriores).
- **El código no usa recursión para resolver.** Lo hacemos con ciclos, de abajo hacia arriba. Así no hay riesgo de que Python se quede sin pila con casos grandes, y es más rápido.
- La única parte recursiva es una **verificación**: un recorrido que revisa, en las pruebas, que el camino más largo esté bien calculado.

---

## 7. Cinco frases para decir de memoria

1. «Acelerar es una mochila: el costo es el peso y el ahorro es el valor. La resolvimos con una tabla de programación dinámica que responde cada subproblema una sola vez. Es rápida mientras el presupuesto sea un número razonable.»
2. «Auditar es cobertura de conjuntos. Usamos un voraz que toma la interacción que más categorías nuevas cubre. No siempre da el mínimo, pero nunca se pasa de H(d) veces.»
3. «En la ponderada el voraz mira el precio por categoría, como el precio por kilo. Puede fallar, como 45 contra 44, pero sigue dentro de la garantía.»
4. «En el presupuesto conjunto, auditar más barato deja más plata para acelerar. Llenamos la tabla una vez y la pérdida es la diferencia entre dos columnas.»
5. «En paralelo los ahorros no se suman: manda el camino más largo. Por eso es más difícil que la mochila. Calculamos ese camino ordenando las etapas, y comparamos la heurística de ahorro por peso con el exacto.»
