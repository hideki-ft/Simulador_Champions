// torneoMundial.js (MODELO §7.2): cuadros de 32 y 48, mejores terceros, desempates FIFA, localía de
// anfitriones, override de matriz, instancia paso a paso y rendimiento. Params SINTÉTICOS (tests).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import {
  simular, crear, restaurar, montecarloDesde, ordenarGrupo, asignacionTerceros, PLAZAS_3, DIECISEISAVOS_48,
  _interno,
} from '../torneoMundial.js';
import { crearRNG } from '../rng.js';
import { paramsSinteticos, mediana } from './ayudas.mjs';

const LETRAS = 'ABCDEFGHIJKL';
const suma = (r, k) => r.equipos.reduce((a, e) => a + e[k], 0);
const cerca = (x, y, tol = 1e-9) => Math.abs(x - y) < tol;
const par = (x, y) => [x, y].sort().join('|');

function chequearSumas(r, n) {
  const nGr = r.formato === 48 ? 12 : 8;
  assert.equal(r.n_torneos, n);
  for (let q = 0; q < 4; q++) assert.ok(cerca(r.equipos.reduce((a, e) => a + e.dist_posicion[q], 0), nGr));
  if (r.formato === 48) {
    assert.ok(cerca(suma(r, 'p_dieciseisavos'), 32), `Σ dieciseisavos = ${suma(r, 'p_dieciseisavos')}`);
    assert.ok(cerca(suma(r, 'p_mejor_tercero'), 8));
  }
  assert.ok(cerca(suma(r, 'p_octavos'), 16), `Σ octavos = ${suma(r, 'p_octavos')}`);
  assert.ok(cerca(suma(r, 'p_cuartos'), 8));
  assert.ok(cerca(suma(r, 'p_semis'), 4));
  assert.ok(cerca(suma(r, 'p_final'), 2));
  assert.ok(cerca(suma(r, 'p_campeon'), 1));
  assert.ok(cerca(r.chequeos.suma_p_campeon, 1) && cerca(r.chequeos.suma_p_octavos, 16));
  for (const e of r.equipos) {
    assert.ok(cerca(e.dist_posicion.reduce((a, b) => a + b, 0), 1));
    const pasa = r.formato === 48 ? e.p_dieciseisavos : 1;
    assert.ok(pasa >= e.p_octavos && e.p_octavos >= e.p_cuartos && e.p_cuartos >= e.p_semis
      && e.p_semis >= e.p_final && e.p_final >= e.p_campeon);
  }
}

/** Torneo sintético de 48 con anfitriones MEX (A1), CAN (B1) y USA (D1). */
function torneo48() {
  const grupos = {};
  for (let q = 0; q < 12; q++) {
    grupos[LETRAS[q]] = [0, 1, 2, 3].map((r) => ({ '0,0': 'mex', '1,0': 'can', '3,0': 'usa' })[`${q},${r}`]
      ?? `${LETRAS[q].toLowerCase()}${r + 1}`);
  }
  return { formato: 48, grupos, anfitriones: ['mex', 'usa', 'can'], partidos: [] };
}
const ids = (t) => Object.values(t.grupos).flat();

// ── Estructura del cuadro de 48 ───────────────────────────────────────────────────────────────

test('48: cada 1.º y 2.º de grupo tiene una plaza y hay 8 plazas de terceros', () => {
  const plazas = DIECISEISAVOS_48.flatMap(([, x, y]) => [x, y]);
  for (const g of LETRAS) for (const r of ['1', '2']) assert.equal(plazas.filter((p) => p === r + g).length, 1, r + g);
  assert.equal(plazas.filter((p) => p[0] === '3').length, 8);
  assert.equal(PLAZAS_3.length, 8);
  assert.deepEqual(DIECISEISAVOS_48.map((p) => p[0]).sort((a, b) => a - b), Array.from({ length: 16 }, (_, k) => 73 + k));
});

