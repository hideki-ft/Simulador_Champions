# MUNDIAL_FIGHTER.md — Fase 8: Mundial Fighter con 2 competiciones × 2 modos

Esta especificación **reemplaza la regla 7 de CLAUDE.md** para la Fase 8: sí se modifica el
repo `hideki-ft/mundial-fighter`, en una rama propia y sin romper lo que ya existe.

## 1. Qué cambia

> **Rediseño (diciembre de 2026, pedido de Hideki).** La primera versión de la Fase 8 se veía como
> un panel de estadísticas y no como el juego. Se volvió al **juego arcade original** (mismas
> animaciones, peleadores, HUD, K.O., caramelos y extras) y se cambiaron solo cinco cosas:
> (1) el motor de resultados es Motor2; (2) los equipos salen de dos competiciones, Mundial 2026
> (48) y Champions 2026-27 (36); (3) la SELECCIÓN es una rejilla arcade; (4) el Modo Admin del
> torneo, pantalla por pantalla; (5) ACTUALIZAR DATOS con la API key de cada jugador. El diseño
> está en `mundial-fighter/docs/diseno/` (maquetas y guía de estilo) y se sigue al pie de la letra.

Flujo: INICIO → [MUNDIAL] o [CHAMPIONS] → SELECCIÓN (rejilla) → PLAY → VS → COMBATE (el de
siempre) → resultado y caramelos (el de siempre). En la SELECCIÓN, la esquina superior tiene
MODO ADMIN. El Modo Apuesta original (escalera de caramelos, riesgo, retirada) sigue: la rejilla
reemplaza a las ruletas cuando el jugador elige; las ruletas quedan para el modo demo.

Insignias en pixel art, como datos (matrices de paleta en JS) dibujados en canvas con
`image-rendering: pixelated`: 48 banderas de 24×16 fieles y simplificadas, y 36 escudos de club
**originales** de 24×24 (silueta genérica, los 2 colores del club y su código de 3 letras).
Prohibido copiar escudos reales o logos de UEFA/FIFA. Los peleadores siguen con el palette swap
de los colores de cada equipo. Hojas de verificación: `docs/figuras/mf_banderas.png` y
`docs/figuras/mf_escudos.png` (en mundial-fighter).

## 2. Motor y datos

- Ambos modos usan **Motor2** (`motor/` de simulador_champions), copiado en
  `mundial-fighter/motor2/` mediante `scripts/sincronizar_motor.sh` (versión fijada en
  `motor2/VERSION`). Sin CDNs, todo local, igual que hoy.
- Clubes: `params_ucl.json` y `calendario_ucl.json`. Selecciones: `params_mundial.json`.
  Para esto hay que extender el pipeline a selecciones (Elo de selecciones de MODELO §2 +
  Dixon-Coles con partidos internacionales, usando una fuente con licencia verificada, por
  ejemplo openfootball/worldcup, que es CC0). Se valida con el Mundial 2018 y 2022 y se
  compara con el Mundial 2026 real.
- `motor.js` (v1) se queda en el repo como pieza histórica de la pantalla "Línea de tiempo"; el
  juego ya no lo usa para decidir resultados.
- Colores de club: aproximaciones propias de la camiseta y código de 3 letras. **Sin escudos ni
  logos oficiales**: los escudos del juego son originales (§1).
- Hay que actualizar el `CLAUDE.md` de mundial-fighter: las reglas 1–2 cambian (motor y datos
  ahora vienen de Motor2) y se documentan los dos modos.

## 3. Modo Apuesta

Mismo flujo, caramelos, extras y easter eggs de siempre. Cambian la fuente de los equipos (36
clubes o 48 selecciones), la elección (rejilla en vez de ruletas, salvo en el modo demo) y que el
duelo se resuelve con `Motor2.simularDuelo` en sede neutral. El easter egg de Perú existe solo en
el Mundial.

## 4. Modo Admin (reemplaza al Modo Torneo)

Datos por competición: `datos/mundial2026.json` (48) y `datos/ucl2026.json` (36) con nombre,
código, colores, grupo o bombo y, desde los params de Motor2, Elo, λ de ataque y de defensa contra
un rival promedio y forma (últimos 5 a 90'). La ficha al pasar el mouse muestra solo nombre, Elo,
ataque, defensa y forma.

Pantalla por pantalla, con botón SIGUIENTE entre fases:

a) **Sorteo.** Mundial: 12 grupos con [AUTOMÁTICO] (bombos y restricciones de confederación del
   sorteo real) o [MANUAL] (arrastrar banderas). Champions: 4 bombos de 9 con
   [AUTOMÁTICO]/[MANUAL] y luego el calendario de 8 rivales (2 por bombo, 1 en casa y 1 fuera,
   sin rivales del mismo país; backtracking con reinicio si se traba).
