# Decisiones

Registro de decisiones tomadas sin consultar (instrucción de Hideki, dic 2026): fecha, decisión,
por qué y alternativa descartada. Solo se agregan entradas al final (el archivo se fusiona con
`merge=union` entre ramas de trabajo).

## 2026-12-16 — Rating Elo inicial y tope de liga chica
- **Decisión**: todos los clubes arrancan en 1500 en la primera temporada de datos (2011-12); la
  regla de recién llegados (media de descendidos, tope 1400) solo rige desde la segunda.
- **Por qué**: MODELO no fija el valor inicial; con el tope aplicado desde el inicio, todos los
  equipos empezarían en 1400 porque ninguna liga tiene aún 30 partidos internacionales.
- **Alternativa descartada**: inicializar por liga con eloratings/ClubElo (ClubElo está caído y
  sería otra fuente).

## 2026-12-16 — Frontera de temporada del Elo el 1 de julio
- **Decisión**: la regresión entre temporadas se aplica a todos los clubes el 1 de julio.
- **Por qué**: hay ligas de año calendario (NOR, SWE, FIN, IRL) intercaladas con las de agosto-mayo;
  una frontera por etiqueta de temporada disparaba regresiones constantes.
- **Alternativa descartada**: una frontera por liga (más compleja, poca ganancia).

## 2026-12-16 — Cuotas de cierre de Football-Data.co.uk
- **Decisión**: Pinnacle de cierre (PSC*) cuando existe; si no, el promedio de cierre (AvgC*). La
  columna `casa_cuota` registra cuál se usó.
- **Por qué**: desde 2026-27 el CSV ya no trae Pinnacle.
- **Alternativa descartada**: usar siempre el promedio (peor calidad cuando sí hay Pinnacle).

## 2026-12-16 — Diseño del walk-forward
- **Decisión**: un origen por semana con partidos UCL del split (lunes 00:00). Se entrena con todo
  partido jugado con fecha < origen y se pronostican los partidos de [origen, origen + 7 días): la UCL
  (métrica principal) y, como métrica secundaria, las ligas que caen en esas semanas. El predictor
  recibe el partido objetivo sin goles ni estado; el Elo se congela en el origen.
- **Por qué**: un origen por jornada UCL cumple MODELO §8 y el mismo ajuste sirve para las ligas de
  esa semana sin costo extra. El lunes deja fuera de la muestra los partidos del martes/miércoles.
- **Alternativa descartada**: orígenes semanales todo el año para las ligas (3× más ajustes por
  modelo; se puede activar si hace falta más potencia en ligas).

## 2026-12-16 — Línea base A (Maher): ventana de 5 temporadas y mínimo de 5 partidos
- **Decisión**: Maher sin decaimiento con ventana de 1825 días y solo equipos con ≥ 5 partidos en la
  ventana (el resto, equipo promedio). Elegido en tuning: 365 d → 0.1986, 730 → 0.1945, 1095 →
  0.1931, 1460 → 0.1888, 1825 → 0.1884 (RPS UCL); mínimo 0 → 0.1901, 5 → 0.1884, 10 → 0.1884.
- **Por qué**: sin prior, un equipo con 1–2 partidos en la ventana da λ ≈ 0 (p. ej. un solo 0-0 →
  a, d → −∞). La ventana de 5 temporadas es la misma de Dixon-Coles (MODELO §3.3), así el paso
  "+ decaimiento" de la ablación compara solo el efecto de los pesos.
- **Alternativa descartada**: Maher puro sin mínimo (0.1901 en tuning y casos patológicos).

## 2026-12-16 — Línea base B (motor v1) y su variante calibrada
- **Decisión**: el v1 se reproduce como lo pide el PLAN (stats de los últimos 10 partidos de liga,
  posesión 0.5, racha 0, mediaXg = 1.25 del comentario "UCL ≈ 1.25") y su distribución a 90' se
  calcula EXACTA con programación dinámica (verificada contra 200 000 simulaciones del JS). Tiros a
  puerta concedidos faltantes = goles en contra × 3.42 (tiros a puerta por gol de las ligas con tiros
  antes del 2016-07-01). Además se reporta "v1 calibrado" con mediaXg = 0.4, el mejor de la rejilla
  {0.3, …, 0.8, 1.25} en tuning.
- **Por qué**: con stats reales el v1 predice 6.2 goles por partido UCL (real 3.05): sus
  constantes (ATTACK_REF = 1, DEFENSE_REF = 4) suponen stats de otra escala y no hay fuerza de liga.
  La variante calibrada evita comparar contra un rival de paja; aun así sigue muy lejos de Maher.
- **Alternativa descartada**: reescalar las stats por liga (sería otro modelo, ya no el v1).

## 2026-12-16 — Benchmark de mercado solo en ligas
- **Decisión**: el mercado (método de potencia; Shin como control) se evalúa en los partidos de liga
  de las semanas UCL. En la UCL se reporta "sin cuotas".
- **Por qué**: ninguna fuente actual trae cuotas UCL históricas (OddsPapi requiere key en la URL,
  ver PENDIENTES). Potencia y Shin dan el mismo RPS (0.1971 vs 0.1971 en tuning).
- **Alternativa descartada**: estimar cuotas UCL con otra fuente sin licencia (prohibido, regla 3).

## 2026-12-16 — Cómo se decide "mejora" (regla 1)
- **Decisión**: cada comparación se hace sobre los mismos partidos con la diferencia pareada
  ΔRPS = RPS_nuevo − RPS_base: IC95 bootstrap pareado (2000 remuestreos) y p de Diebold-Mariano.
  Un componente entra solo si el IC95 de ΔRPS queda entero por debajo de 0 (equivale a DM p < 0.05,
  criterio que el PLAN acepta en la Fase 3). En cada tabla se informa también si los IC95 marginales
  de cada modelo se solapan, que es el criterio más estricto de CLAUDE.md.
- **Por qué**: con 619 partidos UCL, el IC95 marginal del RPS mide ±0.012; casi todo ese ruido es
  común a los dos modelos (depende del partido, no del modelo) y se cancela al comparar pareado. El
  criterio marginal rechazaría casi cualquier mejora real de un componente.