test('48: las 495 combinaciones de terceros tienen asignación válida (sin repetir, grupo elegible)', () => {
  let n = 0;
  for (let m = 0; m < 4096; m++) {
    let bits = 0;
    for (let x = m; x; x &= x - 1) bits++;
    if (bits !== 8) continue;
    n++;
    const a = asignacionTerceros(m);
    assert.ok(a, `sin asignación para ${m.toString(2)}`);
    let usados = 0;
    a.forEach((g, s) => {
      const b = 1 << g;
      assert.ok(m & b, 'grupo que no clasificó');
      assert.ok(PLAZAS_3[s].elegibles & b, 'grupo no elegible para la plaza');
      assert.ok(!(usados & b), 'tercero repetido');
      usados |= b;
    });
  }
  assert.equal(n, 495);
});

// ── Desempates FIFA con grupos armados a mano ────────────────────────────────────────────────

/** Torneo de 32 cuyo grupo A tiene los resultados dados ([local, visita, gl, gv] con a, b, c, d). */
function grupoA(resultados) {
  const grupos = {};
  for (let q = 0; q < 8; q++) grupos[LETRAS[q]] = [0, 1, 2, 3].map((r) => (q === 0 ? 'abcd'[r] : `${LETRAS[q].toLowerCase()}${r + 1}`));
  const partidos = resultados.map(([l, v, gl, gv], k) => ({
    id: `A-${k}`, fase: 'grupos', grupo: 'A', fecha: `2018-06-${String(14 + k).padStart(2, '0')}`, local: l, visita: v,
    estado: 'jugado', gl, gv,
  }));
  const torneo = { formato: 32, grupos, anfitriones: [], partidos };
  return { torneo, params: paramsSinteticos(ids(torneo), { competicion: 'MUNDIAL' }) };
}
function ordenA(resultados, desempates, rng = null) {
  const { torneo, params } = grupoA(resultados);
  const ctx = _interno.prepararContexto(params, torneo, { desde: 'hoy', desempates });
  const out = new Int16Array(4);
  ordenarGrupo(ctx, 0, ctx.fgl, ctx.fgv, rng, out, 0);
  return Array.from(out, (t) => ctx.ids[t]).join('');
}

test('desempates: 2018 desempata por DG general; 2026 por el partido directo', () => {
  // a y b con 4 puntos: a le ganó a b, pero b tiene mejor DG general.
  const res = [['a', 'b', 1, 0], ['c', 'a', 3, 0], ['a', 'd', 0, 0], ['b', 'c', 4, 0], ['b', 'd', 0, 0], ['c', 'd', 1, 0]];
  assert.equal(ordenA(res, 'fifa2018'), 'cbad');
  assert.equal(ordenA(res, 'fifa2026'), 'cabd');
});

test('desempates 2026: se reaplica el directo a los que siguen empatados y luego DG general', () => {
  // a, b y c con 5 puntos y empates entre ellos; en el mini-grupo a y c (GF 3) superan a b (GF 2);
  // reaplicado a a–c (2-2) siguen iguales → DG general: c (+3) sobre a (+1).
  // Con 2018: DG general b (+4, GF 6), c (+3, GF 6), a (+1).
  const res = [['a', 'b', 1, 1], ['b', 'c', 1, 1], ['a', 'c', 2, 2], ['a', 'd', 1, 0], ['b', 'd', 4, 0], ['c', 'd', 3, 0]];
  assert.equal(ordenA(res, 'fifa2026'), 'cabd');
  assert.equal(ordenA(res, 'fifa2018'), 'bcad');
});

