// Validación del cuadro UCL (MODELO §7.1) con las temporadas completas 2024-25 y 2025-26:
// con la tabla final real (Art. 18.01) los emparejamientos reales de playoff, octavos, cuartos y
// semis deben ser compatibles con la lógica implementada en torneoUCL.js.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ordenarTabla, simular, crear } from '../torneoUCL.js';
import { definirLlave } from '../partido.js';
import { crearRNG } from '../rng.js';
import { fixture, paramsSinteticos } from './ayudas.mjs';

const CAMPEON = { '2024-25': 'paris-saint-germain', '2025-26': 'paris-saint-germain' };

/** Llaves reales de una fase: { equipos: [x, y], ida, vuelta } (ids). */
function llavesReales(cal, fase) {
  const m = new Map();
  for (const p of cal.partidos.filter((q) => q.fase === fase)) {
    const k = [p.local, p.visita].sort().join('|');
    if (!m.has(k)) m.set(k, {});
    m.get(k)[p.pierna] = p;
  }
  return [...m.values()];
}

/** Ganador real de una llave ida/vuelta (global a 90', prórroga y penales de la vuelta). */
function ganadorReal(ll) {
  const ida = ll[1], vta = ll[2];
  const real = { prorroga: vta.gl120 != null ? [vta.gl120 - vta.gl, vta.gv120 - vta.gv] : [0, 0],
    penales: vta.pen_l != null ? [vta.pen_l, vta.pen_v] : null };
  const r = definirLlave([ida.gl, ida.gv], [vta.gl, vta.gv], 1, 1, crearRNG(1), { real });
  return r.ganador === 0 ? ida.local : vta.local;
}

const OPCIONES = [];
for (const x of [7, 8]) for (const y of [3, 4]) for (const z of [5, 6]) OPCIONES.push([1, x, y, z, 2, 15 - x, 7 - y, 11 - z]);

for (const temporada of ['2024-25', '2025-26']) {
  test(`cuadro real ${temporada}: playoff, octavos, cuartos y semis compatibles con la lógica`, () => {
    const cal = fixture(`calendario_ucl_${temporada}.json`);
    const ids = cal.equipos.map((e) => e.id), ix = new Map(ids.map((id, i) => [id, i]));
    const liga = cal.partidos.filter((p) => p.fase === 'liga');
    assert.equal(liga.length, 144);
    const arr = (f) => Int16Array.from(liga.map(f));
    const t1 = ordenarTabla(36, arr((p) => ix.get(p.local)), arr((p) => ix.get(p.visita)), arr((p) => p.gl), arr((p) => p.gv),
      { completo: true, rng: crearRNG(1) });
    const t2 = ordenarTabla(36, arr((p) => ix.get(p.local)), arr((p) => ix.get(p.visita)), arr((p) => p.gl), arr((p) => p.gv),
      { completo: true, rng: crearRNG(99) });
    assert.deepEqual(Array.from(t1.orden), Array.from(t2.orden), 'la tabla final no depende del sorteo');
    const pos = new Map(Array.from(t1.orden).map((t, k) => [ids[t], k + 1]));

    // Playoff: {9+2g, 10+2g} v {23−2g, 24−2g}; vuelta en casa del mejor clasificado
    const po = llavesReales(cal, 'playoff');
    assert.equal(po.length, 8);
    const grupoDe = new Map(); // ganador del playoff → g
    for (const ll of po) {
      const [p, q] = [pos.get(ll[1].local), pos.get(ll[1].visita)].sort((x, y) => x - y);
      const g = Math.floor((p - 9) / 2);
      assert.ok(p >= 9 && p <= 16, `cabeza de serie ${p}`);
      assert.ok(q === 23 - 2 * g || q === 24 - 2 * g, `playoff ${p} v ${q}`);
      assert.equal(pos.get(ll[2].local), p, 'vuelta en casa del mejor clasificado');
      grupoDe.set(ganadorReal(ll), g);
    }

    // Octavos: ganadores del grupo g contra {7−2g, 8−2g}; vuelta en casa del top 8
    const oc = llavesReales(cal, 'octavos');
    assert.equal(oc.length, 8);
    const linea = new Map(), posKO = new Map();
    for (const ll of oc) {
      const equipos = [ll[1].local, ll[1].visita];
      const cabeza = equipos.find((e) => pos.get(e) <= 8), otro = equipos.find((e) => e !== cabeza);
      const s = pos.get(cabeza), g = grupoDe.get(otro);
      assert.ok(g !== undefined, `${otro} debe venir del playoff`);
      assert.ok(s === 7 - 2 * g || s === 8 - 2 * g, `octavos: cabeza ${s} contra grupo ${g}`);
      assert.equal(ll[2].local, cabeza, 'vuelta de octavos en casa del top 8');
      linea.set(cabeza, s); linea.set(otro, s);
      posKO.set(ganadorReal(ll), s); // herencia: el ganador ocupa la posición del cabeza de serie
    }

    // Cuartos y semis: debe existir exactamente una configuración de mitades compatible
    const qf = llavesReales(cal, 'cuartos'), sf = llavesReales(cal, 'semis');
    const lineasQF = qf.map((ll) => [linea.get(ll[1].local), linea.get(ll[1].visita)]);
    const lineasSF = sf.map((ll) => [linea.get(ll[1].local), linea.get(ll[1].visita)]);
    const compatibles = OPCIONES.filter((o) => {
      const okQF = lineasQF.every(([u, v]) => [0, 1, 2, 3].some((k) =>
        (o[2 * k] === u && o[2 * k + 1] === v) || (o[2 * k] === v && o[2 * k + 1] === u)));
      const okSF = lineasSF.every(([u, v]) => [0, 1].some((j) => {
        const P = o.slice(4 * j, 4 * j + 2), Q = o.slice(4 * j + 2, 4 * j + 4);
        return (P.includes(u) && Q.includes(v)) || (P.includes(v) && Q.includes(u));
      }));
      return okQF && okSF;
    });
    assert.equal(compatibles.length, 1, `configuraciones compatibles: ${JSON.stringify(compatibles)}`);

    // Localía de la vuelta en cuartos y semis: mejor posición heredada (2025-26) o sorteo (2024-25)
    let contra = 0;
    for (const ll of qf) {
      const a = posKO.get(ll[2].local), b = posKO.get(ll[2].visita);
      if (a > b) contra++;
      posKO.set(ganadorReal(ll), Math.min(a, b));
    }
    for (const ll of sf) if (posKO.get(ll[2].local) > posKO.get(ll[2].visita)) contra++;
    if (temporada === '2025-26') assert.equal(contra, 0, 'en 2025-26 la vuelta la juega el mejor posicionado');
    else assert.ok(contra > 0, 'en 2024-25 el orden de cuartos y semis fue por sorteo');

    const fin = cal.partidos.find((p) => p.fase === 'final');
    assert.equal(fin.neutral, true);
  });

  test(`motor desde 'hoy' con la temporada ${temporada} completa: reproduce todo sin avisos`, () => {
    const cal = fixture(`calendario_ucl_${temporada}.json`);
    const params = paramsSinteticos(cal, { semilla: 3 });
    const r = simular(params, cal, { n: 300, semilla: 5, desde: 'hoy' });
    assert.deepEqual(r.avisos, []);
    const e = Object.fromEntries(r.equipos.map((x) => [x.id, x]));
    assert.equal(e[CAMPEON[temporada]].p_campeon, 1);
    for (const p of cal.partidos.filter((q) => q.fase === 'octavos')) {
      assert.equal(e[p.local].p_octavos, 1); assert.equal(e[p.visita].p_octavos, 1);
    }
    for (const x of r.equipos) for (const k of ['p_top8', 'p_9_24', 'p_cuartos', 'p_semis', 'p_final']) {
      assert.ok(x[k] === 0 || x[k] === 1, `${x.id} ${k} = ${x[k]}`);
    }
    assert.equal(r.partidos.length, 0);
    const inst = crear(params, cal, { semilla: 1, desde: 'hoy' });
    assert.equal(inst.terminado(), true);
    const est = inst.estado();
    assert.equal(est.campeon, CAMPEON[temporada]);
    const realesQF = new Set(llavesReales(cal, 'cuartos').map((ll) => [ll[1].local, ll[1].visita].sort().join('|')));
    assert.deepEqual(new Set(est.cuadro.cuartos.map((l) => [l.a, l.b].sort().join('|'))), realesQF);
  });
}

