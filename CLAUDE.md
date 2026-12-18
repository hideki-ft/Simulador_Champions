# CLAUDE.md — Simulador Champions v2

Memoria de proyecto para Claude Code. Léela completa antes de escribir código.
- Plan por fases con criterios de aceptación: `docs/PLAN.md`
- Especificación matemática y parámetros iniciales: `docs/MODELO.md`
Síguelos. No inventes modelos ni números que no estén ahí.

## Qué es

Rediseño del motor de predicción del simulador de fútbol del equipo (Hideki Fukuhara,
Angel Vargas, Leonardo Abanto; software registrado ante INDECOPI). El motor v1
(`legacy/motor_v1.js`, copia de `mundial-fighter/motor.js`, port de `motor_simulacion.py`)
es un Poisson log-lineal con 5 stats estimadas a mano y coeficientes fijos. El v2 lo
reemplaza por un modelo **estimado con datos y validado con RPS fuera de muestra**,
escalonado en 4 etapas:

| Etapa | Qué hace | Dónde corre |
|---|---|---|
| 0 Datos | Ingesta, IDs de equipos unificados, Elo propio | Python (local y GitHub Actions) |
| 1 Pre-partido | Dixon-Coles + decaimiento + ridge + fuerza de liga + ΔElo, mezcla con mercado | Python ajusta → `public/data/params_*.json` |
| 2 En vivo | Poisson no homogéneo + efecto marcador/rojas + Gamma-Poisson con xG | JS en navegador, datos vía proxy |
| 3 Torneo | Montecarlo UCL formato suizo (36) / Mundial (48) | JS (Web Worker en web, Node en Actions) |

Objetivo #1: probabilidades de la **Champions 2026-27 en curso** y backtest sobre
UCL 2016-17 → 2025-26. El Mundial queda como segundo objetivo.

## Reglas duras

1. **Nada entra sin ganarle a la línea base en RPS fuera de muestra** (walk-forward,
   PLAN Fase 2). Un componente a la vez (ablación). Cada experimento se registra en
   `docs/experimentos.md` con RPS, log-loss, Brier e IC bootstrap 95%. Si los IC se
   solapan, no se declara mejora.
2. **Cero fuga de información.** Para pronosticar un partido solo se usan datos con
   fecha < kickoff. Elo, forma y parámetros se congelan en el origen del pronóstico.
   La temporada de holdout no se usa para elegir hiperparámetros.
3. **Cero scraping.** Prohibido SofaScore, FotMob, Transfermarkt, Understat, WhoScored,
   FBref. Solo las fuentes con licencia o API oficial de `docs/MODELO.md` §9.
4. **API keys nunca en el frontend ni en git.** Solo `.env` local (gitignored),
   GitHub Secrets y Cloudflare Workers Secrets. El navegador nunca llama a una API con key.
   Única excepción: ACTUALIZAR DATOS de mundial-fighter, con la key propia de cada jugador y solo
   en memoria de la sesión (`docs/MUNDIAL_FIGHTER.md` §4).
5. **Datos crudos no se publican.** `data/raw/` y `data/interim/` en `.gitignore`.
   A `public/data/` solo van artefactos propios derivados (parámetros, Elo,
   probabilidades) y el calendario mínimo.
6. **Sin escudos ni logos oficiales** (UEFA, FIFA, clubes). Códigos de 3 letras y
   colores propios. Página "Fuentes y atribuciones" obligatoria.
7. **`mundial-fighter` solo se toca en la Fase 8**, según `docs/MUNDIAL_FIGHTER.md`: en una
   rama propia, sin romper lo que ya existe y conservando todos sus extras. Hasta entonces no
   se toca. El motor JS v2 expone una API compatible con `Motor.simularDuelo` y
   `Motor.calcularCuotas` (mismo formato de retorno, incluido `eventos`); el juego lo usa vía
   una copia fijada en `mundial-fighter/motor2/` (`scripts/sincronizar_motor.sh`).
8. **Python ajusta, JS simula.** Sin Pyodide. La simulación de torneo tiene una sola
   implementación (JS); Actions la corre con Node.