test('desempates: empate total → sorteo (determinista con la semilla; sin rng queda el orden del sorteo)', () => {
  // a y b idénticos en todo (empataron entre sí) → sorteo
  const res = [['a', 'b', 1, 1], ['a', 'c', 1, 0], ['b', 'c', 1, 0], ['d', 'a', 0, 1], ['d', 'b', 0, 1], ['c', 'd', 2, 0]];
  for (const reglas of ['fifa2018', 'fifa2026']) {
    assert.equal(ordenA(res, reglas), 'abcd');
    const vistos = new Set();
    for (let s = 0; s < 30; s++) vistos.add(ordenA(res, reglas, crearRNG(s)));
    assert.deepEqual([...vistos].sort(), ['abcd', 'bacd']);
    assert.equal(ordenA(res, reglas, crearRNG(7)), ordenA(res, reglas, crearRNG(7)));
  }
});

// ── Cuadros reales de 2018 y 2022 (formato 32) ───────────────────────────────────────────────
// Grupos en el orden final real; los resultados de grupo son INVENTADOS para reproducir ese orden
// (1.º gana todo 1-0, 2.º gana dos, 3.º gana uno). Los de eliminación directa son los reales:
// [local, visita, gl, gv, gl120, gv120, pen_l, pen_v].
const REAL = {
  2018: {
    anfitrion: 'rus', campeon: 'fra',
    grupos: ['uru rus ksa egy', 'esp por irn mar', 'fra den per aus', 'cro arg nga isl', 'bra sui srb crc',
      'swe mex kor ger', 'bel eng tun pan', 'col jpn sen pol'],
    octavos: [['uru', 'por', 2, 1], ['fra', 'arg', 4, 3], ['bra', 'mex', 2, 0], ['bel', 'jpn', 3, 2],
      ['esp', 'rus', 1, 1, 1, 1, 3, 4], ['cro', 'den', 1, 1, 1, 1, 3, 2], ['swe', 'sui', 1, 0], ['col', 'eng', 1, 1, 1, 1, 3, 4]],
    cuartos: [['uru', 'fra', 0, 2], ['bra', 'bel', 1, 2], ['rus', 'cro', 1, 1, 2, 2, 3, 4], ['swe', 'eng', 0, 2]],
    semis: [['fra', 'bel', 1, 0], ['cro', 'eng', 1, 1, 2, 1]],
    final: [['fra', 'cro', 4, 2]],
  },
  2022: {
    anfitrion: 'qat', campeon: 'arg',
    grupos: ['ned sen ecu qat', 'eng usa irn wal', 'arg pol mex ksa', 'fra aus tun den', 'jpn esp ger crc',
      'mar cro bel can', 'bra sui cmr srb', 'por kor uru gha'],
    octavos: [['ned', 'usa', 3, 1], ['arg', 'aus', 2, 1], ['jpn', 'cro', 1, 1, 1, 1, 1, 3], ['bra', 'kor', 4, 1],
      ['eng', 'sen', 3, 0], ['fra', 'pol', 3, 1], ['mar', 'esp', 0, 0, 0, 0, 3, 0], ['por', 'sui', 6, 1]],
    cuartos: [['cro', 'bra', 0, 0, 1, 1, 4, 2], ['ned', 'arg', 2, 2, 2, 2, 3, 4], ['mar', 'por', 1, 0], ['eng', 'fra', 1, 2]],
    semis: [['arg', 'cro', 3, 0], ['fra', 'mar', 2, 0]],
    final: [['arg', 'fra', 2, 2, 3, 3, 4, 2]],
  },
};

