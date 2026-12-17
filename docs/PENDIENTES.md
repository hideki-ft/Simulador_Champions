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

## Secrets de GitHub para `actualizar.yml`
- Settings → Secrets and variables → Actions → New repository secret:
  `FOOTBALL_DATA_ORG_KEY` (obligatorio: calendario y resultados de la Champions en curso),
  `ODDS_API_KEY` y `ODDSPAPI_KEY` (opcionales: sin ellos el modelo corre sin mezcla de mercado).
- TODO(pendiente-hideki). Sin `FOOTBALL_DATA_ORG_KEY` el paso de ingesta falla con 403.

## Activar el workflow programado y GitHub Pages
- El `schedule` de Actions solo corre en la rama por defecto: hay que fusionar la rama de trabajo
  en `main` (PR normal) para que `actualizar.yml` corra cada 6 h.
- Pages: Settings → Pages → Source "Deploy from a branch" → `main` / raíz (`/`). La web queda en
  `https://hideki-ft.github.io/Simulador_Champions/`.
- Settings → Actions → General → Workflow permissions: "Read and write" (el workflow hace commit de
  `public/data`).

## Logo de StatsBomb (atribución obligatoria)
- El README de StatsBomb Open Data pide indicar la fuente y usar su logo del Media Pack
  (statsbomb.com/media-pack), dominio fuera de la red de la sesión.
- Paso: bajar el logo y guardarlo como `public/img/statsbomb.png`; la página "Fuentes y
  atribuciones" ya lo referencia (si falta, muestra solo el texto).

## Verificar términos de uso (TODO(verificar))
- football-data.org (texto de atribución del plan gratis), The Odds API, OddsPapi y API-Football
  (redistribución de datos derivados). Sus páginas de términos no son accesibles desde la sesión.
  Criterio aplicado mientras tanto: solo se publican derivados propios (ver `docs/fuentes.md`).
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
