# Informe final — Simulador Champions v2 (corte 2026-12-17)

Rama `claude/jolly-lamport-oy9xt3` de `hideki-ft/Simulador_Champions` (y rama homónima en
`hideki-ft/mundial-fighter` para la Fase 8). Todos los números salen de archivos versionados:
`public/data/metricas.json`, `public/data/backtest/*.json`, `public/data/probabilidades_ucl.json`,
`public/data/envivo.json`, y cada uno tiene su comando en `docs/experimentos.md`. Las explicaciones
paso a paso (idea simple → fórmula → ejemplo con un partido real) están en `docs/explicaciones/`:
`dixon_coles.md`, `elo.md`, `mercado.md`, `racha.md`, `en_vivo.md` y `xg_sintetico.md`.

## 0. En cinco líneas

1. El modelo final de clubes (Maher + sede neutral, `dixon_coles__neutral=True`) **no le gana a la
   línea base Maher** en el holdout de la Champions (RPS 0.1931 los dos; Δ −0.0000 [−0.0004,
   +0.0003]): el criterio de aceptación de la Fase 3 **no se cumple**.
2. Sí le gana con claridad al **motor v1**: 0.1931 contra 0.2393 (Δ −0.0462 [−0.0627, −0.0299]).
3. En las ligas con cuotas de cierre el **mercado es mejor** que el modelo (0.1968 contra 0.2063);
   por eso, donde hay cuotas, se usan (w = 1). Para la Champions no hay cuotas con licencia (falta key).
4. Racha dentro del torneo (K_sim), ρ, decaimiento, ridge, fuerza de liga, ΔElo y los componentes
   del modo en vivo (xG, marcador, rojas) **no pasaron la regla** (IC entero < 0): quedan apagados.
5. Champions 2026-27: Arsenal 21.5 %, Manchester City 17.4 % y Real Madrid 10.4 % de ser campeón.

## 1. Métricas fuera de muestra (RPS, log-loss y Brier con IC 95 % bootstrap)

### 1.1 Champions, holdout 2021-22 → 2025-26 (753 partidos, una sola corrida por fase)

Marcador a 90'. Δ = diferencia pareada de RPS contra Maher (negativo = mejor), con p de Diebold-Mariano.

| modelo | RPS [IC 95 %] | log-loss [IC 95 %] | Brier [IC 95 %] | ΔRPS vs Maher [IC 95 %] | p |
|---|---|---|---|---|---|
| Motor v1 | 0.2393 [0.2245, 0.2553] | 1.0669 [1.0089, 1.1278] | 0.6321 [0.5950, 0.6708] | +0.0462 [+0.0299, +0.0627] | 3e−8 |
| Motor v1 calibrado (media_xg 0.4) | 0.2276 [0.2177, 0.2381] | 1.0612 [1.0278, 1.0974] | 0.6319 [0.6110, 0.6543] | +0.0345 [+0.0221, +0.0469] | 4e−8 |
| Maher (línea base) | 0.1931 [0.1831, 0.2036] | 0.9121 [0.8765, 0.9509] | 0.5352 [0.5105, 0.5613] | — | — |
| **Dixon-Coles final** | **0.1931 [0.1832, 0.2035]** | **0.9120 [0.8759, 0.9508]** | **0.5352 [0.5104, 0.5616]** | −0.0000 [−0.0004, +0.0003] | 0.85 |
| Mercado | sin cuotas de la Champions en fuentes con licencia | | | | |

- **El modelo final no le gana a Maher** (son casi el mismo modelo: solo cambia la localía en
  sede neutral, que en el holdout son pocas finales). Le gana al motor v1 con IC que no se solapan.
- Calibración: subestima la victoria local en la Champions (0.453 pronosticada contra 0.489 real;
  `docs/figuras/fase3_calibracion_ucl_holdout.png`).

### 1.2 Ligas con cuota de cierre, holdout (11,652 partidos)