function torneoReal(anio, { conEliminatorias = true } = {}) {
  const d = REAL[anio], grupos = {}, partidos = [];
  d.grupos.forEach((s, q) => {
    const [w, r, t, f] = s.split(' ');
    grupos[LETRAS[q]] = [w, r, t, f];
    [[w, r], [t, f], [w, t], [r, f], [w, f], [r, t]].forEach(([l, v], k) => partidos.push({
      id: `${anio}-${LETRAS[q]}${k}`, fase: 'grupos', grupo: LETRAS[q], fecha: `${anio}-06-${String(14 + k).padStart(2, '0')}`,
      local: l, visita: v, pais_sede: d.anfitrion.toUpperCase(), estado: 'jugado', gl: 1, gv: 0,
    }));
  });
  if (conEliminatorias) {
    for (const fase of ['octavos', 'cuartos', 'semis', 'final']) {
      d[fase].forEach(([l, v, gl, gv, gl120 = null, gv120 = null, pl = null, pv = null], k) => partidos.push({
        id: `${anio}-${fase}-${k}`, fase, fecha: `${anio}-07-0${k}`, local: l, visita: v, pais_sede: d.anfitrion.toUpperCase(),
        estado: 'jugado', gl, gv, gl120, gv120, pen_l: pl, pen_v: pv,
      }));
    }
  }
  return { formato: 32, grupos, anfitriones: [d.anfitrion], partidos };
}

for (const anio of [2018, 2022]) {
  test(`32: el cuadro reproduce el Mundial ${anio} real desde 'hoy' (sin avisos, campeón real)`, () => {
    const torneo = torneoReal(anio);
    const params = paramsSinteticos(ids(torneo), { semilla: 2, competicion: 'MUNDIAL' });
    const r = simular(params, torneo, { n: 200, semilla: 3, desde: 'hoy' });
    assert.deepEqual(r.avisos, []);
    assert.equal(r.partidos.length, 0);
    const e = Object.fromEntries(r.equipos.map((x) => [x.id, x]));
    assert.equal(e[REAL[anio].campeon].p_campeon, 1);
    for (const x of r.equipos) for (const k of ['p_octavos', 'p_cuartos', 'p_semis', 'p_final', 'p_campeon']) {
      assert.ok(x[k] === 0 || x[k] === 1, `${x.id} ${k} = ${x[k]}`);
    }
    const inst = crear(params, torneo, { semilla: 1, desde: 'hoy' });
    assert.equal(inst.terminado(), true);
    const est = inst.estado();
    assert.equal(est.campeon, REAL[anio].campeon);
    for (const f of ['octavos', 'cuartos', 'semis']) {
      assert.deepEqual(new Set(est.cuadro[f].map((l) => par(l.a, l.b))), new Set(REAL[anio][f].map(([l, v]) => par(l, v))));
    }
  });

  test(`32: con los grupos de ${anio} jugados, los octavos simulados son los reales (1A-2B, 1C-2D, …)`, () => {
    const torneo = torneoReal(anio, { conEliminatorias: false });
    const params = paramsSinteticos(ids(torneo), { semilla: 2, competicion: 'MUNDIAL' });
    const inst = crear(params, torneo, { semilla: 1, desde: 'hoy' });
    assert.equal(inst.rondaActual, 'octavos');
    assert.deepEqual(inst.estado().cuadro.octavos.map((l) => par(l.a, l.b)), REAL[anio].octavos.map(([l, v]) => par(l, v)));
    // Un solo anfitrión: todo el torneo en su país → los cruces del anfitrión tienen localía.
    for (const l of inst.estado().cuadro.octavos) {
      const tieneAnf = l.a === REAL[anio].anfitrion || l.b === REAL[anio].anfitrion;
      assert.equal(l.neutral, !tieneAnf);
      if (tieneAnf) assert.equal(l.localia, REAL[anio].anfitrion);
    }
    const r = simular(params, torneo, { n: 500, semilla: 4 });
    chequearSumas(r, 500);
    assert.deepEqual(r.avisos, []);
  });
}

test('localía: el anfitrión de visita en su país juega con h (se simula dado vuelta)', () => {
  const torneo = torneoReal(2018, { conEliminatorias: false });
  const p = torneo.partidos.find((x) => x.visita === 'rus');
  assert.ok(p);
  const params = paramsSinteticos(ids(torneo), { competicion: 'MUNDIAL' });
  const ctx = _interno.prepararContexto(params, torneo, { desde: 'cero' });
  const k = [...ctx.idsG].indexOf(p.id);
  assert.equal(ctx.vent[k], 2);
  const otro = [...ctx.idsG].findIndex((id, x) => ctx.ids[ctx.li[x]] !== 'rus' && ctx.ids[ctx.lv[x]] !== 'rus');
  assert.equal(ctx.vent[otro], 0);
});

