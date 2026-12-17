// Paridad Python/JS con los parámetros reales publicados (public/data/params_ucl.json).
// El fixture lo genera pipeline/tests/test_paridad_params_reales.py con el código de Python;
// aquí se recalcula todo desde el mismo JSON con motor/dixonColes.js. Tolerancia 1e-12.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { lambdas, matriz } from '../dixonColes.js';

const leer = (ruta) => JSON.parse(readFileSync(new URL(ruta, import.meta.url), 'utf8'));
const fx = leer('./fixtures/paridad_params_ucl.json');
const params = leer('../../' + fx.params);

test('el fixture corresponde a los params publicados', () => {
  assert.equal(fx.fecha_corte, params.fecha_corte, 'regenerar con pytest: los params cambiaron');
});

test('λ_L y λ_V de los 2,520 cruces coinciden con Python a 1e-12', () => {
  let max = 0;
  for (let k = 0; k < fx.local.length; k++) {
    const [l, v] = lambdas(params, fx.local[k], fx.visita[k], { neutral: fx.neutral[k] === 1 });
    max = Math.max(max, Math.abs(l - fx.lam_l[k]), Math.abs(v - fx.lam_v[k]));
  }
  assert.ok(max < 1e-12, `máx |Δλ| = ${max}`);
});

test('matrices 11×11 de 60 cruces coinciden con Python a 1e-12', () => {
  let max = 0;
  for (const { k, matriz: esperada } of fx.matrices) {
    const [l, v] = lambdas(params, fx.local[k], fx.visita[k], { neutral: fx.neutral[k] === 1 });
    const m = matriz(l, v, params.rho ?? 0);
    for (let c = 0; c < esperada.length; c++) max = Math.max(max, Math.abs(m[c] - esperada[c]));
  }
  assert.ok(max < 1e-12, `máx |Δp| = ${max}`);
});