- **Alternativa descartada**: exigir IC marginales disjuntos para cada componente (se reporta, pero
  no se usa para activar componentes).

## 2026-12-16 — Workflow en local sin Docker

- **Decisión:** `scripts/correr_workflow_local.py` corre los workflows en local: clona el último
  commit en un directorio temporal, emula `checkout`/`setup-python`/`setup-node`/`cache` y ejecuta
  los pasos `run:` con `bash -eo pipefail`. La caché `data/raw` se COPIA desde el repo (son los
  "datos de prueba": crudos ya descargados) y `git push` va a un repo bare desechable.
- **Por qué:** no hay demonio de Docker en el contenedor, así que `act` no corre. El ejecutor
  prueba los mismos comandos del YAML sin tocar el `data/` compartido ni el origin real.
- **Descartado:** `act` (necesita Docker); correr el orquestador a mano (no probaría el YAML).
- **Nota de dependencias:** `penaltyblog` (solo `dev`, para la paridad de la Fase 3) arrastra un
  paquete marcador de PyPI llamado `socks==0` sin código (solo metadatos). No se usa en producción.

## 2026-12-17 — Protocolo de calibración de K_sim (pre-registrado, antes de ver resultados)

- **Conflicto:** MODELO §7.6 y PLAN Fase 4 dicen elegir K_sim con el TRPS de UCL 2024-25 y 2025-26
  y de los Mundiales 2018 y 2022. Pero 2024-25 y 2025-26 son temporadas de **holdout** (2021-22 →
  2025-26) y la regla dura 2 prohíbe usarlas para elegir hiperparámetros. Manda la regla dura.
- **Decisión:**
  1. Conjunto de selección: Mundiales 2018 y 2022 (modelo de selecciones, parámetros congelados el
     día antes del partido inaugural). K_sim = f · K del Elo del partido, f ∈ {0, 1/2, 1}.
  2. Métrica: TRPS (Ekstrøm et al.) por equipo sobre las etapas ordenadas del torneo (fase de
     grupos, octavos, cuartos, semis, final perdida, campeón; en el formato de 48 se agregan
     dieciseisavos). TRPS_i = Σ_k (F_ik − O_ik)² / (C − 1) con F y O acumuladas. Se promedia sobre
     los equipos de ambos Mundiales.
  3. Regla: f* = argmin del TRPS medio. Queda activado por defecto solo si el IC 95% bootstrap
     pareado por equipo (2000 remuestreos, semilla 2026) de ΔTRPS(f* − 0) está entero por debajo
     de 0. Si no, K_sim = 0 por defecto y se documenta.
  4. Simulación: 10,000 torneos por (torneo, f), semilla 2026, misma configuración S × M que la
     producción.
  5. UCL 2024-25 y 2025-26: el TRPS para cada f se calcula y se **informa** recién después de fijar
     f; no participa en la elección (aceptación, como el holdout de cada fase). El Mundial 2026
     real se informa igual (fuera de muestra para selecciones).
- **Por qué:** respeta la regla 2 sin dejar K_sim sin calibrar; fijar el protocolo antes de mirar
  números evita elegir a posteriori el conjunto que más favorezca a la racha.
- **Descartado:** (a) usar UCL 2024-25/2025-26 para elegir (viola la regla 2); (b) simular el
  formato UCL clásico 2016-17 → 2020-21 (tuning) para calibrar con clubes: exige un tercer
  formato de torneo (grupos ida y vuelta con desempate por enfrentamiento directo, sorteo de
  octavos con restricciones de país, gol de visitante, final a 8 de Lisboa 2020) y queda como
  trabajo futuro.
## 2026-12-17 — Dixon-Coles: detalles de implementación no fijados en MODELO §3
- **Decisión**: (1) θ = (c, h, γ, ρ, a, d, δ); cada componente apagado queda fijo en 0 y fuera del
  optimizador, así que con todo apagado el objetivo es el de Maher (mismo ε = 1e-6, misma ventana de
  1825 días y mínimo de 5 partidos) y lo reproduce (test). (2) Cotas de ρ: se recalculan con las λ de
  todos los partidos de entrenamiento para que τ > 0 en las 4 celdas (intervalo × 0.99), y en la
  predicción ρ̂ se recorta por partido a ese intervalo (solo importa con λ ≈ 1/|ρ̂| ≈ 10). (3) Equipo sin
  Elo al origen (debutante de una liga sin datos domésticos): 1400, el rating de recién llegado de liga
  chica de MODELO §2. (4) δ de liga solo se identifica junto con la media de a y d de la liga
  ((a_i + k, d_i − k, δ_L − k) da la misma verosimilitud): el reparto lo decide el ridge, por eso δ va
  después del ridge en la ablación. (5) Covarianza: Hessiano por diferencias centrales del gradiente
  analítico; los bloques sin ridge se identifican con Σ = 0 (Σ̂ = Z (ZᵀHZ)⁻¹ Zᵀ).
- **Por qué**: son las elecciones mínimas que dejan el modelo bien definido sin agregar supuestos.
- **Alternativa descartada**: cotas fijas para ρ (p. ej. ±0.3): no garantizan τ > 0 con λ grandes.

## 2026-12-17 — Tolerancia de la paridad con penaltyblog
- **Decisión**: el test compara (1) la función objetivo: la pérdida de `DixonColesGoalModel` y nuestra
  −ℓ difieren en una constante (Σ φ log x!y!) a 1e-8 en varios θ; y (2) el óptimo: nuestro θ̂ tiene una
  pérdida de penaltyblog ≤ la de su propio óptimo, parámetros a 0.02 y 1X2 a 0.005.
- **Por qué**: penaltyblog usa SLSQP con la restricción Σ attack = n; con ftol = 1e-8 se detiene a
  ~0.03 de log-verosimilitud del óptimo (medido) y con ftol ≤ 1e-10 agota las iteraciones. Una
  tolerancia más estricta en los parámetros mediría su optimizador, no el modelo.
