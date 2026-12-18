// torneoUCL.js: Montecarlo (sumas, determinismo, goles medios), instancia paso a paso, instantánea,
// override de matriz por partido, racha K_sim y rendimiento (MODELO §7.1, §7.5, §7.6; PLAN Fase 4).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { simular, crear, montecarloDesde, restaurar, _interno } from '../torneoUCL.js';
import { matriz, golesEsperados } from '../dixonColes.js';
import { crearRNG } from '../rng.js';
import { fixture, paramsSinteticos, mediana } from './ayudas.mjs';

const params = fixture('params_prueba.json');
const cal = fixture('calendario_prueba.json');
const suma = (r, k) => r.equipos.reduce((a, e) => a + e[k], 0);
const cerca = (x, y, tol = 1e-9) => Math.abs(x - y) < tol;

function chequearSumas(r, n) {
  assert.ok(cerca(suma(r, 'p_top8'), 8), `Σ top8 = ${suma(r, 'p_top8')}`);
  assert.ok(cerca(suma(r, 'p_9_24'), 16));
  assert.ok(cerca(suma(r, 'p_eliminado'), 12));
  assert.ok(cerca(suma(r, 'p_octavos'), 16), `Σ octavos = ${suma(r, 'p_octavos')}`);
  assert.ok(cerca(suma(r, 'p_cuartos'), 8));
  assert.ok(cerca(suma(r, 'p_semis'), 4));
  assert.ok(cerca(suma(r, 'p_final'), 2));
  assert.ok(cerca(suma(r, 'p_campeon'), 1));
  for (const e of r.equipos) {
    assert.equal(e.dist_posicion.length, 36);
    assert.ok(cerca(e.dist_posicion.reduce((a, b) => a + b, 0), 1));
    // Monotonía por etapa (un equipo del playoff puede ser campeón: P(campeón) no está acotada por P(top 8))
    assert.ok(e.p_octavos >= e.p_cuartos && e.p_cuartos >= e.p_semis && e.p_semis >= e.p_final
      && e.p_final >= e.p_campeon && e.p_octavos >= e.p_top8 - 1e-12);
  }
  for (let p = 0; p < 36; p++) assert.ok(cerca(r.equipos.reduce((a, e) => a + e.dist_posicion[p], 0), 1));
  assert.equal(r.n_torneos, n);
}

test("Montecarlo desde 'hoy': Σ P(top 8) = 8, Σ P(octavos) = 16, Σ P(campeón) = 1 y esquema §4", () => {
  const r = simular(params, cal, { n: 3000, semilla: 2026 });
  chequearSumas(r, 3000);
  assert.equal(r.s_sorteos, 200); assert.equal(r.m_por_sorteo, 15);
  // Bloque de chequeos (MODELO §7.5): sumas y goles a 90' de los 36 partidos de liga simulados.
  assert.ok(cerca(r.chequeos.suma_p_top8, 8) && cerca(r.chequeos.suma_p_campeon, 1) && cerca(r.chequeos.suma_p_octavos, 16));
  assert.equal(r.chequeos.n_partidos_simulados, 36 * 3000);
  const lam = r.partidos.reduce((a, p) => a + p.lambda_l + p.lambda_v, 0) / r.partidos.length;
  assert.ok(Math.abs(r.chequeos.goles_medios_simulados / lam - 1) < 0.05, `${r.chequeos.goles_medios_simulados} vs ${lam}`);
  assert.equal(r.partidos.length, 36); // jornadas 7 y 8 pendientes
  for (const p of r.partidos) {
    assert.ok(cerca(p.p_l + p.p_e + p.p_v, 1));
    assert.match(p.marcador_mas_probable, /^\d+-\d+$/);
    assert.ok(p.lambda_l > 0 && p.lambda_v > 0);
  }
  // Puntos esperados ≥ puntos reales ya sumados (6 jornadas jugadas)
  const jug = cal.partidos.filter((p) => p.estado === 'jugado');
  const reales = {};
  for (const p of jug) {
    reales[p.local] = (reales[p.local] ?? 0) + (p.gl > p.gv ? 3 : p.gl === p.gv ? 1 : 0);
    reales[p.visita] = (reales[p.visita] ?? 0) + (p.gv > p.gl ? 3 : p.gl === p.gv ? 1 : 0);
  }
  for (const e of r.equipos) {
    assert.ok(e.pts_esperados >= reales[e.id] - 1e-9 && e.pts_esperados <= reales[e.id] + 6 + 1e-9);
  }
});

