// partido.js: 90', prórroga κ, penales, tanda cosmética, eventos con H(t), Elo y llave ida/vuelta.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { crearRNG } from '../rng.js';
import { matriz, cdfDesdeMatriz, golesEsperados } from '../dixonColes.js';
import {
  poisson, jugarProrroga, probPenalesLocal, tandaPenales, minutoGol, minutoGolProrroga,
  eventosPartido, deltaElo, factorG, jugarPartido, probGanaLocalUnico, definirLlave, GAMMA_W,
} from '../partido.js';

test('Poisson por inversión: media y varianza ≈ λ', () => {
  const r = crearRNG(1);
  for (const lam of [0.2, 0.45, 1.7]) {
    let s = 0, s2 = 0; const n = 100000;
    for (let i = 0; i < n; i++) { const k = poisson(r, lam); s += k; s2 += k * k; }
    const m = s / n, v = s2 / n - m * m;
    assert.ok(Math.abs(m - lam) < 4 * Math.sqrt(lam / n), `media ${m} vs ${lam}`);
    assert.ok(Math.abs(v - lam) < 0.03 * lam + 0.01);
  }
});

test('prórroga: λ_ET = κ·λ90/3 por lado', () => {
  const r = crearRNG(2); const n = 100000;
  let gl = 0, gv = 0;
  for (let i = 0; i < n; i++) { const [a, b] = jugarProrroga(1.8, 0.9, 0.9, r); gl += a; gv += b; }
  assert.ok(Math.abs(gl / n - 0.54) < 0.01 && Math.abs(gv / n - 0.27) < 0.01);
});

test('penales: 50/50 por defecto e invlogit(β·ΔElo) en modo elo (+200 ≈ 52.5%)', () => {
  assert.equal(probPenalesLocal({ modo: '50_50', beta_elo: 0.0005 }, 1900, 1500), 0.5);
  const p = probPenalesLocal({ modo: 'elo', beta_elo: 0.0005 }, 1700, 1500);
  assert.ok(Math.abs(p - 0.52498) < 1e-4);
  assert.throws(() => probPenalesLocal({ modo: 'raro' }, 0, 0));
});

test('tanda cosmética: respeta el ganador, margen ≤ 3 y muerte súbita por 1', () => {
  const r = crearRNG(3);
  for (let i = 0; i < 5000; i++) {
    const ganaLocal = i % 2 === 0;
    const [a, b] = tandaPenales(r, ganaLocal);
    assert.equal(a > b, ganaLocal);
    assert.ok(Math.abs(a - b) <= 3 && Math.min(a, b) >= 0);
    if (Math.max(a, b) > 5) assert.equal(Math.abs(a - b), 1);
  }
});

test('minutos de gol: 1..90 con H(t) = (t/90)^1.13 y prórroga en 91..120', () => {
  const r = crearRNG(4); const n = 100000;
  let hasta45 = 0;
  for (let i = 0; i < n; i++) {
    const m = minutoGol(r);
    assert.ok(Number.isInteger(m) && m >= 1 && m <= 90);
    if (m <= 45) hasta45++;
  }
  assert.ok(Math.abs(hasta45 / n - Math.pow(0.5, GAMMA_W)) < 0.006);
  for (let i = 0; i < 2000; i++) {
    const m = minutoGolProrroga(r);
    assert.ok(Number.isInteger(m) && m >= 91 && m <= 120);
  }
  const ev = eventosPartido(r, 2, 1, 1, 0);
  assert.equal(ev.length, 4);
  assert.deepEqual(ev.map((e) => e.lado).sort(), ['away', 'home', 'home', 'home']);
  for (let i = 1; i < ev.length; i++) assert.ok(ev[i - 1].minuto <= ev[i].minuto);
  assert.ok(ev[3].minuto > 90 && ev[3].lado === 'home');
});

test('Elo de la racha: fórmula de MODELO §2 (HFA solo fuera de sede neutral, G por diferencia)', () => {
  const d = deltaElo(1500, 1500, 1, 0, true, 20);
  assert.ok(Math.abs(d - 10) < 1e-12);
  const e = deltaElo(1500, 1500, 3, 0, true, 20);
  assert.ok(Math.abs(e - 10 * Math.sqrt(3)) < 1e-12);
  const conHfa = deltaElo(1500, 1500, 1, 1, false, 20, 400, 70);
  assert.ok(conHfa < 0); // empatar en casa con HFA quita puntos al local
  assert.ok(deltaElo(1600, 1500, 0, 2, false, 0) === 0); // K_sim = 0 → sin cambio
});