- **Alternativa descartada**: exigir parámetros a 1e-4 (falla por el criterio de parada de SLSQP).

## 2026-12-17 — Ablación de δ de liga: rejilla conjunta con el ridge de a y d

**Decisión**: el paso "+δ liga" de MODELO §3.4 se evalúa con una rejilla conjunta
κ = κ_a = κ_d × κ_δ, no con κ_δ solo sobre el modelo sin ridge.

**Por qué**: sin ridge en a y d, el modelo es invariante a (a_i + k, d_i − k, δ_L − k) para todos
los equipos de la liga L: δ no se identifica y cualquier κ_δ > 0 lo lleva a 0 sin cambiar una
sola predicción. δ solo tiene efecto cuando el ridge encoge a los equipos hacia la media de su
liga (encogimiento jerárquico). Por eso el componente "δ" es en la práctica el par (ridge, δ);
el ridge solo ya se probó en el paso 3 y no entró.

**Alternativa descartada**: fijar κ_a = κ_d = 0 y buscar solo κ_δ (no cambia nada), o fijar κ
en el óptimo del paso 3 (κ = 0.1), donde el encogimiento es tan débil que δ casi no se mueve.
## 2026-12-17 — xG sintético: GLM de Poisson con enlace identidad, reajustado con los 4 torneos
- **Decisión**: xG = b_minutos·minutos + b_puerta·tiros_puerta + b_area·tiros_area + b_penal·penales
  (b ≥ 0), por equipo y tramo de 15' del tiempo regular. Se valida entrenando con Mundial 2018 +
  Euro 2020 y probando en Mundial 2022 + Euro 2024; los coeficientes publicados se reajustan con
  los 4 torneos y los de entrenamiento quedan en `validacion` del mismo JSON.
- **Por qué**: el enlace identidad es aditivo (el xG hasta t sale de los conteos ACUMULADOS, que
  es lo que da la API en cada consulta) y en la prueba ajusta mucho mejor que el log (devianza
  0.410 vs 0.543; nulo 0.691). Reajustar con todo duplica los datos de cada coeficiente sin
  cambiar el procedimiento validado. Las repeticiones en vivo usan SOLO el ajuste de
  entrenamiento (sin fuga).
- **Alternativa descartada**: enlace log con offset de minutos (explota con muchos tiros y obliga a
  guardar la historia por tramo); quitar tiros_area (pesa ≈ 0, pero MODELO §6.6 lo pide y no
  estorba).

## 2026-12-17 — Modo en vivo: réplica Python exacta de `motor/enVivo.js` para calibrar
- **Decisión**: `pipeline/simchamp/modelos/en_vivo.py` replica la DP de `motor/enVivo.js` con los
  mismos bucles y las mismas claves de parámetros, más una versión vectorizada por lotes. La
  paridad se comprueba con un fixture compartido (`motor/tests/fixtures/envivo_paridad.json`): la
  diferencia máxima es 4e-16. La calibración y las repeticiones corren en Python; la web y el juego
  usan el JS.
- **Por qué**: regla 8 (Python ajusta, JS simula). La rejilla son 72 configuraciones × 690 estados,
  y en Python vectorizado tarda minutos. La paridad garantiza que lo calibrado es exactamente lo
  que corre en el navegador.
- **Alternativa descartada**: llamar a Node desde Python en cada configuración (lento, y deja dos
  lenguajes dentro del bucle de calibración).

## 2026-12-17 — Modo en vivo: calibración por rejilla de RPS (β0 = 2.5, sin tabla de marcador) con prior constante
- **Decisión**: β0, la escala s de la tabla de marcador (m(Δg)^s: s = 1 es MODELO §6.4, s = 0
  la apaga) y la fórmula de â2 se eligen en una rejilla por el RPS medio de t = 15…90 en
  entrenamiento (Mundial 2018 + Euro 2020, 115 partidos). Elegido: β0 = 2.5 (borde inferior de
  MODELO §6.1), s = 0, â2 de MODELO. Rojas fijas en ×0.68 / ×1.30 (MODELO §6.4: solo 9 rojas en
  entrenamiento). t = 90 es el reloj en 90:00 (falta el descuento). Lo calibrado se publica en
  `public/data/envivo.json`; `PARAMS_DEFECTO` de `motor/enVivo.js` conserva los valores de MODELO.
- **Por qué**: la rejilla optimiza directamente la métrica del proyecto sin supuestos extra. Con
  un prior constante (sin fuerza de equipos), ir ganando es evidencia de ser más fuerte y la
  tabla de marcador (que frena al que gana) empuja en contra: de ahí s = 0 y β0 mínimo. Es un
  efecto del prior, no un hallazgo sobre el fútbol: se recalibra con el prior de Dixon-Coles
  internacional (`docs/PENDIENTES.md`).
- **Resultado en prueba** (Mundial 2022 + Euro 2024, 115 partidos, una sola corrida): el RPS baja
  de 0.228 (t = 0) a 0.050 (t = 90). Ninguna ablación (sin xG, con tabla de marcador, sin rojas,
  Poisson puro, MODELO sin calibrar) tiene un IC95 pareado que excluya 0, así que por la regla 1
  NO se declara que el xG, el marcador o las rojas mejoren. Se mantienen porque son la
  especificación de MODELO §6 y en promedio no empeoran (sin xG: +0.0012 de RPS; Poisson puro:
  +0.0018). Se reevalúan con más partidos.
- **Alternativa descartada**: estimar los multiplicadores con un GLM de goles minuto a minuto con
  efectos fijos por equipo-partido. Δg contiene los goles propios pasados y el efecto fijo
  condiciona en el total del equipo: dio m(+1) = 0.28 y m(−1) = 4.1 (un artefacto). Sin efectos
  fijos, el efecto queda confundido con la fuerza.

