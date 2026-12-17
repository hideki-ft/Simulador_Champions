// dixonColes.js: paridad a 1e-12 con pipeline/simchamp/modelos/matriz.py, CDF, muestreo e intensidades.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import {
  matriz, prob1x2, cdf, cdfDesdeMatriz, muestrear, golesEsperados, marcadorMasProbable,
  lambdas, logLambdasDC, mezclarMercado,
} from '../dixonColes.js';
import { crearRNG } from '../rng.js';

const fixture = (n) => JSON.parse(readFileSync(new URL(`./fixtures/${n}`, import.meta.url), 'utf8'));

test('paridad con Python: misma matriz a 1e-12 celda a celda (matrices_python.json)', () => {
  const datos = fixture('matrices_python.json');
  assert.ok(datos.casos.length >= 40);
  let maxDelta = 0;
  for (const c of datos.casos) {
    const m = matriz(c.lam_l, c.lam_v, c.rho);
    assert.equal(m.length, 121);
    for (let k = 0; k < 121; k++) maxDelta = Math.max(maxDelta, Math.abs(m[k] - c.matriz[k]));
    const p = prob1x2(m);
    for (let r = 0; r < 3; r++) maxDelta = Math.max(maxDelta, Math.abs(p[r] - c.p1x2[r]));
  }
  assert.ok(maxDelta < 1e-12, `máx |Δ| = ${maxDelta}`);
  console.log(`# paridad Python↔JS: ${datos.casos.length} matrices, máx |Δ| = ${maxDelta.toExponential(2)}`);
});

test('la matriz suma 1, ρ = 0 es producto de Poisson y τ actúa solo en 4 celdas', () => {
  const m0 = matriz(1.6, 1.1, 0);
  const s = m0.reduce((a, b) => a + b, 0);
  assert.ok(Math.abs(s - 1) < 1e-15);
  const m = matriz(1.3, 0.9, -0.12), b = matriz(1.3, 0.9, 0);
  const k = m[5 * 11 + 5] / b[5 * 11 + 5];
  assert.ok(Math.abs(m[0] / b[0] / k - (1 - 1.3 * 0.9 * -0.12)) < 1e-12);
  assert.ok(Math.abs(m[1] / b[1] / k - (1 + 1.3 * -0.12)) < 1e-12);
  assert.ok(Math.abs(m[11] / b[11] / k - (1 + 0.9 * -0.12)) < 1e-12);
  assert.ok(Math.abs(m[12] / b[12] / k - (1 + 0.12)) < 1e-12);
  assert.ok(Math.abs(m[2] / b[2] / k - 1) < 1e-12);
});

test('CDF y búsqueda binaria: límites exactos y frecuencias = matriz', () => {
  const m = matriz(1.4, 1.0, -0.07);
  const F = cdfDesdeMatriz(m);
  assert.equal(F[120], 1);
  assert.equal(muestrear(F, 0), 0);
  assert.equal(muestrear(F, F[0] - 1e-15), 0);
  assert.equal(muestrear(F, F[0]), 1); // primer k con F[k] > u
  assert.equal(muestrear(F, 0.999999999), 120 - [...m].reverse().findIndex((p) => p > 1e-9));
  const F2 = cdf(1.4, 1.0, -0.07);
  for (let k = 0; k < 121; k++) assert.ok(Math.abs(F2[k] - F[k]) < 1e-15);
  // Frecuencias empíricas: error < 4 desviaciones estándar en cada celda con p > 1e-3.
  const rng = crearRNG(5), n = 200000, cuenta = new Float64Array(121);
  for (let i = 0; i < n; i++) cuenta[muestrear(F, rng())]++;
  for (let k = 0; k < 121; k++) {
    if (m[k] < 1e-3) continue;
    const de = Math.sqrt(m[k] * (1 - m[k]) / n);
    assert.ok(Math.abs(cuenta[k] / n - m[k]) < 4 * de, `celda ${k}`);
  }
  // Muestreo dentro de un arreglo más grande (CDF guardadas en bloque)
  const bloque = new Float64Array(242);
  bloque.set(F, 121);
  assert.equal(muestrear(bloque, 0.5, 121, 121), muestrear(F, 0.5));
});