9. **Marcador a 90'.** El modelo de goles se ajusta con el marcador al minuto 90, nunca
   con el de prórroga. La prórroga y los penales se modelan aparte.

## Estructura

```
.
├── CLAUDE.md
├── docs/            PLAN.md · MODELO.md · MUNDIAL_FIGHTER.md · experimentos.md · fuentes.md
│                    decisiones.md · PENDIENTES.md · explicaciones/ · figuras/ · investigacion/
├── legacy/          motor_v1.js (+ motor_simulacion.py si se recupera)
├── pipeline/        Python: pyproject.toml
│   ├── simchamp/
│   │   ├── ingesta/      openfootball.py · football_data_couk.py · football_data_org.py
│   │   │                 oddspapi.py · the_odds_api.py · eloratings.py · statsbomb.py
│   │   ├── normalizar/   equipos.py (IDs canónicos) · partidos.py (esquema unificado)
│   │   ├── ratings/      elo.py
│   │   ├── modelos/      maher.py · motor_v1.py · dixon_coles.py · mercado.py · lgbm_poisson.py
│   │   ├── evaluacion/   metricas.py · walk_forward.py · reporte.py
│   │   └── exportar/     params.py
│   └── tests/
├── data/            raw/ (ignorado) · interim/ (ignorado) · ref/equipos.csv (sí se versiona)
├── motor/           JS sin build, ES modules
│   ├── rng.js · dixonColes.js · partido.js · torneoUCL.js · torneoMundial.js
│   ├── enVivo.js · worker.js · index.js (API pública Motor2)
│   ├── cli/simular.mjs (lo usa Actions)
│   └── tests/*.test.mjs
├── proxy/           Cloudflare Worker (Etapa 2): wrangler.toml · src/index.js
├── public/data/     params_ucl.json · probabilidades_ucl.json · elo.json · calendario_ucl.json
├── index.html       front (Fase 7)
└── .github/workflows/  tests.yml · actualizar.yml
```

## Comandos

- Python: `cd pipeline && python -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]"`
- Tests Python: `pytest -q` · Tests JS: `node --test "motor/tests/*.test.mjs"` (Node ≥ 22 no acepta una carpeta)
- Evaluar: `python -m simchamp.evaluacion.walk_forward --modelo <nombre> --split tuning|holdout`
- Simular: `node motor/cli/simular.mjs --params public/data/params_ucl.json --n 10000 --semilla 2026`
- Web local: `python -m http.server 8000` en la raíz.

## Cómo trabajar con Hideki

- Todo en español, directo y conciso. Ejecuta sin preguntar lo que esté claro en el plan;
  pregunta solo si algo bloquea o si una decisión no se puede deshacer.
- Hideki domina matemáticas y física pero **no sabe ML**: en cualquier parte de ML
  (LightGBM, regresión logística, calibración, stacking), explica desde cero qué hace
  cada paso, cómo funciona y cuál es el siguiente.
- Para la matemática: primero la idea simple, luego de dónde sale la fórmula (qué es
  escalar, qué es vector, qué se estima y qué se fija).
- Cada función de modelo lleva un docstring con su fórmula en texto plano y la sección
  de `docs/MODELO.md` que implementa.
- Ediciones puntuales, no reescrituras completas. Un commit por tarea, mensaje en español.
- Al cerrar cada fase: marca el checklist de `docs/PLAN.md`, actualiza
  `docs/experimentos.md` y resume en 5 líneas qué cambió en las métricas.
- Si un número o una regla no está verificada (reglamento UEFA, límites de API), déjala
  como `TODO(verificar)` y avisa. No la inventes.

## Estilo de código

- Nombres y comentarios en español, consistente con el motor v1.
- Python ≥ 3.11, type hints, pandas/numpy/scipy, funciones puras en `modelos/`,
  semillas fijas en todo lo aleatorio.
- JS moderno sin dependencias ni CDNs; `Float64Array` para matrices; RNG mulberry32
  con semilla (el mismo de v1) para reproducibilidad.
- No sobre-ingenierices: pocos archivos, sin frameworks.
