# Experimentos

Registro de cada experimento (CLAUDE.md regla 1). RPS sobre el resultado a 90' en partidos UCL
salvo que la nota diga otra cosa. IC95 = bootstrap con 2000 remuestreos (MODELO §8).
Si los IC se solapan, no se declara mejora.

| fecha | modelo | split | n | RPS | IC95 | log-loss | Brier | nota |
|---|---|---|---|---|---|---|---|---|
| 2026-12-16 | maher__min_partidos=5__ventana_dias=1825 | tuning | 619 | 0.1884 | [0.1767, 0.2002] | 0.9242 | 0.5456 | UCL; commit 190cf1b; `python -m simchamp.evaluacion.walk_forward --modelo maher --split tuning --param ventana_dias=1825 --param min_partidos=5` |
| 2026-12-16 | motor_v1 | tuning | 619 | 0.2573 | [0.2397, 0.2762] | 1.1908 | 0.6946 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0689 [+0.0514, +0.0870]; commit 6b89b14; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split tuning` |
| 2026-12-16 | motor_v1__media_xg=0.4 | tuning | 619 | 0.2376 | [0.2253, 0.2510] | 1.1257 | 0.6695 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0492 [+0.0354, +0.0633]; commit 6b89b14; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split tuning --param media_xg=0.4` |
| 2026-12-16 | maher__min_partidos=5__ventana_dias=1825 | tuning | 10313 | 0.2057 | [0.2032, 0.2082] | 0.9989 | 0.5957 | ligas; commit 190cf1b; `python -m simchamp.evaluacion.walk_forward --modelo maher --split tuning --param ventana_dias=1825 --param min_partidos=5` |
| 2026-12-16 | motor_v1 | tuning | 10313 | 0.2272 | [0.2235, 0.2310] | 1.0882 | 0.6463 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0215 [+0.0186, +0.0245]; commit 6b89b14; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split tuning` |
| 2026-12-16 | motor_v1__media_xg=0.4 | tuning | 10313 | 0.2202 | [0.2176, 0.2229] | 1.0862 | 0.6527 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0145 [+0.0123, +0.0168]; commit 6b89b14; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split tuning --param media_xg=0.4` |
| 2026-12-16 | maher__min_partidos=5__ventana_dias=1825 | tuning | 10295 | 0.2058 | [0.2034, 0.2084] | 0.9992 | 0.5959 | ligas_con_cuota; commit 190cf1b; `python -m simchamp.evaluacion.walk_forward --modelo maher --split tuning --param ventana_dias=1825 --param min_partidos=5` |
| 2026-12-16 | motor_v1 | tuning | 10295 | 0.2273 | [0.2235, 0.2312] | 1.0886 | 0.6466 | ligas_con_cuota; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0215 [+0.0186, +0.0244]; commit 6b89b14; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split tuning` |
| 2026-12-16 | motor_v1__media_xg=0.4 | tuning | 10295 | 0.2203 | [0.2176, 0.2229] | 1.0865 | 0.6528 | ligas_con_cuota; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0145 [+0.0123, +0.0166]; commit 6b89b14; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split tuning --param media_xg=0.4` |
| 2026-12-16 | mercado | tuning | 10295 | 0.1971 | [0.1944, 0.1997] | 0.9702 | 0.5769 | ligas_con_cuota; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0088 [-0.0102, -0.0074]; commit 6b89b14+cambios; `python -m simchamp.evaluacion.walk_forward --modelo mercado --split tuning` |
| 2026-12-16 | mercado__metodo=shin | tuning | 10295 | 0.1971 | [0.1945, 0.1997] | 0.9703 | 0.5769 | ligas_con_cuota; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0088 [-0.0102, -0.0074]; commit 6b89b14+cambios; `python -m simchamp.evaluacion.walk_forward --modelo mercado --split tuning --param metodo=shin` |
| 2026-12-16 | maher__min_partidos=5__ventana_dias=1825 | tuning | 619 | 0.1884 | [0.1767, 0.2002] | 0.9242 | 0.5456 | UCL; commit 190cf1b; `python -m simchamp.evaluacion.walk_forward --modelo maher --split tuning --param ventana_dias=1825 --param min_partidos=5` |
| 2026-12-16 | maher__min_partidos=5__ventana_dias=365 | tuning | 619 | 0.1986 | [0.1846, 0.2127] | 0.9659 | 0.5673 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0102 [+0.0018, +0.0188]; commit 190cf1b; `python -m simchamp.evaluacion.walk_forward --modelo maher --split tuning --param ventana_dias=365 --param min_partidos=5` |
| 2026-12-16 | maher__min_partidos=5__ventana_dias=730 | tuning | 619 | 0.1945 | [0.1820, 0.2071] | 0.9441 | 0.5585 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0061 [+0.0007, +0.0117]; commit 190cf1b; `python -m simchamp.evaluacion.walk_forward --modelo maher --split tuning --param ventana_dias=730 --param min_partidos=5` |
| 2026-12-16 | maher__min_partidos=5__ventana_dias=1095 | tuning | 619 | 0.1931 | [0.1808, 0.2053] | 0.9536 | 0.5556 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0048 [+0.0008, +0.0085]; commit 190cf1b; `python -m simchamp.evaluacion.walk_forward --modelo maher --split tuning --param ventana_dias=1095 --param min_partidos=5` |
| 2026-12-16 | maher__min_partidos=5__ventana_dias=1460 | tuning | 619 | 0.1888 | [0.1774, 0.2006] | 0.9257 | 0.5462 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0004 [-0.0019, +0.0027]; commit 190cf1b; `python -m simchamp.evaluacion.walk_forward --modelo maher --split tuning --param ventana_dias=1460 --param min_partidos=5` |
| 2026-12-16 | maher__min_partidos=0__ventana_dias=730 | tuning | 619 | 0.1996 | [0.1869, 0.2131] | 0.9895 | 0.5717 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0112 [+0.0048, +0.0179]; commit c55b99f; `python -m simchamp.evaluacion.walk_forward --modelo maher --split tuning --param ventana_dias=730 --param min_partidos=0` |
| 2026-12-16 | maher__min_partidos=10__ventana_dias=730 | tuning | 619 | 0.1958 | [0.1833, 0.2091] | 0.9478 | 0.5614 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0074 [+0.0012, +0.0136]; commit 6b89b14; `python -m simchamp.evaluacion.walk_forward --modelo maher --split tuning --param ventana_dias=730 --param min_partidos=10` |
| 2026-12-16 | maher__min_partidos=0__ventana_dias=1825 | tuning | 619 | 0.1901 | [0.1785, 0.2019] | 0.9411 | 0.5510 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0017 [-0.0000, +0.0040]; commit 6b89b14; `python -m simchamp.evaluacion.walk_forward --modelo maher --split tuning --param ventana_dias=1825 --param min_partidos=0` |
| 2026-12-16 | maher__min_partidos=10__ventana_dias=1825 | tuning | 619 | 0.1884 | [0.1770, 0.2002] | 0.9247 | 0.5456 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0001 [-0.0007, +0.0009]; commit 6b89b14; `python -m simchamp.evaluacion.walk_forward --modelo maher --split tuning --param ventana_dias=1825 --param min_partidos=10` |
| 2026-12-16 | motor_v1__media_xg=0.3 | tuning | 619 | 0.2399 | [0.2283, 0.2524] | 1.1600 | 0.6961 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0515 [+0.0381, +0.0653]; commit 6b89b14; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split tuning --param media_xg=0.3` |
| 2026-12-16 | motor_v1__media_xg=0.5 | tuning | 619 | 0.2386 | [0.2251, 0.2528] | 1.1175 | 0.6615 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0502 [+0.0363, +0.0645]; commit 6b89b14; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split tuning --param media_xg=0.5` |
| 2026-12-16 | motor_v1__media_xg=0.6 | tuning | 619 | 0.2409 | [0.2267, 0.2560] | 1.1230 | 0.6617 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0525 [+0.0379, +0.0676]; commit 6b89b14+cambios; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split tuning --param media_xg=0.6` |
| 2026-12-16 | motor_v1__media_xg=0.7 | tuning | 619 | 0.2438 | [0.2288, 0.2596] | 1.1359 | 0.6657 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0554 [+0.0402, +0.0711]; commit 6b89b14+cambios; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split tuning --param media_xg=0.7` |
| 2026-12-16 | motor_v1__media_xg=0.8 | tuning | 619 | 0.2468 | [0.2314, 0.2634] | 1.1514 | 0.6713 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0584 [+0.0425, +0.0747]; commit 6b89b14+cambios; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split tuning --param media_xg=0.8` |
| 2026-12-16 | maher__min_partidos=5__ventana_dias=1825 | holdout | 753 | 0.1931 | [0.1831, 0.2036] | 0.9121 | 0.5352 | UCL; commit e513d0e; `python -m simchamp.evaluacion.walk_forward --modelo maher --split holdout --param ventana_dias=1825 --param min_partidos=5 --confirmar-holdout --nota cierre Fase 2 (config elegida en tuning)` |
| 2026-12-16 | motor_v1 | holdout | 753 | 0.2393 | [0.2245, 0.2553] | 1.0669 | 0.6321 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0462 [+0.0299, +0.0627]; commit e513d0e; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split holdout --confirmar-holdout --nota cierre Fase 2 (config elegida en tuning)` |
| 2026-12-16 | motor_v1__media_xg=0.4 | holdout | 753 | 0.2276 | [0.2177, 0.2381] | 1.0612 | 0.6319 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0345 [+0.0221, +0.0469]; commit e513d0e; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split holdout --param media_xg=0.4 --confirmar-holdout --nota cierre Fase 2 (config elegida en tuning)` |
| 2026-12-16 | maher__min_partidos=5__ventana_dias=1825 | holdout | 11667 | 0.2063 | [0.2041, 0.2086] | 1.0078 | 0.6024 | ligas; commit e513d0e; `python -m simchamp.evaluacion.walk_forward --modelo maher --split holdout --param ventana_dias=1825 --param min_partidos=5 --confirmar-holdout --nota cierre Fase 2 (config elegida en tuning)` |
| 2026-12-16 | motor_v1 | holdout | 11667 | 0.2248 | [0.2216, 0.2283] | 1.0889 | 0.6477 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0186 [+0.0160, +0.0212]; commit e513d0e; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split holdout --confirmar-holdout --nota cierre Fase 2 (config elegida en tuning)` |
| 2026-12-16 | motor_v1__media_xg=0.4 | holdout | 11667 | 0.2172 | [0.2149, 0.2196] | 1.0747 | 0.6456 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0109 [+0.0090, +0.0128]; commit e513d0e; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split holdout --param media_xg=0.4 --confirmar-holdout --nota cierre Fase 2 (config elegida en tuning)` |
| 2026-12-16 | maher__min_partidos=5__ventana_dias=1825 | holdout | 11652 | 0.2063 | [0.2040, 0.2086] | 1.0080 | 0.6026 | ligas_con_cuota; commit e513d0e; `python -m simchamp.evaluacion.walk_forward --modelo maher --split holdout --param ventana_dias=1825 --param min_partidos=5 --confirmar-holdout --nota cierre Fase 2 (config elegida en tuning)` |
| 2026-12-16 | motor_v1 | holdout | 11652 | 0.2251 | [0.2216, 0.2286] | 1.0900 | 0.6484 | ligas_con_cuota; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0188 [+0.0160, +0.0214]; commit e513d0e; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split holdout --confirmar-holdout --nota cierre Fase 2 (config elegida en tuning)` |
| 2026-12-16 | motor_v1__media_xg=0.4 | holdout | 11652 | 0.2174 | [0.2150, 0.2200] | 1.0754 | 0.6460 | ligas_con_cuota; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0111 [+0.0092, +0.0132]; commit e513d0e; `python -m simchamp.evaluacion.walk_forward --modelo motor_v1 --split holdout --param media_xg=0.4 --confirmar-holdout --nota cierre Fase 2 (config elegida en tuning)` |
| 2026-12-16 | mercado | holdout | 11652 | 0.1968 | [0.1944, 0.1992] | 0.9767 | 0.5818 | ligas_con_cuota; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0094 [-0.0107, -0.0081]; commit e513d0e; `python -m simchamp.evaluacion.walk_forward --modelo mercado --split holdout --confirmar-holdout --nota cierre Fase 2 (config elegida en tuning)` |

