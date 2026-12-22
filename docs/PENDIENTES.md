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

## Sesgo de goles del modelo de selecciones en los Mundiales (−13 % a −18 %)
- El Dixon-Coles internacional, ajustado con todos los partidos entre selecciones, pronostica menos
  goles de los que hay en un Mundial: 2.15 contra 2.59 (2018), 2.15 contra 2.62 (2022) y 2.45 contra
  2.88 (2026) por partido. Por eso el chequeo de goles medios ±5 % de la simulación NO se cumple en
  los Mundiales (−13 % a −16 %) y el prior del modo en vivo sale 10 % bajo.
- No se corrige con los Mundiales 2018–2026 porque ya se usaron para validar. Hace falta otro
  conjunto: por ejemplo, ajustar un término de "partido de fase final" con las fases finales
  continentales (tuning) y validar en torneos que no se hayan mirado. Lo mismo para δ por
  confederación, que el tuning con partidos dentro de cada confederación no puede identificar.

## Reevaluar xG, marcador y rojas del modo en vivo con más partidos
- Hecho (2026-12-17): recalibrado con el prior de Dixon-Coles internacional. Con la regla de
  activación (Δ pareado de RPS con IC95 < 0 en entrenamiento) ninguno de los tres entra y
  `public/data/envivo.json` publica Poisson puro (`docs/decisiones.md`, `docs/experimentos.md`).
- Con 115 partidos de entrenamiento los IC son de ±0.002 de RPS. Si aparecen más partidos con
  licencia (más torneos en StatsBomb Open Data o partidos de la UCL seguidos con el proxy),
  repetir `python -m simchamp.evaluacion.repeticion_envivo --prior tabla:<λ por partido> --exportar`.
- El prior hereda el sesgo de goles de los Mundiales (λ medio −10 %); se corrige en el modelo de
  selecciones, no aquí (ver la entrada del sesgo de goles).

## Desplegar el proxy de Cloudflare del modo en vivo (Fase 6) — TODO(pendiente-hideki)
El código está en `proxy/` (tests: `node --test "proxy/tests/*.test.mjs"`), pero NO está desplegado:
hace falta una cuenta y las keys, que nunca pasan por git ni por el navegador.
1. Crear una cuenta gratis en Cloudflare e instalar Wrangler (`npm i -g wrangler` o `npx wrangler`).
2. `cd proxy && wrangler login`.
3. Cargar las keys como Workers Secrets (las pide por teclado, no quedan en archivos):
   `wrangler secret put API_FOOTBALL_KEY` (key gratis del panel de API-Football) y
   `wrangler secret put ODDS_API_KEY` (key gratis de The Odds API).
4. `wrangler deploy` → anotar la URL `https://simchamp-envivo.<subdominio>.workers.dev` para el front
   (Fase 7).
5. Probar: `curl -i -H "Origin: https://hideki-ft.github.io" "<URL>/partido?id=<id_de_partido>"` debe dar
   200 con `Cache-Control: ... s-maxage=30`; sin `Origin` (o con otro) debe dar 403. En el navegador,
   DevTools → Red: ni el cuerpo ni los encabezados deben contener la key (el test lo cubre con fetch
   simulado; esto lo confirma en real).
6. Para probar en local: `proxy/.dev.vars` (ignorado por git) con `API_FOOTBALL_KEY=...`,
   `ODDS_API_KEY=...` y `PERMITIR_SIN_ORIGEN=1`; luego `wrangler dev`.
- TODO(verificar) con la documentación oficial, antes o durante el paso 5: host
  `v3.football.api-sports.io` y encabezado `x-apisports-key` (en RapidAPI son otros); que
  `/fixtures?id=` traiga `events` y `statistics` (si no, el proxy hace 2 consultas extra por
  refresco); los nombres "Shots on Goal", "Shots insidebox", "Total Shots", "Red Cards",
  "expected_goals"; que `score.fulltime` sea el marcador a 90'; y si "Shots on Goal" incluye los
  penales (en StatsBomb sí, y el xG sintético se ajustó así). Claves de The Odds API:
  `soccer_uefa_champs_league` y `soccer_fifa_world_cup`.
- TODO(verificar): la Cache API de Cloudflare no actúa en subdominios `*.workers.dev` (solo con
  dominio propio). El Worker igual cachea en memoria por instancia, pero con varias instancias
  puede haber más consultas al upstream de las calculadas abajo.
- Cuota del plan gratis de API-Football (100 consultas/día, TODO(verificar)): con `s-maxage=30` son
  2 consultas por minuto, ~50 minutos de partido por día. Para cubrir un partido entero (~115 min con
  el descanso) en el plan gratis hay que subir `CACHE_SEGUNDOS` a 70-75 en `wrangler.toml`
  (decisión de Hideki: frescura vs. cobertura). El proxy devuelve `limite_restante` en cada respuesta.
- CORS protege la key, pero no la cuota: fuera del navegador cualquiera puede mandar
  `Origin: https://hideki-ft.github.io`. Si se ve abuso (`limite_restante` cae sin usuarios), hay
  dos salidas: una regla de Rate Limiting de Cloudflare sobre `/partido` (TODO(verificar) si el
  plan gratis la incluye) o limitar los ids a los partidos del día.

## Prueba en una jornada real del modo en vivo — TODO(pendiente-hideki)
Con el proxy desplegado y la key gratis de API-Football, en un partido real (próxima jornada de la
UCL; enero de 2027 en adelante):
- Latencia: anotar cada ~5 min la hora real, `fixture.minuto` del proxy y el último evento
  (gol/roja) que trae; estimar cuántos segundos tarda API-Football en reflejar un gol.