// ── Formato 48 ────────────────────────────────────────────────────────────────────────────────

test('48 desde cero: Σ P(dieciseisavos) = 32, Σ P(mejor tercero) = 8, Σ P(octavos) = 16, Σ P(campeón) = 1', () => {
  const torneo = torneo48();
  const params = paramsSinteticos(ids(torneo), { semilla: 5, competicion: 'MUNDIAL' });
  const r = simular(params, torneo, { n: 3000, semilla: 2026, desde: 'cero' });
  chequearSumas(r, 3000);
  assert.equal(r.competicion, 'MUNDIAL'); assert.equal(r.formato, 48);
  assert.equal(r.partidos.length, 72);
  assert.equal(r.chequeos.n_partidos_simulados, 72 * 3000);
  const lam = r.partidos.reduce((a, p) => a + p.lambda_l + p.lambda_v, 0) / 72;
  assert.ok(Math.abs(r.chequeos.goles_medios_simulados / lam - 1) < 0.05, `${r.chequeos.goles_medios_simulados} vs ${lam}`);
  assert.deepEqual(r.avisos, []);
  // determinismo con la semilla; params.torneo por defecto
  const r2 = simular({ ...params, torneo }, { n: 3000, semilla: 2026, desde: 'cero' });
  assert.deepEqual(r2.equipos, r.equipos);
});

test('48 con grupos jugados: terceros y dieciseisavos del calendario, localía de MEX/CAN/USA por sede', () => {
  const torneo = torneo48();
  // Resultados inventados: 1.º gana todo, 2.º gana dos, 3.º gana uno (3-0 en A–H, 1-0 en I–L).
  const tablas = {};
  for (const [g, [w, r, t, f]] of Object.entries(torneo.grupos)) {
    tablas[g] = [w, r, t, f];
    const gT = 'ABCDEFGH'.includes(g) ? 3 : 1;
    [[w, r, 1, 0], [t, f, gT, 0], [w, t, 1, 0], [r, f, 1, 0], [w, f, 1, 0], [r, t, 1, 0]].forEach(([l, v, gl, gv], k) => {
      torneo.partidos.push({ id: `${g}${k}`, fase: 'grupos', grupo: g, fecha: `2026-06-${11 + k}`, local: l, visita: v,
        estado: 'jugado', gl, gv });
    });
  }
  // Todas las asignaciones válidas de los terceros de A–H; el calendario usa una distinta a la aproximada.
  const mask = 0xff, validas = [];
  const buscar = (s, libres, acc) => {
    if (s === 8) { validas.push(acc.slice()); return; }
    for (let g = 0; g < 12; g++) {
      if ((libres & (1 << g)) && (PLAZAS_3[s].elegibles & (1 << g))) { acc[s] = g; buscar(s + 1, libres & ~(1 << g), acc); }
    }
  };
  buscar(0, mask, []);
  const aprox = Array.from(asignacionTerceros(mask));
  const elegida = validas.find((v) => v.join() !== aprox.join());
  assert.ok(elegida, 'hay más de una asignación válida');
  const plaza = (c, s3) => (c[0] === '3' ? tablas[LETRAS[elegida[s3]]][2] : tablas[c[1]][Number(c[0]) - 1]);
  const r32 = DIECISEISAVOS_48.map(([num, x, y]) => {
    const s3 = PLAZAS_3.findIndex((p) => p.cod === y);
    return { id: `m${num}`, fase: 'dieciseisavos', fecha: '2026-06-30', local: plaza(x), visita: plaza(y, s3), estado: 'pendiente' };
  });
  torneo.partidos.push(...r32);
  const params = paramsSinteticos(ids(torneo), { semilla: 6, competicion: 'MUNDIAL' });
  const r = simular(params, torneo, { n: 300, semilla: 1, desde: 'hoy' });
  assert.deepEqual(r.avisos, []);
  chequearSumas(r, 300);
  const pasan = new Set(r32.flatMap((p) => [p.local, p.visita]));
  for (const e of r.equipos) assert.equal(e.p_dieciseisavos, pasan.has(e.id) ? 1 : 0);
  assert.equal(r.partidos.length, 16);
  const inst = crear(params, torneo, { semilla: 2, desde: 'hoy' });
  assert.equal(inst.rondaActual, 'dieciseisavos');
  const est = inst.estado();
  assert.deepEqual(est.cuadro.dieciseisavos.map((l) => par(l.a, l.b)), r32.map((p) => par(p.local, p.visita)));
  assert.equal(est.terceros.length, 12);
  assert.deepEqual(est.terceros.filter((x) => x.clasifica).map((x) => x.grupo).sort().join(''), 'ABCDEFGH');
  // Sedes del cuadro FIFA 2026: 1A en Ciudad de México (79), 1B en Vancouver (85), 1D en EE. UU. (81).
  const de = (id) => est.cuadro.dieciseisavos.find((l) => l.a === id || l.b === id);
  assert.equal(de('mex').localia, 'mex');
  assert.equal(de('can').localia, 'can');
  assert.equal(de('usa').localia, 'usa');
  assert.equal(de('b2').neutral, true); // 73: 2A v 2B en Los Ángeles
  // Partido de grupo de un anfitrión sin pais_sede en el calendario: en su país.
  const ctx = _interno.prepararContexto(params, torneo, { desde: 'hoy' });
  for (let k = 0; k < ctx.nG; k++) {
    const anf = ['mex', 'can', 'usa'].find((h) => ctx.ids[ctx.li[k]] === h || ctx.ids[ctx.lv[k]] === h);
    assert.equal(ctx.vent[k] !== 0, !!anf);
  }
});