test("Montecarlo desde 'cero' y sin covarianza: sumas y reproducibilidad por semilla", () => {
  const a = simular(params, cal, { n: 1500, semilla: 7, desde: 'cero' });
  chequearSumas(a, 1500);
  assert.equal(a.partidos.length, 144);
  const b = simular(params, cal, { n: 1500, semilla: 7, desde: 'cero' });
  assert.deepEqual(a.equipos, b.equipos);
  const c = simular(params, cal, { n: 1500, semilla: 8, desde: 'cero' });
  assert.notDeepEqual(a.equipos, c.equipos);
  const sinCov = simular({ ...params, cov: null }, cal, { n: 1000, semilla: 7 });
  assert.equal(sinCov.s_sorteos, 1); assert.equal(sinCov.m_por_sorteo, 1000);
  chequearSumas(sinCov, 1000);
});

test('goles medios simulados coherentes con la matriz (± error Montecarlo)', () => {
  // Sin incertidumbre: la media de goles de los partidos pendientes debe ser Σ E[x + y] de sus matrices.
  const ctx = _interno.prepararContexto(params, cal, { desde: 'hoy' });
  const est0 = _interno.estadoInicial(ctx);
  const mod = new _interno.Modelo(ctx.base);
  const rng = crearRNG(31);
  const pend = [];
  for (let k = 0; k < ctx.nL; k++) if (ctx.fgl[k] < 0) pend.push(k);
  let esperado = 0, varianza = 0;
  for (const k of pend) {
    const lg = mod.logLambdas(ctx.li[k], ctx.lv[k], false, ctx.base.elo);
    const m = matriz(Math.exp(lg[0]), Math.exp(lg[1]), ctx.base.rho);
    const [eL, eV] = golesEsperados(m);
    esperado += eL + eV;
    let e2 = 0;
    for (let x = 0; x < 11; x++) for (let y = 0; y < 11; y++) e2 += (x + y) ** 2 * m[x * 11 + y];
    varianza += e2 - (eL + eV) ** 2;
  }
  const n = 4000;
  let total = 0;
  for (let t = 0; t < n; t++) {
    const e = _interno.clonarEstado(est0);
    while (e.ronda < ctx.nJornadas) _interno.jugarRonda(ctx, mod, e, rng, null);
    for (const k of pend) total += e.gl[k] + e.gv[k];
  }
  const media = total / n, de = Math.sqrt(varianza / n);
  assert.ok(Math.abs(media - esperado) < 4 * de, `simulado ${media.toFixed(3)} vs matriz ${esperado.toFixed(3)} (±${de.toFixed(3)})`);
  console.log(`# goles por partido pendiente: simulado ${(media / pend.length).toFixed(4)} · matriz ${(esperado / pend.length).toFixed(4)}`);
});

