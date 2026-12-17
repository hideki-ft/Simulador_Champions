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