test('Elo de la racha: G de selecciones (eloratings) distinto del de clubes (MODELO §2)', () => {
  // Valores de elo_selecciones.factor_g (Python) para N = 0..6: 1, 1, 1.5, 14/8, 15/8, 2, 17/8
  const esperado = [1, 1, 1.5, 1.75, 1.875, 2, 2.125];
  esperado.forEach((g, N) => {
    assert.equal(factorG(N, true), g);
    assert.equal(factorG(-N, true), g);
    assert.ok(Math.abs(factorG(N) - Math.sqrt(Math.max(1, N))) < 1e-15);
  });
  // Ganar 2-0 en sede neutral con Elos iguales: clubes 10·√2, selecciones 10·1.5
  assert.ok(Math.abs(deltaElo(1500, 1500, 2, 0, true, 20) - 10 * Math.SQRT2) < 1e-12);
  assert.ok(Math.abs(deltaElo(1500, 1500, 2, 0, true, 20, 400, 100, true) - 15) < 1e-12);
  // Suma cero entre los dos equipos se mantiene: el visitante recibe −ΔR_L (lo aplica el torneo)
  assert.ok(Math.abs(deltaElo(1700, 1500, 0, 4, false, 60, 400, 100, true)
    - 60 * (15 / 8) * (0 - 1 / (1 + Math.pow(10, -(200 + 100) / 400)))) < 1e-12);
});

test('partido único: siempre hay ganador y la frecuencia coincide con la probabilidad exacta', () => {
  const lamL = 1.3, lamV = 1.1, rho = -0.05, kappa = 0.9;
  const m = matriz(lamL, lamV, rho), F = cdfDesdeMatriz(m);
  const pExacta = probGanaLocalUnico(m, lamL, lamV, kappa, 0.5);
  const r = crearRNG(6); const n = 60000;
  let gana = 0, goles = 0;
  for (let i = 0; i < n; i++) {
    const res = jugarPartido(F, lamL, lamV, r, { kappa, pPenL: 0.5, eventos: i < 2000 });
    assert.ok(res.ganador === 0 || res.ganador === 1);
    if (res.ganador === 0) gana++;
    goles += res.gl + res.gv;
    if (res.eventos) assert.equal(res.eventos.length, res.gl + res.gv + (res.prorroga ? res.prorroga[0] + res.prorroga[1] : 0));
    if (res.penales) assert.equal(res.penales[0] > res.penales[1], res.ganador === 0);
  }
  assert.ok(Math.abs(gana / n - pExacta) < 4 * Math.sqrt(pExacta * (1 - pExacta) / n));
  const [eL, eV] = golesEsperados(m);
  assert.ok(Math.abs(goles / n - (eL + eV)) < 0.03);
  // Simetría: equipos iguales en sede neutral → 0.5 exacto
  const ms = matriz(1.2, 1.2, -0.1);
  assert.ok(Math.abs(probGanaLocalUnico(ms, 1.2, 1.2, 0.9, 0.5) - 0.5) < 1e-12);
});

test('llave ida y vuelta: global a 90, sin gol de visitante, prórroga en la vuelta y penales', () => {
  const r = crearRNG(7);
  // A gana 2-1 la ida y pierde 1-0 la vuelta → global 2-2 (los goles de visitante no cuentan)
  // Prórroga fija: B (local de la vuelta) 0, A 1 → gana A 3-2
  let res = definirLlave([2, 1], [1, 0], 1.5, 1.0, r, { real: { prorroga: [0, 1], penales: null } });
  assert.deepEqual([res.ganador, res.global, res.prorroga, res.penales], [0, [3, 2], [0, 1], null]);
  // Global distinto: sin prórroga
  res = definirLlave([3, 0], [2, 1], 1.5, 1.0, r);
  assert.deepEqual([res.ganador, res.global, res.prorroga], [0, [4, 2], null]);
  res = definirLlave([0, 1], [0, 0], 1.5, 1.0, r);
  assert.deepEqual([res.ganador, res.global], [1, [0, 1]]);
  // Penales reales: [B, A] = [4, 3] → gana B
  res = definirLlave([1, 1], [0, 0], 1.5, 1.0, r, { real: { prorroga: [0, 0], penales: [4, 3] } });
  assert.deepEqual([res.ganador, res.global, res.penales], [1, [1, 1], [4, 3]]);
  // Simulada: si hay penales, su marcador concuerda con el ganador
  let conPenales = 0;
  for (let i = 0; i < 3000; i++) {
    const s = definirLlave([1, 1], [1, 1], 0.6, 0.6, r, { kappa: 0.9 });
    if (s.penales) { conPenales++; assert.equal(s.penales[0] > s.penales[1], s.ganador === 1); }
    else assert.notEqual(s.global[0], s.global[1]);
  }
  assert.ok(conPenales > 1000);
});
