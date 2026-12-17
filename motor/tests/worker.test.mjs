// worker.js (docs/esquemas.md §5): mensajes 'simular' y 'montecarlo', id de vuelta, errores y un
// worker real (worker_threads) atendiendo varios pedidos a la vez.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { Worker } from 'node:worker_threads';
import { procesarMensaje } from '../worker.js';
import { simular, crear } from '../torneoUCL.js';
import { fixture, paramsSinteticos } from './ayudas.mjs';

const params = fixture('params_prueba.json');
const cal = fixture('calendario_prueba.json');
const CAMPOS_4 = ['id', 'p_top8', 'p_9_24', 'p_eliminado', 'p_octavos', 'p_cuartos', 'p_semis', 'p_final', 'p_campeon',
  'pts_esperados', 'dist_posicion'];

function paramsMundial() {
  const grupos = {};
  'ABCDEFGH'.split('').forEach((g) => { grupos[g] = [1, 2, 3, 4].map((k) => `${g.toLowerCase()}${k}`); });
  return { ...paramsSinteticos(Object.values(grupos).flat(), { competicion: 'MUNDIAL' }),
    torneo: { formato: 32, grupos, anfitriones: ['a1'] } };
}

test("'simular' UCL: id de vuelta, equipos con el formato de probabilidades_ucl.json, partidos y ms", () => {
  const r = procesarMensaje({ tipo: 'simular', id: 'a1', competicion: 'UCL', params, calendario: cal, opciones: { n: 500, semilla: 3 } });
  assert.equal(r.tipo, 'resultado'); assert.equal(r.id, 'a1');
  assert.ok(typeof r.ms === 'number' && r.ms >= 0);
  assert.equal(r.equipos.length, 36);
  for (const k of CAMPOS_4) assert.ok(k in r.equipos[0], k);
  assert.deepEqual(r.equipos, simular(params, cal, { n: 500, semilla: 3 }).equipos);
  assert.equal(r.partidos.length, 36);
  assert.ok(Math.abs(r.chequeos.suma_p_top8 - 8) < 1e-9);
});

test("'simular' Mundial sin calendario usa params.torneo (competición sin distinguir mayúsculas)", () => {
  const r = procesarMensaje({ tipo: 'simular', id: 2, competicion: 'Mundial', params: paramsMundial(), opciones: { n: 300, semilla: 1 } });
  assert.equal(r.tipo, 'resultado'); assert.equal(r.id, 2);
  assert.equal(r.competicion, 'MUNDIAL'); assert.equal(r.equipos.length, 32);
  assert.ok(Math.abs(r.chequeos.suma_p_campeon - 1) < 1e-9);
});

test("'montecarlo' desde una instantánea (la competición sale de la instantánea)", () => {
  const inst = crear(params, cal, { semilla: 5 });
  inst.siguiente();
  const foto = JSON.parse(JSON.stringify(inst.instantanea()));
  const r = procesarMensaje({ tipo: 'montecarlo', id: 9, instantanea: foto, n: 300, semilla: 1 });
  assert.equal(r.tipo, 'resultado'); assert.equal(r.id, 9);
  for (const k of CAMPOS_4) assert.ok(k in r.equipos[0], k);
  assert.ok(Math.abs(r.chequeos.suma_p_top8 - 8) < 1e-9);
  assert.equal(r.n_torneos, 300);
});

test("errores → { tipo: 'error', id, mensaje } (nunca lanza)", () => {
  const casos = [
    { tipo: 'otro', id: 1 },
    { tipo: 'simular', id: 2, competicion: 'UCL', params }, // sin calendario
    { tipo: 'simular', id: 3, competicion: 'NBA', params, calendario: cal },
    { tipo: 'montecarlo', id: 4 },
    null,
  ];
  for (const m of casos) {
    const r = procesarMensaje(m);
    assert.deepEqual(Object.keys(r), ['tipo', 'id', 'mensaje']);
    assert.equal(r.tipo, 'error'); assert.equal(r.id, m?.id ?? null);
    assert.ok(r.mensaje.length > 0);
  }
});

test('worker real (worker_threads): varios pedidos a la vez, cada respuesta con su id', async () => {
  const w = new Worker(new URL('../worker.js', import.meta.url));
  try {
    const resp = new Map();
    const listo = new Promise((ok, mal) => {
      w.on('message', (m) => { resp.set(m.id, m); if (resp.size === 3) ok(); });
      w.on('error', mal);
    });
    w.postMessage({ tipo: 'simular', id: 1, competicion: 'UCL', params, calendario: cal, opciones: { n: 200, semilla: 1 } });
    w.postMessage({ tipo: 'simular', id: 2, competicion: 'Mundial', params: paramsMundial(), opciones: { n: 200, semilla: 2 } });
    w.postMessage({ tipo: 'nada', id: 3 });
    await listo;
    assert.equal(resp.get(1).tipo, 'resultado'); assert.equal(resp.get(1).equipos.length, 36);
    assert.deepEqual(resp.get(1).equipos, simular(params, cal, { n: 200, semilla: 1 }).equipos);
    assert.equal(resp.get(2).tipo, 'resultado'); assert.equal(resp.get(2).equipos.length, 32);
    assert.equal(resp.get(3).tipo, 'error');
  } finally {
    await w.terminate();
  }
});
