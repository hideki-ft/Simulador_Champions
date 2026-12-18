# PLAN.md — Implementación del motor v2 por fases

Regla: no se pasa de fase sin cumplir su **criterio de aceptación**. Cada fase termina
con un resumen de 5 líneas y las métricas en `docs/experimentos.md`.
La especificación matemática está en `docs/MODELO.md` (las secciones se citan como §).

---

## Fase 0 — Andamiaje

- [x] Estructura de carpetas de `CLAUDE.md`, `.gitignore` (`data/raw`, `data/interim`, `.env`, `.venv`, `node_modules`)
- [x] `pipeline/pyproject.toml`: numpy, pandas, scipy, statsmodels, pyarrow, requests, python-dotenv; dev: pytest, penaltyblog; extra `ml`: lightgbm
- [x] `.env.example` con `FOOTBALL_DATA_ORG_KEY`, `ODDSPAPI_KEY`, `ODDS_API_KEY`, `API_FOOTBALL_KEY`
- [x] Copiar `mundial-fighter/motor.js` → `legacy/motor_v1.js` sin cambios (commit 952d738 de mundial-fighter). Falta `motor_simulacion.py` si Hideki lo pasa
- [x] `.github/workflows/tests.yml`: pytest + `node --test` en cada push
- [x] `docs/experimentos.md` con una tabla vacía: fecha · modelo · split · n · RPS · IC95 · log-loss · Brier · nota

**Aceptación**: `pytest -q` y `node --test motor/tests/` pasan (tests de humo) en local y en Actions. ✅ (Actions verde en 9e76c36)

---

## Fase 1 — Datos (Etapa 0)

- [x] `ingesta/openfootball.py`: parser de `cl.txt`, `el.txt`, `conf.txt` (2011-12 → 2025-26). Extrae fecha, fase, equipos, país, marcador a 90', 120' y penales. Tests con las líneas reales de §9 de MODELO.md. Cobertura real: `el.txt` solo desde 2020-21, `conf.txt` de 2021-22 a 2024-25; 2025-26 solo trae CL completa (UEL/UECL solo previas)
- [x] `ingesta/football_data_couk.py`: CSV de ligas (E0, SP1, D1, I1, F1, N1, P1, B1, T1, G1, SC0 y las que aparezcan en la UCL) 2011 → hoy: FTHG, FTAG, HST, AST y cuotas de cierre. 11 principales + 10 extra (AUT, SUI, DEN, RUS, POL, ROU, NOR, SWE, FIN, IRL). 2026-27 sin Pinnacle → promedio de cierre (`casa_cuota`)
- [x] `ingesta/football_data_org.py`: CL 2026-27 (calendario + resultados) y las ligas de 2026-27. Limitador a 10 req/min y caché en `data/raw/AAAA-MM-DD/`. Ligas 2026-27: se toman de Football-Data.co.uk (ya las trae); el cliente sirve para cualquier código si hace falta
- [ ] `ingesta/oddspapi.py`: cuotas de cierre UCL 2016-17 → hoy (presupuesto 250 req/mes: caché obligatoria, nunca repetir llamadas). **Bloqueado**: la key va como parámetro `apiKey` en la URL (no en encabezado), así que no puede correr en la nube de Claude; correrá local o en Actions. Falta la documentación de endpoints
- [x] `normalizar/equipos.py` + `data/ref/equipos.csv`: id canónico, nombre por fuente, país, liga. Coincidencia difusa + revisión manual de los dudosos
- [x] `normalizar/partidos.py` → `data/interim/partidos.parquet`: fecha, competicion, temporada, fase, local_id, visita_id, neutral, gl90, gv90, gl120, gv120, pen_l, pen_v, tiros, cuotas de cierre
- [x] `ratings/elo.py` (MODELO §2) → `data/interim/elo_diario.parquet` y `public/data/elo.json`
- [ ] `data/ref/coef_uefa_2026.csv` (manual) — pendiente de Hideki (fuente oficial UEFA)
- [x] Reporte de cobertura: partidos por fuente y temporada, % de partidos UCL con cuotas, equipos sin mapear (`normalizar/cobertura.py` → `docs/experimentos.md`)

**Aceptación**: 0 equipos UCL sin id; todos los partidos UCL 2011-12 → 2026-27 a la fecha cargados con marcador a 90'; tests del parser y de las propiedades del Elo en verde; reporte de cobertura en `docs/experimentos.md`. ✅ (2026-12-16; quedan fuera del criterio OddsPapi y coeficientes UEFA)

