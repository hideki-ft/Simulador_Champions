// Ayudas de los tests (no es un archivo de test: el patrón de node --test es *.test.mjs).
import { readFileSync } from 'node:fs';
import { crearRNG, normal } from '../rng.js';

export const fixture = (n) => JSON.parse(readFileSync(new URL(`./fixtures/${n}`, import.meta.url), 'utf8'));

/**
 * Params SINTÉTICOS con el esquema de docs/esquemas.md §1 para los equipos de un calendario o de una
 * lista de ids (solo para tests: no son estimaciones). a, d ~ N(0, σ) con semilla fija; Elo coherente
 * con la fuerza; covarianza diagonal opcional.
 */
export function paramsSinteticos(equiposOCalendario, opciones = {}) {
  const { semilla = 1, sigma = 0.3, c = 0.15, h = 0.22, rho = -0.06, gamma = 0, kSim = 0,
    sigmaCov = 0.05, cov = true, competicion = 'UCL', ligas = null } = opciones;
  const lista = Array.isArray(equiposOCalendario) ? equiposOCalendario : equiposOCalendario.equipos;
  const r = crearRNG(semilla);
  const equipos = {};
  for (const e of lista) {
    const id = typeof e === 'string' ? e : e.id;
    const a = sigma * normal(r), d = sigma * normal(r);
    equipos[id] = { nombre: e.nombre ?? id, codigo: e.codigo ?? id.slice(0, 3).toUpperCase(), pais: e.pais ?? 'XXX',
      colores: e.colores ?? ['#9c9c9c', '#ffffff'], liga: e.pais ?? 'XXX', a, d, elo: 1500 + 400 * (a - d), coef_uefa: null };
  }
  const ids = Object.keys(equipos);
  const orden = ['c', 'h', ...ids.flatMap((id) => [`a:${id}`, `d:${id}`])];
  return {
    version: '2.0.0', fecha_corte: '2000-01-01', generado: '2000-01-01T00:00:00Z', provisional: true,
    competicion, temporada: 'sintetica', modelo: 'sintetico_tests', c, h, rho, gamma, w_mercado: 0, max_goles: 10,
    elo_params: { s: 400, k: 25, hfa: 70 }, k_sim: kSim, ligas: ligas ?? {}, equipos,
    cov: cov ? { orden, L: orden.map((_, i) => Array.from({ length: i + 1 }, (_, j) => (i === j ? sigmaCov : 0))) } : null,
    lambdas_mercado: {}, prorroga_kappa: 0.9, penales: { modo: '50_50', beta_elo: 0.0005 },
  };
}

/** Mediana de los tiempos (ms) de `rep` corridas de f. */
export function mediana(f, rep = 3) {
  const ts = [];
  for (let i = 0; i < rep; i++) { const t0 = performance.now(); f(); ts.push(performance.now() - t0); }
  ts.sort((x, y) => x - y);
  return { mediana: ts[ts.length >> 1], tiempos: ts };
}