b) **Grupos / liga.** [SIMULAR JORNADA] juega los partidos con Motor2; las tablas se actualizan con
   animación y los desempates reales; los clasificados se iluminan y los eliminados se apagan.
c) **Llaves en UNA sola pantalla (canvas)**, con la lógica del Modo FIFA: por cada ronda la línea
   dorada avanza del ganador a la casilla siguiente y el perdedor queda tachado con una X
   pixelada. Champions: playoff → octavos → cuartos → semis → final (ida y vuelta + prórroga +
   penales, final a partido único). Mundial: dieciseisavos → final.
d) **Final y campeón.** La final se juega como combate pixel art y luego viene la celebración
   existente (copa, confeti).
e) **Estadísticas.** Lista de partidos por fase; cada uno con marcador, goles esperados y
   probabilidad previa. Minimalista.

La racha dentro del torneo (§5, MODELO §7.6) se aplica con el valor validado de K_sim (= 0). El
panel del equipo muestra cómo cambió su Elo ronda a ronda (con K_sim = 0 ese Elo se calcula con
la K de `elo_params` solo para mostrar, y el panel lo avisa).

### Botón "ACTUALIZAR DATOS"
- Modal donde el jugador pega **su** API key (API-Football: permite CORS desde el navegador;
  football-data.org solo responde CORS a `http://localhost`, verificado).
- Con esa key se descargan resultados y calendarios nuevos, se actualizan en el navegador el Elo
  y los resultados ya jugados ("desde hoy") y se recargan los params publicados más recientes. El
  ajuste completo del modelo sigue en GitHub Actions.
- La key vive solo en memoria de la sesión: nunca en localStorage, ni en el repo, ni en logs. El
  aviso es visible en el modal. Sin key, el juego funciona con los últimos datos publicados.
  Es la única excepción a la regla 4 de CLAUDE.md.

## 5. Matemática del "factor racha" dentro del torneo (MODELO §7.6, nuevo)

Idea simple: si un equipo gana partidos en la simulación, eso es evidencia de que podría ser más
fuerte de lo que creíamos. Su Elo **dentro de esa simulación** sube y su λ en los partidos
siguientes también. No es "momentum psicológico" (la evidencia contra eso es fuerte); es
**aprendizaje sobre la fuerza real**, al estilo de las simulaciones "hot" de FiveThirtyEight.

    Después de cada partido simulado:
      Elo_i ← Elo_i + K_sim · G · (S_i − E_i)        (MODELO §2, con el resultado simulado)
      ΔE se recalcula → entra en log λ con el mismo γ de MODELO §3.1
      Forma mostrada: EWMA de goles a favor y en contra (solo para mostrar)

- K_sim ∈ {0, K/2, K} **[calibrar]**. Se elige con el backtest de torneo (TRPS en UCL 2024-25 y
  2025-26, y en los Mundiales 2018 y 2022). Si K_sim > 0 empeora el TRPS, queda en 0 por defecto y
  se documenta. El modo visual puede ofrecer un interruptor "racha ON/OFF", indicando cuál es el
  validado.
- Este término **reemplaza** al `racha` manual del motor v1.
- La explicación para Hideki va en `docs/explicaciones/racha.md`, con un ejemplo numérico.

## 6. Criterios de aceptación de la Fase 8 (rediseño)

- Playwright: las dos competiciones × (Apuesta completo + Admin hasta el campeón), sorteo manual y
  automático, sin errores en la consola. Capturas en `docs/figuras/`.
- Siguen vivos los extras originales: modo demo, cromo, TOP DEL DÍA, Konami, sonido.
- El audio es solo procedural (nada de música ni efectos de Street Fighter).
- Sin escudos ni logos oficiales en ningún asset.
- El Modo Admin respeta los desempates y el cuadro de Motor2 (los tests de Motor2 lo cubren).

Estado (2026-12-18): `node pruebas/probar_mf.mjs` en mundial-fighter pasa las 61 comprobaciones sin
errores de consola (Admin Mundial manual y automático, Admin Champions automático y con bombos
manuales, las cuatro hasta el campeón; Apuesta completa en las dos competiciones; extras). Las 43
capturas están en `mundial-fighter/docs/figuras/mf_*.png`.