test('instancia paso a paso desde hoy: rondas, partidos con eventos, llaves, estado y campeón', () => {
  const t = crear(params, cal, { semilla: 11, desde: 'hoy' });
  assert.equal(t.rondaActual, 'jornada_7');
  assert.equal(t.rondas.length, 17);
  const esperados = { jornada_7: 18, jornada_8: 18, playoff_ida: 8, playoff_vuelta: 8, octavos_ida: 8,
    octavos_vuelta: 8, cuartos_ida: 4, cuartos_vuelta: 4, semis_ida: 2, semis_vuelta: 2, final: 1 };
  let rondas = 0;
  while (!t.terminado()) {
    const r = t.siguiente();
    rondas++;
    assert.equal(r.partidos.length, esperados[r.ronda], r.ronda);
    for (const p of r.partidos) {
      const goles = p.gl + p.gv + (p.prorroga ? p.prorroga[0] + p.prorroga[1] : 0);
      assert.equal(p.eventos.length, goles);
      for (const ev of p.eventos) {
        assert.ok(ev.lado === 'home' || ev.lado === 'away');
        assert.ok(ev.minuto >= 1 && ev.minuto <= (p.prorroga ? 120 : 90));
      }
      if (p.penales) assert.ok(p.prorroga && p.penales[0] !== p.penales[1]);
    }
    if (r.ronda.endsWith('vuelta') || r.ronda === 'final') assert.equal(r.llaves.length, esperados[r.ronda]);
    if (r.ronda === 'jornada_8') {
      const e = t.estado();
      assert.equal(e.tablaFinal, true);
      assert.equal(e.cuadro.playoff.length, 8);
      assert.deepEqual(e.tabla.slice(0, 8).map((f) => f.zona), Array(8).fill('octavos'));
    }
  }
  assert.equal(rondas, 11);
  assert.equal(t.siguiente(), null);
  const e = t.estado();
  assert.ok(e.campeon);
  assert.equal(e.cuadro.final[0].ganador, e.campeon);
  assert.equal(e.equipos[e.campeon].alcance, 'campeon');
  assert.equal(e.historial.length, 11);
  assert.equal(e.tabla.length, 36);
  assert.equal(e.tabla.reduce((a, f) => a + f.pj, 0), 288);
  assert.ok(e.equipos[e.campeon].forma.length === 5 && e.equipos[e.campeon].ataque > 0);
  // Misma semilla → mismo torneo
  const t2 = crear(params, cal, { semilla: 11, desde: 'hoy' });
  while (!t2.terminado()) t2.siguiente();
  assert.equal(t2.estado().campeon, e.campeon);
  assert.deepEqual(t2.estado().cuadro, e.cuadro);
});

test('instantánea serializable → montecarloDesde con P por etapa; restaurar continúa igual', () => {
  const t = crear(params, cal, { semilla: 5, desde: 'hoy' });
  t.siguiente(); t.siguiente(); // jornadas 7 y 8 → tabla final y playoff sorteado
  const snap = JSON.parse(JSON.stringify(t.instantanea()));
  const r = montecarloDesde(snap, 2000, 9);
  chequearSumas(r, 2000);
  const tabla = t.estado().tabla;
  for (const f of tabla) {
    const e = r.equipos.find((x) => x.id === f.id);
    assert.equal(e.p_top8, f.pos <= 8 ? 1 : 0);
    assert.equal(e.dist_posicion[f.pos - 1], 1);
    if (f.pos > 24) assert.equal(e.p_campeon, 0);
    if (f.pos <= 8) assert.equal(e.p_octavos, 1);
  }
  assert.ok(cerca(Object.values(r.pCampeon).reduce((a, b) => a + b, 0), 1));
  // Partidos de la próxima ronda (ida del playoff) con 1X2
  assert.equal(r.partidos.filter((p) => p.fase === 'playoff' && p.pierna === 1).length, 8);
  // restaurar(): la continuación es idéntica a la de la instancia original
  const u = restaurar(snap);
  assert.equal(u.rondaActual, 'playoff_ida');
  for (let k = 0; k < 4; k++) assert.deepEqual(u.siguiente(), t.siguiente());
  // Al final del torneo: P(campeón) = 1 para el campeón
  while (!t.terminado()) t.siguiente();
  const fin = montecarloDesde(t.instantanea(), 50, 1);
  assert.equal(fin.pCampeon[t.estado().campeon], 1);
});

test('override de matriz por partido: delta en 2-1 → siempre 2-1 (y 1X2 del override en partidos)', () => {
  const objetivo = cal.partidos.find((p) => p.estado === 'pendiente' && p.jornada === 7);
  const delta = Array(121).fill(0); delta[2 * 11 + 1] = 1;
  const cal2 = { ...cal, partidos: cal.partidos.map((p) => (p.id === objetivo.id ? { ...p, matriz: delta } : p)) };
  for (let s = 1; s <= 30; s++) {
    const t = crear(params, cal2, { semilla: s, desde: 'hoy' });
    const r = t.siguiente();
    const p = r.partidos.find((q) => q.id === objetivo.id);
    assert.deepEqual([p.gl, p.gv], [2, 1]);
  }
  const r = simular(params, cal2, { n: 200, semilla: 1 });
  const p = r.partidos.find((q) => q.id === objetivo.id);
  assert.deepEqual([p.p_l, p.p_e, p.p_v, p.marcador_mas_probable], [1, 0, 0, '2-1']);
  // Condicionar a "gana la visita": ceros en las celdas x ≥ y → el local nunca gana ni empata
  const m = matriz(1.4, 1.1, 0);
  const soloV = Array.from(m, (v, k) => (Math.floor(k / 11) < k % 11 ? v : 0));
  const cal3 = { ...cal, partidos: cal.partidos.map((q) => (q.id === objetivo.id ? { ...q, matriz: soloV } : q)) };
  for (let s = 1; s <= 20; s++) {
    const q = crear(params, cal3, { semilla: s }).siguiente().partidos.find((x) => x.id === objetivo.id);
    assert.ok(q.gv > q.gl);
  }
  assert.throws(() => simular(params, { ...cal, partidos: cal.partidos.map((q) => (q.id === objetivo.id ? { ...q, matriz: [1, 2] } : q)) }, { n: 1 }), /121/);
});