test("desde una fecha (2024-25): solo cuenta lo jugado y sorteado antes del corte (sin fuga)", () => {
  const cal = fixture('calendario_ucl_2024-25.json');
  const params = paramsSinteticos(cal, { semilla: 3 });
  // 15-feb-2025: liga completa e idas del playoff jugadas; vueltas, octavos y lo demás por delante.
  const r = simular(params, cal, { n: 400, semilla: 9, desde: '2025-02-15' });
  assert.deepEqual(r.avisos, []);
  const e = Object.fromEntries(r.equipos.map((x) => [x.id, x]));
  const reales = llavesReales(cal, 'playoff');
  assert.equal(reales.length, 8);
  for (const ll of reales) { // llave real conocida: exactamente uno de los dos pasa a octavos
    assert.ok(Math.abs(e[ll[1].local].p_octavos + e[ll[1].visita].p_octavos - 1) < 1e-12);
  }
  // Los octavos reales (sorteados el 21-feb) no se conocían: el cuadro se sortea en cada torneo.
  const rivalesOct = new Set();
  const inst = crear(params, cal, { semilla: 4, desde: '2025-02-15' });
  while (!inst.terminado()) inst.siguiente();
  assert.equal(inst.estado().cuadro.octavos.length, 8);
  for (let s = 0; s < 40; s++) {
    const x = crear(params, cal, { semilla: s, desde: '2025-02-15' });
    while (x.rondaActual !== 'octavos_ida') x.siguiente();
    for (const l of x.estado().cuadro.octavos) rivalesOct.add([l.a, l.b].sort().join('|'));
  }
  assert.ok(rivalesOct.size > 8, 'los cruces de octavos varían entre simulaciones');
  // Pendientes: solo las 8 vueltas del playoff entre los partidos ya definidos.
  assert.equal(r.partidos.filter((p) => p.fase === 'playoff').length, 8);
  // Antes de la jornada 8: ninguna llave conocida y quedan los 18 partidos de la jornada 8.
  const r8 = simular(params, cal, { n: 200, semilla: 9, desde: '2025-01-25' });
  assert.deepEqual(r8.avisos, []);
  assert.equal(r8.partidos.length, 18);
});