---

## Resumen Fase 2 (2026-12-16)

1. Línea base A (Maher, 5 temporadas, ≥ 5 partidos): RPS UCL 0.1884 [0.1767, 0.2002] en tuning y 0.1931 [0.1831, 0.2036] en holdout.
2. Línea base B (motor v1 reproducido): 0.2573 en tuning y 0.2393 en holdout; predice ~6.1 goles por partido UCL (reales 3.1–3.2).
3. B calibrado (mediaXg 0.4): 0.2376 y 0.2276; sigue peor que A por +0.035 [+0.022, +0.047] en holdout (DM p = 4e-8).
4. Mercado sin margen (potencia ≈ Shin), solo ligas: 0.1968 vs 0.2063 de Maher en holdout (ΔRPS −0.0094 [−0.0107, −0.0081]); en UCL no hay cuotas.
5. Calibración: Maher sin desvío sistemático; el v1 es sobreconfiado (curvas planas) y subestima el empate (14% vs 21.5% real).

---

## Cobertura de datos — Fase 1 (corte 2026-12-16)

Generado con `python -m simchamp.normalizar.cobertura` sobre `data/interim/partidos.parquet`
(90 232 partidos: openfootball 3 390 · football-data.org 144 · Football-Data.co.uk 86 698).

#### Partidos UEFA por temporada