test('override de matriz en un partido de grupo: delta en 2-1 → siempre 2-1', () => {
  const torneo = torneo48();
  const m = new Array(121).fill(0); m[2 * 11 + 1] = 1;
  torneo.partidos.push({ id: 'fijado', fase: 'grupos', grupo: 'C', local: 'c3', visita: 'c1', estado: 'pendiente', matriz: m });
  const params = paramsSinteticos(ids(torneo), { semilla: 7, competicion: 'MUNDIAL' });
  for (let s = 0; s < 25; s++) {
    const inst = crear(params, torneo, { semilla: s, desde: 'cero' });
    let p = null;
    while (!p) p = inst.siguiente().partidos.find((x) => x.id === 'fijado') ?? null;
    assert.equal(p.gl, 2); assert.equal(p.gv, 1);
  }
  const r = simular(params, torneo, { n: 200, semilla: 1, desde: 'cero' });
  const f = r.partidos.find((p) => p.id === 'fijado');
  assert.equal(f.p_l, 1); assert.equal(f.marcador_mas_probable, '2-1');
});

test('instancia paso a paso: rondas, instantánea, restaurar y montecarloDesde con todas las etapas', () => {
  const torneo = torneo48();
  const params = paramsSinteticos(ids(torneo), { semilla: 8, competicion: 'MUNDIAL' });
  const inst = crear(params, torneo, { semilla: 11, desde: 'cero' });
  assert.deepEqual(inst.rondas, ['grupos_1', 'grupos_2', 'grupos_3', 'dieciseisavos', 'octavos', 'cuartos', 'semis', 'final']);
  const r1 = inst.siguiente();
  assert.equal(r1.ronda, 'grupos_1'); assert.equal(r1.partidos.length, 24);
  for (const p of r1.partidos) assert.equal(p.eventos.length, p.gl + p.gv);
  inst.siguiente(); inst.siguiente();
  const e3 = inst.estado();
  assert.equal(e3.tablaFinal, true);
  assert.equal(Object.keys(e3.grupos).length, 12);
  assert.equal(e3.terceros.filter((x) => x.clasifica).length, 8);
  assert.equal(e3.cuadro.dieciseisavos.length, 16);
  const foto = JSON.parse(JSON.stringify(inst.instantanea()));
  const copia = restaurar(foto);
  while (!inst.terminado()) {
    const a = inst.siguiente(), b = copia.siguiente();
    assert.deepEqual(b, a);
  }
  assert.equal(copia.estado().campeon, inst.estado().campeon);
  const ko = inst.estado().cuadro.final[0];
  assert.ok(ko.ganador === ko.a || ko.ganador === ko.b);
  const mc = montecarloDesde(foto, 1000, 5);
  chequearSumas(mc, 1000);
  const enCuadro = new Set(e3.cuadro.dieciseisavos.flatMap((l) => [l.a, l.b]));
  for (const e of mc.equipos) assert.equal(e.p_dieciseisavos, enCuadro.has(e.id) ? 1 : 0);
  assert.equal(mc.chequeos.n_partidos_simulados, 0);
});

