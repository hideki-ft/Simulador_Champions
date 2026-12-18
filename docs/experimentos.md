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
| 2026-12-17 | dixon_coles__vida_media=90 | tuning | 619 | 0.2010 | [0.1865, 0.2163] | 0.9838 | 0.5715 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0126 [+0.0031, +0.0224]; commit ca4a0f3; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param vida_media=90` |
| 2026-12-17 | dixon_coles__vida_media=180 | tuning | 619 | 0.1952 | [0.1821, 0.2088] | 0.9490 | 0.5598 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0068 [+0.0001, +0.0137]; commit fbe3367+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param vida_media=180` |
| 2026-12-17 | dixon_coles__vida_media=270 | tuning | 619 | 0.1922 | [0.1799, 0.2052] | 0.9378 | 0.5537 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0038 [-0.0013, +0.0088]; commit ca4a0f3; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param vida_media=270` |
| 2026-12-17 | dixon_coles__vida_media=365 | tuning | 619 | 0.1906 | [0.1786, 0.2032] | 0.9324 | 0.5503 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0022 [-0.0018, +0.0061]; commit ca4a0f3; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param vida_media=365` |
| 2026-12-17 | dixon_coles__vida_media=540 | tuning | 619 | 0.1895 | [0.1777, 0.2017] | 0.9283 | 0.5479 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0011 [-0.0017, +0.0038]; commit ca4a0f3; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param vida_media=540` |
| 2026-12-17 | dixon_coles__vida_media=730 | tuning | 619 | 0.1890 | [0.1772, 0.2008] | 0.9266 | 0.5469 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0006 [-0.0015, +0.0027]; commit ca4a0f3; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param vida_media=730` |
| 2026-12-17 | dixon_coles__vida_media=90 | tuning | 10313 | 0.2075 | [0.2047, 0.2104] | 1.0091 | 0.6002 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0018 [+0.0001, +0.0035]; commit ca4a0f3; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param vida_media=90` |
| 2026-12-17 | dixon_coles__vida_media=180 | tuning | 10313 | 0.2042 | [0.2015, 0.2069] | 0.9953 | 0.5928 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0016 [-0.0028, -0.0004]; commit fbe3367+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param vida_media=180` |
| 2026-12-17 | dixon_coles__vida_media=270 | tuning | 10313 | 0.2034 | [0.2009, 0.2060] | 0.9925 | 0.5911 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0023 [-0.0032, -0.0014]; commit ca4a0f3; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param vida_media=270` |
| 2026-12-17 | dixon_coles__vida_media=365 | tuning | 10313 | 0.2034 | [0.2009, 0.2059] | 0.9919 | 0.5909 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0024 [-0.0031, -0.0016]; commit ca4a0f3; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param vida_media=365` |
| 2026-12-17 | dixon_coles__vida_media=540 | tuning | 10313 | 0.2036 | [0.2012, 0.2061] | 0.9926 | 0.5914 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0021 [-0.0026, -0.0016]; commit ca4a0f3; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param vida_media=540` |
| 2026-12-17 | dixon_coles__vida_media=730 | tuning | 10313 | 0.2039 | [0.2015, 0.2065] | 0.9935 | 0.5920 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0018 [-0.0022, -0.0014]; commit ca4a0f3; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param vida_media=730` |
| 2026-12-17 | dixon_coles__kappa=0.01 | tuning | 619 | 0.1883 | [0.1767, 0.2001] | 0.9241 | 0.5456 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0001 [-0.0004, +0.0003]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=0.01` |
| 2026-12-17 | dixon_coles__kappa=0.03 | tuning | 619 | 0.1880 | [0.1766, 0.1997] | 0.9229 | 0.5450 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0004 [-0.0011, +0.0002]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=0.03` |
| 2026-12-17 | dixon_coles__kappa=0.1 | tuning | 619 | 0.1876 | [0.1763, 0.1991] | 0.9212 | 0.5441 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0008 [-0.0023, +0.0004]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=0.1` |
| 2026-12-17 | dixon_coles__kappa=0.3 | tuning | 619 | 0.1879 | [0.1767, 0.1991] | 0.9217 | 0.5443 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0005 [-0.0027, +0.0016]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=0.3` |
| 2026-12-17 | dixon_coles__kappa=1 | tuning | 619 | 0.1906 | [0.1798, 0.2018] | 0.9301 | 0.5494 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0022 [-0.0013, +0.0057]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=1` |
| 2026-12-17 | dixon_coles__kappa=3 | tuning | 619 | 0.1964 | [0.1864, 0.2070] | 0.9476 | 0.5611 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0080 [+0.0027, +0.0132]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=3` |
| 2026-12-17 | dixon_coles__kappa=10 | tuning | 619 | 0.2036 | [0.1937, 0.2137] | 0.9689 | 0.5756 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0152 [+0.0079, +0.0222]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=10` |
| 2026-12-17 | dixon_coles__kappa=30 | tuning | 619 | 0.2080 | [0.1988, 0.2177] | 0.9818 | 0.5843 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0196 [+0.0117, +0.0277]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=30` |
| 2026-12-17 | dixon_coles__kappa=100 | tuning | 619 | 0.2127 | [0.2044, 0.2213] | 0.9952 | 0.5937 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0243 [+0.0155, +0.0331]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=100` |
| 2026-12-17 | dixon_coles__kappa_a=0.1__kappa_d=0.3 | tuning | 619 | 0.1876 | [0.1763, 0.1989] | 0.9209 | 0.5439 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0008 [-0.0026, +0.0008]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa_a=0.1 --param kappa_d=0.3` |
| 2026-12-17 | dixon_coles__kappa_a=0.3__kappa_d=0.1 | tuning | 619 | 0.1877 | [0.1764, 0.1990] | 0.9212 | 0.5441 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0007 [-0.0027, +0.0010]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa_a=0.3 --param kappa_d=0.1` |
| 2026-12-17 | dixon_coles__kappa_a=0.03__kappa_d=0.1 | tuning | 619 | 0.1877 | [0.1764, 0.1992] | 0.9217 | 0.5444 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0007 [-0.0018, +0.0002]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa_a=0.03 --param kappa_d=0.1` |
| 2026-12-17 | dixon_coles__kappa_a=0.1__kappa_d=0.03 | tuning | 619 | 0.1877 | [0.1764, 0.1992] | 0.9218 | 0.5444 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0006 [-0.0019, +0.0003]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa_a=0.1 --param kappa_d=0.03` |
| 2026-12-17 | dixon_coles__kappa=0.01 | tuning | 10313 | 0.2056 | [0.2032, 0.2081] | 0.9983 | 0.5956 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0001 [-0.0003, +0.0001]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=0.01` |
| 2026-12-17 | dixon_coles__kappa=0.03 | tuning | 10313 | 0.2056 | [0.2032, 0.2081] | 0.9983 | 0.5955 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0001 [-0.0004, +0.0001]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=0.03` |
| 2026-12-17 | dixon_coles__kappa=0.1 | tuning | 10313 | 0.2056 | [0.2031, 0.2080] | 0.9981 | 0.5954 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0002 [-0.0004, +0.0001]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=0.1` |
| 2026-12-17 | dixon_coles__kappa=0.3 | tuning | 10313 | 0.2055 | [0.2030, 0.2079] | 0.9978 | 0.5952 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0002 [-0.0005, -0.0000]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=0.3` |
| 2026-12-17 | dixon_coles__kappa=1 | tuning | 10313 | 0.2053 | [0.2029, 0.2078] | 0.9973 | 0.5949 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0004 [-0.0007, -0.0001]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=1` |
| 2026-12-17 | dixon_coles__kappa=3 | tuning | 10313 | 0.2052 | [0.2028, 0.2076] | 0.9968 | 0.5946 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0005 [-0.0009, -0.0002]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=3` |
| 2026-12-17 | dixon_coles__kappa=10 | tuning | 10313 | 0.2053 | [0.2030, 0.2075] | 0.9970 | 0.5948 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0005 [-0.0010, +0.0000]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=10` |
| 2026-12-17 | dixon_coles__kappa=30 | tuning | 10313 | 0.2064 | [0.2043, 0.2084] | 1.0005 | 0.5971 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0006 [-0.0001, +0.0014]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=30` |
| 2026-12-17 | dixon_coles__kappa=100 | tuning | 10313 | 0.2108 | [0.2090, 0.2125] | 1.0138 | 0.6064 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0050 [+0.0038, +0.0063]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa=100` |
| 2026-12-17 | dixon_coles__kappa_a=0.1__kappa_d=0.3 | tuning | 10313 | 0.2055 | [0.2031, 0.2080] | 0.9980 | 0.5953 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0002 [-0.0005, +0.0000]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa_a=0.1 --param kappa_d=0.3` |
| 2026-12-17 | dixon_coles__kappa_a=0.3__kappa_d=0.1 | tuning | 10313 | 0.2055 | [0.2031, 0.2079] | 0.9979 | 0.5953 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0002 [-0.0005, -0.0000]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa_a=0.3 --param kappa_d=0.1` |
| 2026-12-17 | dixon_coles__kappa_a=0.03__kappa_d=0.1 | tuning | 10313 | 0.2056 | [0.2031, 0.2081] | 0.9982 | 0.5955 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0001 [-0.0004, +0.0001]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa_a=0.03 --param kappa_d=0.1` |
| 2026-12-17 | dixon_coles__kappa_a=0.1__kappa_d=0.03 | tuning | 10313 | 0.2056 | [0.2031, 0.2080] | 0.9982 | 0.5955 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0001 [-0.0004, +0.0001]; commit 4a5a4a2+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param kappa_a=0.1 --param kappa_d=0.03` |
| 2026-12-17 | dixon_coles__rho=True | tuning | 619 | 0.1885 | [0.1769, 0.2003] | 0.9243 | 0.5460 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0001 [-0.0001, +0.0003]; commit f42c363+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param rho=true` |
| 2026-12-17 | dixon_coles__neutral=True | tuning | 619 | 0.1875 | [0.1760, 0.1992] | 0.9218 | 0.5440 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0009 [-0.0018, -0.0001]; commit f42c363+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true` |
| 2026-12-17 | dixon_coles__rho=True | tuning | 10313 | 0.2057 | [0.2032, 0.2082] | 0.9989 | 0.5957 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0000 [-0.0001, +0.0000]; commit f42c363+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param rho=true` |
| 2026-12-17 | dixon_coles__neutral=True | tuning | 10313 | 0.2057 | [0.2032, 0.2082] | 0.9989 | 0.5957 | ligas; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 +0.0000 [+0.0000, +0.0000]; commit f42c363+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true` |
| 2026-12-17 | dixon_coles__neutral=True__rho=True | tuning | 619 | 0.1876 | [0.1761, 0.1993] | 0.9220 | 0.5444 | UCL; ΔRPS vs dixon_coles__rho=True -0.0009 [-0.0018, -0.0001]; commit f42c363+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param rho=true --param neutral=true` |
| 2026-12-17 | dixon_coles__neutral=True__rho=True | tuning | 10313 | 0.2057 | [0.2032, 0.2082] | 0.9989 | 0.5957 | ligas; ΔRPS vs dixon_coles__rho=True +0.0000 [+0.0000, +0.0000]; commit f42c363+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param rho=true --param neutral=true` |
| 2026-12-17 | dixon_coles__kappa=10__kappa_l=10__liga=True__neutral=True | tuning | 619 | 0.1860 | [0.1750, 0.1973] | 0.9159 | 0.5399 | UCL; ΔRPS vs dixon_coles__neutral=True -0.0016 [-0.0039, +0.0004]; commit 42875af+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param liga=true --param kappa=10 --param kappa_l=10` |
| 2026-12-17 | dixon_coles__kappa=10__kappa_l=10__liga=True__neutral=True | tuning | 10313 | 0.2052 | [0.2030, 0.2075] | 0.9969 | 0.5947 | ligas; ΔRPS vs dixon_coles__neutral=True -0.0005 [-0.0010, -0.0000]; commit 42875af+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param liga=true --param kappa=10 --param kappa_l=10` |
| 2026-12-17 | dixon_coles__elo=True__neutral=True | tuning | 619 | 0.1873 | [0.1757, 0.1990] | 0.9216 | 0.5438 | UCL; ΔRPS vs dixon_coles__neutral=True -0.0002 [-0.0011, +0.0007]; commit f89c017+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param elo=true` |
| 2026-12-17 | dixon_coles__elo=True__elo_hist=elo_diario_kl20_ku30__neutral=True | tuning | 619 | 0.1874 | [0.1757, 0.1991] | 0.9217 | 0.5439 | UCL; ΔRPS vs dixon_coles__neutral=True -0.0001 [-0.0010, +0.0008]; commit f89c017+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param elo=true --param elo_hist=elo_diario_kl20_ku30` |
| 2026-12-17 | dixon_coles__elo=True__elo_hist=elo_diario_kl15_ku20__neutral=True | tuning | 619 | 0.1874 | [0.1758, 0.1991] | 0.9216 | 0.5438 | UCL; ΔRPS vs dixon_coles__neutral=True -0.0002 [-0.0010, +0.0006]; commit f89c017+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param elo=true --param elo_hist=elo_diario_kl15_ku20` |
| 2026-12-17 | dixon_coles__elo=True__elo_hist=elo_diario_kl30_ku35__neutral=True | tuning | 619 | 0.1873 | [0.1757, 0.1991] | 0.9216 | 0.5438 | UCL; ΔRPS vs dixon_coles__neutral=True -0.0002 [-0.0012, +0.0008]; commit f89c017+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param elo=true --param elo_hist=elo_diario_kl30_ku35` |
| 2026-12-17 | dixon_coles__elo=True__kappa=10__kappa_l=10__liga=True__neutral=True | tuning | 619 | 0.1863 | [0.1750, 0.1978] | 0.9179 | 0.5411 | UCL; ΔRPS vs dixon_coles__neutral=True -0.0012 [-0.0045, +0.0019]; commit f89c017+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param liga=true --param kappa=10 --param kappa_l=10 --param elo=true` |
| 2026-12-17 | dixon_coles__elo=True__kappa=10__kappa_l=10__liga=True__neutral=True__rho=True | tuning | 619 | 0.1864 | [0.1750, 0.1978] | 0.9179 | 0.5414 | UCL; ΔRPS vs dixon_coles__neutral=True -0.0012 [-0.0045, +0.0019]; commit f89c017+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param liga=true --param kappa=10 --param kappa_l=10 --param elo=true --param rho=true` |
| 2026-12-17 | dixon_coles__elo=True__neutral=True__vida_media=730 | tuning | 619 | 0.1883 | [0.1767, 0.2003] | 0.9251 | 0.5458 | UCL; ΔRPS vs dixon_coles__neutral=True +0.0008 [-0.0016, +0.0032]; commit f89c017+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param elo=true --param vida_media=730` |
| 2026-12-17 | dixon_coles__elo=True__neutral=True | tuning | 10313 | 0.2048 | [0.2023, 0.2073] | 0.9960 | 0.5938 | ligas; ΔRPS vs dixon_coles__neutral=True -0.0009 [-0.0011, -0.0007]; commit f89c017+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param elo=true` |
| 2026-12-17 | dixon_coles__elo=True__elo_hist=elo_diario_kl20_ku30__neutral=True | tuning | 10313 | 0.2048 | [0.2023, 0.2074] | 0.9960 | 0.5938 | ligas; ΔRPS vs dixon_coles__neutral=True -0.0009 [-0.0011, -0.0007]; commit f89c017+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param elo=true --param elo_hist=elo_diario_kl20_ku30` |
| 2026-12-17 | dixon_coles__elo=True__elo_hist=elo_diario_kl15_ku20__neutral=True | tuning | 10313 | 0.2049 | [0.2025, 0.2075] | 0.9964 | 0.5940 | ligas; ΔRPS vs dixon_coles__neutral=True -0.0008 [-0.0010, -0.0006]; commit f89c017+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param elo=true --param elo_hist=elo_diario_kl15_ku20` |
| 2026-12-17 | dixon_coles__elo=True__elo_hist=elo_diario_kl30_ku35__neutral=True | tuning | 10313 | 0.2047 | [0.2022, 0.2072] | 0.9956 | 0.5935 | ligas; ΔRPS vs dixon_coles__neutral=True -0.0010 [-0.0013, -0.0008]; commit f89c017+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param elo=true --param elo_hist=elo_diario_kl30_ku35` |
| 2026-12-17 | dixon_coles__elo=True__kappa=10__kappa_l=10__liga=True__neutral=True | tuning | 10313 | 0.2032 | [0.2008, 0.2057] | 0.9904 | 0.5904 | ligas; ΔRPS vs dixon_coles__neutral=True -0.0026 [-0.0033, -0.0018]; commit f89c017+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param liga=true --param kappa=10 --param kappa_l=10 --param elo=true` |
| 2026-12-17 | dixon_coles__elo=True__kappa=10__kappa_l=10__liga=True__neutral=True__rho=True | tuning | 10313 | 0.2031 | [0.2008, 0.2057] | 0.9902 | 0.5902 | ligas; ΔRPS vs dixon_coles__neutral=True -0.0026 [-0.0033, -0.0018]; commit f89c017+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param liga=true --param kappa=10 --param kappa_l=10 --param elo=true --param rho=true` |
| 2026-12-17 | dixon_coles__elo=True__neutral=True__vida_media=730 | tuning | 10313 | 0.2037 | [0.2012, 0.2062] | 0.9926 | 0.5914 | ligas; ΔRPS vs dixon_coles__neutral=True -0.0021 [-0.0026, -0.0016]; commit f89c017+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param elo=true --param vida_media=730` |
| 2026-12-17 | dixon_coles__neutral=True | tuning | 10295 | 0.2058 | [0.2034, 0.2084] | 0.9992 | 0.5959 | ligas_con_cuota; ΔRPS vs mercado +0.0088 [+0.0074, +0.0102]; commit f42c363+cambios; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true` |
| 2026-12-17 | dixon_coles__neutral=True+mkt__w=1.00 | tuning | 10295 | 0.1972 | [0.1946, 0.1999] | 0.9724 | 0.5780 | ligas_con_cuota; ΔRPS vs mercado +0.0002 [+0.0001, +0.0003]; commit f89c017+cambios; `python -m simchamp.modelos.mercado --base dixon_coles__neutral=True --split tuning --rejilla` |
| 2026-12-17 | dixon_coles__neutral=True+pool__w=1.00 | tuning | 10295 | 0.1971 | [0.1944, 0.1997] | 0.9702 | 0.5769 | ligas_con_cuota; ΔRPS vs mercado -0.0000 [-0.0000, +0.0000]; commit f89c017+cambios; `python -m simchamp.modelos.mercado --base dixon_coles__neutral=True --split tuning --rejilla` |
| 2026-12-17 | dixon_coles__neutral=True | holdout | 753 | 0.1931 | [0.1832, 0.2035] | 0.9120 | 0.5352 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0000 [-0.0004, +0.0003]; commit b117e82; `python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split holdout --param neutral=true --confirmar-holdout --nota cierre Fase 3 (modelo final elegido en tuning)` |
| 2026-12-17 | dixon_coles__neutral=True+mkt__w=1.00 | holdout | 753 | 0.1931 | [0.1832, 0.2035] | 0.9120 | 0.5352 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0000 [-0.0004, +0.0003]; commit b117e82+cambios; `python -m simchamp.modelos.mercado --base dixon_coles__neutral=True --split holdout --w 1.0 --confirmar-holdout --nota cierre Fase 3 (w elegido en tuning)` |
| 2026-12-17 | dixon_coles__neutral=True+pool__w=1.00 | holdout | 753 | 0.1931 | [0.1832, 0.2035] | 0.9120 | 0.5352 | UCL; ΔRPS vs maher__min_partidos=5__ventana_dias=1825 -0.0000 [-0.0004, +0.0003]; commit b117e82+cambios; `python -m simchamp.modelos.mercado --base dixon_coles__neutral=True --split holdout --w 1.0 --confirmar-holdout --nota cierre Fase 3 (w elegido en tuning)` |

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

## Ablación Fase 3 — Dixon-Coles en tuning (MODELO §3.4; regla de decisión en `docs/decisiones.md`)

Cada paso agrega UN componente al último modelo aceptado; los hiperparámetros del componente se
eligen por RPS UCL en tuning y el componente entra solo si el IC95 pareado de ΔRPS (UCL) queda
entero bajo 0.

- **Paso 2 — decaimiento (vida media 90…730 d) sobre Maher**: NO entra. RPS UCL 0.2010 / 0.1952 /
  0.1922 / 0.1906 / 0.1895 / 0.1890 para 90 / 180 / 270 / 365 / 540 / 730 d contra 0.1884 de Maher;
  el mejor (730 d) da ΔRPS +0.0006 [−0.0015, +0.0027]. En ligas sí mejora (365 d: −0.0024
  [−0.0031, −0.0016]): sin ridge, bajar el peso de lo viejo deja con menos datos efectivos a los
  equipos de ligas chicas, que son los que más pesan en la UCL. Se vuelve a probar al final, cuando
  ya estén el ridge y la fuerza de liga.
- **Paso 3 — ridge sobre Maher (κ_a = κ_d ∈ {0.01, …, 100} y 4 combinaciones κ_a ≠ κ_d)**: NO
  entra. El mejor es κ = 0.1 (0.1876; ΔRPS −0.0008 [−0.0023, +0.0004], DM p = 0.26); κ ≥ 3 empeora
  claro (κ = 10: +0.0152 [+0.0079, +0.0222]). Sin fuerza de liga, el ridge encoge a todos hacia la
  media GLOBAL de 21 ligas, mal centro para cruces entre ligas; por eso solo sirve muy suave.
- **Paso 4 — τ/ρ sobre Maher**: NO entra. ΔRPS +0.0001 [−0.0001, +0.0003] (ρ̂ ≈ −0.04: solo mueve
  un poco el empate de los marcadores bajos; en el RPS no se nota).
- **Paso 5 — sede neutral sobre Maher**: ENTRA. ΔRPS −0.0009 [−0.0018, −0.0001], DM p = 0.031
  (0.1875). La ganancia viene de las finales y de los partidos de Lisboa 2019-20, donde ya no se
  suma localía. Control: neutral + ρ contra ρ da −0.0009 [−0.0018, −0.0001]. Modelo aceptado:
  `dixon_coles__neutral=True`.
- **Paso 6 — fuerza de liga δ sobre el modelo aceptado (sede neutral)**: NO ENTRA. δ solo se
  identifica si a y d tienen ridge (ver decisiones), así que se buscó en rejilla conjunta
  κ = κ_a = κ_d ∈ {0.3, 1, 3, 10, 30, 100} × κ_δ ∈ {0.1, 1, 3, 10, 30, 100} (18 puntos).
  RPS UCL: con κ_δ = 0.1 → 0.1876/0.1875/0.1873/0.1872 (κ 0.3/1/3/10); κ_δ = 1 →
  0.1871/0.1870/0.1868/0.1867/0.1869 (κ 0.3/1/3/10/30); κ_δ = 3 → 0.1862/0.1864 (κ 10/30);
  κ_δ = 10 → 0.1860/0.1860/0.1877 (κ 10/30/100); κ_δ = 30 → 0.1870/0.1870/0.1883
  (κ 10/30/100); κ_δ = 100 → 0.1910 (κ 10). Mejor: κ = 10, κ_δ = 10 → 0.1860
  [0.1750, 0.1973], ΔRPS −0.0016 [−0.0039, +0.0004], DM p = 0.146. El IC pareado toca el 0
  (y es el mejor de 18 puntos, así que el sesgo de selección lo favorece): no se declara
  mejora. Segundo, κ_δ = 3: −0.0014 [−0.0030, +0.0000], p = 0.080. En ligas el ridge κ = 10
  da −0.0005 [−0.0010, −0.0000] (δ no actúa dentro de una liga). Modelo aceptado sigue siendo
  `dixon_coles__neutral=True`; δ se reevalúa al final sobre el modelo con ΔElo.
- **Paso 7 — ΔElo (γ estimado) sobre el modelo aceptado**: NO ENTRA. Elo de clubes con K
  (liga, UEFA) = (20, 25) por defecto y tres variantes calculadas aparte
  (`ratings/elo.py --k-liga --k-uefa`, archivos `elo_diario_kl*_ku*.parquet`): RPS UCL 0.1873
  (20/25), 0.1874 (20/30), 0.1874 (15/20), 0.1873 (30/35); ΔRPS −0.0002 [−0.0011, +0.0007],
  p = 0.71 (el mejor K da lo mismo). En ligas SÍ ayuda: −0.0009 [−0.0011, −0.0007], p ≈ 1e−17
  (K 30/35: −0.0010). La regla de decisión se aplica en UCL, así que no entra. Con a y d libres
  en una ventana de 5 años, ΔElo es casi colineal con a − d; solo aporta la forma reciente.
- **Diagnósticos (no sirven para aceptar nada: combinan componentes ya rechazados)**:
  δ(κ 10, κ_δ 10) + ΔElo 0.1863, ΔRPS −0.0012 [−0.0045, +0.0019]; + ρ 0.1864, igual;
  ΔElo + vida media 730 0.1883, +0.0008 [−0.0016, +0.0032]. En ligas el combinado δ + ΔElo
  baja −0.0026 [−0.0033, −0.0018]. Ninguna combinación cambia la conclusión en UCL.
- **Modelo final de la Fase 3** (lo que entró): `dixon_coles__neutral=True` = Maher (ventana
  5 años, mín. 5 partidos) + sede neutral. Ridge, decaimiento, ρ, δ y ΔElo quedaron fuera por
  no tener IC pareado entero < 0 en UCL tuning.
- **Mezcla con el mercado (MODELO §4.3), calibrada en ligas con cuota de cierre (tuning,
  n = 10 295, 2 205 con O/U 2.5)**: rejilla w ∈ {0, 0.05, …, 1} sobre el modelo final. El RPS
  baja de forma monótona hasta w = 1 en las dos variantes: log-λ 0.2058 → 0.1972, log-pool
  0.2058 → 0.1971. w elegido = 1.00 (borde de la rejilla: el modelo no aporta nada que el
  mercado no tenga). Skill frente al mercado: modelo − mercado = +0.0088 [+0.0074, +0.0102]
  (el modelo es peor). En UCL no hay cuotas históricas: w solo actúa en los partidos con
  cuotas actuales (`lambdas_mercado` de params_ucl.json), hoy ninguno (falta la key, PENDIENTES).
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

Figuras (de esta corrida, renombradas al recalibrar con el prior de Dixon-Coles): `docs/figuras/envivo_rps_tramos_prior_constante.png`, `docs/figuras/envivo_calibracion_60_prior_constante.png`, `docs/figuras/envivo_xg_sintetico.png`.

#### Lectura (5 líneas)

1. Criterio de aceptación de la Fase 6 cumplido en la prueba: el RPS baja de 0.228 (t = 0) a 0.050 (t = 90), sin subir en ningún tramo.
2. A t = 75 la prueba (0.112) queda peor que el entrenamiento (0.079). Coincide con más goles desde el minuto 75 en el Mundial 2022 (0.66 por partido, contra 0.57 en los otros tres torneos) y con descuentos más largos (7.4 min de media en el 2T).
3. Regla 1: ninguna ablación tiene un IC95 pareado que excluya 0 (Diebold-Mariano: p = 0.39 sin xG, 0.21 Poisson puro). "Sin rojas" cambia solo 3 partidos (7 rojas en la prueba).
4. Calibración en el minuto 60: los quintiles caen sobre la diagonal dentro del IC95. El empate sale algo bajo (0.260 frente a 0.296; error estándar ≈ 0.043), igual que en t = 0 (0.263): viene del prior constante.
5. Siguiente: recalibrar con el prior de Dixon-Coles internacional (`docs/PENDIENTES.md`) y probar en una jornada real de la UCL con el proxy.

## Backtest de torneo — TRPS (MODELO §7.5 y §8; `scripts/backtest_trps.mjs`)

Simulación desde cero (nada del torneo conocido), 10,000 torneos, semilla 2026, parámetros del
modelo final congelados el día del primer partido (`public/data/backtest/params_ucl_<temporada>.json`).
Son temporadas de holdout: se reportan con el modelo ya fijado, sin elegir nada con ellas.
Etapas (C = 7): eliminado en la liga, en el playoff, en octavos, cuartos, semis, final perdida,
campeón. IC 95% por bootstrap sobre los 36 equipos. "Nulo" = todos los equipos iguales (a = d = 0,
misma localía): referencia para leer el TRPS. Δ = nulo − modelo (positivo = el modelo es mejor).

| Fecha | Torneo | Modelo | TRPS | IC 95% | Nulo | Δ (nulo − modelo) | IC 95% Δ | Comando |
|---|---|---|---|---|---|---|---|---|
| 2026-12-17 | UCL 2024-25 | dixon_coles__neutral=True (K_sim = 0) | ~~0.1048~~ | ~~[0.0734, 0.1453]~~ | ~~0.1365~~ | ~~+0.0317~~ | ~~[−0.0012, +0.0599]~~ | reemplazada por la fila siguiente: simulaba cuartos y semis con la vuelta en casa del mejor clasificado (regla de 2025-26) |
| 2026-12-17 | UCL 2024-25 | dixon_coles__neutral=True (K_sim = 0), vuelta por sorteo | 0.1043 | [0.0731, 0.1445] | 0.1368 | +0.0325 | [−0.0008, +0.0613] | `node scripts/backtest_trps.mjs --comp UCL --params public/data/backtest/params_ucl_2024-25.json --calendario motor/tests/fixtures/calendario_ucl_2024-25.json --n 10000 --semilla 2026 --orden-vuelta sorteo` |
| 2026-12-17 | UCL 2025-26 | dixon_coles__neutral=True (K_sim = 0) | 0.1026 | [0.0740, 0.1375] | 0.1362 | +0.0337 | [+0.0058, +0.0614] | ídem con `2025-26` y `--orden-vuelta clasificacion` (el valor por defecto) |

- Corrección de la auditoría (2026-12-17): en 2024-25 el orden de la vuelta en cuartos y semis
  salió del sorteo (en 2025-26, de la clasificación, Art. 19.04). La primera corrida usó la regla
  de 2025-26 para las dos temporadas; con la regla de cada temporada el TRPS de 2024-25 baja de
  0.1048 a 0.1043 y el de 2025-26 no cambia. Ninguna decisión dependía de este número.
- K_sim no se evalúa en UCL: el modelo final tiene γ = 0 (ΔElo no entró), así que la racha no
  cambia ningún λ de clubes (MODELO §7.6). Queda K_sim = 0.
- Goles por partido en la fase de liga (chequeo MODELO §7.5, ±5%; simulados = promedio de los
  10,000 torneos, con la incertidumbre de parámetros): 2024-25 observados 3.264, simulados 3.168
  (−2.9%, **cumple**); 2025-26 observados 3.382, simulados 3.208 (−5.1%, **no cumple**, por 0.1
  puntos). Con λ puntuales (sin incertidumbre) los esperados son 3.150 y 3.169. El modelo, ajustado
  con los 5 años previos, no anticipa una temporada más goleadora; no se corrige con estos datos
  porque son holdout.

### Mundiales y protocolo de K_sim (pre-registrado en `docs/decisiones.md`, 2026-12-17)

Modelo final de selecciones (`dc_int__neutral=True__rho=True`) congelado el día del primer partido
(`public/data/backtest/params_mundial_<año>.json`). Se simula el torneo tal como se conocía al
kickoff (`params.torneo`: solo los grupos); la etapa real sale de `calendario_mundial_<año>.json`.
Etapas: 32 equipos C = 6 (grupos, octavos, cuartos, semis, final, campeón); 48 equipos C = 7 (se
agregan los dieciseisavos). 10,000 torneos, semilla 2026, IC 95% bootstrap sobre equipos; Δ pareado
contra K_sim = 0 con la misma semilla. K = 60 (K de partidos de Mundial del Elo de selecciones).

| Fecha | Torneo | K_sim | TRPS | IC 95% | Δ vs K_sim = 0 [IC 95%] | Nulo | Goles grupos obs / sim | Comando |
|---|---|---|---|---|---|---|---|---|
| 2026-12-17 | Mundial 2018 | 0 | 0.0974 | [0.0651, 0.1388] | — | 0.1247 | 2.542 / 2.186 (−14.0%) | `node scripts/backtest_trps.mjs --comp Mundial --params public/data/backtest/params_mundial_2018.json --calendario public/data/backtest/calendario_mundial_2018.json --n 10000 --semilla 2026 --ksim 0,0.5,1` |
| 2026-12-17 | Mundial 2018 | K/2 = 30 | 0.0974 | [0.0651, 0.1388] | +0.0000 [+0.0000, +0.0000] | — | — | ídem |
| 2026-12-17 | Mundial 2018 | K = 60 | 0.0974 | [0.0651, 0.1388] | +0.0000 [+0.0000, +0.0000] | — | — | ídem |
| 2026-12-17 | Mundial 2022 | 0 | 0.1073 | [0.0711, 0.1497] | — | 0.1293 | 2.500 / 2.175 (−13.0%) | ídem con `2022` |
| 2026-12-17 | Mundial 2022 | K/2 = 30 | 0.1073 | [0.0711, 0.1497] | +0.0000 [+0.0000, +0.0000] | — | — | ídem |
| 2026-12-17 | Mundial 2022 | K = 60 | 0.1073 | [0.0711, 0.1497] | +0.0000 [+0.0000, +0.0000] | — | — | ídem |
| 2026-12-17 | Mundial 2026 (reporte, después de fijar K_sim) | 0 | 0.0783 | [0.0600, 0.0982] | — | 0.1184 | 2.986 / 2.524 (−15.5%) | ídem con `2026` |

- **Corrección (2026-12-17, tarde):** la primera corrida del Mundial 2026 dio 0.0666 [0.0513, 0.0855]
  (nulo 0.0985) porque el calendario real tenía los 4 cuartos y las 2 semis etiquetados como
  `octavos` (openfootball escribe "Quarter-final"/"Semi-final" en singular en 2026 y la ingesta solo
  aceptaba el plural). Con eso, ninguna selección "llegaba" a cuartos ni a semis y la etapa real
  quedaba mal. Arreglado en `ingesta/internacional.py` (acepta las dos formas y falla ante una
  sección desconocida) y regenerados `params_mundial.json` y `calendario_mundial_2026.json`.
  2018 y 2022 no cambian (usan el plural). El valor válido es 0.0783.

- **Decisión de K_sim: queda en 0 (no se activa).** Ni el modelo de clubes ni el de selecciones
  usan ΔElo (γ = 0: no pasó la ablación en ninguno de los dos), y la racha de MODELO §7.6 solo
  cambia λ a través de γ·ΔE. Por eso el TRPS es idéntico, número por número, con K_sim = 0, K/2 y
  K: el Δ pareado es exactamente 0 y su IC no queda por debajo de 0. No hay nada que reportar como
  mejora; la racha queda implementada en Motor2 y apagada.
- El modelo le gana al nulo en los tres Mundiales (Δ nulo − modelo: 2018 +0.0273 [+0.0063,
  +0.0476]; 2022 +0.0221 [−0.0049, +0.0557]; 2026 +0.0401 [+0.0204, +0.0620]).
- Chequeo de goles medios (±5%): **no se cumple en ningún Mundial** (−13% a −16%). Es el mismo
  desvío que encontró la validación por partido (la Fase 3b): el modelo, ajustado con todos los
  partidos internacionales, subestima cuántos goles hay en un Mundial. No se corrige con estos
  torneos porque son validación.

### Cierre Fase 3 — holdout UCL 2021-22 → 2025-26 (una sola corrida, 2026-12-17)

Modelo final `dixon_coles__neutral=True` (elegido solo en tuning) y mezcla con w = 1.00 fijo:

| subconjunto | modelo | n | RPS [IC95] | log-loss | Brier | ΔRPS [IC95 pareado], p DM |
|---|---|---|---|---|---|---|
| UCL | A: Maher | 753 | 0.1931 [0.1831, 0.2036] | 0.9121 | 0.5352 | — |
| UCL | DC final | 753 | 0.1931 [0.1832, 0.2035] | 0.9120 | 0.5352 | vs A −0.0000 [−0.0004, +0.0003], p 0.85 |
| UCL | B: motor v1 | 753 | 0.2393 [0.2245, 0.2553] | 1.0669 | 0.6321 | DC vs B −0.0462 [−0.0627, −0.0299] |
| UCL | B calibrado (media_xg 0.4) | 753 | 0.2276 [0.2177, 0.2381] | 1.0612 | 0.6319 | DC vs B cal. −0.0346 [−0.0470, −0.0222], p 4e−8 |
| ligas con cuota | DC final | 11652 | 0.2063 [0.2040, 0.2086] | 1.0080 | 0.6025 | vs mercado +0.0094 [+0.0081, +0.0107] |
| ligas con cuota | mercado | 11652 | 0.1968 [0.1944, 0.1992] | 0.9767 | 0.5818 | — |
| ligas con cuota | DC + mercado log-λ w 1.00 | 11652 | 0.1970 [0.1947, 0.1994] | 0.9786 | 0.5828 | vs DC final −0.0093 [−0.0106, −0.0079]; vs mercado +0.0002 [+0.0001, +0.0003], p 1.7e−4 |

Comandos (en `pipeline/`, commit b117e82; las dos corridas de la mezcla quedaron con cambios sin
commit en el árbol, ver `docs/holdout_log.md`, y desde la auditoría el holdout exige el árbol limpio):
`python -m simchamp.evaluacion.walk_forward --modelo dixon_coles --split holdout --param neutral=true
--confirmar-holdout`; `python -m simchamp.modelos.mercado --base dixon_coles__neutral=True --split
holdout --w 1.0 --confirmar-holdout`; la tabla, con las predicciones guardadas (no vuelve a tocar el
holdout): `python -m simchamp.evaluacion.reporte --split holdout --modelos
maher__min_partidos=5__ventana_dias=1825 dixon_coles__neutral=True motor_v1 motor_v1__media_xg=0.4
mercado dixon_coles__neutral=True+mkt__w=1.00 --referencia maher__min_partidos=5__ventana_dias=1825`
(y `--referencia mercado --subconjuntos ligas_con_cuota` para la última columna de las ligas).
Corrección de la auditoría (2026-12-17): la última fila decía "vs A" y es contra el DC final; contra
el mercado la mezcla queda apenas peor (+0.0002, p 1.7e−4): con w = 1 la mezcla es casi el mercado.

Criterio de aceptación de la Fase 3 (PLAN): **NO se cumple**. El DC final le gana a B con IC que no
se solapan, pero frente a A (Maher) la diferencia es nula (ΔRPS −0.0000 [−0.0004, +0.0003],
p = 0.85): la sede neutral, lo único que entró, solo cambia las 5 finales del holdout.
Calibración (figura `docs/figuras/fase3_calibracion_ucl_holdout.png`): el modelo subestima la
victoria local en UCL, 0.489 observada contra 0.453 pronosticada (obs − pred +0.036
[+0.005, +0.067], bootstrap), y sobrestima el empate (0.185 contra 0.212, −0.027 [−0.055, +0.001]);
la visita está bien (0.327 contra 0.335). Skill frente al mercado en ligas: negativo
(+0.0094 de RPS, el mercado es mejor); por eso w = 1.

Resumen en 5 líneas:
1. Ablación en tuning: solo entró la sede neutral (−0.0009 [−0.0018, −0.0001] sobre Maher en UCL).
2. Decaimiento, ridge, ρ, δ de liga y ΔElo no tuvieron IC pareado entero < 0 en UCL (δ + ridge rozó: −0.0016 [−0.0039, +0.0004]).
3. En ligas sí ayudan ΔElo (−0.0009) y δ + ridge + ΔElo (−0.0026), pero la regla se aplica en UCL.
4. Holdout UCL: DC final 0.1931 = Maher 0.1931; ambos muy por debajo de v1 (0.2393) y v1 calibrado (0.2276).
5. El mercado domina en ligas (0.1968 contra 0.2063): w = 1; la victoria local en UCL queda subestimada ~3.6 pp.

## Fase 3b — Selecciones: Dixon-Coles internacional (2026-12-17)

Datos: `data/interim/internacional.parquet` (martj42 + openfootball, CC0), solo partidos entre
miembros FIFA con 90' fiable. Ventana 4 años, mínimo 5 partidos. Elo de selecciones de
`ratings/elo_selecciones.py`. Protocolo (`python -m simchamp.evaluacion.mundial`): un origen por
día con partidos; TUNING = fases finales continentales 2014 → 2025 (n = 883; Euro, Copa América,
Copa Africana, Copa Asiática, Copa Oro, Oceanía); VALIDACIÓN = Mundiales 2018, 2022 y 2026, que
no se usaron para elegir nada. Regla: IC95 pareado de ΔRPS entero < 0 contra el último aceptado.

Tuning (referencia: Maher internacional, `dc_int`, localía para el local listado aunque la sede
sea neutral):

| conjunto | modelo | n | RPS [IC95] | log-loss | Brier | goles pred/real | ΔRPS vs `dc_int` [IC95] | p DM |
|---|---|---|---|---|---|---|---|---|
| tuning | `dc_int` | 883 | 0.1813 [0.1717, 0.1920] | 0.9571 | 0.5736 | 2.51/2.37 | — | — |
| tuning | `dc_int__elo=True__kappa=10000__neutral=True` | 883 | 0.1782 [0.1697, 0.1866] | 0.9472 | 0.5651 | 2.31/2.37 | -0.0031 [-0.0080, +0.0018] | 0.206 |
| tuning | `dc_int__neutral=True` | 883 | 0.1758 [0.1669, 0.1851] | 0.9368 | 0.5595 | 2.32/2.37 | -0.0055 [-0.0088, -0.0024] | 0.000954 |
| tuning | `dc_int__neutral=True__rho=True` | 883 | 0.1756 [0.1667, 0.1848] | 0.9339 | 0.5580 | 2.32/2.37 | -0.0057 [-0.0091, -0.0025] | 0.000627 |
| tuning | `dc_int__neutral=True__rho=True__ventana_dias=2922` | 883 | 0.1749 [0.1665, 0.1837] | 0.9307 | 0.5566 | 2.33/2.37 | -0.0064 [-0.0109, -0.0020] | 0.00574 |
| tuning | `dc_int__neutral=True__rho=True__vida_media=1461` | 883 | 0.1753 [0.1664, 0.1846] | 0.9329 | 0.5576 | 2.32/2.37 | -0.0060 [-0.0095, -0.0027] | 0.000609 |
| tuning | `dc_int__kappa=0.3__neutral=True` | 883 | 0.1770 [0.1682, 0.1861] | 0.9413 | 0.5620 | 2.32/2.37 | -0.0043 [-0.0078, -0.0011] | 0.0112 |
| tuning | `dc_int__kappa=0.3__kappa_l=1__liga=True__neutral=True__rho=True` | 883 | 0.1759 [0.1671, 0.1851] | 0.9352 | 0.5587 | 2.32/2.37 | -0.0054 [-0.0089, -0.0022] | 0.00139 |
| tuning | `dc_int__elo=True__neutral=True__rho=True` | 883 | 0.1768 [0.1677, 0.1863] | 0.9374 | 0.5606 | 2.32/2.37 | -0.0045 [-0.0084, -0.0007] | 0.0198 |

- **Sede neutral (localía solo para el anfitrión, lo pide el PLAN)**: ENTRA. −0.0055 [−0.0088,
  −0.0024] contra Maher internacional (0.1758 contra 0.1813).
- **ρ (τ de Dixon-Coles)**: ENTRA. −0.0003 [−0.0004, −0.0001], p = 0.007 sobre la sede neutral
  (ρ̂ = −0.066 al corte de 2026).
- No entran (contra neutral + ρ): ventana 8 años −0.0007 [−0.0038, +0.0025]; ventana 2 años
  +0.0080 (contra neutral); vida media 1461 −0.0002 [−0.0010, +0.0005]; 730 y 365 peores; ridge
  κ = 0.3 +0.0011 [+0.0004, +0.0018] (κ 1, 3, 10 peor aún); δ por confederación (κ 0.3, κ_δ 1)
  +0.0003 [+0.0000, +0.0006] y (κ 1, κ_δ 1) +0.0008; ΔElo +0.0012 [−0.0008, +0.0032]. Elo puro
  (c, h y γ·ΔElo, sin a ni d) 0.1782, peor que el Dixon-Coles.
- Limitación: el tuning son torneos DENTRO de cada confederación, donde δ no actúa (igual que δ de
  liga en partidos de liga). δ queda sin evaluar donde importa (cruces entre confederaciones).
- **Modelo final de selecciones**: `dc_int__neutral=True__rho=True` (exportado en
  `public/data/params_mundial.json` y `public/data/backtest/params_mundial_<año>.json`).

Validación en Mundiales (un origen por día; "congelado" = un solo ajuste al kickoff, lo que usa el
backtest de torneo). ΔRPS contra Maher internacional en los mismos partidos:

| Mundial | modelo | n | RPS [IC95] | log-loss | Brier | goles pred/real | ΔRPS vs `dc_int` [IC95] | p DM |
|---|---|---|---|---|---|---|---|---|
| mundial2018 | `dc_int` | 64 | 0.2102 [0.1758, 0.2482] | 0.9871 | 0.5918 | 2.38/2.59 | — | — |
| mundial2018 | `dc_int__neutral=True__rho=True` | 64 | 0.1968 [0.1672, 0.2265] | 0.9521 | 0.5660 | 2.15/2.59 | -0.0134 [-0.0285, +0.0020] | 0.0841 |
| mundial2018 | `dc_int__neutral=True` | 64 | 0.1965 [0.1669, 0.2262] | 0.9493 | 0.5640 | 2.15/2.59 | -0.0138 [-0.0289, +0.0016] | 0.077 |
| mundial2018 | `dc_int__elo=True__kappa=10000__neutral=True` | 64 | 0.2045 [0.1760, 0.2368] | 0.9823 | 0.5843 | 2.17/2.59 | -0.0058 [-0.0260, +0.0147] | 0.563 |
| mundial2018 | `dc_int__neutral=True__rho=True__congelado` | 64 | 0.1962 [0.1659, 0.2272] | 0.9532 | 0.5653 | 2.15/2.59 | -0.0140 [-0.0295, +0.0020] | 0.0812 |
| mundial2018 | `dc_int__congelado` | 64 | 0.2088 [0.1741, 0.2466] | 0.9858 | 0.5887 | 2.38/2.59 | -0.0014 [-0.0056, +0.0026] | 0.49 |
| mundial2018 | `dc_int__elo=True__kappa=10000__neutral=True__congelado` | 64 | 0.2055 [0.1755, 0.2369] | 0.9854 | 0.5849 | 2.17/2.59 | -0.0048 [-0.0257, +0.0160] | 0.643 |
| mundial2022 | `dc_int` | 64 | 0.2213 [0.1762, 0.2695] | 1.0583 | 0.6187 | 2.36/2.62 | — | — |
| mundial2022 | `dc_int__neutral=True__rho=True` | 64 | 0.2198 [0.1768, 0.2653] | 1.0609 | 0.6167 | 2.15/2.62 | -0.0016 [-0.0137, +0.0101] | 0.802 |
| mundial2022 | `dc_int__neutral=True` | 64 | 0.2197 [0.1768, 0.2651] | 1.0586 | 0.6162 | 2.15/2.62 | -0.0017 [-0.0138, +0.0099] | 0.79 |
| mundial2022 | `dc_int__elo=True__kappa=10000__neutral=True` | 64 | 0.2239 [0.1827, 0.2682] | 1.0658 | 0.6210 | 2.22/2.62 | +0.0025 [-0.0181, +0.0223] | 0.808 |
| mundial2022 | `dc_int__neutral=True__rho=True__congelado` | 64 | 0.2161 [0.1740, 0.2604] | 1.0489 | 0.6098 | 2.12/2.62 | -0.0053 [-0.0189, +0.0074] | 0.445 |
| mundial2022 | `dc_int__congelado` | 64 | 0.2178 [0.1721, 0.2660] | 1.0456 | 0.6114 | 2.36/2.62 | -0.0035 [-0.0084, +0.0013] | 0.152 |
| mundial2022 | `dc_int__elo=True__kappa=10000__neutral=True__congelado` | 64 | 0.2174 [0.1778, 0.2607] | 1.0419 | 0.6087 | 2.22/2.62 | -0.0040 [-0.0261, +0.0161] | 0.717 |
| mundial2026 | `dc_int` | 104 | 0.1560 [0.1350, 0.1765] | 0.8721 | 0.5195 | 2.63/2.88 | — | — |
| mundial2026 | `dc_int__neutral=True__rho=True` | 104 | 0.1541 [0.1345, 0.1740] | 0.8544 | 0.5090 | 2.45/2.88 | -0.0020 [-0.0095, +0.0053] | 0.606 |
| mundial2026 | `dc_int__neutral=True` | 104 | 0.1542 [0.1347, 0.1740] | 0.8591 | 0.5100 | 2.45/2.88 | -0.0018 [-0.0090, +0.0053] | 0.619 |
| mundial2026 | `dc_int__elo=True__kappa=10000__neutral=True` | 104 | 0.1673 [0.1465, 0.1891] | 0.9048 | 0.5370 | 2.40/2.88 | +0.0113 [-0.0021, +0.0245] | 0.0913 |
| mundial2026 | `dc_int__neutral=True__rho=True__congelado` | 104 | 0.1549 [0.1360, 0.1742] | 0.8573 | 0.5115 | 2.43/2.88 | -0.0011 [-0.0094, +0.0072] | 0.792 |
| mundial2026 | `dc_int__congelado` | 104 | 0.1561 [0.1352, 0.1764] | 0.8726 | 0.5203 | 2.62/2.88 | +0.0000 [-0.0027, +0.0030] | 0.981 |
| mundial2026 | `dc_int__elo=True__kappa=10000__neutral=True__congelado` | 104 | 0.1648 [0.1452, 0.1860] | 0.8989 | 0.5335 | 2.40/2.88 | +0.0088 [-0.0046, +0.0224] | 0.19 |

- El modelo final le gana a Maher internacional en los tres Mundiales, pero ningún IC pareado
  queda entero bajo 0: 2018 −0.0134 [−0.0285, +0.0020] (p 0.084), 2022 −0.0016 [−0.0137,
  +0.0101], 2026 −0.0020 [−0.0095, +0.0053]. Al Elo puro le gana en los tres (2026: 0.1541 contra
  0.1673). Congelado al kickoff rinde casi igual que actualizando día a día (2018 0.1962, 2022
  0.2161, 2026 0.1549).
- **Desvío sistemático de goles en Mundiales**: el modelo pronostica 2.15 goles por partido contra
  2.59 reales en 2018, 2.15 contra 2.62 en 2022 y 2.45 contra 2.88 en 2026 (−15 a −18 %). En el
  tuning (finales continentales) el nivel está bien (2.32 contra 2.37). El chequeo de goles medios
  ±5 % del backtest de torneo va a fallar con estos params: avisado en PENDIENTES.

### Bloque de selecciones para la página de metodología (2026-12-17)

`public/data/backtest/metricas_selecciones.json` (formato del bloque `selecciones` de esquemas
§6), Mundiales 2018 + 2022 + 2026 juntos (232 partidos de validación, un origen por día):

    cd pipeline
    python -m simchamp.evaluacion.mundial --conjunto mundial2026 --stats-v1 /home/user/mundial-fighter/selecciones_mundial2026.json
    python -m simchamp.evaluacion.mundial --metricas

| modelo | n | RPS [IC95] | log-loss | Brier | ΔRPS vs Maher internacional [IC95] | p DM |
|---|---|---|---|---|---|---|
| Maher internacional | 232 | 0.1890 [0.1704, 0.2091] | 0.9552 | 0.5668 | — | — |
| Dixon-Coles final (sede neutral + ρ) | 232 | 0.1840 [0.1674, 0.2026] | 0.9383 | 0.5544 | −0.0050 [−0.0112, +0.0017] | 0.12 |
| Elo puro | 232 | 0.1932 [0.1761, 0.2114] | 0.9706 | 0.5732 | +0.0042 [−0.0057, +0.0140] | 0.40 |
| motor v1, stats de Mundial Fighter (solo 2026) | 104 | 0.1649 [0.1492, 0.1808] | 0.9051 | 0.5308 | +0.0089 [−0.0061, +0.0229] | 0.23 |

El motor v1 usa mediaXg = 1.2 (la que recomienda el
archivo) y las 5 stats fijas de `selecciones_mundial2026.json`, que se subió el 2026-11-18, después
del Mundial: pueden tener información posterior, así que no es una comparación limpia (y aun así
queda peor que Maher internacional en los mismos 104 partidos, 0.1649 contra 0.1560). Sin fila de
mercado: no hay cuotas históricas de Mundiales en las fuentes con licencia. Ningún IC pareado queda
entero bajo 0: el Dixon-Coles final no le gana con claridad a Maher internacional en los Mundiales.

### Prior pre-partido del modo en vivo (MODELO §6) — 2026-12-17

`data/interim/prior_envivo.parquet` (match_id, lambda_l, lambda_v) para los 230 partidos de StatsBomb
(Mundiales 2018 y 2022, Euro 2020 y 2024): λ del modelo final de selecciones
(`dc_int__neutral=True__rho=True`) ajustado con partidos de fecha < día de cada partido; sede neutral
salvo el anfitrión en su país (según martj42), en el orden local/visita de StatsBomb.

    cd pipeline
    python -m simchamp.evaluacion.mundial --prior-envivo
    python -m simchamp.evaluacion.repeticion_envivo --prior tabla:data/interim/prior_envivo.parquet   # (repetición: la corre el modo en vivo)

λ medio 1.207 / 1.068 contra goles reales 1.343 / 1.196 a los 90' (−10 %): el mismo desvío de goles
de los Mundiales anotado arriba (por torneo: Mundial 2018 1.16/0.99 contra 1.39/1.20; Mundial 2022
1.17/0.98 contra 1.55/1.08; Euro 2020 1.27/1.17 contra 1.14/1.51; Euro 2024 1.26/1.17 contra 1.24/1.02).

---

## Fase 6 — En vivo con prior de Dixon-Coles internacional: repeticiones StatsBomb (2026-12-17)

Generado con `python -m simchamp.evaluacion.repeticion_envivo --prior tabla:data/interim/prior_envivo.parquet --figuras --exportar --registrar`. Entrenamiento: Mundial 2018 + Euro 2020 (115 partidos); prueba: Mundial 2022 + Euro 2024 (115 partidos), corrida una sola vez con la configuración elegida en entrenamiento. Resultado a 90'. Datos: StatsBomb Open Data.

- Prior λ0: tabla:data/interim/prior_envivo.parquet. xG sintético con coeficientes ajustados solo en entrenamiento.
- t = 45 es el descanso; t = 90 es el reloj en 90:00 (falta el descuento).
- Rojas: ×0.68 propia y ×1.30 rival (MODELO; 9 rojas en entrenamiento no alcanzan para calibrar).

#### Calibración en entrenamiento

RPS medio (t = 15…90) por β0 (filas) y escala s de la tabla de marcador (columnas; s = 1 es MODELO §6.4, s = 0 sin efecto), con â2 = MODELO (4.5 + 1.0·[|Δg| ≤ 1] + 0.5·eventos). β0 = 1.5 y 2.0 están fuera del rango de MODELO: solo diagnóstico.

| β0 | s = 0 | s = 0.5 | s = 1 | s = 1.5 |
|---|---|---|---|---|
| 1.5 | 0.12752 | 0.12722 | 0.12715 | 0.12734 |
| 2 | 0.12704 | 0.12675 | 0.12668 | 0.12689 |
| 2.5 | 0.12677 | 0.12649 | 0.12644 | 0.12665 |
| 2.75 | 0.12669 | 0.12640 | 0.12636 | 0.12657 |
| 3 | 0.12662 | 0.12634 | 0.12629 | 0.12651 |
| 3.25 | 0.12656 | 0.12628 | 0.12624 | 0.12646 |
| 3.5 | 0.12651 | 0.12624 | 0.12620 | 0.12642 |
| 3.75 | 0.12648 | 0.12620 | 0.12616 | 0.12639 |
| 4 | 0.12644 | 0.12617 | 0.12614 | 0.12636 |

Con la otra fórmula de â2 (MCO entrenamiento) y el mismo β0 y s: RPS 0.12624 (elegida: 0.12614).

Elegido en la rejilla: β0 = 4, s = 1, â2 = MODELO.

#### Regla de activación (entrenamiento)

Cada componente se agrega SOLO a la base (Poisson puro: λ0 pre-partido fijo, perfil H(t) y descuentos, sin xG, sin tabla de marcador y sin rojas) con lo elegido en la rejilla. Queda activo si el Δ pareado de RPS (t = 15…90, por partido) tiene el IC95 bootstrap entero < 0 (regla 1 de CLAUDE.md). Base: RPS 0.12709.

| componente | RPS entrenamiento | Δ vs base [IC95] | ¿activo? |
|---|---|---|---|
| xG (Gamma-Poisson) | 0.12732 | +0.00023 [-0.00129, +0.00172] | no |
| marcador | 0.12696 | -0.00013 [-0.00208, +0.00174] | no |
| rojas | 0.12617 | -0.00092 [-0.00276, +0.00004] | no |

Publicado en `public/data/envivo.json`: ninguno de los tres (Poisson puro) · â2 = MODELO.

#### RPS por minuto (prueba, configuración publicada)

| t | n | RPS prueba [IC95] | log-loss | Brier | RPS entrenamiento |
|---|---|---|---|---|---|
| 0 | 115 | 0.2099 [0.1812, 0.2396] | 1.0548 | 0.6254 | 0.1890 |
| 15 | 115 | 0.2057 [0.1749, 0.2386] | 1.0555 | 0.6103 | 0.1837 |
| 30 | 115 | 0.1846 [0.1556, 0.2168] | 0.9775 | 0.5688 | 0.1745 |
| 45 | 115 | 0.1617 [0.1287, 0.1968] | 0.8953 | 0.5119 | 0.1545 |
| 60 | 115 | 0.1196 [0.0910, 0.1481] | 0.7212 | 0.4139 | 0.1223 |
| 75 | 115 | 0.1114 [0.0836, 0.1405] | 0.6960 | 0.4041 | 0.0763 |
| 90 | 115 | 0.0516 [0.0284, 0.0780] | 0.3815 | 0.1993 | 0.0513 |

#### Variantes (prueba; informativas, no se usaron para elegir)

Δ = RPS de la variante − RPS de lo publicado, pareado por partido (Δ > 0: la variante es peor). Regla 1: si el IC incluye 0 no se declara diferencia.

| variante | RPS t=0 | RPS t=60 | RPS medio t=15…90 | Δ vs final [IC95] |
|---|---|---|---|---|
| publicado (tras la regla de activación) | 0.2099 | 0.1196 | 0.1391 | +0.0000 [+0.0000, +0.0000] |
| con xG (Gamma-Poisson) | 0.2099 | 0.1202 | 0.1385 | -0.0006 [-0.0019, +0.0008] |
| con marcador | 0.2093 | 0.1202 | 0.1389 | -0.0002 [-0.0021, +0.0016] |
| con rojas | 0.2099 | 0.1192 | 0.1384 | -0.0007 [-0.0021, +0.0000] |
| todo activado (rejilla, sin la regla) | 0.2093 | 0.1202 | 0.1375 | -0.0016 [-0.0037, +0.0003] |
| MODELO sin calibrar (β0 = 3.25, s = 1) | 0.2093 | 0.1203 | 0.1374 | -0.0017 [-0.0038, +0.0003] |
| todo activado con xG de StatsBomb (referencia) | 0.2093 | 0.1193 | 0.1377 | -0.0014 [-0.0039, +0.0009] |

#### Calibración en el minuto 60 (prueba, quintiles)

| resultado | quintil | n | p media | frecuencia |
|---|---|---|---|---|
| local | 1 | 23 | 0.021 | 0.043 |
| local | 2 | 23 | 0.154 | 0.087 |
| local | 3 | 23 | 0.314 | 0.174 |
| local | 4 | 23 | 0.697 | 0.783 |
| local | 5 | 23 | 0.941 | 0.913 |
| empate | 1 | 23 | 0.017 | 0.087 |
| empate | 2 | 23 | 0.127 | 0.174 |
| empate | 3 | 23 | 0.227 | 0.217 |
| empate | 4 | 23 | 0.438 | 0.348 |
| empate | 5 | 23 | 0.514 | 0.652 |
| visita | 1 | 23 | 0.007 | 0.000 |
| visita | 2 | 23 | 0.061 | 0.043 |
| visita | 3 | 23 | 0.192 | 0.304 |
| visita | 4 | 23 | 0.421 | 0.304 |
| visita | 5 | 23 | 0.869 | 0.870 |

Promedio en t = 60, p media vs frecuencia observada: local 0.425 vs 0.400; empate 0.265 vs 0.296; visita 0.310 vs 0.304.

Figuras: `docs/figuras/envivo_rps_tramos.png`, `docs/figuras/envivo_calibracion_60.png`, `docs/figuras/envivo_xg_sintetico.png`.

#### Transparencia y lectura (5 líneas)

Historia de esta prueba: (1) con el prior de Dixon-Coles se calibró la rejilla en entrenamiento
(β0 = 4.0, s = 1) y se corrió la prueba con todo activado: RPS t = 0 0.2093, t = 60 0.1202, medio
t = 15…90 0.1375 (es la fila "todo activado" de arriba). (2) Después se aplicó la regla que Hideki
fijó de antemano para todo el proyecto ("un componente que no mejora con IC que no se solapa no
queda activado por defecto"), calculada SOLO en entrenamiento: ninguno entra. (3) Se volvió a correr
la prueba con lo publicado. La prueba no se usó para elegir nada: la regla y sus números son de
entrenamiento. Comando del Δ contra lo publicado antes:
`scripts/delta_envivo.py` (mismo cálculo que las variantes de arriba, con las dos configuraciones).

1. Se publica Poisson puro con λ0 de Dixon-Coles internacional: xG, tabla de marcador y rojas
   quedan implementados en `motor/enVivo.js` pero apagados en `public/data/envivo.json`
   (`usarXg: false`, multiplicadores en 1). Ninguno mejoró en entrenamiento con IC95 < 0
   (rojas, el más cercano: −0.00092 [−0.00276, +0.00004]).
2. Aceptación de la Fase 6 en la prueba: el RPS baja de 0.2099 (t = 0) a 0.0516 (t = 90) y no
   sube en ningún tramo.
3. Frente a lo publicado antes (prior constante, β0 = 2.5, xG y rojas activos): Δ medio t = 15…90
   −0.0031 [−0.0146, +0.0089]; t = 0 −0.0185 [−0.0469, +0.0103]. Mejor en promedio, sin IC < 0:
   no se declara mejora. El cambio de prior no es un componente: en producción λ0 siempre sale del
   modelo pre-partido, así que la calibración con prior constante no correspondía a su uso real.
4. Con todo activado (rejilla sin la regla) la prueba da −0.0016 [−0.0037, +0.0003] frente a lo
   publicado: mismo signo que en entrenamiento y sin significancia. Se reevalúa con más partidos.
5. El prior hereda el sesgo de goles de los Mundiales (λ medio −10 %); con tan pocos partidos no
   se corrige aquí (queda en `docs/PENDIENTES.md` junto con la prueba en una jornada real con el proxy).

## Auditoría independiente — correcciones (2026-12-17)

Un subagente verificador que no vio el código mientras se escribía auditó (a) fuga de información,
(b) uso del holdout, (c) reproducibilidad, (d) keys y crudos en git, (e) fórmulas vs MODELO.md y
(f) Mundial Fighter. Sin hallazgos críticos. Lo que cambió números, en orden:

1. **Elo: plantillas sin equipos de playoff** (hallazgo (a)1, `docs/decisiones.md`). Cambia el Elo
   de 222 equipos (casi todos ±0.1–0.2). Los params de UCL (actual y backtest) solo cambian en el
   campo `elo`; `probabilidades_ucl.json` re-simulado sale idéntico. Reproducibilidad del ajuste:
   con BLAS fijo en 2 hilos, `python -m simchamp.exportar.params --corte 2026-12-17` reproduce bit a
   bit c, h, a, d y cov.L publicados (antes, en una máquina de 4 núcleos, difería hasta 2.8e-5).
   Re-corrida de la ablación de ΔElo en tuning con el Elo corregido (`python -m
   simchamp.evaluacion.walk_forward --modelo dixon_coles --split tuning --param neutral=true --param
   elo=true`, commit 01efd61): UCL 0.1873 [0.1757, 0.1990], ΔRPS −0.0002 [−0.0011, +0.0007], p 0.72;
   ligas −0.0009 [−0.0011, −0.0007]. Los mismos números que la fila original: ΔElo sigue sin entrar.
2. **TRPS de UCL 2024-25 con la vuelta por sorteo** (hallazgo (b)4). `scripts/backtest_trps.mjs`
   recibe `--orden-vuelta` y `scripts/regenerar_metricas.sh` pasa `sorteo` en 2024-25: TRPS 0.1048
   [0.0734, 0.1453] → 0.1043 [0.0731, 0.1445]; nulo 0.1368; Δ (nulo − modelo) +0.0325 [−0.0008,
   +0.0613]. `trps.json` y `metricas.json` regenerados; el resto de las métricas sale idéntico.
3. **Guardas y limpieza** (hallazgos (c)2, (c)3 y (d)1). `walk_forward` y `mercado` con `--split
   holdout` se niegan a correr con cambios sin commit fuera de `docs/` (test
   `test_holdout_exige_arbol_limpio`); `.gitignore` ignora `.env*` (salvo `.env.example`) y
   `.dev.vars*`; la tabla "Cierre Fase 3" tiene sus comandos y la etiqueta corregida de la última fila
   (DC + mercado contra el mercado: +0.0002 [+0.0001, +0.0003], p 1.7e−4).
4. **G de selecciones en la racha del Mundial** (hallazgo (e)3). `deltaElo` usaba el G de clubes
   (sqrt(max(1, N))) también en el Mundial; ahora usa el de MODELO §2 para selecciones (1 · 1.5 ·
   (11 + N)/8), el mismo de `elo_selecciones.factor_g` (test de paridad en `partido.test.mjs`). Con
   K_sim = 0 publicado no cambia nada: TRPS de los Mundiales 2018 y 2022 idéntico con 0, K/2 y K
   (0.0974 y 0.1073). Mundial Fighter resincronizado (`3ab4589`) y su Playwright en verde.
5. **κ de la prórroga** (hallazgo (e)2; MODELO §7.4, `python -m simchamp.evaluacion.prorroga`).
   Estimador de máxima verosimilitud κ̂ = Σ goles de prórroga / Σ (λ_L + λ_V)/3, con los λ del modelo
   final congelados antes de cada partido e IC 95 % exacto de Garwood. Sin holdout: prórrogas de UCL
   y UEL de 2011-12 a 2020-21 (openfootball marca "a.e.t.", así que entran también las prórrogas
   sin goles).

   | partidos | n | goles en prórroga | Σ(λ_L+λ_V)/3 | κ̂ [IC 95 %] | κ = 0.90 |
   |---|---|---|---|---|---|
   | UCL y UEL 2011-12 → 2020-21 | 16 | 19 | 13.35 | 1.42 [0.86, 2.22] | dentro |
   | solo UCL (primera corrida) | 14 | 18 | 11.69 | 1.54 [0.91, 2.43] | fuera por 0.01 |
   | selecciones, continentales 2014 → 2025 (sesgado) | 26 | 35 | 18.88 | 1.85 [1.29, 2.58] | — |

   La primera corrida usó solo la UCL; después se agregaron las 2 prórrogas de UEL anteriores al
   holdout (κ es de prórrogas de clubes en general). Las dos corridas se reportan. La fila de
   selecciones no sirve: martj42 no marca la prórroga y la ingesta la detecta por goles con minuto
   > 90, así que faltan las prórrogas sin goles (selección por el resultado, sesgo hacia arriba).
   Sensibilidad (reporte, temporadas de holdout): con κ = 1.42 el TRPS no mejora (UCL 2024-25 0.1050
   contra 0.1043; 2025-26 0.1028 contra 0.1026) y P(campeón) de 2026-27 cambia como mucho 0.8 pp.
   **κ queda en 0.90**: el IC del estimador lo incluye y cambiarlo no mejora el TRPS (regla del
   proyecto). Con 16 partidos la incertidumbre es grande; queda en `docs/PENDIENTES.md`.
6. **Subdispersión** (hallazgo (e)4; MODELO §7.5, `node scripts/chequeo_dispersion.mjs`). Varianza de
   los puntos de la fase de liga entre los 36 equipos, observada contra 10,000 torneos simulados
   desde cero con los params congelados (reporte sobre temporadas de holdout; no se elige nada):

   | temporada | observada | simulada: media [IC 95 %] | percentil de la observada | p = P(V_sim ≥ V_obs) |
   |---|---|---|---|---|
   | UCL 2024-25 | 30.36 | 24.30 [16.63, 32.31] | 93.4 | 0.066 |
   | UCL 2025-26 | 25.32 | 24.16 [16.77, 32.42] | 62.2 | 0.378 |

   En las dos temporadas la tabla real está algo más estirada que la simulada (mismo signo que la
   victoria local subestimada), pero dentro del IC 95 % (Fisher combinado p ≈ 0.12): no hay
   subdispersión demostrada y la fragilidad gamma sigue apagada, como pide MODELO §7.5.
7. **Documentación sin cambio de números**: (a)2 w de la mezcla calibrado con cuotas de cierre, (b)1
   registro de la prueba del modo en vivo, (b)2 Euro 2024 en el tuning de selecciones y en la prueba
   del modo en vivo, (b)3 protocolo de K_sim con los Mundiales 2018 y 2022, (e)5 parámetros
   "[calibrar]" del Elo y (e)6 β0 sin efecto con xG apagado: ver `docs/decisiones.md` (entrada
   "Auditoría: puntos documentados sin cambiar números") y `docs/holdout_log.md`.

Resumen de la auditoría en 5 líneas:
1. Holdout UCL, ligas y selecciones: ningún número cambió (el Elo no entra en los pronósticos, γ = 0).
2. TRPS UCL 2024-25: 0.1048 → 0.1043 [0.0731, 0.1445] con la vuelta por sorteo; el resto igual.
3. Fuga leve del Elo corregida (playoff de promoción); ΔElo re-corrido en tuning: mismo −0.0002, no entra.
4. κ de la prórroga estimado (1.42 [0.86, 2.22]) y subdispersión revisada: ninguno cambia lo publicado.
5. Reproducibilidad: params bit a bit con BLAS fijo; el holdout ya no corre con el árbol sucio.