## 2026-12-17 — Proxy en vivo: `GET /partido?id=` con resumen propio, caché compartida y key solo en el Worker
- **Decisión**: la web consulta `${PROXY_URL}/partido?id=<fixtureId>`; `/envivo/<fixtureId>` (el
  nombre del PLAN) queda como alias con la misma caché. El Worker arma un JSON propio con lo que
  usa `estadoDesdeProxy` (contrato en `docs/esquemas.md` §8): marcador a 90', rojas y penales
  hasta el 90', tiros y xG, y eventos sin jugadores ni logos. Antes de responder, un filtro
  reemplaza cualquier key en el cuerpo y en los encabezados. La caché tiene 3 capas: memoria del
  isolate, Cache API y `s-maxage=30`. Las peticiones simultáneas comparten una sola consulta al
  upstream, y el id se normaliza ("007" = "7"). CORS solo para `https://hideki-ft.github.io`.
- **Por qué**: el plan gratis de API-Football da 100 consultas por día, así que cada consulta
  ahorrada cuenta. Armar la respuesta (en vez de reenviarla) garantiza que no salen la key,
  mensajes del upstream ni imágenes (reglas 4 y 6).
- **Alternativa descartada**: reenviar la respuesta cruda de API-Football (expone logos, jugadores
  y textos de error del proveedor, y deja la web atada a su formato).

## 2026-12-17 — Fuentes de partidos internacionales (Fase 3b) y marcador a 90'

**Decisión**: los partidos de selecciones salen de dos repositorios públicos con licencia CC0,
bajados por raw.githubusercontent.com (sin API ni scraping):
- `martj42/international_results` — LICENSE: "CC0 1.0 Universal" (verificado el 2026-12-17).
  results.csv (1872 → 2026-11-17, marcador final con prórroga y sin penales), shootouts.csv y
  goalscorers.csv (minuto de cada gol; el descuento del 90 figura como 90).
- `openfootball/worldcup` — LICENSE.md: CC0 1.0 (verificado el 2026-12-17). Mundiales 2018,
  2022 y 2026 con grupos, fases y el marcador a 90' explícito cuando hubo prórroga.
El marcador a 90' de martj42 se reconstruye restando los goles con minuto > 90. En los 232
partidos de los tres Mundiales coincide con openfootball (test). Los partidos con penales sin
goleadores registrados quedan con `fiable_90 = False` (328 de 50 093) y no se usan para ajustar.
Las selecciones que no son miembros FIFA quedan como `x-<nombre>` y entran al Elo (como en
eloratings.net); los estados disueltos (Yugoslavia, Checoslovaquia) no se fusionan con sus
sucesores: Serbia y Chequia arrancan en 1500 en 1994, con más de 20 años de margen antes de 2018.

**Por qué**: la regla 3 de CLAUDE.md prohíbe scraping; ambas fuentes son de dominio público y
el PLAN (Fase 3b) nombra openfootball/worldcup "y, si hace falta, otra fuente CC0": hace falta,
porque el Elo y el Dixon-Coles necesitan todos los partidos internacionales, no solo los
Mundiales.

**Alternativa descartada**: solo openfootball (no tiene eliminatorias ni amistosos, imposible
estimar fuerzas); eloratings.net como fuente de partidos (no tiene licencia de reutilización:
solo se cita para validar, MODELO §9).

## 2026-12-17 — Elo de selecciones: historia completa, 1500 inicial y marcador a 90'

**Decisión**: el Elo de selecciones (`ratings/elo_selecciones.py`) recorre los 50 093 partidos de
martj42 desde 1872, con todas las selecciones en 1500 en su primer partido, y usa el marcador a
90' para S y para G, como dice MODELO §2 (una serie a penales o ganada en la prórroga es empate).
Los partidos con 90' no fiable (penales sin goleadores) entran igual: terminaron empatados a los
90', así que S = ½ y G = 1 son exactos salvo en una vuelta de eliminatoria a doble partido.

**Por qué**: con K de 20 a 60, una selección necesita decenas de partidos para separarse de 1500;
arrancar en 1872 deja un siglo de margen antes de cualquier torneo que evaluamos. El marcador a
90' es una regla explícita de MODELO §2 y es la misma convención del modelo de goles (regla 9).

**Alternativa descartada**: replicar exactamente eloratings.net contando la prórroga (contradice
MODELO §2) o arrancar en 1990 (los grandes llegarían subvaluados a 2018).
## 2026-12-17 — Cuadro de eliminación directa UCL (formato suizo)
- **Decisión**: el cuadro se programa con lo deducido de los cuadros reales 2024-25 y 2025-26
  (test `motor/tests/cuadroReal.test.mjs`): playoff {9,10} v {23,24}, {11,12} v {21,22},
  {13,14} v {19,20}, {15,16} v {17,18} con rival sorteado dentro del par; octavos por pares de
  posiciones; mitades sorteadas (8 configuraciones); vuelta en casa del mejor clasificado con
  herencia de posición. En cuartos y semis el orden de la vuelta es por clasificación (2025-26,
  por defecto) u `ordenVuelta: 'sorteo'` (2024-25 se sorteó). TODO(verificar) Art. 19 2026/27.
- **Por qué**: las dos temporadas reales caben en exactamente una configuración del cuadro y la
  regla de vuelta de 2025-26 no tiene ninguna excepción; la de 2024-25 sí, por eso queda la opción.
- **Alternativa descartada**: sortear todo cruce de cero en cada ronda (no reproduce los cuadros reales).

## 2026-12-17 — Lo conocido del calendario manda sobre lo sorteado (sin fuga)
- **Decisión**: con `desde = 'hoy'` los resultados, los cruces y `calendario.cuadro` del calendario
  se respetan: cada sorteo elige uniforme entre las opciones compatibles con lo conocido y, si nada es
  compatible, sigue y deja un `aviso`. Con `desde = 'AAAA-MM-DD'` solo cuenta lo de fecha anterior;
  con `'cero'`, nada. `simular()` arranca cada torneo del estado inicial (lo jugado se repite sin
  azar) para que los sorteos aún desconocidos cambien entre simulaciones.
- **Por qué**: regla 2 de CLAUDE.md (un cruce posterior al corte es información del futuro) y P(campeón)
  "desde hoy" debe reproducir exactamente lo ya jugado (P = 1 para el campeón real de 2024-25 y 2025-26).
