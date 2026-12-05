/* Enunciado de cada ejemplo, contado como una situación del flujo de solicitudes.
   La clave es el nombre del archivo sin ".json" (para un caso subido, sin el sello
   AAAAMMDD-HHMMSS_ del principio). Los resultados de «deberian» salen de correr
   cada caso con src/servidor.py; no están calculados aquí.

   Campos: titulo, enunciado, muestra (qué muestra el caso), deberian (qué se
   debe ver) y monitor (true si viene de los datos del monitor). */
"use strict";

window.DESCRIPCIONES = {

  // ------------------------------------------------------------- Acelerar
  ejemplo_tres_etapas: {
    titulo: "Tres revisiones en fila",
    enunciado: "Una solicitud pasa por tres revisiones en fila: la primera dura 8 min, la segunda 5 y la tercera 9 (22 en total). Se pueden pagar mejoras para acortarlas: la 1 cuesta 4 y ahorra 3 min, la 2 cuesta 3 y ahorra 2, la 3 cuesta 5 y ahorra 4. Hay 10 de presupuesto. ¿Cuáles conviene pagar?",
    muestra: "El caso base de la mochila: la tabla DP pequeña y su reconstrucción completa.",
    deberian: "Acelerar la 1 y la 3 (costo 9 de 10); la duración baja de 22 a 15.",
  },
  ejemplo_almuerzo: {
    titulo: "Tres trámites que se pueden saltar",
    enunciado: "Una solicitud pasa por tres trámites de 6, 10 y 12 min. Cada mejora elimina el trámite por completo (ahorra todo lo que dura) y cuesta 1, 2 y 3. Solo hay 5 de presupuesto, así que no alcanzan las tres.",
    muestra: "Que conviene gastar el presupuesto en los trámites más largos, no en el más barato.",
    deberian: "Acelerar la 2 y la 3 (costo 5 de 5); la duración baja de 28 a 6.",
  },
  voraz_por_razon_falla: {
    titulo: "Elegir por «ahorro por peso» falla",
    enunciado: "Tres etapas de 60, 100 y 120 min, con mejoras que eliminan cada una y cuestan 10, 20 y 30. Hay 50 de presupuesto. La etapa 1 tiene el mejor ahorro por peso (60 ÷ 10 = 6), así que un voraz por razón la tomaría primero.",
    muestra: "Por qué se usa programación dinámica: el voraz por razón daría 1 y 2 (ahorro 160), pero lo óptimo es otra cosa.",
    deberian: "Acelerar la 2 y la 3 (costo 50 de 50); la duración baja de 280 a 60.",
  },
  borde_costo_cero: {
    titulo: "Una mejora gratis",
    enunciado: "Dos etapas de 5 y 4 min. La mejora de la primera no cuesta nada (ahorra 2 min); la de la segunda cuesta 1. El presupuesto es 0.",
    muestra: "Un caso borde: con B = 0 todavía se puede acelerar lo que cuesta 0.",
    deberian: "Acelerar la 1 (costo 0); la duración baja de 9 a 7.",
  },
  borde_nada_cabe: {
    titulo: "Ninguna mejora alcanza",
    enunciado: "Dos etapas de 5 y 4 min con mejoras que cuestan 3 y 5. Solo hay 2 de presupuesto: ninguna mejora cabe.",
    muestra: "Un caso borde: la tabla queda en ceros y no se acelera nada.",
    deberian: "No acelerar ninguna; la duración sigue en 9.",
  },
  borde_presupuesto_cero: {
    titulo: "Sin presupuesto",
    enunciado: "Dos etapas de 5 y 4 min con mejoras que cuestan 2 y 1. El presupuesto es 0.",
    muestra: "Un caso borde: la tabla tiene una sola columna (b = 0).",
    deberian: "No acelerar ninguna; la duración sigue en 9.",
  },
  borde_sin_reduccion: {
    titulo: "Una mejora que no ahorra",
    enunciado: "Dos etapas de 5 y 4 min. La mejora de la primera cuesta 1 pero no ahorra nada (d = 0); la de la segunda cuesta 2 y ahorra 4. Hay 5 de presupuesto.",
    muestra: "Que una mejora con d = 0 nunca se elige, aunque sea barata.",
    deberian: "Acelerar solo la 2 (costo 2); la duración baja de 9 a 5.",
  },
  borde_todo_cabe: {
    titulo: "Alcanza para todo",
    enunciado: "Tres etapas de 5, 4 y 7 min con mejoras que cuestan 2, 1 y 3 (6 en total). Hay 100 de presupuesto, mucho más de lo necesario.",
    muestra: "Un caso borde: si todo cabe, se acelera todo.",
    deberian: "Acelerar la 1, la 2 y la 3 (costo 6 de 100); la duración baja de 16 a 5.",
  },
  aleatorio_n15_s7: {
    titulo: "Quince etapas al azar",
    enunciado: "Un flujo de 15 etapas generado al azar (semilla 7), que suman 156 min, con 33 de presupuesto para mejoras.",
    muestra: "Un caso mediano: la tabla tiene 16 × 34 casillas y la fuerza bruta todavía revisa las 2¹⁵ combinaciones.",
    deberian: "Acelerar 11 etapas (1, 2, 3, 5, 7, 8, 9, 10, 12, 13 y 15) con costo 29; la duración baja de 156 a 69. La fuerza bruta coincide.",
  },
  aleatorio_n200_s1: {
    titulo: "Doscientas etapas al azar",
    enunciado: "Un flujo de 200 etapas generado al azar (semilla 1), que suman 2130 min, con 824 de presupuesto.",
    muestra: "Un caso grande: la tabla es demasiado grande para mostrarla entera (solo se ve la última fila) y la fuerza bruta no aplica.",
    deberian: "Se aceleran 113 etapas con costo 824; la duración baja de 2130 a 1188.",
  },

  // ------------------------------------------------------------- Auditar
  auditoria_ejemplo: {
    titulo: "Cinco riesgos, cinco revisores",
    enunciado: "Antes de aprobar una solicitud hay que revisar 5 riesgos: sesgo (S), privacidad (P), formato (F), seguridad (A) y trazabilidad (T). Hay 5 revisiones posibles (I1 a I5) y cada una cubre algunos riesgos. Se quiere usar la menor cantidad de revisiones que cubra los 5.",
    muestra: "El voraz paso a paso: en cada vuelta toma la revisión que cubre más riesgos que faltan.",
    deberian: "El voraz elige I1 e I4 (2) y el mínimo real también es 2.",
  },
  auditoria_voraz_falla: {
    titulo: "El voraz usa una de más",
    enunciado: "Hay 6 riesgos (S, P, F, A, T, L) y tres revisores: Ana cubre S, P, F; Beto cubre A, T, L; Caro cubre S, P, A, T. Caro cubre más que nadie (4), así que el voraz la toma primero.",
    muestra: "El voraz no es óptimo: empezar por quien más cubre obliga a usar a los tres.",
    deberian: "El voraz usa 3 (Caro, Ana, Beto) y el mínimo es 2 (Ana y Beto). La razón 3/2 = 1,5 no pasa de H(4) ≈ 2,083.",
  },
  auditoria_no_factible: {
    titulo: "Un riesgo que nadie revisa",
    enunciado: "Hay 5 riesgos (S, P, F, A, T) y 5 revisiones posibles, pero ninguna cubre trazabilidad (T).",
    muestra: "Qué pasa cuando no existe ninguna cobertura: se detecta antes de correr el voraz.",
    deberian: "Una tarjeta roja: «Nadie cubre: T».",
  },
  auditoria_borde_una_cubre_todo: {
    titulo: "Un revisor que lo cubre todo",
    enunciado: "Hay 5 riesgos y tres revisiones; I2 cubre los cinco por sí sola.",
    muestra: "Un caso borde: el voraz termina en una vuelta.",
    deberian: "El voraz elige solo I2 (1) y el mínimo también es 1.",
  },

  // ------------------------------------------------------------- Ponderada
  ponderada_ejemplo: {
    titulo: "Revisiones con precio",
    enunciado: "Los mismos 5 riesgos (S, P, F, A, T) y 5 revisiones, pero ahora cada revisión tiene un costo: I1 cuesta 6, I2 2, I3 2, I4 5 e I5 1. Se quiere cubrir todo gastando lo menos posible.",
    muestra: "El voraz con costos elige por razón costo ÷ riesgos nuevos, y aquí llega al óptimo.",
    deberian: "El voraz con costos elige I2, I3 e I5 por costo 5, igual que el mínimo real. Sin costos elegía I1 e I4.",
  },
  ponderada_voraz_falla: {
    titulo: "El voraz con costos paga de más",
    enunciado: "Hay 4 riesgos (S, P, F, A). X los cubre todos por 44; Y cubre S, P, F por 30; W cubre solo A por 15. Por razón, Y parece mejor (30 ÷ 3 = 10 contra 44 ÷ 4 = 11).",
    muestra: "El voraz ponderado no es óptimo: empieza por Y y luego tiene que pagar W.",
    deberian: "El voraz cuesta 45 (Y y W) y el mínimo es 44 (solo X). La razón 45/44 ≈ 1,023 no pasa de H(4).",
  },

  // ------------------------------------------------------------- Presupuesto conjunto
  combinado_con_perdida: {
    titulo: "Auditar y acelerar con la misma plata",
    enunciado: "Una solicitud pasa por 3 etapas (10, 8 y 7 min) y además hay que auditar 4 riesgos con X (44), Y (30) o W (15). Hay un único presupuesto de 50 para auditar y acelerar: lo que no se gasta en auditar se usa para acortar etapas.",
    muestra: "Que una auditoría un poco más cara (la del voraz) deja menos para acelerar y el flujo termina más lento.",
    deberian: "Con la auditoría más barata (X, 44) sobran 6 y se acelera la etapa 1: 25 → 19. Con la del voraz (Y y W, 45) sobran 5: 25 → 21. Pérdida 2, tope teórico 6.",
  },
  combinado_sin_perdida: {
    titulo: "Presupuesto conjunto sin pérdida",
    enunciado: "Las mismas 3 etapas (10, 8 y 7 min), 5 riesgos y 5 revisiones baratas (de 1 a 6). El presupuesto único es 15.",
    muestra: "Que cuando el voraz encuentra la auditoría más barata, no se pierde nada.",
    deberian: "Las dos auditan I2, I3 e I5 por 5, sobran 10 y aceleran las etapas 1 y 3: 25 → 18. Pérdida 0.",
  },
  combinado_infactible: {
    titulo: "No alcanza ni para auditar",
    enunciado: "Las mismas 3 etapas y revisores que en «combinado_con_perdida», pero el presupuesto único es 40.",
    muestra: "Qué pasa cuando ni la auditoría más barata cabe en el presupuesto.",
    deberian: "Tarjetas rojas: la auditoría mínima cuesta 44 > 40 y la del voraz 45 > 40.",
  },

  // ------------------------------------------------------------- En paralelo
  dag_ramas: {
    titulo: "Dos ramas que se juntan",
    enunciado: "Las etapas A (3 min) y B (5 min) pueden hacerse a la vez; C (2 min) espera a las dos y D (4 min) espera a C. Acelerar cuesta 1, 2, 3 y 2 y ahorra 2, 3, 1 y 2. Hay 4 de presupuesto.",
    muestra: "Que la heurística de la ruta crítica no siempre es óptima.",
    deberian: "La heurística acelera B y A: 11 → 8. El exacto acelera B y D: 11 → 7.",
  },
  dag_cadena_igual_parte1: {
    titulo: "Una cadena escrita como grafo",
    enunciado: "Las mismas tres revisiones de «ejemplo_tres_etapas» (8, 5 y 9 min), pero escritas como grafo con flechas 1 → 2 → 3. Hay 10 de presupuesto.",
    muestra: "Que en una cadena el problema en paralelo da lo mismo que la Parte 1.",
    deberian: "La heurística y el exacto aceleran 1 y 3: 22 → 15.",
  },
  dag_cadena_heuristica_falla: {
    titulo: "La heurística se equivoca en una cadena",
    enunciado: "Tres etapas en fila de 60, 100 y 120 min; cada mejora elimina la etapa y cuesta 10, 20 y 30. Hay 50 de presupuesto.",
    muestra: "Que elegir por la mayor razón d ÷ c dentro de la ruta crítica puede fallar aun sin ramas.",
    deberian: "La heurística acelera 1 y 2: 280 → 120. El exacto acelera 2 y 3: 280 → 60.",
  },

  // ------------------------------------------------------------- Monitor (pruebas/casos)
  monitor_g3_variante_1: {
    titulo: "Monitor: auditoría ponderada",
    enunciado: "Datos del monitor para el grupo 3: 10 etapas (E01 a E10), cada una con una auditoría completa que cubre de 2 a 3 de los 8 riesgos (R1 a R8) y cuesta entre 2 y 7. Hay que cubrir los 8 riesgos al menor costo.",
    muestra: "Que el voraz con costos queda cerca del óptimo, pero no llega.",
    deberian: "El voraz con costos elige E03, E01, E05 y E09 por 14; el mínimo es 13 (E01, E05 y E06).",
    monitor: true,
  },
  monitor_g3_variante_2: {
    titulo: "Monitor: presupuesto conjunto",
    enunciado: "Datos del monitor: 10 etapas en fila (120 min en total) y 6 riesgos. Cada etapa trae su auditoría con costo. Hay un único presupuesto de 30 para auditar y acelerar.",
    muestra: "La pérdida que causa auditar con el voraz en un caso real del monitor.",
    deberian: "La auditoría más barata cuesta 7 (E01 y E02) y deja acelerar 6 etapas: 120 → 89. La del voraz cuesta 10: 120 → 93. Pérdida 4.",
    monitor: true,
  },
  monitor_g3_variante_3: {
    titulo: "Monitor: paralelo sin cruces",
    enunciado: "Datos del monitor: 10 etapas con 11 flechas; hay ramas que se separan y se vuelven a juntar sin cruzarse. Sin acelerar, el flujo dura 69. Hay 20 de presupuesto.",
    muestra: "La heurística frente al exacto en un grafo real del monitor.",
    deberian: "La heurística acelera E02, E07, E03 y E06: 69 → 57. El exacto acelera E01, E02, E07 y E10: 69 → 48.",
    monitor: true,
  },
  monitor_g3_variante_4: {
    titulo: "Monitor: paralelo con cruces",
    enunciado: "Datos del monitor: 10 etapas con 16 flechas que se cruzan entre ramas. Sin acelerar, el flujo dura 75. Hay 24 de presupuesto.",
    muestra: "Que con cruces la ruta crítica cambia de una vuelta a otra.",
    deberian: "La heurística acelera 6 etapas: 75 → 52. El exacto acelera E01, E05, E07, E09 y E10: 75 → 49.",
    monitor: true,
  },

  // ------------------------------------------------------------- casos_demo/ (archivos)
  monitor_completo_demo: {
    titulo: "Archivo completo del monitor (demo)",
    enunciado: "Un archivo con el formato del monitor y sin variante: 6 etapas en fila (recepción, clasificación, identidad, análisis, aprobación y notificación), 5 riesgos, auditorías con su costo y los dos presupuestos (12 para acelerar y 30 conjunto).",
    muestra: "Que de un solo archivo completo salen 5 casos, uno por pestaña. Las variaciones «parcial» se ignoran.",
    deberian: "5 casos guardados: Acelerar, Auditar, Ponderada, Presupuesto conjunto y En paralelo.",
    monitor: true,
  },
  monitor_variantes_demo: {
    titulo: "Lote con las 4 variantes del monitor (demo)",
    enunciado: "Un lote {\"casos\": [...]} con cuatro casos pequeños en formato del monitor, uno por variante: auditoria_ponderada, presupuesto_conjunto, paralelo_sin_cruce y paralelo_con_cruces.",
    muestra: "Cómo se sube un lote del monitor y a qué pestaña va cada caso.",
    deberian: "4 casos guardados: 1 en Ponderada, 1 en Presupuesto conjunto y 2 en En paralelo.",
    monitor: true,
  },
  lote_mixto_demo: {
    titulo: "Lote con un caso de cada tipo (demo)",
    enunciado: "Una lista JSON con cinco casos en formato propio: uno de aceleración, uno de auditoría, uno ponderado, uno combinado y uno en paralelo.",
    muestra: "Un lote en formato propio: cada caso va a su pestaña.",
    deberian: "5 casos guardados, uno en cada pestaña.",
  },
  lote_con_un_error: {
    titulo: "Lote con un caso malo (demo)",
    enunciado: "Un lote con cinco casos: cuatro buenos (aceleración, auditoría, combinado y en paralelo) y uno con una etapa que ahorra más de lo que dura.",
    muestra: "Que los buenos se guardan aunque uno falle, y el malo se reporta.",
    deberian: "4 ✓ y 1 ✗: el caso 3 falla porque «en la etapa 1 no se cumple d <= t (5 > 3)».",
  },
  mal_falta_campo: {
    titulo: "Error: falta un campo (demo)",
    enunciado: "Un caso de aceleración donde a la segunda etapa le falta el costo c.",
    muestra: "La alerta cuando falta un dato.",
    deberian: "Alerta roja: «a la etapa 2 le falta 'c'».",
  },
  mal_d_mayor_t: {
    titulo: "Error: ahorra más de lo que dura (demo)",
    enunciado: "Un caso de aceleración donde la etapa 2 dura 3 min pero dice ahorrar 4.",
    muestra: "La alerta cuando d > t.",
    deberian: "Alerta roja: «en la etapa 2 no se cumple d <= t (4 > 3)».",
  },
  mal_ciclo: {
    titulo: "Error: flujo con ciclo (demo)",
    enunciado: "Un caso en paralelo con flechas A → B → C → A: cada etapa espera a la anterior y la primera espera a la última.",
    muestra: "La alerta cuando el grafo tiene un ciclo.",
    deberian: "Alerta roja: «el grafo tiene un ciclo: no se pueden ordenar las etapas A, B, C».",
  },
  mal_variante: {
    titulo: "Error: variante desconocida (demo)",
    enunciado: "Un caso del monitor con parametros.variante = \"paralelo_rapido\", que no existe.",
    muestra: "La alerta con la lista de variantes que sí se aceptan.",
    deberian: "Alerta roja: «variante desconocida 'paralelo_rapido'».",
  },
  mal_json_roto: {
    titulo: "Error: JSON mal escrito (demo)",
    enunciado: "Un archivo al que le falta una coma entre dos etapas.",
    muestra: "La alerta con la línea y la columna del error.",
    deberian: "Alerta roja: JSON mal escrito en la línea 6, columna 5.",
  },
  mal_categoria_inexistente: {
    titulo: "Error: riesgo que no existe (demo)",
    enunciado: "Un caso de auditoría donde la revisión I2 dice cubrir el riesgo Z, que no está en la lista de categorías.",
    muestra: "La alerta cuando una interacción cubre una categoría desconocida.",
    deberian: "Alerta roja: «I2 cubre 'Z', que no está en 'categorias'».",
  },
  mal_flujo_no_cadena_conjunto: {
    titulo: "Error: presupuesto conjunto con ramas (demo)",
    enunciado: "Un caso del monitor con variante presupuesto_conjunto, pero el flujo tiene ramas (E01 → E02 y E01 → E03). El presupuesto conjunto supone etapas en fila.",
    muestra: "La alerta cuando el flujo no es una cadena.",
    deberian: "Alerta roja: «el flujo no es la cadena de las etapas en orden».",
    monitor: true,
  },

  // ------------------------------------------------------------- Casos que salen de casos_demo/
  monitor_completo_demo_aceleracion: {
    titulo: "Demo del monitor: acelerar la cadena",
    enunciado: "Las 6 etapas del archivo completo en fila: recepción 12 min, clasificación 9, identidad 15, análisis 10, aprobación 8 y notificación 11 (65 en total). Hay 12 de presupuesto para mejoras.",
    muestra: "El caso de aceleración que sale del archivo completo del monitor.",
    deberian: "Acelerar 1, 3 y 5 (costo 12 de 12); la duración baja de 65 a 51.",
    monitor: true,
  },
  monitor_completo_demo_auditoria: {
    titulo: "Demo del monitor: auditar sin costos",
    enunciado: "Las 6 etapas del archivo completo, cada una con una auditoría completa que cubre algunos de los 5 riesgos (privacidad, sesgo, seguridad, formato y cumplimiento). Se quiere usar la menor cantidad de auditorías.",
    muestra: "El caso de auditoría sin costos que sale del archivo completo.",
    deberian: "El voraz elige E03 y E04 (2) y el mínimo también es 2.",
    monitor: true,
  },
  monitor_completo_demo_ponderada: {
    titulo: "Demo del monitor: auditar con costos",
    enunciado: "Las mismas 6 auditorías, ahora con su costo (5, 6, 9, 4, 3 y 7). En E01 y E04 viene en costo_auditoria; en las demás se toma el de la variación «completa».",
    muestra: "Que el costo sale de costo_auditoria o, si falta, de la variación «completa».",
    deberian: "El voraz con costos elige E04 y E03 por 13, igual que el mínimo.",
    monitor: true,
  },
  monitor_completo_demo_conjunto: {
    titulo: "Demo del monitor: presupuesto conjunto",
    enunciado: "Las 6 etapas en fila (65 min) y las 6 auditorías con costo, con un único presupuesto de 30 para auditar y acelerar.",
    muestra: "El caso combinado que sale del archivo completo.",
    deberian: "Las dos auditan E03 y E04 por 13, sobran 17 y aceleran 1, 2, 3 y 6: 65 → 45. Pérdida 0.",
    monitor: true,
  },
  monitor_completo_demo_dag: {
    titulo: "Demo del monitor: la cadena como grafo",
    enunciado: "Las 6 etapas del archivo completo con sus flechas E01 → E02 → … → E06, y 12 de presupuesto.",
    muestra: "Que aun en una cadena la heurística de la ruta crítica puede quedar por encima del exacto.",
    deberian: "La heurística acelera E01, E06 y E02: 65 → 52. El exacto acelera E01, E03 y E05: 65 → 51.",
    monitor: true,
  },
  monitor_variantes_demo_1_ponderada: {
    titulo: "Demo del monitor: auditoría ponderada",
    enunciado: "4 etapas con auditorías de costo 7, 3, 3 y 2 que cubren 4 riesgos. E01 cubre tres riesgos pero es la más cara.",
    muestra: "El voraz con costos prefiere dos auditorías baratas a una cara.",
    deberian: "El voraz con costos elige E02 y E03 por 6, igual que el mínimo. Sin costos elegía E01 y E03.",
    monitor: true,
  },
  monitor_variantes_demo_2_conjunto: {
    titulo: "Demo del monitor: presupuesto conjunto",
    enunciado: "4 etapas en fila (10, 8, 12 y 6 min) y 4 riesgos; las auditorías cuestan 4, 2, 6 y 1. Hay un único presupuesto de 14.",
    muestra: "Un presupuesto conjunto pequeño del monitor.",
    deberian: "Las dos auditan E01, E02 y E04 por 7, sobran 7 y aceleran 2 y 3: 36 → 27. Pérdida 0.",
    monitor: true,
  },
  monitor_variantes_demo_3_dag: {
    titulo: "Demo del monitor: paralelo sin cruces",
    enunciado: "5 etapas: E01 (4 min) se abre en dos ramas, E02 (9) y E03 (6) → E04 (5), que se juntan en E05 (3). Hay 5 de presupuesto.",
    muestra: "Dos ramas sin cruces donde la heurística no llega al óptimo.",
    deberian: "La heurística acelera E04 y E02: 18 → 15. El exacto acelera E01, E03 y E05: 18 → 13.",
    monitor: true,
  },
  monitor_variantes_demo_4_dag: {
    titulo: "Demo del monitor: paralelo con cruces",
    enunciado: "6 etapas: E01 se abre en E02 y E03, y las flechas se cruzan (E02 y E03 van tanto a E04 como a E05) antes de juntarse en E06. Hay 6 de presupuesto.",
    muestra: "Un grafo con cruces donde la heurística queda a 1 del óptimo.",
    deberian: "La heurística acelera E04, E05 y E01: 21 → 17. El exacto acelera E01, E02 y E04: 21 → 16.",
    monitor: true,
  },
  lote_mixto_demo_1_aceleracion: {
    titulo: "Lote mixto: acelerar",
    enunciado: "4 revisiones en fila de 6, 10, 4 y 8 min (28 en total), con mejoras que cuestan 3, 4, 2 y 3. Hay 7 de presupuesto.",
    muestra: "El caso de aceleración del lote mixto.",
    deberian: "Acelerar 2 y 4 (costo 7 de 7); la duración baja de 28 a 20.",
  },
  lote_mixto_demo_2_auditoria: {
    titulo: "Lote mixto: auditar",
    enunciado: "5 riesgos (S, P, F, A, T) y 4 revisiones: I1 cubre S, P; I2 cubre P, F, A; I3 cubre A, T; I4 cubre S, T.",
    muestra: "El caso de auditoría del lote mixto.",
    deberian: "El voraz elige I2 e I4 (2) y el mínimo también es 2.",
  },
  lote_mixto_demo_3_ponderada: {
    titulo: "Lote mixto: auditar con costos",
    enunciado: "4 riesgos y 4 revisiones con costo: I1 (S, P, F) cuesta 9, I2 (S, P) 4, I3 (F, A) 4 e I4 (A) 2.",
    muestra: "El caso ponderado del lote mixto.",
    deberian: "El voraz con costos elige I2 e I3 por 8, igual que el mínimo. Sin costos elegía I1 e I3.",
  },
  lote_mixto_demo_4_conjunto: {
    titulo: "Lote mixto: presupuesto conjunto",
    enunciado: "3 etapas en fila (9, 7 y 5 min), 3 riesgos y revisiones de costo 8, 4 y 3, con un único presupuesto de 16.",
    muestra: "El caso combinado del lote mixto.",
    deberian: "Las dos auditan I2 e I3 por 7, sobran 9 y aceleran las tres etapas: 21 → 13. Pérdida 0.",
  },
  lote_mixto_demo_5_dag: {
    titulo: "Lote mixto: en paralelo",
    enunciado: "A (4 min) se abre en B (6) y C (3), que se juntan en D (5). Hay 4 de presupuesto.",
    muestra: "El caso en paralelo del lote mixto.",
    deberian: "La heurística y el exacto aceleran A y B: 15 → 10.",
  },
  lote_con_un_error_1_aceleracion: {
    titulo: "Lote con error: acelerar",
    enunciado: "3 revisiones de 7, 5 y 6 min con mejoras que cuestan 2, 3 y 2. Hay 5 de presupuesto.",
    muestra: "Uno de los casos buenos del lote con un error.",
    deberian: "Acelerar 1 y 2 (costo 5 de 5); la duración baja de 18 a 13.",
  },
  lote_con_un_error_2_auditoria: {
    titulo: "Lote con error: auditar",
    enunciado: "3 riesgos (S, P, F) y 3 revisiones: I1 cubre S, P; I2 cubre P, F; I3 cubre F.",
    muestra: "Uno de los casos buenos del lote con un error.",
    deberian: "El voraz elige I1 e I2 (2) y el mínimo también es 2.",
  },
  lote_con_un_error_4_conjunto: {
    titulo: "Lote con error: presupuesto conjunto",
    enunciado: "2 etapas (6 y 4 min) y 2 riesgos con revisiones de 5, 2 y 2. Hay un único presupuesto de 10.",
    muestra: "Uno de los casos buenos del lote con un error.",
    deberian: "Las dos auditan I2 e I3 por 4, sobran 6 y aceleran las dos etapas: 10 → 6. Pérdida 0.",
  },
  lote_con_un_error_5_dag: {
    titulo: "Lote con error: en paralelo",
    enunciado: "A (4 min) y B (3 min) a la vez, y C (5 min) espera a las dos. Hay 3 de presupuesto.",
    muestra: "Uno de los casos buenos del lote con un error.",
    deberian: "La heurística y el exacto aceleran A y C: 9 → 6.",
  },
};

/** Clave de un archivo: sin ".json", sin el sello de subida ni el sufijo -2, -3… */
window.claveDescripcion = function (archivo) {
  return String(archivo).replace(/\.json$/, "").replace(/^\d{8}-\d{6}_/, "").replace(/-\d+$/, "");
};