| temporada   |   UCL |   UEL |   UECL | UCL 90'   |   UCL pendientes | UCL con cuota   |
|:------------|------:|------:|-------:|:----------|-----------------:|:----------------|
| 2011-12     |   125 |     0 |      0 | 100%      |                0 | 0%              |
| 2012-13     |   125 |     0 |      0 | 100%      |                0 | 0%              |
| 2013-14     |   125 |     0 |      0 | 100%      |                0 | 0%              |
| 2014-15     |   125 |     0 |      0 | 100%      |                0 | 0%              |
| 2015-16     |   125 |     0 |      0 | 100%      |                0 | 0%              |
| 2016-17     |   125 |     0 |      0 | 100%      |                0 | 0%              |
| 2017-18     |   125 |     0 |      0 | 100%      |                0 | 0%              |
| 2018-19     |   125 |     0 |      0 | 100%      |                0 | 0%              |
| 2019-20     |   119 |     0 |      0 | 100%      |                0 | 0%              |
| 2020-21     |   125 |   205 |      0 | 100%      |                0 | 0%              |
| 2021-22     |   125 |   141 |    141 | 100%      |                0 | 0%              |
| 2022-23     |   125 |   141 |    141 | 100%      |                0 | 0%              |
| 2023-24     |   125 |   141 |    141 | 100%      |                0 | 0%              |
| 2024-25     |   189 |   189 |    153 | 100%      |                0 | 0%              |
| 2025-26     |   189 |     0 |      0 | 100%      |                0 | 0%              |
| 2026-27     |   144 |     0 |      0 | 100%      |               36 | 0%              |