| modelo | RPS [IC 95 %] | log-loss [IC 95 %] | Brier [IC 95 %] | ΔRPS vs mercado [IC 95 %] |
|---|---|---|---|---|
| Dixon-Coles final | 0.2063 [0.2040, 0.2086] | 1.0080 [0.9999, 1.0161] | 0.6025 [0.5968, 0.6082] | +0.0094 [+0.0081, +0.0107] |
| **Mercado** (cuotas de cierre, método de potencia) | **0.1968 [0.1944, 0.1992]** | **0.9767 [0.9685, 0.9854]** | **0.5818 [0.5761, 0.5879]** | — |
| Dixon-Coles + mercado (w = 1, log-λ) | 0.1970 [0.1947, 0.1994] | 0.9786 [0.9701, 0.9875] | 0.5828 [0.5769, 0.5888] | +0.0002 [+0.0001, +0.0003] |

### 1.3 Selecciones: Mundiales 2018 + 2022 + 2026 (232 partidos; validación, no se usaron para elegir)

Tuning en las fases finales continentales 2014-2025 (883 partidos). Cada partido se pronostica con
un ajuste hecho con partidos anteriores a ese día.

| modelo | n | RPS [IC 95 %] | log-loss [IC 95 %] | Brier [IC 95 %] | ΔRPS vs Maher int. [IC 95 %] | p |
|---|---|---|---|---|---|---|
| Maher internacional (línea base) | 232 | 0.1890 [0.1704, 0.2091] | 0.9552 [0.8852, 1.0297] | 0.5668 [0.5197, 0.6178] | — | — |
| **Dixon-Coles final** (sede neutral + ρ) | 232 | **0.1840 [0.1674, 0.2026]** | **0.9383 [0.8763, 1.0070]** | **0.5544 [0.5125, 0.5986]** | −0.0050 [−0.0112, +0.0017] | 0.12 |
| Elo puro | 232 | 0.1932 [0.1761, 0.2114] | 0.9706 [0.9103, 1.0370] | 0.5732 [0.5321, 0.6172] | +0.0042 [−0.0057, +0.0140] | 0.40 |
| Motor v1 (stats de Mundial Fighter; solo 2026, ver nota) | 104 | 0.1649 [0.1492, 0.1808] | 0.9051 [0.8270, 0.9855] | 0.5308 [0.4741, 0.5908] | +0.0089 [−0.0061, +0.0229] | 0.23 |
| Mercado | — | sin cuotas históricas de Mundiales en fuentes con licencia | | | | |

- Por Mundial (final contra Maher int.): 2018 0.1968 contra 0.2102 (−0.0134 [−0.0285, +0.0020]);
  2022 0.2198 contra 0.2213; 2026 0.1541 contra 0.1560. Mejor en promedio, **sin IC entero < 0**.
- Motor v1: sus 5 estadísticas por selección se publicaron después del Mundial 2026 (pueden traer
  información posterior), así que solo se evalúa en 2026 y no es una comparación limpia. Aun así
  queda peor en promedio que Maher internacional en los mismos 104 partidos (0.1649 contra 0.1560;
  Δ +0.0089 [−0.0061, +0.0229], IC que toca el 0) y que el modelo final (0.1541).
- **Problema abierto**: el modelo subestima los goles de los Mundiales en 15–18 % (2.15 contra 2.59
  en 2018; 2.45 contra 2.88 en 2026). Está en `docs/PENDIENTES.md`.

## 2. Ablación: qué aportó cada componente

Regla (CLAUDE.md, regla 1): un componente entra solo si el IC 95 % pareado de ΔRPS contra el modelo
anterior queda entero bajo 0, en tuning. Detalle y comandos en `docs/experimentos.md`.