- **Alternativa descartada**: avanzar una vez lo fijo y clonar ese estado (congelaba los sorteos
  futuros en una sola realización para todos los torneos).

## 2026-12-17 — Tabla intermedia de la liga UCL (jornadas 1–7)
- **Decisión**: con la fase de liga incompleta solo se aplican los criterios 1–5 del Art. 18.01,
  luego el coeficiente (si todos lo tienen) y luego el nombre, sin sorteo. TODO(verificar) Art. 18.02.
- **Por qué**: es la tabla que se muestra en la web y en Mundial Fighter durante la fase de liga; no
  decide clasificación, así que no debe cambiar al recargar la página.
- **Alternativa descartada**: aplicar los criterios 6–8 de rivales con jornadas a medias (dependen de
  partidos que faltan jugar).

## 2026-12-17 — Partido simulado: minutos, tanda cosmética y cuotas exactas
- **Decisión**: (1) minuto de cada gol t = 90·U^(1/1.13) (H(t) = (t/90)^1.13, MODELO §6) y en la
  prórroga el mismo perfil continuado en 91–120; (2) la tanda de penales se dibuja con 5 tiros
  (p = 0,75 cada uno) y muerte súbita, condicionada al ganador que ya decidió el modelo (50/50 o Elo);
  (3) `calcularCuotas` usa la probabilidad exacta p_A + p_E·[P_ET(A) + P_ET(E)·p_pen] y devuelve
  `nSims` tal cual, con el mismo margen, recorte y piso que v1; un empate numérico (|Δ| < 1e-12) da
  favorito 'A'.
- **Por qué**: los minutos y la tanda son para animar (no cambian ninguna probabilidad); la cuota
  exacta no tiene ruido Montecarlo y cuesta menos que 2000 duelos.
- **Alternativa descartada**: minutos uniformes por bloques de 15' como v1 (no siguen MODELO §6).

## 2026-12-17 — Incertidumbre S × M y racha en el motor
- **Decisión**: n torneos = S sorteos θ^(s) = θ̂ + L·z × M torneos (S = min(200, n), M = ⌈n/S⌉;
  sin `cov`, S = 1). La instancia paso a paso usa un solo sorteo θ. Si a un equipo le falta el Elo y
  γ = 0, se usa 1500 (solo para mostrar y para la racha); con γ ≠ 0 es un error. La forma EWMA
  (α = 0,3) del panel de equipo es solo para mostrar (MODELO §7.6).
- **Por qué**: MODELO §7.5 (S = 200, M = 50 para 10 000); un θ por instancia es lo que corresponde
  a "una" realización del torneo.
- **Alternativa descartada**: un θ nuevo por partido (no es incertidumbre de parámetros, es ruido).

## 2026-12-17 — Mundial: cuadros, terceros, desempates y localía
- **Decisión**: formato 32 con octavos 1A-2B, 1C-2D, 1E-2F, 1G-2H, 1B-2A, 1D-2C, 1F-2E, 1H-2G
  (reproduce 2018 y 2022 en los tests). Formato 48 con los partidos 73–104 del calendario FIFA 2026
  (plazas y sedes) y, para los terceros, el primer emparejamiento válido en orden fijo (si el
  calendario ya trae los dieciseisavos, se toman de ahí). Desempates 'fifa2018' (puntos, DG, GF y
  luego directos) y 'fifa2026' (puntos y luego directos reaplicados, DG, GF). Fair play y ranking
  FIFA sin datos → sorteo, que prefiere a quien ya figura en la primera ronda eliminatoria del
  calendario. Localía solo para el anfitrión en su país; con un anfitrión, todo el torneo es en su
  país. El tercer puesto no se simula. TODO(verificar): cuadro, sedes, anexo de terceros y
  desempates contra los reglamentos FIFA.
- **Por qué**: MODELO §7.2 y esquemas §2; la asignación aproximada de terceros es válida en las 495
  combinaciones y solo mueve a qué 1.º enfrenta cada tercero.
- **Alternativa descartada**: sortear la plaza de cada tercero (el anexo FIFA es determinista).

## 2026-12-17 — Dixon-Coles de selecciones: tuning en finales continentales, validación en Mundiales

**Decisión**: los hiperparámetros del Dixon-Coles internacional se eligen con las fases finales
continentales 2014 → 2025 (883 partidos, un origen por día) y los Mundiales 2018, 2022 y 2026 solo
se miran al final, para validar. Componentes probados en el orden de MODELO §3.4 con la misma regla
que en clubes (IC95 pareado de ΔRPS entero < 0). La sede neutral se trata como parte de la base:
el PLAN exige "localía solo para el anfitrión" (igual pasa la regla: −0.0055 [−0.0088, −0.0024]).
Los params de backtest de cada Mundial se congelan al kickoff (fecha_corte = primer partido) y
llevan solo los partidos de grupos como pendientes; los resultados reales a 90' van aparte en
`calendario_mundial_<año>.json`, para que el backtest de torneo no los lea por error.

**Por qué**: con solo 64 partidos por Mundial, elegir hiperparámetros con ellos sería ruido puro y
dejaría sin validación limpia. Las finales continentales son el torneo más parecido que hay en
cantidad suficiente.

**Alternativa descartada**: elegir con 2018 + 2022 y validar solo en 2026 (128 partidos para elegir,
IC de ±0.03 en RPS); incluir los resultados reales dentro de params_mundial_<año>.json.

## 2026-12-17 — Modo en vivo: prior de Dixon-Coles y regla de activación (se publica Poisson puro)

**Decisión**: el modo en vivo se recalibra con λ0 del Dixon-Coles internacional final
(`data/interim/prior_envivo.parquet`, ajustado con partidos de fecha < cada partido). Después de la
rejilla β0 × s × â2 (entrenamiento: Mundial 2018 + Euro 2020) se aplica la regla de activación que
Hideki fijó para todo el proyecto: cada componente (corrección con xG, tabla de marcador, rojas) se
agrega SOLO a la base "Poisson puro" y queda activo si el Δ pareado de RPS en entrenamiento tiene el
IC95 entero < 0. Ninguno pasa (xG +0.00023 [−0.00129, +0.00172]; marcador −0.00013 [−0.00208,
+0.00174]; rojas −0.00092 [−0.00276, +0.00004]), así que `public/data/envivo.json` publica Poisson
puro: `usarXg: false` (nuevo parámetro de `motor/enVivo.js` y de la réplica Python, con paridad) y
multiplicadores en 1. `PARAMS_DEFECTO` sigue siendo MODELO §6 (todo activado).

