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