| componente | dónde se probó | ΔRPS [IC 95 %] | ¿entra? |
|---|---|---|---|
| Sede neutral (clubes) | UCL tuning 2016-17 → 2020-21 (619) | −0.0009 [−0.0018, −0.0001] | **sí** |
| Decaimiento temporal (vida media 90–730 d) | ídem | mejor +0.0006 [−0.0015, +0.0027] | no |
| Ridge (κ 0.01–100) | ídem | mejor −0.0008 [−0.0023, +0.0004] | no |
| ρ de Dixon-Coles (clubes) | ídem | +0.0001 [−0.0001, +0.0003] | no |
| Fuerza de liga δ (con ridge, 18 combinaciones) | ídem | mejor −0.0016 [−0.0039, +0.0004] | no |
| ΔElo (γ, 4 juegos de K) | ídem | −0.0002 [−0.0011, +0.0007] (igual con el Elo corregido en la auditoría) | no (en ligas sí ayuda: −0.0009) |
| Mezcla con mercado (w) | ligas con cuota, tuning (10,295) | w = 1: el mercado solo | w = 1 donde hay cuotas |
| Sede neutral (selecciones) | finales continentales (883) | −0.0055 [−0.0088, −0.0024] | **sí** |
| ρ (selecciones) | ídem | −0.0003 [−0.0004, −0.0001] | **sí** |
| Ventana, decaimiento, ridge, δ por confederación, ΔElo (selecciones) | ídem | ninguno con IC < 0 | no |
| **Racha K_sim** (K/2 y K) | TRPS Mundiales 2018 + 2022 (pre-registrado) | 0.0000 exacto (γ = 0: la racha solo mueve λ vía γ·ΔElo) | **no: K_sim = 0** |
| En vivo: corrección con xG | entrenamiento StatsBomb (115) | +0.00023 [−0.00129, +0.00172] | no |
| En vivo: tabla de marcador | ídem | −0.00013 [−0.00208, +0.00174] | no |
| En vivo: rojas | ídem | −0.00092 [−0.00276, +0.00004] | no |
| κ de la prórroga (MODELO §7.4) | 16 prórrogas UCL/UEL 2011-12 → 2020-21 (máx. verosimilitud) | κ̂ = 1.42 [0.86, 2.22]; con 1.42 el TRPS no mejora | no: queda κ = 0.90 |
| Fragilidad gamma (MODELO §7.5) | varianza de puntos de la liga UCL 2024-25 y 2025-26 (reporte) | observada dentro del IC 95 % simulado (percentiles 93 y 62) | no |
| LightGBM | no se usó | — | — |

## 3. Champions 2026-27 (corte 2026-12-17: 6 de 8 jornadas jugadas; 10,000 torneos, semilla 2026)

Faltan las jornadas 7 (19 y 20 de enero de 2027) y 8 (27 de enero). Simulación desde hoy: los 108
partidos jugados quedan fijos y se simula el resto (36 partidos de liga, playoff y eliminatorias),
con la incertidumbre de parámetros (200 sorteos × 50 torneos) y K_sim = 0.

| # | equipo | P(campeón) | P(top 8) | P(octavos) | puntos esperados |
|---|---|---|---|---|---|
| 1 | Arsenal (ARS) | 21.5 % | 79.5 % | 97.4 % | 15.9 |
| 2 | Manchester City (MCI) | 17.4 % | 47.6 % | 91.8 % | 14.3 |
| 3 | Real Madrid (RMA) | 10.4 % | 100.0 % | 100.0 % | 23.0 |
| 4 | Liverpool (LIV) | 10.1 % | 74.0 % | 94.8 % | 15.6 |
| 5 | Barcelona (BAR) | 9.3 % | 99.3 % | 99.9 % | 18.7 |
| 6 | París Saint-Germain (PSG) | 8.5 % | 97.6 % | 99.6 % | 18.1 |
| 7 | Bayern Múnich (BAY) | 6.9 % | 7.5 % | 73.9 % | 12.0 |
| 8 | Inter (INT) | 4.8 % | 30.4 % | 79.6 % | 13.2 |
| 9 | Borussia Dortmund (BVB) | 1.9 % | 82.7 % | 93.3 % | 16.5 |
| 10 | Aston Villa (AVL) | 1.7 % | 31.5 % | 73.9 % | 13.6 |
| 11 | Como (COM) | 1.5 % | 58.2 % | 83.7 % | 14.9 |
| 12 | Atlético de Madrid (ATM) | 1.3 % | 2.8 % | 56.3 % | 11.9 |
| 13 | Porto (FCP) | 1.1 % | 29.5 % | 68.1 % | 13.5 |
| 14 | Napoli (NAP) | 1.0 % | 0.0 % | 50.4 % | 11.8 |
| 15 | Sporting CP (SCP) | 0.8 % | 11.2 % | 59.4 % | 12.7 |

