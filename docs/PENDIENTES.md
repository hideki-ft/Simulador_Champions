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
