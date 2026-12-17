// API pública Motor2 (docs/esquemas.md §5): compatibilidad de formato con Motor v1 (CLAUDE.md
// regla 7), probabilidad exacta de las cuotas vs Montecarlo del duelo, probPartido y simularTorneo.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import * as Motor2 from '../index.js';
import { fixture, paramsSinteticos } from './ayudas.mjs';

const require = createRequire(import.meta.url);
const MotorV1 = require('../../legacy/motor_v1.js');
const params = fixture('params_prueba.json');
const cal = fixture('calendario_prueba.json');
const [ID1, ID2] = Object.keys(params.equipos);
const equipoV1 = { Equipo: 'X', tiros_arco: 5, conversion: 0.2, tiros_concedidos: 4, posesion: 0.5, racha: 0 };

test('sin params cargados avisa con un error claro', () => {
  assert.equal(Motor2.parametros(), null);
  assert.throws(() => Motor2.simularDuelo({ id: ID1 }, { id: ID2 }), /cargarParametros/);
});

test('cargarParametros: objeto (síncrono) y URL (promesa)', async () => {
  const url = `data:application/json,${encodeURIComponent(JSON.stringify(params))}`;
  const p = await Motor2.cargarParametros(url);
  assert.equal(p.c, params.c);
  assert.equal(Motor2.cargarParametros(params), params);
  assert.equal(Motor2.parametros(), params);
  assert.throws(() => Motor2.cargarParametros({ hola: 1 }), /params inválidos/);
});

test('simularDuelo: mismas claves que v1, determinista con la semilla, eventos coherentes', () => {
  Motor2.cargarParametros(params);
  const v1 = MotorV1.simularDuelo(equipoV1, { ...equipoV1, Equipo: 'Y' }, { seed: 3 });
  const A = { id: ID1, nombre: 'A' }, B = { id: ID2, nombre: 'B' };
  const d = Motor2.simularDuelo(A, B, { seed: 3 });
  assert.deepEqual(Object.keys(d), Object.keys(v1));
  assert.deepEqual(Motor2.simularDuelo(A, B, { seed: 3 }), d);
  let prorrogas = 0, penales = 0;
  for (let s = 0; s < 3000; s++) {
    const x = Motor2.simularDuelo(A, B, { seed: s });
    assert.equal(x.seed, s);
    assert.equal(x.eventos.length, x.golesA + x.golesB);
    assert.equal(x.eventos.filter((e) => e.lado === 'home').length, x.golesA);
    for (let k = 1; k < x.eventos.length; k++) assert.ok(x.eventos[k - 1].minuto <= x.eventos[k].minuto);
    for (const e of x.eventos) assert.ok(e.minuto >= 1 && e.minuto <= (x.huboProrroga ? 120 : 90));
    assert.equal(x.marcador, `${x.golesA} - ${x.golesB}`);
    assert.equal(x.ganador, x.ganadorIdx === 0 ? A : B);
    assert.equal(x.perdedor, x.ganadorIdx === 0 ? B : A);
    if (x.huboPenales) {
      penales++;
      assert.ok(x.huboProrroga && x.golesA === x.golesB);
      assert.equal(x.marcadorPenales[0] > x.marcadorPenales[1] ? 0 : 1, x.ganadorIdx);
    } else {
      assert.equal(x.marcadorPenales, null);
      assert.equal(x.golesA > x.golesB ? 0 : 1, x.ganadorIdx);
    }
    if (x.huboProrroga) prorrogas++;
  }
  assert.ok(prorrogas > 300 && penales > 50, `${prorrogas} prórrogas, ${penales} penales`);
});