P(octavos) = llegar a octavos, directo (top 8) o ganando el playoff (puestos 9 a 24). Chequeos:
Σ P(top 8) = 8.0000, Σ P(octavos) = 16.0000, Σ P(campeón) = 1.0000. Lectura honesta: el modelo pesa igual los 5 años de partidos (el decaimiento no pasó la
regla en la Champions), así que un equipo con temporadas muy fuertes hace 3 o 4 años conserva esa
fuerza aunque este año vaya peor. Es probable que eso infle a Manchester City (17.4 % de campeón con
47.6 % de top 8) y a Bayern (6.9 % de campeón con 7.5 % de top 8). Es una hipótesis: el backtest de
torneo (§4) no alcanza para confirmarla.

## 4. TRPS de torneos completos (simulación desde cero con params congelados al primer partido)

TRPS_i = Σ_k (F_ik − O_ik)² / (C − 1) por equipo y etapa (C = 7 en la UCL y en el Mundial de 48;
C = 6 en el de 32). IC bootstrap sobre equipos. "Nulo" = mismo simulador con todos los equipos iguales.

| torneo | TRPS [IC 95 %] | nulo | goles medios obs / sim (liga o grupos) |
|---|---|---|---|
| UCL 2024-25 | 0.1043 [0.0731, 0.1445] | 0.1368 | 3.264 / 3.168 (−2.9 %, dentro de ±5 %) |
| UCL 2025-26 | 0.1026 [0.0740, 0.1375] | 0.1362 | 3.382 / 3.208 (−5.1 %, **fuera** por 0.1 pp) |
| Mundial 2018 | 0.0974 [0.0651, 0.1388] | 0.1247 | 2.542 / 2.186 (−14.0 %, **fuera**) |
| Mundial 2022 | 0.1073 [0.0711, 0.1497] | 0.1293 | 2.500 / 2.175 (−13.0 %, **fuera**) |
| Mundial 2026 | 0.0783 [0.0600, 0.0982] | 0.1184 | 2.986 / 2.524 (−15.5 %, **fuera**) |

- El modelo le gana al nulo en los cinco torneos; con IC pareado entero a favor en UCL 2025-26
  (+0.0337 [+0.0058, +0.0614]), Mundial 2018 (+0.0273 [+0.0063, +0.0476]) y Mundial 2026
  (+0.0401 [+0.0204, +0.0620]); en UCL 2024-25 (+0.0325 [−0.0008, +0.0613]) y Mundial 2022
  (+0.0221 [−0.0049, +0.0557]) el IC toca el 0.
- UCL 2024-25 se simula con la vuelta de cuartos y semis por sorteo, como se jugó esa temporada
  (corrección de la auditoría, §9; antes daba 0.1048).
- K_sim = 0, K/2 y K dan el mismo TRPS número por número (γ = 0) → la racha queda apagada.
- El chequeo de goles ±5 % falla en 4 de 5 torneos: es el sesgo de goles descrito en §1.3.
- Varianza de los puntos de la liga entre equipos (chequeo de subdispersión, MODELO §7.5): 2024-25
  observada 30.4 contra 24.3 [16.6, 32.3] simulada; 2025-26 25.3 contra 24.2 [16.8, 32.4]. La tabla
  real sale algo más estirada que la simulada, pero dentro del IC: la fragilidad gamma no se activa.
- Mundial 2026: la primera corrida dio 0.0666 por un error de datos (cuartos y semis etiquetados
  como octavos); corregido y documentado en `docs/experimentos.md`.

## 5. Mundial Fighter (Fase 8): 2 competiciones × 2 modos

Rama `claude/jolly-lamport-oy9xt3` de `hideki-ft/mundial-fighter`, commit `3ab4589` (en origin; sin PR
y sin tocar `main`). El juego usa la copia fijada `motor2/`, verificada contra `motor2/VERSION`.
Prueba: `node pruebas/probar_mf.mjs` (Playwright). Son 35 comprobaciones en verde, sin errores de
consola, excepciones ni HTTP ≥ 400, y tarda de 73 a 81 s (dos corridas propias, la última con el
motor corregido en la auditoría, además de las 3 de D).

