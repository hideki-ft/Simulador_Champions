# Experimentos

Registro de cada experimento (CLAUDE.md regla 1). RPS sobre el resultado a 90' en partidos UCL
salvo que la nota diga otra cosa. IC95 = bootstrap con 2000 remuestreos (MODELO §8).
Si los IC se solapan, no se declara mejora.

| fecha | modelo | split | n | RPS | IC95 | log-loss | Brier | nota |
|---|---|---|---|---|---|---|---|---|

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
