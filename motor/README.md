# motor/ — Motor JS v2 (Etapa 3: partido y torneo)

ES modules sin dependencias ni build. Corre igual en el navegador (Web Worker de módulo) y en
Node ≥ 22 (GitHub Actions). Contrato de datos: `docs/esquemas.md`. Modelo: `docs/MODELO.md`.

| Archivo | Qué hace |
|---|---|
| `rng.js` | mulberry32 idéntico a v1 (`crearRNG`), estado serializable, `derivarSemilla`, normal |
| `dixonColes.js` | λ (MODELO §3.1), mezcla con mercado (§4.3), matriz DC exacta de `matriz.py` (paridad 1e-12), CDF y muestreo |
| `partido.js` | 90', prórroga κ·λ/3, penales (50/50 o Elo), tanda cosmética, minutos de gol H(t), llave ida y vuelta, Elo de la racha |
| `modelo.js` | params compilados, sorteos θ = θ̂ + L·z (§7.5), caché de CDF, override de matriz |
| `torneoUCL.js` | Champions de 36 (§7.1): liga, Art. 18.01, playoff, cuadro, ida y vuelta, final |
| `torneoMundial.js` | Mundial de 32 y 48 (§7.2): grupos, desempates FIFA, mejores terceros, cuadro |
| `index.js` | API pública `Motor2` (compatible con Motor v1 de Mundial Fighter) |
| `worker.js` | Web Worker (`simular`, `montecarlo`) |
| `cli/simular.mjs` | Montecarlo en Node → `probabilidades_ucl.json` |

Tests: `node --test "motor/tests/*.test.mjs"` (las matrices de paridad las genera
`pipeline/tests/test_paridad_js.py`).

## API (`import * as Motor2 from './motor/index.js'`)

```js
Motor2.cargarParametros(urlOObjeto)          // fija los params (esquemas §1/§2); URL → promesa
Motor2.cargarCalendario(urlOObjeto)          // calendario UCL por defecto (esquemas §3); URL → promesa
Motor2.probPartido(idA, idB, { neutral = false, params, elo })
  // → { pL, pE, pV, matriz: Float64Array(121) (fila = goles de A), lambdas: [λA, λB] }
Motor2.simularDuelo(teamA, teamB, { seed, isNeutral = true, params })
  // → { seed, teamA, teamB, golesA, golesB (con prórroga), ganador, perdedor, ganadorIdx (0|1),
  //     huboProrroga, huboPenales, marcadorPenales ([pA, pB] | null),
  //     eventos: [{ minuto (1–120), lado: 'home' | 'away' }], marcador: 'gA - gB' }   (igual que v1)
  // teamA/teamB: { id } de los params o { ataque, defensa, elo } en la escala log de los params.
Motor2.calcularCuotas(teamA, teamB, { nSims = 2000, margen = 0.06, isNeutral = true, params })
  // → { nSims, probA, probB, cuotaA, cuotaB, favorito: 'A' | 'B' }   (igual que v1; probabilidad exacta)
Motor2.simularTorneo({ n, semilla, competicion, calendario, params, ...opciones })   // → salida de simular()
Motor2.lambdas(params, idL, idV, { neutral, elo, idPartido })   // → [λL, λV]
Motor2.matriz(λL, λV, ρ)                                        // → Float64Array(121)
```

### Torneos (`Motor2.torneoUCL`, `Motor2.torneoMundial`)

```js
torneoUCL.simular(params, calendario, opciones)
torneoMundial.simular(params, torneo = params.torneo, opciones)   // o simular(params, opciones)
  // opciones: { n = 10000, semilla, s = 200, m, kSim = params.k_sim, desde: 'hoy' | 'cero' | 'AAAA-MM-DD',
  //             incertidumbre = true, ordenVuelta (UCL), desempates (Mundial) }
  // → { esquema, competicion, temporada, corte, n_torneos, semilla, s_sorteos, m_por_sorteo, k_sim, desde,
  //     equipos: [...esquemas §4 (UCL) o §5.1 (Mundial)], pCampeon: { id: p }, partidos: [pendientes con
  //     1X2, λ y marcador más probable], chequeos: { suma_p_top8, suma_p_campeon, suma_p_octavos,
  //     goles_medios_simulados, n_partidos_simulados }, avisos: [] }

const inst = torneoUCL.crear(params, calendario, { semilla, desde, kSim })   // torneoMundial.crear(params, torneo, …)
inst.rondas            // UCL: jornada_1..8, playoff_ida/vuelta, octavos_…, cuartos_…, semis_…, final
                       // Mundial: grupos_1..3, (dieciseisavos), octavos, cuartos, semis, final
inst.rondaActual; inst.terminado()
inst.siguiente()       // → { ronda, partidos: [{ id, fase, local, visita, neutral, gl, gv, prorroga, penales,
                       //     eventos, real }], llaves: [...] } | null
inst.estado()          // → { tabla | grupos, terceros, cuadro, elo, equipos (panel: forma, λ, Elo), historial, campeon }
inst.instantanea()     // JSON serializable → restaurar(foto) o montecarloDesde(foto, n, semilla)
torneoUCL.montecarloDesde(foto, n = 2000, semilla = 2026)   // mismas probabilidades por etapa que simular()
```

Un partido pendiente del calendario puede traer `matriz` (121 probabilidades a 90') para fijar o
condicionar su resultado ("¿qué pasa si…?", modo en vivo): ver esquemas §5.1.

### Worker

```js
const w = new Worker('motor/worker.js', { type: 'module' });
w.postMessage({ tipo: 'simular', id: 1, competicion: 'UCL', params, calendario, opciones: { n: 10000, semilla: 2026 } });
w.postMessage({ tipo: 'montecarlo', id: 2, instantanea: inst.instantanea(), n: 2000, semilla: 7 });
// ← { tipo: 'resultado', id, ...salida, ms }  |  { tipo: 'error', id, mensaje }
```

### CLI

```bash
node motor/cli/simular.mjs --params public/data/params_ucl.json --calendario public/data/calendario_ucl.json \
     --n 10000 --semilla 2026 --salida public/data/probabilidades_ucl.json [--s 200 --m 50 --k-sim 0 --desde hoy]
```

## Rendimiento (Node 22, un hilo, mediana de 3; tests de `torneoUCL` y `torneoMundial`)

| Caso | 2 000 torneos | 10 000 torneos |
|---|---|---|
| UCL desde hoy (S = 200) | 69–70 ms | 221–292 ms |
| Mundial 48 desde cero | 75–87 ms | 253–309 ms |

Metas del PLAN: 10 000 < 1,5 s y 2 000 < 300 ms. Las cifras más altas de cada rango son de la
suite completa corriendo con otros procesos en la misma máquina.

## Pendiente de verificar (`TODO(verificar)` en el código)

Art. 19 (cuadro UCL) y Art. 18.02 (tabla intermedia); cuadro, sedes, anexo de terceros y desempates
del Mundial 2026; desempates FIFA 2018/2022. Ver `docs/decisiones.md` (2026-12-17).