| combinación | qué se jugó hasta el final | captura |
|---|---|---|
| Champions × Apuesta | ruletas con los 36 clubes (nunca Perú), perfiles con Elo y λ, pelea con `Motor2.simularDuelo` en sede neutral, panel de la matemática con cuotas, cromo, escalera completa | `mf_apuesta.png`, `mf_pelea.png` |
| Mundial × Apuesta | 48 selecciones; con `__peruTest` aparece Perú y gana la "leyenda inca"; retirada con bote; iniciales al TOP DEL DÍA | sin captura propia (la opción se ve en `mf_selector.png`) |
| Champions × Torneo | "desde hoy" carga las 6 jornadas reales; tabla de 36 con zonas 8/16/12 y flechas; panel de equipo; partido minuto a minuto; "ver en pelea" respeta el resultado; AUTO hasta la final, celebración y curva de P(campeón) | `mf_selector_modo.png`, `mf_tabla_liga.png`, `mf_panel_equipo.png`, `mf_partido.png`, `mf_exhibicion.png`, `mf_cuadro.png`, `mf_celebracion.png` |
| Mundial × Torneo | "desde cero": 12 grupos, ranking de terceros, cuadro de 32 hasta la final (misma semilla → mismo campeón); "MUNDIAL REAL" reproduce las 8 rondas reales y corona a España | `mf_grupos_mundial.png`, `mf_cuadro_mundial.png` |

- P(campeón) en vivo en el Web Worker (2,000 torneos por ronda, 51 cálculos): UCL mediana 46–61 ms
  (máx. 124–160 ms), Mundial mediana 29–41 ms (máx. 80–116 ms) en las dos corridas; ninguna ronda
  pasa de 300 ms. Con la CPU
  saturada por otros procesos, D midió rondas de 300 a 450 ms; por eso el Worker se precalienta al
  elegir la competición.
- Extras probados: música, Konami, modo demo, Modo FIFA, cromo, caramelos y TOP DEL DÍA, Perú solo
  en Mundial (en `probar_mf.mjs`); cursor de guante, CRT, pantalla completa y las 6 arenas, en una
  prueba puntual de Playwright del 2026-12-18, sin errores.
- Sin escudos ni logos: los clubes son camisetas pixel con colores propios y código de 3 letras.
  Las selecciones, banderas pixel generadas por código.
- Decisiones del juego (en el `CLAUDE.md` de mundial-fighter): `motor.js` (v1) ya no decide
  resultados y queda en la Línea de tiempo; las cuotas se muestran solo después de jugar; sin
  interruptor de racha (K_sim = 0); hasta el playoff, el cuadro de octavos usa un orden provisional y
  lo avisa; "ver en pelea" es una exhibición y no suma caramelos.
- Limitaciones: el calendario aún no trae las eliminatorias de 2026-27 (hay que resincronizar
  después del sorteo) y Motor2 no simula el partido por el tercer puesto del Mundial.
- Link: <https://hideki-ft.github.io/mundial-fighter/>. Mostrará los dos modos cuando la rama se
  fusione en `main` (`docs/PENDIENTES.md`). Hasta entonces, para verlo en local:
  `python3 -m http.server 8001` dentro de `mundial-fighter` y abrir <http://localhost:8001>.

## 6. Pruebas obligatorias

| prueba | resultado |
|---|---|
| `pytest -q` | 190 passed |
| `node --test "motor/tests/*.test.mjs"` | 100 pass, 0 fail, 0 skip |
| `node --test "proxy/tests/*.test.mjs"` | 13 pass |
| Paridad Python/JS de la matriz (params reales, 2,520 pares de λ y 60 matrices) | máx \|Δ\| < 1e−12 |
| Σ P(top 8) = 8 | 8.0000 (exacto en todas las corridas) |
| Goles medios ±5 % | **no se cumple** en 4 de 5 torneos (§4) |
| 10,000 torneos < 1.5 s | UCL 241 ms (desde hoy) / 326 ms (desde cero); Mundial 48: 225 ms (mediana de 5, Node, sin el arranque) |
| 2,000 torneos < 300 ms | UCL 71 ms; Mundial 48: 65 ms |
| Playwright simulador (`node scripts/probar_web.mjs`) | todo verde, sin errores de consola; capturas `docs/figuras/web_*.png` |
| Playwright Mundial Fighter (`node pruebas/probar_mf.mjs`) | 35 comprobaciones en verde, las 4 combinaciones hasta el final, sin errores de consola; capturas `docs/figuras/mf_*.png` |
| P(campeón) en vivo en Mundial Fighter (2,000 torneos en el Worker) | mediana 46–61 ms (UCL) y 29–41 ms (Mundial); máximo 160 ms |
| `actualizar.yml` en local (`scripts/correr_workflow_local.py`) | verde en 114 s (re-corrido el 2026-12-18 con el estado final; push a un repo desechable) |