**Por qué**: (1) en producción λ0 siempre sale del modelo pre-partido; calibrar con el prior
constante no correspondía a su uso. (2) "Si un componente no mejora con IC que no se solape, no
queda activado por defecto". La regla de C (mantenerlos por ser la especificación de MODELO) la
contradecía. La regla se calcula solo con entrenamiento; la prueba (Mundial 2022 + Euro 2024) ya se
había corrido una vez con todo activado (fila "todo activado" en `docs/experimentos.md`) y se volvió
a correr con lo publicado: no se usó para elegir.

**Resultado en prueba**: RPS 0.2099 (t = 0) → 0.0516 (t = 90), sin subir en ningún tramo. Frente a
lo publicado antes (prior constante): Δ medio t = 15…90 −0.0031 [−0.0146, +0.0089] → no se declara
mejora. Todo activado frente a lo publicado: −0.0016 [−0.0037, +0.0003] → tampoco.

**Alternativa descartada**: mantener activados xG, marcador y rojas porque son la especificación de
MODELO §6 (contradice la regla de honestidad); elegir qué activar mirando la prueba (fuga).

## 2026-12-17 — Fase 8: Mundial Fighter en una rama propia, sin fusionar a `main`
- **Decisión**: todo el trabajo de la Fase 8 queda en la rama `claude/jolly-lamport-oy9xt3` de
  `hideki-ft/mundial-fighter` (en origin, commit `3ab4589`), sin PR y sin tocar `main`. El juego usa
  la copia fijada `motor2/` (sincronizada con `scripts/sincronizar_motor.sh`, verificable con
  `--verificar`). Las decisiones de diseño del juego (sede neutral en la Apuesta, cuotas solo después
  de jugar, "MUNDIAL REAL", minutos ilustrativos en partidos reales, sin interruptor de racha,
  orden provisional del cuadro de octavos, exhibición en "ver en pelea", precalentamiento del
  Worker) están en la sección "Decisiones (Fase 8 …)" del `CLAUDE.md` de mundial-fighter.
- **Por qué**: `docs/MUNDIAL_FIGHTER.md` pide una rama propia y no romper lo que ya existe; fusionar
  a `main` publica en GitHub Pages, y eso lo decide el equipo.
- **Alternativa descartada**: fusionar o abrir el PR desde la sesión (no autorizado; el paso queda
  en `docs/PENDIENTES.md`).

## 2026-12-17 — Auditoría: plantillas del Elo sin equipos de playoff y BLAS con 2 hilos fijos
- **Decisión 1**: la "plantilla" de cada (liga, temporada), que el Elo usa para dar a un ascendido
  la media de los descendidos (MODELO §2), se arma solo con los equipos que juegan al menos el 25 %
  de los partidos del que más juega (`FRACCION_PLANTILLA` en `ratings/elo.py`). Antes entraba todo
  equipo que apareciera en la competición, incluidos los que solo juegan el playoff de promoción al
  final de la temporada: al arrancar la temporada se usaba un dato del futuro (fuga leve, hallazgo
  (a)1 del verificador). Test: `test_plantilla_sin_equipos_de_playoff_no_mira_hacia_adelante`.
- **Por qué el 25 %**: en las 15 ligas los equipos de la liga regular juegan ≥ 84 % de los partidos
  del máximo y los de playoff ≤ 21 % (2 a 4 partidos). Un umbral relativo funciona también con la
  temporada en curso (RUS 2026-27 lleva 2 partidos por equipo y entran todos).
- **Efecto**: 222 de 385 equipos cambian su Elo al corte; casi todo ±0.1–0.2, los rusos −8 (venían
  de un ascendido mal anclado), LASK +3.3. Chequeo de truncamiento sobre datos reales en 8 fechas:
  el Elo calculado con la historia completa y con la historia cortada en la fecha coinciden en todos
  los equipos, salvo 2 en GRE el 2021-09-13 (Ionikos y AEK), porque el fixture completo de la
  temporada se conoce al inicio: no es fuga. Con γ = 0, K_sim = 0 y penales 50/50 el Elo no entra en
  la simulación: `probabilidades_ucl.json` re-simulado con el Elo nuevo sale idéntico (solo cambia
  la marca de tiempo, por eso no se reescribe).
- **Decisión 2**: `simchamp/__init__.py` fija `OPENBLAS_NUM_THREADS = OMP_NUM_THREADS = 2` (con
  `setdefault`, se puede sobreescribir). OpenBLAS reparte las sumas entre hilos y el orden cambia el
  redondeo; L-BFGS-B (gtol 1e-7) se detiene en puntos que difieren hasta 2.8e-5 en a, d entre 2 y 4
  hilos (medido: con 1, 2, 3 y 4 hilos salen cuatro ajustes distintos, y cada uno es idéntico bit a
  bit al repetirlo). Los params publicados se generaron con 2 hilos: con el valor fijo se reproducen
  bit a bit (c, h, a, d y cov.L idénticos; solo cambia el campo `elo`). Hallazgo (c)1 del verificador.
- **Alternativa descartada**: 1 hilo (también determinista, pero no reproduce lo ya publicado) y
  `threadpoolctl` (dependencia nueva para lo mismo).

## 2026-12-17 — Auditoría: κ de la prórroga queda en 0.90 y la fragilidad gamma sigue apagada
- **Decisión**: `prorroga_kappa` = 0.90 en `params_ucl.json` y `params_mundial.json`, como el valor
  inicial de MODELO §7.4. La fragilidad gamma de MODELO §7.5 no se activa.