---

## Fase 2 — Arnés de evaluación y líneas base

- [x] `evaluacion/metricas.py`: RPS, log-loss, Brier, calibración por deciles, IC bootstrap. Test: 0.145 / 0.445 (MODELO §8)
- [x] `evaluacion/walk_forward.py`: un origen por jornada; congela datos y Elo en el origen; guarda las predicciones por partido en `data/interim/preds_<modelo>.parquet`
- [x] `modelos/maher.py`: **línea base A** (Poisson MLE sin decaimiento)
- [x] `modelos/motor_v1.py`: **línea base B**, el v1 reproducido. Sus 5 stats se derivan de ventanas móviles de 10 partidos de liga: tiros_arco = tiros a puerta, conversion = goles / tiros a puerta, tiros_concedidos = tiros a puerta del rival, posesion = 0.5 si no hay dato, racha = 0. Documentar estas aproximaciones
- [x] **Benchmark mercado**: cuotas de cierre sin margen (método de potencia, MODELO §4.1)
- [x] `evaluacion/reporte.py`: tabla comparativa + gráfico de calibración (PNG en `docs/figuras/`)

**Aceptación**: tabla con RPS e IC de A, B y mercado sobre el split de tuning (el holdout se corre una sola vez, al final de la fase, y se registra).

**Estado (2026-12-16)**: cumplida. Tabla en `docs/experimentos.md` (tuning y holdout), corridas del holdout en `docs/holdout_log.md`, calibración en `docs/figuras/fase2_*.png`. El mercado se evalúa solo en ligas: no hay cuotas UCL históricas (ver `docs/decisiones.md`).

---

## Fase 3 — Etapa 1: pre-partido

- [x] `modelos/dixon_coles.py` (MODELO §3) con gradiente analítico y covarianza de Laplace
- [x] Test de paridad con penaltyblog (γ = δ = 0, sin ridge)
- [x] Ablación en orden (MODELO §3.4), un commit y una fila de `experimentos.md` por paso: decaimiento → ridge → ρ → sede neutral → δ de liga → ΔElo
- [x] `modelos/mercado.py`: potencia + Shin, λ implícitos (§4.2), mezcla en log-λ con w calibrado (§4.3)
- [x] `exportar/params.py` → `public/data/params_ucl.json` (esquema abajo)
- [ ] (Opcional, rama aparte) `modelos/lgbm_poisson.py` (MODELO §5), explicado paso a paso para Hideki. **No se hizo**: el
  Dixon-Coles no le ganó a Maher y el mercado ya le gana a los dos; queda como opción futura

**Fase 3b — Selecciones** (lo pide la Fase 8; `docs/MUNDIAL_FIGHTER.md` §2):
- [x] Ingesta de partidos internacionales con licencia verificada (openfootball/worldcup CC0 y, si
  hace falta, otra fuente CC0) con marcador a 90'
- [x] Elo de selecciones (MODELO §2, réplica de eloratings.net) con tests de propiedades
- [x] Dixon-Coles internacional (mismas piezas que clubes; localía solo para el anfitrión)
- [x] Validación con los Mundiales 2018 y 2022 (RPS por partido, TRPS) y comparación con el 2026 real
- [x] `public/data/params_mundial.json` (mismo esquema que `params_ucl.json`)

Esquema `params_ucl.json`:
```json
{ "version": "2.0.0", "fecha_corte": "AAAA-MM-DD", "modelo": "dc_elo_liga_mkt",
  "c": 0.0, "h": 0.0, "rho": 0.0, "gamma": 0.0, "w_mercado": 0.0,
  "ligas": { "ENG": 0.0 },
  "equipos": { "ARS": { "nombre": "Arsenal", "liga": "ENG", "a": 0.0, "d": 0.0, "elo": 0.0, "coef_uefa": 0.0 } },
  "cov": { "orden": ["c","h","a:ARS","d:ARS"], "L": [[0.0]] },
  "lambdas_mercado": { "<id_partido>": [1.6, 1.1] },
  "prorroga_kappa": 0.90, "penales": { "modo": "50_50", "beta_elo": 0.0005 } }
```
(`cov.L` = factor de Cholesky del bloque de Σ̂ de los equipos del torneo, para muestrear en JS.)

**Aceptación**: en el holdout UCL, Dixon-Coles final < línea base A y < línea base B en RPS, con IC que no se solapan (o Diebold-Mariano p < 0.05); calibración sin desvío sistemático; skill frente al mercado reportado.