## 7. Pendientes manuales y cómo correr todo

`docs/PENDIENTES.md` tiene el detalle y los pasos. Lo que necesita a Hideki:

1. Fusionar `claude/jolly-lamport-oy9xt3` en `main` (en los dos repos), activar GitHub Pages desde
   `main` / raíz y dar permiso de escritura al workflow (Settings → Actions → General → "Read and
   write"): el `schedule` de `actualizar.yml` solo corre en la rama por defecto.
2. Secrets de GitHub: `FOOTBALL_DATA_ORG_KEY` (obligatorio: sin él la ingesta de la Champions en
   curso falla con 403), `ODDS_API_KEY` y `ODDSPAPI_KEY` (opcionales: cuotas; sin ellos el modelo
   corre sin mezcla con el mercado). Las dos APIs de cuotas llevan la key en la URL, así que no
   pueden correr en la nube de Claude: se prueban en local o en Actions.
3. Modo en vivo: cuenta de Cloudflare, `wrangler deploy` del proxy (`proxy/`) con los Workers
   Secrets `API_FOOTBALL_KEY` y `ODDS_API_KEY`, poner la URL en `web/config.js` (`PROXY_URL`) y
   probarlo en una jornada real (la próxima es el 19 de enero de 2027): latencia, si el xG llega en
   vivo y que la key no aparezca en DevTools. El id del partido de API-Football se escribe a mano.
4. Datos a mano: coeficientes UEFA 2026 (`data/ref/coef_uefa_2026.csv`, criterio 10 de desempate;
   mientras falte se sortea) y el logo de StatsBomb para la atribución (`public/img/statsbomb.png`).
5. `TODO(verificar)`: términos de uso de football-data.org, The Odds API, OddsPapi y API-Football;
   formato de OddsPapi; reglamentos UEFA (Art. 18 y 19 de 2026-27) y FIFA (cuadro del Mundial 2026,
   anexo de terceros, desempates); trigramas FIFA; categorías de K del Elo de selecciones y cotejo
   con eloratings.net.
6. Problemas de modelo abiertos (no se corrigen con datos ya usados para validar): sesgo de goles
   en los Mundiales y δ por confederación; reevaluar xG, marcador y rojas del modo en vivo con más
   partidos.
7. Opcional, tras el sorteo de octavos: cargar `calendario.cuadro` (los 8 cabezas de serie en orden
   de cuadro, `docs/esquemas.md`). Sin eso el motor respeta los cruces que ya traiga el calendario y
   sortea las mitades de forma compatible.
8. Revisar con más datos (de la auditoría): κ de la prórroga, w de la mezcla con cuotas previas al
   cierre (antes de activar las keys de cuotas), prórrogas de selecciones sin goles en la ingesta y el
   chequeo de subdispersión al cerrar 2026-27.

Tres comandos (desde la raíz; Python ≥ 3.11 y Node ≥ 22; el segundo necesita
`FOOTBALL_DATA_ORG_KEY` en `.env`, copiando `.env.example`):

```bash
cd pipeline && python3 -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]"
```

```bash
python -m simchamp.actualizar --n-torneos 10000 --semilla 2026
```

```bash
cd .. && python3 -m http.server 8000
```

1. Instala el pipeline. 2. Corre todo lo que hace `actualizar.yml` cada 6 horas: ingesta → Elo →
calendario → Dixon-Coles (+ mercado) → simulación con Node → `public/data/*.json`. 3. Sirve la web
en <http://localhost:8000>.

## 8. Dónde ver las dos webs

- Simulador: <https://hideki-ft.github.io/Simulador_Champions/> una vez fusionado en `main` y con
  Pages activado (Settings → Pages → Deploy from a branch → `main` / raíz). Mientras tanto:
  `python3 -m http.server 8000` en la raíz y abrir <http://localhost:8000>.
- Mundial Fighter: <https://hideki-ft.github.io/mundial-fighter/> (el README de `main` ya enlaza ahí;
  desde la sesión no se puede comprobar que Pages esté activo: ni la API de Pages ni `github.io` están
  permitidos). La versión con las dos competiciones y los dos modos se publica al fusionar la rama
  de la Fase 8 en `main`.

