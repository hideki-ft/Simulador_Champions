# MUNDIAL_FIGHTER.md — Fase 8: Mundial Fighter con 2 competiciones × 2 modos

Esta especificación **reemplaza la regla 7 de CLAUDE.md** para la Fase 8: sí se modifica el
repo `hideki-ft/mundial-fighter`, en una rama propia y sin romper lo que ya existe.

## 1. Qué cambia

Mundial Fighter deja de ser solo de selecciones. Ahora tiene:

|                  | **Modo Apuesta** (ya existe)                                | **Modo Torneo** (nuevo)                                 |
|------------------|-------------------------------------------------------------|---------------------------------------------------------|
| **Champions**    | Pelea pixel art entre 2 de los 36 clubes UCL 2026-27, caramelos | Simulación completa de la UCL fase por fase en pantalla |
| **Mundial**      | Igual que hoy, con las 48 selecciones                       | Simulación completa del Mundial de 48 fase por fase     |

Flujo de entrada: START → elegir **competición** (Champions / Mundial) → elegir **modo**
(Apuesta / Torneo).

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
  logos**.
- Hay que actualizar el `CLAUDE.md` de mundial-fighter: las reglas 1–2 cambian (motor y datos
  ahora vienen de Motor2) y se documentan los dos modos.

## 3. Modo Apuesta

Mismo flujo, caramelos, extras y easter eggs de hoy. Lo único que cambia es la fuente de los
equipos (36 clubes o 48 selecciones) y que el duelo se resuelve con `Motor2.simularDuelo` en
sede neutral. El easter egg de Perú existe solo en Mundial.

## 4. Modo Torneo

### Champions
1. **Fase de liga, jornada por jornada (8)**: los partidos de la jornada pasan como resúmenes
   animados rápidos. La **tabla de 36** se actualiza con animación de subidas y bajadas y con
   zonas de color (1–8 octavos, 9–24 playoff, 25–36 eliminados). Desempates según el Art. 18.01.
2. **Playoff → octavos → cuartos → semis → final**: en un cuadro (reutilizar la lógica del canvas
   del Modo FIFA existente), ida y vuelta con global, prórroga y penales.
3. Opción de inicio: **"Desde hoy"** (los resultados reales 2026-27 quedan fijos y se simula lo
   pendiente) o **"Desde cero"** (las 8 jornadas simuladas).

### Mundial
12 grupos de 4 → tablas de grupo → ranking de mejores terceros → dieciseisavos → final.

### Común a los dos
- **Panel de equipo** (clic en cualquier equipo). Se actualiza tras cada ronda: Elo, λ de
  ataque/defensa contra un rival promedio, racha (últimos 5 resultados en V/E/D), GF/GC,
  P(campeón) actual y un minigráfico de cómo evolucionó.
- **P(campeón) en vivo**: después de cada ronda, el Worker corre un Montecarlo rápido (2,000
  torneos) desde el estado actual y se actualiza un top 10 lateral.
- Controles: SIGUIENTE (avanza una ronda), AUTO, velocidad, NUEVA SIMULACIÓN y semilla visible.
  Clic en un partido → partido minuto a minuto con `eventos`, prórroga y penales.
- Final: celebración del campeón (reutilizar la copa y el confeti), su recorrido completo y la
  curva de su P(campeón) a lo largo del torneo.
- Botón "ver en pelea": cualquier partido del torneo se puede ver como combate pixel art.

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

## 6. Criterios de aceptación de la Fase 8

- Playwright prueba las 4 combinaciones (2 competiciones × 2 modos) completas hasta el final, sin
  errores en la consola. Se guardan capturas en `docs/figuras/mf_*.png`.
- El Modo Torneo UCL respeta los desempates y el cuadro (los tests de Motor2 ya lo cubren). La
  tabla y el panel cambian tras cada ronda.
- Una ronda de P(campeón) en vivo con 2,000 torneos tarda menos de 300 ms en el Worker.
- El Modo Apuesta conserva caramelos, modo demo, cromo y todos los extras del CLAUDE.md de
  mundial-fighter.
- GitHub Pages de mundial-fighter funcionando con los dos modos.