**Estado (2026-12-17): aceptación NO cumplida.** Holdout UCL 2021-22 → 2025-26 (753 partidos):
Dixon-Coles final (`dixon_coles__neutral=True`) 0.1931 [0.1832, 0.2035] contra Maher 0.1931
[0.1831, 0.2036]: ΔRPS −0.0000 [−0.0004, +0.0003], DM p = 0.85, **no le gana a la línea base A**.
Sí le gana a la línea base B (motor v1, 0.2393): Δ −0.0462 [−0.0627, −0.0299], p = 3e−8.
Calibración: subestima la victoria local (0.453 pronosticada contra 0.489 observada). Skill frente
al mercado (ligas, 11,652 partidos): modelo − mercado = +0.0094 [+0.0081, +0.0107] (el mercado es
mejor; por eso w = 1 donde hay cuotas). En la ablación solo entró la sede neutral. Fase 3b:
`dc_int__neutral=True__rho=True` le gana en promedio a Maher internacional en los Mundiales 2018,
2022 y 2026 (0.1840 contra 0.1890; Δ −0.0050 [−0.0112, +0.0017], p = 0.12), sin IC entero < 0, y
subestima los goles de los Mundiales en 15–18 % (`docs/PENDIENTES.md`). Detalle en
`docs/experimentos.md` y `docs/INFORME_FINAL.md`.

---

## Fase 4 — Motor JS v2 + Etapa 3: torneo

