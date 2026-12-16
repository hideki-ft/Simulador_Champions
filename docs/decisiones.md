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