## 9. Auditoría del verificador independiente

Un subagente que no vio el código mientras se escribía auditó los seis puntos pedidos. **Sin
hallazgos críticos**: el holdout no se usó para tunear (b), cada fila de `docs/experimentos.md` se
reproduce con su comando (c), no hay keys ni datos crudos en git (d) y Mundial Fighter no tiene
escudos ni logos y sus extras funcionan (f). Lo que encontró y cómo quedó:

| hallazgo | corrección | efecto en los números |
|---|---|---|
| (a)1 El Elo daba a los ascendidos la media de los descendidos usando la plantilla de toda la temporada, con los equipos del playoff de promoción que se juega al final: un dato del futuro (fuga leve) | la plantilla solo cuenta equipos con ≥ 25 % de los partidos del que más juega; test de truncamiento | 222 Elos cambian (casi todos ±0.1–0.2). Con γ = 0 los pronósticos no cambian: probabilidades idénticas; ΔElo re-corrido en tuning da lo mismo |
| (a)2 w de la mezcla se eligió con cuotas de cierre, pero el modelo se congela antes del cierre | documentado; recalibrar w con cuotas previas antes de activar las keys | ninguno hoy (sin keys no hay λ de mercado) |
| (b)1 La prueba del modo en vivo se miró tres veces | registro en `docs/holdout_log.md` y pre-registro de las próximas | ninguno: nada se eligió con la prueba |
| (b)2 La Euro 2024 está en el tuning de selecciones y en la prueba del modo en vivo | documentado; sin ella las decisiones del tuning son las mismas | ninguno |
| (b)3 K_sim se eligió con los Mundiales 2018 y 2022, que `mundial.py` llamaba validación | docstring y nota en MODELO §7.6 | ninguno (K_sim = 0) |
| (b)4 El backtest de UCL 2024-25 usaba la regla de vuelta de 2025-26 (aquel año fue por sorteo) | `--orden-vuelta sorteo` | TRPS 2024-25: 0.1048 → 0.1043 |
| (c)1 El ajuste no era idéntico bit a bit entre máquinas (hilos de BLAS) | BLAS fijo en 2 hilos | los params publicados se reproducen bit a bit |
| (c)2 Dos corridas del holdout quedaron con cambios sin commit | el holdout se niega a correr con el árbol sucio (test) | ninguno |
| (c)3 Tabla "Cierre Fase 3": faltaba el comando y una fila decía "vs A" siendo contra el DC final | corregida; DC + mercado contra el mercado: +0.0002 [+0.0001, +0.0003], p 1.7e−4 | ninguno |
| (d)1 `.gitignore` solo ignoraba `.env` | `.env*` (salvo `.env.example`) y `.dev.vars*` | — |
| (e)2 κ de la prórroga sin calibrar | estimado: 1.42 [0.86, 2.22] con 16 prórrogas; queda 0.90 (§2) | ninguno |
| (e)3 La racha del Mundial usaba el G de clubes | G de selecciones de MODELO §2 + test; Mundial Fighter resincronizado | ninguno (K_sim = 0) |
| (e)4 Faltaba el chequeo de subdispersión | hecho (§4): no hay subdispersión | ninguno |
| (e)5, (e)6 Parámetros "[calibrar]" del Elo en su valor inicial; β0 sin efecto con xG apagado | documentados (con γ = 0 y `usarXg: false` no actúan) | ninguno |
| (e)1, (e)7, (d)2 Sesgo de goles, coeficientes UEFA, chequeo de Origin del proxy | ya estaban en `docs/PENDIENTES.md` | — |
| (f)1 `musica/` de mundial-fighter trae covers 8-bit de Street Fighter II (© Capcom) | no se tocó: es una decisión del equipo registrada en su `CLAUDE.md`; riesgo de propiedad intelectual | — |
| (f)2 El texto "MODO FIFA" usa una marca registrada | no se tocó; se informa | — |

Detalle de cada corrección, con comandos y números, en `docs/experimentos.md` ("Auditoría
independiente — correcciones") y `docs/decisiones.md` (entradas del 2026-12-17 que empiezan con
"Auditoría").