#### Ligas domésticas (Football-Data.co.uk)

| competicion   |   partidos | desde   | hasta   | tiros   | cuota_1x2   | cuota_ou   | pinnacle   |
|:--------------|-----------:|:--------|:--------|:--------|:------------|:-----------|:-----------|
| AUT           |       2734 | 2012-13 | 2026-27 | 0%      | 100%        | 0%         | 92%        |
| BEL           |       4131 | 2011-12 | 2026-27 | 65%     | 94%         | 54%        | 86%        |
| DEN           |       3054 | 2012-13 | 2026-27 | 0%      | 100%        | 0%         | 93%        |
| ENG           |       5850 | 2011-12 | 2026-27 | 100%    | 94%         | 48%        | 88%        |
| ESP           |       5862 | 2011-12 | 2026-27 | 100%    | 94%         | 48%        | 87%        |
| FIN           |       2723 | 2012    | 2026    | 0%      | 100%        | 0%         | 93%        |
| FRA           |       5503 | 2011-12 | 2026-27 | 100%    | 93%         | 45%        | 88%        |
| GER           |       4707 | 2011-12 | 2026-27 | 100%    | 93%         | 47%        | 88%        |
| GRE           |       3816 | 2011-12 | 2026-27 | 59%     | 90%         | 46%        | 83%        |
| IRL           |       2744 | 2012    | 2026    | 0%      | 100%        | 0%         | 93%        |
| ITA           |       5850 | 2011-12 | 2026-27 | 100%    | 93%         | 48%        | 88%        |
| NED           |       4658 | 2011-12 | 2026-27 | 61%     | 93%         | 47%        | 87%        |
| NOR           |       3622 | 2012    | 2026    | 0%      | 100%        | 0%         | 92%        |
| POL           |       4242 | 2012-13 | 2026-27 | 0%      | 100%        | 0%         | 92%        |
| POR           |       4517 | 2011-12 | 2026-27 | 64%     | 95%         | 50%        | 88%        |
| ROU           |       4333 | 2012-13 | 2026-27 | 0%      | 100%        | 0%         | 91%        |
| RUS           |       3416 | 2012-13 | 2026-27 | 0%      | 100%        | 0%         | 95%        |
| SCO           |       3476 | 2011-12 | 2026-27 | 100%    | 93%         | 48%        | 85%        |
| SUI           |       2777 | 2012-13 | 2026-27 | 0%      | 100%        | 0%         | 90%        |
| SWE           |       3624 | 2012    | 2026    | 0%      | 100%        | 0%         | 93%        |
| TUR           |       5059 | 2011-12 | 2026-27 | 63%     | 93%         | 51%        | 87%        |