- **Por qué**: el estimador de máxima verosimilitud con las 16 prórrogas de clubes anteriores al
  holdout da κ̂ = 1.42 [0.86, 2.22] (IC que incluye 0.90), y con κ = 1.42 el TRPS de UCL 2024-25 y
  2025-26 no mejora (0.1050 y 0.1028 contra 0.1043 y 0.1026). La varianza de puntos observada en la
  liga UCL queda dentro del IC 95 % de la simulada en las dos temporadas (percentiles 93 y 62): no hay
  subdispersión demostrada. Detalle en `docs/experimentos.md`, auditoría, ítems 5 y 6.
- **Alternativa descartada**: publicar κ̂ = 1.42 (no mejora el TRPS y su IC es muy ancho); estimar κ
  con las selecciones (los datos de martj42 omiten las prórrogas sin goles: sesgo por el resultado).

## 2026-12-17 — Auditoría: puntos documentados sin cambiar números
- **(a)2 Mezcla con el mercado**: w = 1.00 se eligió en tuning con cuotas de **cierre**, pero en
  producción el modelo se congela antes (lunes) y las cuotas que llegan son anteriores al cierre, menos
  afinadas. Hoy no cambia nada: sin key de cuotas, `params_ucl.json` lleva 0 λ de mercado. Antes de
  activar las keys hay que recalibrar w con cuotas previas al cierre (columnas B365H/PSH de
  football-data.co.uk en vez de B365CH/PSCH); queda en `docs/PENDIENTES.md`.
- **(b)1 Prueba del modo en vivo**: Mundial 2022 + Euro 2024 se evaluó tres veces (Fase 6 con prior
  constante; recalibración con el prior de Dixon-Coles con todo activado; lo publicado tras aplicar la
  regla de activación). Ninguna elección salió de la prueba (la regla y sus números son de
  entrenamiento), pero cada mirada gasta la prueba: las tres quedan en `docs/holdout_log.md`, y de aquí
  en adelante cada evaluación en la prueba se registra ahí antes de correrla.
- **(b)2 Euro 2024**: está en el tuning del Dixon-Coles de selecciones (continentales 2014 → 2025) y en
  la prueba del modo en vivo. Las decisiones del tuning no cambian sin ella (sede neutral −0.0052
  [−0.0085, −0.0018]; ρ −0.000227 [−0.000411, −0.000039], ambos con IC < 0), así que la prueba no
  quedó contaminada por esa elección; se deja constancia.
- **(b)3 K_sim**: MODELO §7.6 pide calibrarlo con TRPS en UCL 2024-25 y 2025-26 (holdout) y en los
  Mundiales 2018 y 2022; el protocolo pre-registrado eligió solo con los Mundiales 2018 y 2022, que en
  `evaluacion/mundial.py` figuran como validación. Es la única excepción y no cambió nada: con γ = 0 el
  TRPS es idéntico con 0, K/2 y K, así que K_sim = 0. Se corrigió el docstring de `mundial.py` y se
  agregó una nota en MODELO §7.6.
- **(e)5 Parámetros "[calibrar]" del Elo** (K UEFA, HFA, regresión entre temporadas): se probaron tres
  pares de K en la ablación de ΔElo; como ΔElo no entró (γ = 0), el Elo no cambia ningún pronóstico y
  HFA y la regresión quedaron en los valores iniciales de MODELO §2. Solo se usa para mostrar.
- **(e)6 β0 del modo en vivo**: `envivo.json` publica β0 = 4.0, pero con `usarXg: false` la
  actualización Gamma-Poisson no corre y β0 no tiene efecto. Se recalibra si el xG se activa.

## 2026-12-18 — Rediseño de Mundial Fighter: juego arcade, rejilla, Modo Admin y ACTUALIZAR DATOS
Pedido de Hideki: volver al juego arcade original y cambiar solo cinco cosas (MUNDIAL_FIGHTER §1 y
§4, que reemplazan al antiguo Modo Torneo). Diseño de Claude Design en `mundial-fighter/docs/diseno/`.
- **Qué se conservó de la primera Fase 8**: la integración de Motor2 (`motor2/`, `dueloMotor2`), los
  params y el calendario, y la idea de elegir competición. Se retiró la interfaz tipo panel
  (`torneo.js`), el selector de modo y la carpeta de música externa.
- **Sprites**: la carpeta `C:\Users\hidef\Downloads\mundial-fighter-sprites` no estaba al alcance de
  esta sesión (no había computadora conectada); se usaron los PNG del diseño (`img/`) y el sprite
  generado del juego. Si esos sprites difieren, falta incorporarlos.
- **Escudos con una sola silueta** (el pedido decía 3 o 4 variantes): las maquetas usan una; la
  variedad va en los 2 colores del club y el código. Todos originales, sin copiar escudos reales.
- **Ficha en vez de los perfiles en la selección**: el pedido limita la ficha a nombre, Elo, ataque,
  defensa y forma. La forma sale de `public/data/forma.json` (nuevo export, últimos 5 a 90' antes
  del corte). La leyenda de Perú sigue en el Mundial (1 %) e irrumpe como rival desde la rejilla.
- **Sorteo del Mundial**: el automático respeta bombos, anfitriones fijos (A1, B1, D1) y
  confederaciones (máx. una por grupo; UEFA entre 1 y 2). **No** se aplica la regla de caminos de
  los cuatro primeros del ranking: no está verificada aquí (TODO(verificar)). El manual no impone
  restricciones: decide el administrador.
- **Sorteo de la Champions**: 2 rivales por bombo, 1 en casa y 1 fuera, sin rivales del propio país
  y máximo 2 del mismo país (regla UEFA de la fase de liga); backtracking con presupuesto y reinicio.
- **Todo sorteo propio se juega `desde: "cero"`** con `incertidumbre: false` (los params publicados
  θ̂): con un sorteo inventado no hay resultados reales que respetar.
- **Zonas de la liga en vivo**: se ilumina o apaga un club solo cuando es seguro (cotas: cuántos
  rivales pueden todavía alcanzarlo o superarlo); al final, la posición manda.
- **Llaves de la Champions**: el diseño empieza en octavos; el playoff se agregó como etapa previa
  en la columna exterior, con VER OCTAVOS. Cada clic juega ida y vuelta juntas.