test('racha K_sim (MODELO §7.6): el Elo cambia solo con partidos simulados, Σ cambios = 0, y con γ = 0 no altera λ', () => {
  const pg = { ...params, gamma: 0.1 };
  const t = crear(pg, cal, { semilla: 3, kSim: 20, desde: 'hoy' });
  const antes = t.estado().elo;
  assert.deepEqual(antes, Object.fromEntries(Object.entries(pg.equipos).map(([id, e]) => [id, e.elo])));
  t.siguiente();
  const despues = t.estado().elo;
  const dif = Object.keys(antes).map((id) => despues[id] - antes[id]);
  assert.ok(Math.abs(dif.reduce((a, b) => a + b, 0)) < 1e-9);
  assert.ok(dif.some((d) => Math.abs(d) > 1));
  // Montecarlo con Elo dinámico (sin caché) mantiene las sumas
  chequearSumas(simular(pg, cal, { n: 600, semilla: 4, kSim: 20 }), 600);
  // Con γ = 0 la racha no cambia los resultados del Montecarlo
  const a = simular(params, cal, { n: 800, semilla: 4, kSim: 0 });
  const b = simular(params, cal, { n: 800, semilla: 4, kSim: 25 });
  assert.deepEqual(a.equipos.map((e) => e.p_campeon), b.equipos.map((e) => e.p_campeon));
});

test("orden de vuelta por sorteo (reglas 2024-25) y desde una fecha", () => {
  const r = simular(params, cal, { n: 500, semilla: 2, ordenVuelta: 'sorteo' });
  chequearSumas(r, 500);
  const r2 = simular(params, cal, { n: 500, semilla: 2, desde: '2026-10-01' }); // en el fixture solo la jornada 1 (8–10 sep)
  chequearSumas(r2, 500);
  const fijos = cal.partidos.filter((p) => p.estado === 'jugado' && p.fecha < '2026-10-01').length;
  assert.equal(fijos, 18);
  assert.equal(r2.partidos.length, 144 - fijos);
  assert.throws(() => simular(params, cal, { n: 1, desde: 'ayer' }), /desde/);
});

test('rendimiento: 10 000 torneos UCL desde hoy < 1.5 s y 2 000 < 300 ms (mediana de 3, un hilo)', () => {
  simular(params, cal, { n: 2000, semilla: 1 }); // calentamiento del JIT
  const m10 = mediana(() => simular(params, cal, { n: 10000, semilla: 2026 }));
  const m2 = mediana(() => simular(params, cal, { n: 2000, semilla: 2026 }));
  console.log(`# 10 000 torneos: mediana ${m10.mediana.toFixed(0)} ms ${JSON.stringify(m10.tiempos.map(Math.round))}`);
  console.log(`# 2 000 torneos: mediana ${m2.mediana.toFixed(0)} ms ${JSON.stringify(m2.tiempos.map(Math.round))}`);
  assert.ok(m10.mediana < 1500, `10 000 torneos en ${m10.mediana} ms`);
  assert.ok(m2.mediana < 300, `2 000 torneos en ${m2.mediana} ms`);
});

test('params sintéticos sobre otro calendario (2024-25 desde cero): funciona con cualquier params del esquema', () => {
  const c = fixture('calendario_ucl_2024-25.json');
  const p = paramsSinteticos(c, { semilla: 4 });
  const r = simular(p, c, { n: 1000, semilla: 3, desde: 'cero' });
  chequearSumas(r, 1000);
  assert.throws(() => simular(params, c, { n: 1 }), /faltan en los params/);
});
