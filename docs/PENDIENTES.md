# Pendientes manuales (para Hideki)

Pasos que no se pueden hacer desde la sesión de Claude (faltan keys, cuentas o permisos). Cada
uno tiene su `TODO(pendiente-hideki)` en el código. Solo se agregan entradas al final.

## OddsPapi — cuotas de cierre históricas de la UCL
- La key va como parámetro `apiKey` en la URL; el proxy de la nube de Claude solo inyecta keys en
  encabezados, así que no puede correr en la sesión.
- Paso: crear la key gratis en OddsPapi y guardarla como Secret `ODDSPAPI_KEY` en GitHub
  (Settings → Secrets and variables → Actions), o en `.env` local para correr la ingesta a mano.

## Coeficientes UEFA 2026 (`data/ref/coef_uefa_2026.csv`)
- Criterio 10 de desempate (Art. 18.01). Hay que copiarlos a mano de la fuente oficial de UEFA.
- Mientras falte, el criterio 10 se resuelve por sorteo (es rarísimo llegar a él).

## The Odds API — cuotas actuales de la UCL (`ingesta/the_odds_api.py`)
- La key también va como parámetro `apiKey` en la URL: no corre en la nube de Claude.
- Paso: crear la key gratis en the-odds-api.com y guardarla como `ODDS_API_KEY` en `.env` y como
  Secret de GitHub. Luego `python -m simchamp.ingesta.the_odds_api` (local) y revisar los nombres
  "sin id" que imprime: agregarlos a `data/ref/alias_equipos.csv` con fuente `the_odds_api`.
- Verificar con la primera respuesta real los `TODO(verificar)` del módulo (formato, nombre del
  empate, créditos por llamada). Con eso `exportar/params.py --cuotas data/interim/cuotas_actuales_ucl.parquet`
  llena `lambdas_mercado`.

## OddsPapi — formato de la API (`ingesta/oddspapi.py`)
- Además de la key (entrada de arriba), falta la documentación de endpoints: el cliente y el parser
  están escritos contra un formato SUPUESTO (constantes marcadas `TODO(verificar)`) y probados solo
  con respuestas simuladas. Con la primera respuesta real: ajustar constantes y fixtures del test.

## Fase 3b — verificaciones de selecciones (2026-12-17)

- TODO(verificar) `data/ref/selecciones.csv`: los 211 trigramas FIFA y la confederación se
  escribieron a mano; falta cotejarlos con la lista oficial de asociaciones miembro de la FIFA.
  Los 48 del Mundial 2026 y los 64 de 2018/2022 sí se ejercitan en los tests (todos mapean).
- TODO(verificar) categorías de K del Elo de selecciones que MODELO §2 no nombra: Copa
  Confederaciones y Finalissima como continentales (50), UEFA/CONCACAF Nations League como
  eliminatorias (40). Revisar contra la descripción del método en eloratings.net.
- TODO(verificar) Elo de selecciones contra eloratings.net (MODELO §9: solo para validar; el host
  no está permitido desde las sesiones). Top 10 nuestro para cotejar a mano
  (`python -m simchamp.ratings.elo_selecciones`):
  - antes del Mundial 2018 (corte 2018-06-14): bra 2187, ger 2111, esp 2085, arg 2046, fra 2037,
    per 2003, col 1990, eng 1987, por 1984, bel 1978.
  - antes del Mundial 2022 (corte 2022-11-20): bra 2230, arg 2204, esp 2082, ned 2080, bel 2062,
    por 2051, fra 2047, den 2035, ita 2035, ger 2010.
  - antes del Mundial 2026 (corte 2026-06-11): esp 2201, arg 2177, fra 2122, eng 2075, col 2073,
    bra 2066, por 2037, ecu 2027, ned 2016, ger 2016.
  Diferencias esperables: usamos el marcador a 90' (MODELO §2; eloratings cuenta la prórroga) y
  arrancamos a todos en 1500 en su primer partido.
- Dixon-Coles de selecciones (`dc_int__neutral=True__rho=True`): subestima los goles de los
  Mundiales en 15–18 % (2.15 contra 2.59 en 2018; 2.15 contra 2.62 en 2022; 2.45 contra 2.88 en
  2026), aunque en las finales continentales del tuning el nivel está bien. El chequeo ±5 % de goles
  del backtest de torneo va a fallar. Candidatos, a validar SIN mirar de nuevo los Mundiales: un
  tuning con partidos entre confederaciones (amistosos intercontinentales, Copa Confederaciones,
  invitados de Copa América / Copa Oro) para evaluar δ por confederación y el nivel de goles; con
  los Mundiales 2018/2022/2026 ya vistos, haría falta otro conjunto de validación.
- `colores` de las selecciones va en null en params_mundial*.json y calendario_mundial_*.json:
  falta una paleta propia (regla 6 de CLAUDE.md), tarea del front (Fase 7).