- **REINICIAR de las llaves**: crea otra instancia con los partidos de grupos/liga como `jugado` y
  `desde: "hoy"` (verificado: misma tabla y empieza en la primera ronda eliminatoria). Un empate
  total se decide por sorteo, así que se exige el mismo orden de la tabla y se reintenta la semilla
  (se encontraron 5 de 20 casos distintos sin esta guarda).
- **Elo del panel**: con K_sim = 0 (validado) y γ = 0 el Elo de Motor2 no se mueve en la simulación;
  el panel muestra un Elo calculado con la K de `elo_params` solo para ver, y lo dice.
- **Estadísticas**: marcador, goles esperados (λ a 90') y probabilidad previa (1X2 a 90') con el Elo
  de antes de la ronda. Sin posesión ni tiros (están en la maqueta): Motor2 no los modela y no se
  inventan. En la Champions cada pierna es una tarjeta y la vuelta muestra el global.
- **ACTUALIZAR DATOS y la regla 4**: excepción pedida por Hideki. La key es del jugador, vive solo
  en el cierre de `datosapi.js` (no storage, no repo, no consola, no mensajes) y el campo se vacía
  al usarla. football-data.org devuelve `Access-Control-Allow-Origin: http://localhost` (verificado),
  así que en GitHub Pages solo sirve API-Football; el formato de API-Football (league.round,
  `score.fulltime` a 90') es TODO(verificar) con una respuesta real. El Elo del navegador se
  actualiza solo con partidos posteriores a `fecha_corte` (los anteriores ya están en el publicado),
  con el marcador a 90' y la K de `elo_params`, igual que `ratings/elo.py`.
- **Audio**: solo procedural (Web Audio); se quitaron la música externa y el crédito a Capcom.

## 2026-12-19 — Mundial Fighter: insignias, camisetas y banderas del kit de Claude Design; sonido arcade

- **Fuente del diseño**: la carpeta `C:\Users\hidef\Downloads\mundial-fighter-insignias` no estaba
  al alcance (sin computadora conectada). Se usó el proyecto de Claude Design del kit (tableros
  `Kit-*`, `Forma-*`, `Patron-*`), copiado a `docs/diseno/sprites/` de mundial-fighter.
- **Al píxel, sin PNG en el juego**: `herramientas/extraer_insignias.py` convierte las hojas del
  diseño en matrices de paleta (`sprites_datos.js`) y `sprites.js` las dibuja en canvas con caché.
  Las hojas rearmadas coinciden con las del diseño con 0 píxeles de diferencia. El generador
  paramétrico (forma, colores, símbolo, patrón, cuello, short, medias) queda de respaldo y para
  equipos nuevos; coincide en promedio un 91 % (mínimo 56 %) porque los dibujos del diseño tienen
  detalles a mano (p. ej. la estrella de Ghana) y su fuente del código se reemplaza por Silkscreen.
- **Datos**: cada equipo lleva el campo `visual` en `datos/*.json`, tomado de las fichas del
  diseño; `generar_datos.mjs` avisa si a alguno le falta un campo (84 + Perú, todos completos).
- **Avatares**: a pedido de Hideki se conservan los peleadores 16×22; solo se les pinta el uniforme
  real (patrón sobre el torso, short y medias) en cada cuadro. Los peleadores 48×66 del diseño no
  se usan.
- **Contraste**: si los kits chocan (distancia RGB < 95 entre los colores principales), el 2P viste
  el suplente (color1 ↔ color2, como en `Kit-Suplente`); si aún chocan, se oscurece 45 %, la regla de
  siempre. Ej.: Bayern–Liverpool → Liverpool de blanco; Argentina–Uruguay → Uruguay oscurecido.
- **Escalas enteras**: escudo 48 en la rejilla y 96 en la ficha, la VS y el campeón (192 = 96×2 en
  la página del campeón de la Champions); el Modo FIFA, que tiene casillas de 24×16, usa la bandera
  a media resolución (1 de cada 2 píxeles) para no reescalar con decimales.
- **Sonido**: todo original y procedural (Web Audio). K.O. arcade con voz sintetizada por formantes
  (al estilo de las recreativas de lucha, sin copiar ninguna voz ni efecto de Street Fighter), tema
  de combate chiptune en re menor a 152 BPM, y para el campeón del Mundial redoble, platillo,
  fanfarria, fuegos artificiales y rayos dorados (Modo Admin y Modo FIFA).

## Expediente para INDECOPI (2026-12-22)

- **Una sola obra**, «Mundial Fighter», con dos componentes: el juego (`mundial-fighter` 5856786) y
  este repositorio. El juego usa el motor de aquí, y así se paga una sola tasa.
- **Sin registro anterior** (confirmado por Hideki): la frase «software registrado ante INDECOPI» se
  refería a otro programa parecido. Se quitó de `README.md`, `CLAUDE.md` y del pie de la web.
- **No se presenta como obra derivada** (decisión de Hideki): el programa registrado aportó la lógica
  inicial de Poisson, pero el motor se rehízo. Por eso el motor v1, que sí es un traslado de ese programa,
  queda fuera del ejemplar y se declara como antecedente. De sus 135 líneas distintas de código, 22 siguen
  iguales en el JavaScript actual: mulberry32, parte del cálculo de cuotas y líneas de uso común.
- **Ejemplar fijado a los commits que indica su portada**: `scripts/expediente_codigo.py` genera el PDF paginado y el ZIP con
  `git archive`, sin historial. Las copias idénticas y los datos generados van solo en el ZIP.
- **Uso de IA declarado** en un anexo aparte, con los aportes de cada persona por completar.
- **Los documentos no se versionan**: el repositorio es público y la declaración llevará datos personales.
- **No derivada (23 dic 2026).** El equipo lo confirma. La «Línea de tiempo» del juego decía «Cuatro generaciones de un
  mismo motor estadístico»; ahora dice que Motor2 es otro motor, escrito de nuevo (`mundial-fighter` 5856786). La memoria
  mantiene la declaración de los antecedentes y la comparación con el motor v1.
