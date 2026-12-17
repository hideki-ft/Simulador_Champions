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