test('goles esperados ≈ λ y marcador más probable', () => {
  const m = matriz(1.5, 1.0, 0);
  const [eL, eV] = golesEsperados(m);
  assert.ok(Math.abs(eL - 1.5) < 1e-5 && Math.abs(eV - 1.0) < 1e-5);
  assert.deepEqual(marcadorMasProbable(m), [1, 0]);
});

test('intensidades: fórmula de docs/esquemas.md §1 con h, neutral, δ de liga y γ·ΔElo', () => {
  const params = {
    c: 0.1, h: 0.25, rho: -0.05, gamma: 0.08, w_mercado: 0,
    ligas: { ENG: 0.3, AZE: -0.4 },
    equipos: {
      ars: { a: 0.4, d: -0.3, elo: 1800, liga: 'ENG' },
      qar: { a: -0.2, d: 0.35, elo: 1550, liga: 'AZE' },
    },
    lambdas_mercado: { m1: [2.2, 0.6] },
  };
  const dE = 0.08 * (1800 - 1550) / 100;
  const esperadoL = Math.exp(0.1 + 0.25 + 0.4 + 0.35 + (0.3 + 0.4) + dE);
  const esperadoV = Math.exp(0.1 - 0.2 - 0.3 + (-0.4 - 0.3) - dE);
  const [lL, lV] = lambdas(params, 'ars', 'qar');
  assert.ok(Math.abs(lL - esperadoL) < 1e-12 && Math.abs(lV - esperadoV) < 1e-12);
  const [nL] = lambdas(params, 'ars', 'qar', { neutral: true });
  assert.ok(Math.abs(nL - esperadoL / Math.exp(0.25)) < 1e-12);
  // Elo alternativo (racha) y simetría al invertir la localía en sede neutral
  const [rL] = lambdas(params, 'ars', 'qar', { elo: { ars: 1900, qar: 1550 } });
  assert.ok(Math.abs(Math.log(rL) - Math.log(esperadoL) - 0.08) < 1e-12);
  const [aL, aV] = lambdas(params, 'ars', 'qar', { neutral: true });
  const [bL, bV] = lambdas(params, 'qar', 'ars', { neutral: true });
  assert.ok(Math.abs(aL - bV) < 1e-12 && Math.abs(aV - bL) < 1e-12);
  // Mezcla con mercado solo si w > 0 y existe el partido
  const sinW = lambdas(params, 'ars', 'qar', { idPartido: 'm1' });
  assert.ok(Math.abs(sinW[0] - esperadoL) < 1e-12);
  const conW = lambdas({ ...params, w_mercado: 0.25 }, 'ars', 'qar', { idPartido: 'm1' });
  assert.ok(Math.abs(Math.log(conW[0]) - (0.75 * Math.log(esperadoL) + 0.25 * Math.log(2.2))) < 1e-12);
  const otro = lambdas({ ...params, w_mercado: 0.25 }, 'ars', 'qar', { idPartido: 'nope' });
  assert.ok(Math.abs(otro[0] - esperadoL) < 1e-12);
  // Equipos explícitos { ataque, defensa, elo }
  const [xL] = lambdas(params, { ataque: 0.4, defensa: -0.3, elo: 1800 }, { ataque: -0.2, defensa: 0.35, elo: 1550 });
  assert.ok(Math.abs(xL - Math.exp(0.1 + 0.25 + 0.4 + 0.35 + dE)) < 1e-12);
  assert.throws(() => lambdas(params, 'ars', 'zzz'), /no está/);
});

test('logLambdasDC y mezclarMercado (funciones puras)', () => {
  const out = logLambdasDC(0, 0.2, 0.1, 0.0, 0, 0, 0, 0, 0, 1500, 1500, false);
  assert.deepEqual(out, [0.30000000000000004, 0]);
  assert.deepEqual(mezclarMercado([0, 0], null, 0.5), [0, 0]);
  const r = mezclarMercado([0, 0], [Math.E, 1], 0.5);
  assert.ok(Math.abs(r[0] - 0.5) < 1e-15 && r[1] === 0);
});
