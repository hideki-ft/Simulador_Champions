// rng.js: misma secuencia que crearRNG del motor v1 (legacy/motor_v1.js, CommonJS/UMD).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { crearRNG, restaurarRNG, derivarSemilla, normal } from '../rng.js';

const require = createRequire(import.meta.url);
const V1 = require('../../legacy/motor_v1.js');

const SEMILLAS = [0, 1, 2, 42, 2026, 123456789, 0x7fffffff, 0x80000000, 0xffffffff, -5, 3.7];

test('mulberry32 idéntico a crearRNG de v1 (varias semillas, 2000 valores)', () => {
  for (const s of SEMILLAS) {
    const a = crearRNG(s), b = V1.crearRNG(s);
    for (let i = 0; i < 2000; i++) assert.equal(a(), b(), `semilla ${s}, paso ${i}`);
  }
});

test('randint y uniform iguales a v1', () => {
  const a = crearRNG(77), b = V1.crearRNG(77);
  for (let i = 0; i < 500; i++) {
    assert.equal(a.randint(3, 5), b.randint(3, 5));
    assert.equal(a.uniform(-1, 2), b.uniform(-1, 2));
  }
});

test('restaurarRNG continúa la misma secuencia', () => {
  const a = crearRNG(2026);
  for (let i = 0; i < 37; i++) a();
  const b = restaurarRNG(a.estado());
  for (let i = 0; i < 100; i++) assert.equal(a(), b());
});

test('derivarSemilla reproduce la regla de calcularCuotas de v1', () => {
  for (const base of [0, 1, 2026, 0xffffffff]) {
    for (const k of [0, 1, 7, 1999, 123456]) {
      assert.equal(derivarSemilla(base, k), ((base >>> 0) + k * 2654435761) % 2 ** 32);
    }
  }
});

test('normal: media ≈ 0 y varianza ≈ 1', () => {
  const r = crearRNG(9);
  let s = 0, s2 = 0;
  const n = 200000;
  for (let i = 0; i < n; i++) { const z = normal(r); s += z; s2 += z * z; }
  assert.ok(Math.abs(s / n) < 0.01);
  assert.ok(Math.abs(s2 / n - 1) < 0.015);
});