- Ver si `estadisticas.xg` (`expected_goals`) se llena EN VIVO o solo al final. Si se llena en vivo,
  comparar contra el xG sintético (`estadoDesdeProxy(datos, pesos, { usarXgApi: true })` en
  `motor/enVivo.js`); el modelo usa el sintético por defecto.
- Confirmar que "Shots on Goal" e "Shots insidebox" se actualizan durante el partido y no solo al
  final (sin ellos el xG sintético queda en el término de minutos y el modelo pesa casi solo el prior).
- Anotar `limite_restante` al principio y al final para medir el consumo real de la cuota.
- Registrar lo observado en `docs/experimentos.md` (sección Fase 6).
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

## Publicar Mundial Fighter rediseñado (Fase 8, arcade + Modo Admin)
- El rediseño está en la rama `claude/jolly-lamport-oy9xt3` de `hideki-ft/mundial-fighter`. Para
  publicarlo: abrir un PR de esa rama a `main`, revisarlo y fusionarlo; Pages (configurado desde
  `main`) lo sirve en `https://hideki-ft.github.io/mundial-fighter/`. Después, abrir esa URL y
  jugar una partida: Pages con el rediseño no está verificado.
- Antes de fusionar, correr en local `node pruebas/probar_mf.mjs` (Playwright, ~4 min) y
  `node --test pruebas/sorteo.test.mjs`.
- Cada vez que cambie Motor2 o los datos: `scripts/sincronizar_motor.sh ../mundial-fighter` desde
  Simulador Champions, regenerar `datos/*.json` con `node herramientas/generar_datos.mjs` y commit en
  mundial-fighter (el juego nunca edita `motor2/` a mano).
- **Insignias de `C:\Users\hidef\Downloads\mundial-fighter-insignias`**: tampoco estuvo al alcance
  (no había computadora conectada). Se usó el proyecto de Claude Design (artefacto del kit de
  insignias), copiado en `docs/diseno/sprites/` de mundial-fighter. Si la carpeta local trae algo
  distinto, súbelo al repo para compararlo.
- **Peleadores 48×66 del diseño**: no se usan; se conservaron los avatares 16×22 con el uniforme
  nuevo. Si los quieres, las hojas ya están en `docs/diseno/sprites/peleador_*.png`.
- **ACTUALIZAR DATOS con API-Football** — TODO(verificar): el formato (`league.round`,
  `score.fulltime` como marcador a 90') se tomó de la documentación pública y se probó con
  respuestas simuladas; probar con una key real y revisar que los nombres de los equipos
  coincidan con `datos/alias_api.json` (`herramientas/generar_alias.mjs`).
- **football-data.org desde el navegador**: su CORS solo acepta el origen exacto `http://localhost`
  (verificado de nuevo el 2026-12-19: tampoco `http://localhost:8000`), así que solo sirve con el
  juego abierto en local en el puerto 80 (`python -m http.server 80`). En GitHub Pages hay que usar
  API-Football (su CORS sigue como TODO(verificar)) o, a futuro, el proxy de `proxy/`.
- **Escudos**: ya no hay una sola silueta; son las 6 formas del kit de Claude Design (`sprites.js`).
  PSG y los clubes con corona (MCI, ATM, GAL, VFB) no llevan símbolo central: así vienen en el diseño.

## Auditoría (2026-12-17) — revisar con más datos

- **κ de la prórroga** (MODELO §7.4): con 16 prórrogas de clubes anteriores al holdout
  κ̂ = 1.42 [0.86, 2.22]; se mantiene 0.90 (ver `docs/decisiones.md`). Reestimar cuando haya más
  prórrogas fuera del holdout (`python -m simchamp.evaluacion.prorroga`), por ejemplo agregando la UEL
  y la UECL de openfootball de temporadas anteriores, que hoy no están en `partidos.parquet`.
- **Prórrogas de selecciones**: `ingesta/internacional.py` solo detecta la prórroga de martj42 por
  goles con minuto > 90, así que faltan las prórrogas sin goles. Para estimar κ de selecciones habría
  que marcarlas con `shootouts.csv` y el reglamento de cada torneo (en la Copa América de 2015 a 2024
  solo la final tuvo prórroga) — TODO(verificar) torneo por torneo.
- **w de la mezcla con el mercado** antes de activar las keys de cuotas: recalibrar en tuning con
  cuotas previas al cierre (B365H/PSH de football-data.co.uk), que es lo que habrá al congelar el
  modelo; w = 1.00 salió con cuotas de cierre.
- **Subdispersión** (MODELO §7.5): repetir `node scripts/chequeo_dispersion.mjs` al cerrar 2026-27;
  si la varianza de puntos observada sale por encima del IC 95 % simulado, calibrar la fragilidad gamma
  en tuning.

## Registro en INDECOPI — TODO(pendiente-hideki)

- Completar y firmar la declaración de autoría y el formulario F-DDA-02 vigente; pagar y presentar.
- TODO(verificar): si el otro programa registrado es el «Champions League Simulator» del que viene
  `motor_simulacion.py` (cabecera de `legacy/motor_v1.js`). De eso depende la casilla «obra derivada».
- Consultar a INDECOPI qué pruebas de aporte humano pide, el formato del ejemplar virtual y la tasa.
- Regenerar el código fuente si cambia la versión que se presenta:
  `python scripts/expediente_codigo.py --mf ../mundial-fighter --salida <carpeta> --commit-mf <hash> --commit-sim <hash>`
