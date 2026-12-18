# Registro de corridas sobre el holdout (UCL 2021-22 → 2025-26)

Cada vez que un modelo se evalúa en el holdout queda una línea aquí. Los
hiperparámetros se eligen SOLO con el split de tuning; esta tabla permite
auditarlo (fecha y commit de cada corrida).

| fecha | etiqueta | commit | n UCL | RPS UCL | nota |
|---|---|---|---|---|---|
| 2026-12-16 22:17 | `maher__min_partidos=5__ventana_dias=1825` | e513d0e | 753 | 0.1931 | cierre Fase 2 (config elegida en tuning) |
| 2026-12-16 22:17 | `motor_v1` | e513d0e | 753 | 0.2393 | cierre Fase 2 (config elegida en tuning) |
| 2026-12-16 22:17 | `motor_v1__media_xg=0.4` | e513d0e | 753 | 0.2276 | cierre Fase 2 (config elegida en tuning) |
| 2026-12-16 22:17 | `mercado` | e513d0e | 753 | nan | cierre Fase 2 (config elegida en tuning) |
| 2026-12-17 05:51 | `dixon_coles__neutral=True` | b117e82 | 753 | 0.1931 | cierre Fase 3 (modelo final elegido en tuning) |
| 2026-12-17 05:52 | `dixon_coles__neutral=True+mkt__w=1.00` | b117e82+cambios | 753 | 0.1931 | cierre Fase 3 (w elegido en tuning) |
| 2026-12-17 05:52 | `dixon_coles__neutral=True+pool__w=1.00` | b117e82+cambios | 753 | 0.1931 | cierre Fase 3 (w elegido en tuning) |

## Prueba del modo en vivo (Mundial 2022 + Euro 2024, StatsBomb Open Data, 115 partidos)

Registro agregado en la auditoría (2026-12-17). La configuración se elige siempre en entrenamiento
(Mundial 2018 + Euro 2020); cada corrida sobre la prueba deja una línea aquí ANTES de mirarla.

| fecha | commit | configuración evaluada | RPS t = 0 | RPS medio t = 15…90 | elegido con la prueba |
|---|---|---|---|---|---|
| 2026-12-17 05:50 | 0cd7954 | Fase 6: prior constante, β0 = 2.5, xG y rojas activos (más ablaciones informativas en la misma corrida) | 0.2284 | 0.1422 | nada |
| 2026-12-17 ~15:00 | 95ff6ce (antes del commit) | prior de Dixon-Coles internacional, todo activado (β0 = 4.0, s = 1) | 0.2093 | 0.1375 | nada |
| 2026-12-17 ~16:00 | 95ff6ce | lo publicado: Poisson puro con prior de Dixon-Coles (la regla de activación, calculada en entrenamiento, apagó xG, marcador y rojas) | 0.2099 | 0.1391 | nada |

Fuente de cada número: `docs/experimentos.md`, secciones "Fase 6 — En vivo: repeticiones StatsBomb"
(fila "final (xG sintético)") y "Fase 6 — En vivo con prior de Dixon-Coles internacional" ("Transparencia y
lectura" y fila "publicado").