test('calcularCuotas: claves de v1, P exacta = frecuencia del duelo (± 4 EE), margen, recorte y piso', () => {
  Motor2.cargarParametros(params);
  const v1 = MotorV1.calcularCuotas(equipoV1, { ...equipoV1, Equipo: 'Y' }, { nSims: 50, seed: 1 });
  const A = { id: ID1 }, B = { id: ID2 };
  const c = Motor2.calcularCuotas(A, B);
  assert.deepEqual(Object.keys(c), Object.keys(v1));
  assert.equal(c.nSims, 2000);
  assert.equal(Motor2.calcularCuotas(A, B, { nSims: 77 }).nSims, 77);
  const n = 6000;
  let ganaA = 0;
  for (let s = 0; s < n; s++) ganaA += Motor2.simularDuelo(A, B, { seed: 1000 + s }).ganadorIdx === 0 ? 1 : 0;
  const ee = Math.sqrt(c.probA * (1 - c.probA) / n);
  assert.ok(Math.abs(ganaA / n - c.probA) < 4 * ee + 0.0005, `${ganaA / n} vs ${c.probA}`);
  assert.ok(Math.abs(c.probA + c.probB - 1) < 0.0011);
  for (const [cuota, prob] of [[c.cuotaA, c.probA], [c.cuotaB, c.probB]]) { // prob viene redondeada a 3 decimales
    const cuotaDe = (pp) => Math.max(1.05, 1 / (pp * 1.06));
    assert.ok(cuota >= cuotaDe(prob + 0.0005) - 0.005 && cuota <= cuotaDe(prob - 0.0005) + 0.005, `${cuota} vs ${prob}`);
  }
  assert.equal(c.favorito, c.probA >= c.probB ? 'A' : 'B');
  // Extremos: recorte a [0.015, 0.985] y piso 1.05, igual que v1.
  const fuerte = { ataque: 2.5, defensa: -2.5, elo: 2200 }, debil = { ataque: -2.5, defensa: 2.5, elo: 900 };
  const e = Motor2.calcularCuotas(fuerte, debil);
  assert.deepEqual(e, { nSims: 2000, probA: 0.985, probB: 0.015, cuotaA: 1.05, cuotaB: +(1 / (0.015 * 1.06)).toFixed(2), favorito: 'A' });
  // Iguales y neutral: 50 %, favorito 'A' (como v1 con pA >= pB).
  const igual = { ataque: 0.1, defensa: -0.1, elo: 1500 };
  const q = Motor2.calcularCuotas(igual, igual);
  assert.equal(q.probA, 0.5); assert.equal(q.favorito, 'A');
});

test('probPartido: 1X2 de la matriz, λ del esquema y localía', () => {
  Motor2.cargarParametros(params);
  const p = Motor2.probPartido(ID1, ID2);
  assert.ok(Math.abs(p.pL + p.pE + p.pV - 1) < 1e-12);
  assert.equal(p.matriz.length, 121);
  assert.deepEqual(p.lambdas, Motor2.lambdas(params, ID1, ID2));
  const n = Motor2.probPartido(ID1, ID2, { neutral: true });
  assert.ok(Math.abs(p.lambdas[0] / n.lambdas[0] - Math.exp(params.h)) < 1e-12);
  assert.ok(Math.abs(p.lambdas[1] - n.lambdas[1]) < 1e-12);
  assert.ok(p.pL > n.pL);
});

test('simularTorneo: UCL con el calendario cargado y Mundial con params.torneo', () => {
  Motor2.cargarParametros(params);
  assert.throws(() => Motor2.simularTorneo({ n: 10 }), /calendario/);
  Motor2.cargarCalendario(cal);
  const r = Motor2.simularTorneo({ n: 1000, semilla: 1 });
  assert.ok(Math.abs(r.chequeos.suma_p_top8 - 8) < 1e-9 && Math.abs(r.chequeos.suma_p_campeon - 1) < 1e-9);
  assert.deepEqual(r.equipos, Motor2.torneoUCL.simular(params, cal, { n: 1000, semilla: 1 }).equipos);
  const grupos = {};
  'ABCDEFGH'.split('').forEach((g, q) => { grupos[g] = [1, 2, 3, 4].map((k) => `${g.toLowerCase()}${k}`); });
  const pm = { ...paramsSinteticos(Object.values(grupos).flat(), { competicion: 'MUNDIAL' }),
    torneo: { formato: 32, grupos, anfitriones: [] } };
  const rm = Motor2.simularTorneo({ params: pm, n: 500, semilla: 2 });
  assert.equal(rm.competicion, 'MUNDIAL');
  assert.ok(Math.abs(rm.chequeos.suma_p_campeon - 1) < 1e-9);
});