test('racha K_sim: el Elo cambia dentro de la instancia solo si K_sim > 0', () => {
  const torneo = torneo48();
  const params = paramsSinteticos(ids(torneo), { semilla: 9, competicion: 'MUNDIAL' });
  for (const kSim of [0, 20]) {
    const inst = crear(params, torneo, { semilla: 3, desde: 'cero', kSim });
    const e0 = inst.estado().elo;
    inst.siguiente();
    const e1 = inst.estado().elo;
    const cambia = Object.keys(e0).some((id) => e0[id] !== e1[id]);
    assert.equal(cambia, kSim > 0);
  }
});

test('rendimiento Mundial 48: 2 000 torneos < 300 ms y 10 000 < 1.5 s (mediana de 3, un hilo)', () => {
  const torneo = torneo48();
  const params = paramsSinteticos(ids(torneo), { semilla: 10, competicion: 'MUNDIAL' });
  simular(params, torneo, { n: 2000, semilla: 1, desde: 'cero' }); // calentamiento
  const m2 = mediana(() => simular(params, torneo, { n: 2000, semilla: 2026, desde: 'cero' }));
  const m10 = mediana(() => simular(params, torneo, { n: 10000, semilla: 2026, desde: 'cero' }));
  console.log(`# Mundial 48, 2 000 torneos: mediana ${m2.mediana.toFixed(0)} ms ${JSON.stringify(m2.tiempos.map(Math.round))}`);
  console.log(`# Mundial 48, 10 000 torneos: mediana ${m10.mediana.toFixed(0)} ms ${JSON.stringify(m10.tiempos.map(Math.round))}`);
  assert.ok(m2.mediana < 300, `2 000 torneos en ${m2.mediana} ms`);
  assert.ok(m10.mediana < 1500, `10 000 torneos en ${m10.mediana} ms`);
});

// ── Archivos de params del Mundial (los entrega el pipeline; si no están, se salta) ──────────

const RUTAS = ['params_mundial.json', 'backtest/params_mundial_2018.json', 'backtest/params_mundial_2022.json',
  'backtest/params_mundial_2026.json'].map((n) => new URL(`../../public/data/${n}`, import.meta.url));
for (const ruta of RUTAS) {
  test(`params reales ${ruta.pathname.split('/').pop()}: simula con params.torneo`, { skip: !existsSync(ruta) }, () => {
    const params = JSON.parse(readFileSync(ruta, 'utf8'));
    const r = simular(params, { n: 500, semilla: 1 });
    chequearSumas(r, 500);
    const rc = simular(params, { n: 500, semilla: 1, desde: 'cero' });
    chequearSumas(rc, 500);
  });
}