#### Equipos

- 715 equipos, 945 alias, 0 por revisar.
- Equipos UCL sin id: 0.
- Equipos UCL 2011-12 → hoy: 114; de ligas sin datos domésticos: 21 (AZE, BLR, BUL, CRO, CYP, CZE, HUN, ISR, KAZ, MDA, SRB, SVK, SVN, UKR).

#### Notas

- **openfootball** solo trae UEL desde 2020-21 y UECL de 2021-22 a 2024-25; en 2025-26 solo
  la CL completa (UEL/UECL solo previas). Menos puentes entre ligas antes de 2020.
- **UCL 2025-26**: football-data.org y openfootball coinciden en 189/189 partidos (fecha, 90',
  prórroga, penales, fase, ida/vuelta). La CL 2026-27 sale de football-data.org.
- **Cuotas UCL: 0%.** Falta OddsPapi (ver pendientes). Las ligas tienen cierres desde ~2012-13
  (más de lo que esperaba el PLAN); en 2026-27 ya no hay Pinnacle y se usa el promedio de cierre.
- **Tiros a puerta**: solo en las 11 ligas principales (BEL, GRE, NED, POR y TUR desde ~2017).
  Las 10 ligas extra no traen tiros ni O/U.
- **21 equipos UCL** son de ligas sin datos domésticos (CZE, CRO, SRB, UKR, ...): su fuerza sale
  solo de los partidos europeos.