- [x] `motor/rng.js`: mulberry32 (idéntico a v1)
- [x] `motor/dixonColes.js`: matriz, CDF y muestreo (búsqueda binaria). **Test de paridad con Python**: fixtures JSON generados por `pipeline/tests/` → misma matriz a 1e-12
- [x] `motor/partido.js`: un partido (90' + prórroga κ + penales) y generación de `eventos` para animar
- [x] `motor/torneoUCL.js`: fase de liga con calendario real, tabla con los desempates del Art. 18.01, playoff, cuadro, ida y vuelta, final neutral (MODELO §7.1). Tests unitarios de cada desempate con tablas armadas a mano
- [x] `motor/torneoMundial.js`: formatos de 32 (2018, 2022) y 48 equipos (2026), grupos, mejores
  terceros, cuadro (MODELO §7.2)
- [x] Incertidumbre S × M (MODELO §7.5) con muestreo vía `cov.L`
- [x] Racha dentro del torneo (MODELO §7.6) con `K_sim` configurable; `K_sim` se elige con TRPS
  (UCL 2024-25 y 2025-26, Mundiales 2018 y 2022) y queda en 0 si no mejora
- [x] `motor/index.js` (API pública `Motor2`):
  - `cargarParametros(url | objeto)`
  - `probPartido(idA, idB, { neutral })` → `{ pL, pE, pV, matriz, lambdas }`
  - `simularTorneo({ n, semilla })` → probabilidades por equipo (MODELO §7.5)
  - `simularDuelo(a, b, opts)` y `calcularCuotas(a, b, opts)`: **mismo formato de retorno que v1**
- [x] `motor/worker.js`: Web Worker para el navegador
- [x] `motor/cli/simular.mjs` → `public/data/probabilidades_ucl.json` (lo usa Actions)
- [x] Backtest de torneo: TRPS para 2024-25 y 2025-26 simulando desde la jornada 1 con los parámetros de ese momento

**Aceptación**: tests en verde; Σ P(top 8) = 8 y las demás sumas consistentes; goles medios simulados dentro de ±5% de los reales; 10,000 torneos en < 1.5 s en una laptop (la estimación es 100–400 ms); TRPS registrado.

**Estado (2026-12-17): cumplida salvo el chequeo de goles.** Tests en verde (`node --test
"motor/tests/*.test.mjs"`); paridad Python/JS de la matriz < 1e−12 con los params reales;
Σ P(top 8) = 8, Σ P(octavos) = 16 y Σ P(campeón) = 1 en todas las corridas; 10,000 torneos UCL en
252–322 ms y 2,000 en 79 ms (Node, este contenedor); TRPS registrado (UCL 2024-25 0.1043 con la vuelta por sorteo, 2025-26
0.1026; Mundiales 2018 0.0974, 2022 0.1073, 2026 0.0783). **Goles medios ±5 %: no se cumple** en
UCL 2025-26 (−5.1 %) ni en los Mundiales (−13 % a −16 %); en UCL 2024-25 sí (−2.9 %). K_sim = 0:
con γ = 0 la racha no cambia ningún λ y el TRPS es idéntico con 0, K/2 y K.

---

## Fase 5 — Automatización (Etapa 0 en la nube)

- [x] `.github/workflows/actualizar.yml`: cron en minutos "raros" (`17 5,11,17,23 * * *`) y `workflow_dispatch`. Pasos: ingesta → Elo → ajuste DC → mercado → exportar → `node motor/cli/simular.mjs` → commit de `public/data/*.json`
- [x] Secrets: `FOOTBALL_DATA_ORG_KEY`, `ODDSPAPI_KEY`, `ODDS_API_KEY`. El caché crudo va en `actions/cache`, nunca en commits
- [x] `docs/fuentes.md` + sección "Fuentes y atribuciones" en la web

**Aceptación**: una corrida completa en Actions actualiza los JSON y GitHub Pages los sirve; ningún dato crudo ni key en el repo.

Estado (2026-12-17): workflow, orquestador (`simchamp.actualizar`), fuentes y ejecutor local listos. Los Secrets se cargan a mano (docs/PENDIENTES.md). La corrida en Actions y Pages requieren fusionar en `main`: no se puede verificar desde la sesión; se verifica con el ejecutor local (`scripts/correr_workflow_local.py`).

Corrida local (2026-12-17, `python3 scripts/correr_workflow_local.py .github/workflows/actualizar.yml
--input n_torneos=10000`, sin Docker ni `act`: clona la rama en un directorio temporal, usa
`data/raw` como caché de prueba y ejecuta los pasos del YAML en orden): **verde en 116 s**
(instalación, ingesta openfootball + football-data.co.uk + football-data.org, alias, partidos, Elo,
calendario, params, simulación de 10,000 torneos en 255 ms con Σ P(top 8) = 8, resumen y commit a un
remoto desechable). El commit automático tocó 4 archivos: `elo.json` (el corte pasa al 17 e incluye
AEK–Atromitos del 16) y marcas de tiempo en los otros tres. Sin key de football-data.org en local,
la ingesta usa la copia de `data/raw`. **Aceptación de la Fase 5: no verificada en GitHub** (requiere
fusionar en `main`, cargar los Secrets y activar Pages: `docs/PENDIENTES.md`).

---

## Fase 6 — Etapa 2: en vivo

- [x] `proxy/` Cloudflare Worker: `GET /envivo/:fixtureId` → API-Football (fixture, eventos, estadísticas); `Cache-Control: s-maxage=30`; CORS solo para `hideki-ft.github.io`; key en Workers Secrets
- [x] `ingesta/statsbomb.py` + ajuste del xG sintético (MODELO §6.6) → `public/data/xg_sintetico.json`
- [x] `motor/enVivo.js` (MODELO §6): estado → 1X2 y marcador final por programación dinámica minuto a minuto
- [x] Repetición de partidos StatsBomb: RPS por tramo y calibración en el minuto 60
- [ ] Prueba con la key gratis de API-Football en una jornada real: latencia y si `expected_goals` se llena en vivo

**Aceptación**: el RPS por tramo baja en promedio a lo largo del partido; el proxy no expone la key (revisado en DevTools); funciona en una jornada real.

Estado (2026-12-17): el proxy está escrito y probado con respuestas simuladas (13 tests; la ruta
quedó `GET /partido?id=`, ver `docs/esquemas.md` §8), pero no desplegado: faltan la cuenta de
Cloudflare y la key de API-Football (TODO(pendiente-hideki), `docs/PENDIENTES.md`). Aceptación:
**cumplida** la primera parte (RPS de la prueba 0.2099 en t = 0 → 0.0516 en t = 90, sin subir en
ningún tramo; prior de Dixon-Coles internacional). **No verificadas** "no expone la key en DevTools"
y "funciona en una jornada real": requieren el despliegue. Por la regla de activación, xG, marcador
y rojas quedan implementados pero apagados (`docs/decisiones.md`).

---

## Fase 7 — Front e integración

- [x] `index.html` del Simulador Champions (vanilla, estética del equipo): tabla de probabilidades, detalle de partido, modo en vivo y "¿qué pasa si…?" (fijar un resultado y re-simular en el Worker)
- [x] Página de metodología: qué cambió frente a v1 y la tabla de RPS
- [x] Mundial Fighter: **decisión aparte del equipo**. Motor2 ya es compatible con su API (se hace en la Fase 8)

Estado (2026-12-17): `node scripts/probar_web.mjs` en verde con datos reales (tabla, partidos, detalle,
"¿qué pasa si…?" con re-simulación en el Worker en ~0.3-0.4 s, en vivo, metodología, fuentes y vista
móvil, sin errores de consola); capturas en `docs/figuras/web_*.png`.

---

## Fase 8 — Mundial Fighter: 2 competiciones × 2 modos

Especificación completa en `docs/MUNDIAL_FIGHTER.md` (reemplaza la antigua regla 7 de CLAUDE.md
para esta fase). Se trabaja en una rama propia de `hideki-ft/mundial-fighter`.

- [x] `scripts/sincronizar_motor.sh` → `mundial-fighter/motor2/` (versión fijada en `motor2/VERSION`)
- [x] Datos: `params_ucl.json`, `calendario_ucl.json`, `params_mundial.json` y colores/códigos propios
- [x] Flujo START → competición (Champions / Mundial) → modo (Apuesta / Torneo)
- [x] Modo Apuesta con los 36 clubes o las 48 selecciones, duelo con `Motor2.simularDuelo` (neutral);
  easter egg de Perú solo en Mundial
- [x] Modo Torneo Champions: 8 jornadas con tabla animada de 36 y zonas, cuadro con ida y vuelta,
  inicio "Desde hoy" / "Desde cero"
- [x] Modo Torneo Mundial: 12 grupos, mejores terceros, cuadro de 32 → final
- [x] Panel de equipo y P(campeón) en vivo (Worker, 2,000 torneos < 300 ms), controles, partido minuto
  a minuto, celebración, "ver en pelea"
- [x] `CLAUDE.md` de mundial-fighter actualizado (reglas 1–2 y los dos modos); extras intactos
- [x] Playwright: las 4 combinaciones hasta el final, sin errores de consola, capturas `docs/figuras/mf_*.png`

**Aceptación** (`docs/MUNDIAL_FIGHTER.md` §6): las 4 combinaciones completas en Playwright sin errores;
desempates y cuadro UCL correctos; tabla y panel cambian tras cada ronda; P(campeón) en vivo < 300 ms;
el Modo Apuesta conserva caramelos, modo demo, cromo y todos los extras; GitHub Pages con los dos modos.

**Estado (2026-12-17): cumplida en la rama, salvo Pages (no verificable desde la sesión).** Rama
`claude/jolly-lamport-oy9xt3` de `hideki-ft/mundial-fighter` (commit `3ab4589`, en origin; sin PR y
sin tocar `main`). `node pruebas/probar_mf.mjs` (Playwright): 35 comprobaciones en verde, sin errores
de consola, excepciones ni HTTP ≥ 400, en 73–81 s; juega hasta el final Apuesta Champions, Apuesta
Mundial, Torneo Champions (desde hoy, con las 6 jornadas reales) y Torneo Mundial (desde cero y el
Mundial real, que corona a España). P(campeón) en vivo en el Worker, 2,000 torneos por ronda: UCL
mediana 46–61 ms (máx. 124–160), Mundial mediana 29–41 ms (máx. 80–116), ninguna ronda > 300 ms. Extras probados:
música, Konami, modo demo, Modo FIFA, cromo, caramelos y TOP DEL DÍA, Perú solo en Mundial; los
demás se verificaron el 2026-12-18 con una prueba puntual de Playwright: cursor de guante, CRT
(scanlines y flicker), pantalla completa (entra y sale) y las 6 arenas definidas, sin errores; las
arenas se dibujan en cada pelea de `probar_mf.mjs`. Capturas `docs/figuras/mf_*.png` (12). Pages: hay que fusionar la rama en
`main` de mundial-fighter (`docs/PENDIENTES.md`).

---

## Riesgos

| Riesgo | Mitigación |
|---|---|
| Nombres de equipos distintos entre fuentes | `equipos.csv` + reporte de no mapeados como bloqueo de la Fase 1 |
| Pocas cuotas UCL (250 req/mes de OddsPapi) | Priorizar holdout; caché; mezcla solo donde haya cuotas |
| Sobreajuste con 8 partidos de liga por equipo | Ridge + Elo + partidos domésticos en el mismo ajuste |
| Cron de Actions con retrasos | Solo pre y post partido; el en vivo va por el proxy |
| Cambios de reglamento o de API | `TODO(verificar)` y tests que documentan cada regla |
