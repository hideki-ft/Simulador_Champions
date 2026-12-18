# Fuentes de datos y atribuciones

Fuente de verdad de qué datos usa el Simulador Champions v2, con qué condición y qué se publica.
Implementa MODELO §9 y las reglas duras 3 (cero scraping), 4 (keys) y 5 (datos crudos) de
`CLAUDE.md`. La web la muestra en la página **Fuentes y atribuciones** (regla 6).

## Resumen

| Fuente | Para qué | Código | Condición | ¿Key? |
|---|---|---|---|---|
| [openfootball/champions-league](https://github.com/openfootball/champions-league) | UCL/UEL/UECL 2011-12 → 2025-26: marcador a 90', prórroga y penales | `ingesta/openfootball.py` | **CC0 1.0** (verificado en su `LICENSE.md`, 2026-12-16) | no |
| [Football-Data.co.uk](https://www.football-data.co.uk) | ligas domésticas: goles, tiros a puerta, cuotas de cierre | `ingesta/football_data_couk.py` | gratis; sin licencia explícita de redistribución (su página legal es solo un descargo de responsabilidad) → **no se redistribuyen los CSV** | no |
| [football-data.org](https://www.football-data.org) (plan gratis) | calendario y resultados de la Champions 2026-27 | `ingesta/football_data_org.py` | key personal; plan gratis = uso no comercial, 10 req/min. TODO(verificar) texto de atribución exigido | sí (`FOOTBALL_DATA_ORG_KEY`) |
| [StatsBomb Open Data](https://github.com/statsbomb/open-data) | calibrar el xG sintético y repetir partidos en vivo (Fase 6) | `ingesta/statsbomb.py` | su README: "si publicas investigación o análisis basado en estos datos, indica StatsBomb como fuente y usa su logo (Media Pack)". No se redistribuyen los JSON | no |
| [The Odds API](https://the-odds-api.com) | cuotas actuales 1X2 + O/U para la mezcla con el mercado | `ingesta/the_odds_api.py` | key; 500 créditos/mes gratis. TODO(verificar) ToS de redistribución → solo se publican λ derivados | sí (`ODDS_API_KEY`) |
| [OddsPapi](https://oddspapi.io) | cuotas de cierre históricas (Pinnacle) UCL/Mundial | `ingesta/oddspapi.py` | key; 250 req/mes gratis. TODO(verificar) ToS | sí (`ODDSPAPI_KEY`) |
| [API-Football](https://www.api-football.com) | en vivo: marcador, minuto, rojas, tiros (Etapa 2) | `proxy/` (Cloudflare Worker) | key solo en el Worker; **no** se usan sus imágenes (derechos de terceros) | sí (Workers Secret) |
| [eloratings.net](https://www.eloratings.net) | validar el Elo propio de selecciones | — (solo comparación) | citar como "World Football Elo Ratings" | no |

**Prohibidas** (regla 3): SofaScore, FotMob, Transfermarkt, Understat, WhoScored, FBref, ClubElo
(API caída; se reemplaza por Elo propio). Ningún módulo hace scraping de HTML: todo es archivo
con licencia o API oficial.

## Qué se publica y qué no

| Se publica (`public/data/`, versionado) | No se publica (`data/raw`, `data/interim`, ignorados) |
|---|---|
| `params_ucl.json`, `params_mundial.json`: parámetros ajustados por nosotros | CSV de Football-Data.co.uk |
| `elo.json`: nuestro Elo | JSON de football-data.org, The Odds API, OddsPapi |
| `probabilidades_ucl.json`: nuestra simulación | JSON de StatsBomb Open Data |
| `calendario_ucl.json`: calendario mínimo (equipos, fechas, marcadores) | parquet intermedios (`partidos.parquet`, Elo diario, predicciones) |
| `xg_sintetico.json`: coeficientes de un GLM propio | cuotas crudas |

Los λ implícitos de mercado (`lambdas_mercado` en `params_ucl.json`) son una transformación
propia de las cuotas (método de potencia + inversión de Poisson), no las cuotas.

Controles automáticos: `.gitignore` ignora `data/raw` y `data/interim` (también si son enlaces);
`actualizar.yml` falla si aparece algo de eso o un `.env` en el árbol antes de commitear.

## Keys

Nunca en git ni en el navegador (regla 4). Local: `.env` (copiar `.env.example`). GitHub Actions:
Secrets `FOOTBALL_DATA_ORG_KEY`, `ODDS_API_KEY`, `ODDSPAPI_KEY`. Proxy en vivo: Cloudflare Workers
Secret `API_FOOTBALL_KEY`. Pasos manuales en `docs/PENDIENTES.md`.

## Texto de atribución para la web

> Resultados históricos de competiciones UEFA: openfootball (CC0). Ligas domésticas y cuotas de
> cierre: Football-Data.co.uk. Calendario y resultados de la temporada en curso: football-data.org.
> xG sintético calibrado con StatsBomb Open Data — datos de **StatsBomb** (logo de StatsBomb:
> TODO(pendiente-hideki), ver PENDIENTES). Elo de selecciones comparado con World Football Elo
> Ratings (eloratings.net). Cuotas actuales: The Odds API / OddsPapi. Datos en vivo: API-Football,
> vía un proxy propio. Sin escudos ni logos de clubes, UEFA o FIFA: los códigos de 3 letras y los
> colores son propios. Las probabilidades son estimaciones de un modelo, no consejos de apuesta.

## Verificaciones (2026-12-16)

- openfootball/champions-league: `LICENSE.md` = CC0 1.0 Universal.
- StatsBomb Open Data: README, sección "Terms & Conditions" (fuente + logo del Media Pack).
- Football-Data.co.uk: `disclaimer.php` solo trae un descargo de responsabilidad (sin licencia de
  redistribución) → criterio conservador: no redistribuir.
- football-data.org, The Odds API, OddsPapi, API-Football: sus términos están en dominios fuera
  de la red de este entorno → `TODO(verificar)` y anotado en PENDIENTES.
