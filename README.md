# Simulador Champions v2

Probabilidades de la UEFA Champions League 2026-27 (y del Mundial) con un modelo de goles
**estimado con datos y validado fuera de muestra**, simulación Montecarlo del torneo completo y
un modo en vivo. Rediseño del motor del simulador del equipo (Hideki Fukuhara, Angel Vargas,
Leonardo Abanto; software registrado ante INDECOPI).

- Web: `index.html` (GitHub Pages) · Especificación: [`docs/MODELO.md`](docs/MODELO.md) ·
  Plan: [`docs/PLAN.md`](docs/PLAN.md) · Resultados: [`docs/experimentos.md`](docs/experimentos.md)
- Explicaciones paso a paso: [`docs/explicaciones/`](docs/explicaciones/) · Fuentes y licencias:
  [`docs/fuentes.md`](docs/fuentes.md) · Pasos manuales: [`docs/PENDIENTES.md`](docs/PENDIENTES.md)

## Cómo correr todo (3 comandos)

```bash
cd pipeline && python3 -m venv .venv && . .venv/bin/activate && pip install -e ".[dev]"
```

```bash
python -m simchamp.actualizar --n-torneos 10000 --semilla 2026
```

```bash
cd .. && python3 -m http.server 8000
```

1. Instala el pipeline de Python (≥ 3.11). Para la ingesta de la temporada en curso hace falta
   `FOOTBALL_DATA_ORG_KEY` en `.env` (copiar `.env.example`).
2. Ingesta → alias → partidos → Elo → calendario → Dixon-Coles (+ mercado) → simulación JS con
   Node ≥ 22 → `public/data/*.json`. Es lo mismo que corre `.github/workflows/actualizar.yml`
   cada 6 horas.
3. Abre <http://localhost:8000> (la web lee `public/data/` y simula en un Web Worker).

## Pruebas

```bash
cd pipeline && pytest -q
```

```bash
node --test "motor/tests/*.test.mjs"
```

```bash
node scripts/probar_web.mjs
```

El último recorre la web con Playwright y guarda capturas en `docs/figuras/web_*.png`.
`python3 scripts/correr_workflow_local.py .github/workflows/actualizar.yml` corre el workflow de
Actions en local (sin Docker).

## Estructura

| Carpeta | Qué hay |
|---|---|
| `pipeline/` | Python: ingesta, normalización, Elo, modelos, evaluación walk-forward, exportadores |
| `motor/` | JS sin dependencias: matriz Dixon-Coles, partido, torneos UCL y Mundial, en vivo, Worker, CLI |
| `web/`, `index.html` | Front del simulador (vanilla) |
| `proxy/` | Cloudflare Worker para datos en vivo (la key nunca llega al navegador) |
| `public/data/` | Artefactos propios publicados: parámetros, Elo, probabilidades, calendario |
| `data/ref/` | IDs de equipos y alias (versionados); `data/raw` y `data/interim` nunca se publican |

Sin escudos ni logos oficiales: códigos de 3 letras y colores propios. Las probabilidades son
estimaciones de un modelo, no consejos de apuesta.