- **Elo** (`public/data/elo.json`): 385 equipos activos. Top al corte: Barcelona 1855, PSG 1822,
  Real Madrid 1819, Arsenal 1791, Bayern 1761.

---

## Fase 6 — En vivo: repeticiones StatsBomb (2026-12-17)

Generado con `python -m simchamp.evaluacion.repeticion_envivo --figuras --exportar --registrar`. Entrenamiento: Mundial 2018 + Euro 2020 (115 partidos); prueba: Mundial 2022 + Euro 2024 (115 partidos), corrida una sola vez con la configuración elegida en entrenamiento. Resultado a 90'. Datos: StatsBomb Open Data.

- Prior λ0: constante λ0 = 1.309 (goles medios por equipo a 90' en entrenamiento, sin localía). xG sintético con coeficientes ajustados solo en entrenamiento.
- t = 45 es el descanso; t = 90 es el reloj en 90:00 (falta el descuento).
- Rojas: ×0.68 propia y ×1.30 rival (MODELO; 9 rojas en entrenamiento no alcanzan para calibrar).

#### Calibración en entrenamiento

RPS medio (t = 15…90) por β0 (filas) y escala s de la tabla de marcador (columnas; s = 1 es MODELO §6.4, s = 0 sin efecto), con â2 = MODELO (4.5 + 1.0·[|Δg| ≤ 1] + 0.5·eventos). β0 = 1.5 y 2.0 están fuera del rango de MODELO: solo diagnóstico.

| β0 | s = 0 | s = 0.5 | s = 1 | s = 1.5 |
|---|---|---|---|---|
| 1.5 | 0.13779 | 0.13787 | 0.13831 | 0.13915 |
| 2 | 0.13793 | 0.13806 | 0.13856 | 0.13947 |
| 2.5 | 0.13809 | 0.13825 | 0.13879 | 0.13975 |
| 2.75 | 0.13816 | 0.13833 | 0.13889 | 0.13987 |
| 3 | 0.13823 | 0.13841 | 0.13899 | 0.13998 |
| 3.25 | 0.13829 | 0.13849 | 0.13907 | 0.14008 |
| 3.5 | 0.13835 | 0.13855 | 0.13915 | 0.14017 |
| 3.75 | 0.13840 | 0.13862 | 0.13922 | 0.14025 |
| 4 | 0.13845 | 0.13867 | 0.13929 | 0.14032 |

Con la otra fórmula de â2 (MCO entrenamiento) y el mismo β0 y s: RPS 0.13817 (elegida: 0.13809).

Elegido: β0 = 2.5, s = 0, â2 = MODELO.

#### RPS por minuto (prueba, configuración final)

| t | n | RPS prueba [IC95] | log-loss | Brier | RPS entrenamiento |
|---|---|---|---|---|---|
| 0 | 115 | 0.2284 [0.2170, 0.2387] | 1.0981 | 0.6661 | 0.2330 |
| 15 | 115 | 0.2195 [0.1969, 0.2426] | 1.0691 | 0.6416 | 0.2145 |
| 30 | 115 | 0.1884 [0.1658, 0.2122] | 0.9678 | 0.5779 | 0.1956 |
| 45 | 115 | 0.1592 [0.1304, 0.1889] | 0.8655 | 0.5083 | 0.1673 |
| 60 | 115 | 0.1235 [0.0957, 0.1517] | 0.7258 | 0.4225 | 0.1221 |
| 75 | 115 | 0.1121 [0.0848, 0.1399] | 0.6823 | 0.4040 | 0.0787 |
| 90 | 115 | 0.0504 [0.0283, 0.0761] | 0.3570 | 0.1967 | 0.0503 |

#### Ablaciones (prueba; informativas, no se usaron para elegir)

Δ = RPS de la variante − RPS de la final, pareado por partido (Δ > 0: la variante es peor). Regla 1: si el IC incluye 0 no se declara diferencia.

| variante | RPS t=0 | RPS t=60 | RPS medio t=15…90 | Δ vs final [IC95] |
|---|---|---|---|---|
| final (xG sintético) | 0.2284 | 0.1235 | 0.1422 | +0.0000 [+0.0000, +0.0000] |
| sin xG (λ fijo) | 0.2284 | 0.1231 | 0.1434 | +0.0012 [-0.0015, +0.0040] |
| con tabla de marcador de MODELO (s = 1) | 0.2282 | 0.1243 | 0.1420 | -0.0002 [-0.0024, +0.0019] |
| sin rojas | 0.2284 | 0.1237 | 0.1428 | +0.0006 [+0.0000, +0.0019] |
| Poisson puro (sin xG, marcador ni rojas) | 0.2284 | 0.1233 | 0.1440 | +0.0018 [-0.0009, +0.0047] |
| MODELO sin calibrar (β0 = 3.25, s = 1) | 0.2282 | 0.1241 | 0.1422 | +0.0000 [-0.0024, +0.0023] |
| xG de StatsBomb (referencia) | 0.2284 | 0.1218 | 0.1423 | +0.0001 [-0.0017, +0.0020] |

#### Calibración en el minuto 60 (prueba, quintiles)

| resultado | quintil | n | p media | frecuencia |
|---|---|---|---|---|
| local | 1 | 23 | 0.031 | 0.043 |
| local | 2 | 23 | 0.197 | 0.130 |
| local | 3 | 23 | 0.285 | 0.217 |
| local | 4 | 23 | 0.661 | 0.739 |
| local | 5 | 23 | 0.908 | 0.870 |
| empate | 1 | 23 | 0.028 | 0.087 |
| empate | 2 | 23 | 0.173 | 0.174 |
| empate | 3 | 23 | 0.206 | 0.217 |
| empate | 4 | 23 | 0.415 | 0.435 |
| empate | 5 | 23 | 0.477 | 0.565 |
| visita | 1 | 23 | 0.018 | 0.043 |
| visita | 2 | 23 | 0.090 | 0.000 |
| visita | 3 | 23 | 0.252 | 0.217 |
| visita | 4 | 23 | 0.417 | 0.478 |
| visita | 5 | 23 | 0.842 | 0.783 |

Promedio en t = 60, p media vs frecuencia observada: local 0.417 vs 0.400; empate 0.260 vs 0.296; visita 0.324 vs 0.304.

Figuras: `docs/figuras/envivo_rps_tramos.png`, `docs/figuras/envivo_calibracion_60.png`, `docs/figuras/envivo_xg_sintetico.png`.

#### Lectura (5 líneas)

1. Criterio de aceptación de la Fase 6 cumplido en la prueba: el RPS baja de 0.228 (t = 0) a 0.050 (t = 90), sin subir en ningún tramo.
2. A t = 75 la prueba (0.112) queda peor que el entrenamiento (0.079). Coincide con más goles desde el minuto 75 en el Mundial 2022 (0.66 por partido, contra 0.57 en los otros tres torneos) y con descuentos más largos (7.4 min de media en el 2T).
3. Regla 1: ninguna ablación tiene un IC95 pareado que excluya 0 (Diebold-Mariano: p = 0.39 sin xG, 0.21 Poisson puro). "Sin rojas" cambia solo 3 partidos (7 rojas en la prueba).
4. Calibración en el minuto 60: los quintiles caen sobre la diagonal dentro del IC95. El empate sale algo bajo (0.260 frente a 0.296; error estándar ≈ 0.043), igual que en t = 0 (0.263): viene del prior constante.
5. Siguiente: recalibrar con el prior de Dixon-Coles internacional (`docs/PENDIENTES.md`) y probar en una jornada real de la UCL con el proxy.
