# Prueba de formatos de entrada

Diecisiete archivos para comprobar que el programa acepta todos los formatos (monitor completo, monitor con variante, formato propio, lotes) y que rechaza bien los archivos malos.
Los resultados de abajo salieron de correr cada archivo con `python src/main.py casos_demo/formatos_prueba/<archivo>`.

**En la web:** botón «Subir archivo». **En la terminal:** `python src/main.py casos_demo/formatos_prueba/<archivo>`. Todos juntos: `python src/main.py casos_demo/formatos_prueba --entrega`.

## Formato del monitor

| Archivo | Qué es | En la web | Resultado esperado |
|---|---|---|---|
| 01_monitor_completo.json | Monitor sin `variante`: un caso por problema | 5 casos, uno por pestaña | Acelerar: [2, 3, 5], 52 → 39 · Auditar: {E03, E01} (2), óptimo 2 · Ponderada: {E01, E04, E02}, costo 9 = óptimo · Conjunto: a* = 9, [1, 2, 5, 6], 52 → 40, pérdida 0 · Paralelo (cadena): heurística 40, exacto 39 |
| 02_monitor_ponderada.json | `variante: auditoria_ponderada` | 1 caso en Ponderada | {E01, E04, E02}, costo 9 = óptimo 9 |
| 03_monitor_conjunto.json | `variante: presupuesto_conjunto` (B = 18) | 1 caso en Presupuesto conjunto | a* = 9 = a_v, acelera [1, 2, 5, 6], 52 → 40, pérdida 0 |
| 04_monitor_paralelo_sin_cruce.json | `variante: paralelo_sin_cruce` (B = 8) | 1 caso en En paralelo | Dura 45; heurística {E05, E01, E06} → 35; exacto 35 (la heurística es óptima) |
| 05_monitor_paralelo_con_cruces.json | `variante: paralelo_con_cruces` (B = 8) | 1 caso en En paralelo | Dura 37; heurística {E05, E01, E06} → 31; exacto {E01, E03} → 28 (la heurística NO es óptima) |

## Formato propio (un problema por archivo)

| Archivo | Tipo | Resultado esperado |
|---|---|---|
| 06_propio_acelerar.json | sin `tipo` (Acelerar), B = 7 | Acelera [1, 4], costo 7, 28 → 19 |
| 07_propio_auditar.json | `auditoria` sin costos | {X2, X1} (2), óptimo 2 |
| 08_propio_ponderada.json | `auditoria` con costos | Voraz ponderado {X4, X2, X3}, costo 15; óptimo 13 (el voraz falla); 15/13 ≈ 1,15 ≤ H(4) |
| 09_propio_conjunto.json | `combinado`, B = 20 | Exacta: a* = 13, [1, 4], 28 → 19 · Voraz: a_v = 15, [4], 28 → 22 · Pérdida 3 |
| 10_propio_paralelo.json | `dag`, B = 5 | Dura 15; heurística {D, B} → 9; exacto 9 |

## Lotes (varios casos en un archivo)

| Archivo | Qué es | Resultado esperado |
|---|---|---|
| 11_lote_lista.json | Lista `[ … ]` con 06, 07 y 10 | 3 casos, los mismos resultados de 06, 07 y 10 |
| 12_lote_mezclado.json | `{"casos": [ … ]}` con monitor y propio mezclados (02, 09, 04) | 3 casos, los mismos resultados de 02, 09 y 04 |
| 16_lote_con_un_error.json | Lote con un caso malo en el medio | 2 ✓ y 1 ✗: «lote #2: en la etapa 1 no se cumple d <= t (5 > 3)». Los otros dos corren igual |

## Archivos malos (deben fallar con un mensaje claro, sin caerse)

| Archivo | Mensaje esperado |
|---|---|
| 13_mal_variante.json | variante desconocida 'paralelo'; se conocen 'auditoria_ponderada', 'presupuesto_conjunto', 'paralelo_sin_cruce', 'paralelo_con_cruces' |
| 14_mal_falta_presupuesto.json | la variante 'presupuesto_conjunto' necesita parametros.presupuesto_conjunto_aceleracion_y_auditoria |
| 15_mal_ciclo.json | el grafo tiene un ciclo: no se pueden ordenar las etapas A, C, D |
| 17_mal_json_roto.json | el archivo no es JSON válido (… line 4 column 3): falta una coma |
