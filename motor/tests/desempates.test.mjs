// Desempates de la fase de liga UCL (Art. 18.01, MODELO §7.1) con tablas armadas a mano.
// Equipos: A = 0, B = 1 (los que se comparan) y rellenos 2..7. Cada caso iguala a A y B en todos
// los criterios anteriores y los separa en el criterio probado, en contra de los posteriores.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ordenarTabla } from '../torneoUCL.js';
import { crearRNG } from '../rng.js';

const A = 0, B = 1, X = 2, Y = 3, Z = 4, W = 5, V = 6, U = 7;

/** partidos: [local, visita, gl, gv]. Devuelve el orden (índices) y una función de posición. */
function tabla(partidos, opciones = {}, N = 8) {
  const li = Int16Array.from(partidos.map((p) => p[0])), lv = Int16Array.from(partidos.map((p) => p[1]));
  const gl = Int16Array.from(partidos.map((p) => p[2])), gv = Int16Array.from(partidos.map((p) => p[3]));
  const { orden, stats } = ordenarTabla(N, li, lv, gl, gv, opciones);
  const pos = (t) => Array.from(orden).indexOf(t);
  return { orden: Array.from(orden), pos, stats };
}

/** Intercambia A y B en los partidos (para comprobar que el resultado no depende del índice). */
const espejo = (ps) => ps.map(([l, v, x, y]) => [l === A ? B : l === B ? A : l, v === A ? B : v === B ? A : v, x, y]);

function antes(partidos, opciones = {}) {
  const t1 = tabla(partidos, opciones);
  const t2 = tabla(espejo(partidos), opciones);
  return t1.pos(A) < t1.pos(B) && t2.pos(B) < t2.pos(A);
}

test('0) puntos 3/1/0', () => {
  const ps = [[A, X, 1, 0], [B, Y, 0, 0], [B, Z, 5, 5]]; // A 3 pts; B 2 pts con más goles
  assert.ok(antes(ps));
  const { stats } = tabla(ps);
  assert.deepEqual([stats.pts[A], stats.pts[B], stats.pts[X], stats.pts[Z]], [3, 2, 0, 1]);
});

test('1) diferencia de goles (antes que goles a favor)', () => {
  // A: 2-0 (DG +2, GF 2); B: 3-2 (DG +1, GF 3)
  assert.ok(antes([[A, X, 2, 0], [B, Y, 3, 2]]));
});

test('2) goles a favor (antes que goles de visitante)', () => {
  // A: 3-1 en casa (GF 3, GFv 0); B: 0-2 de visita (GF 2, GFv 2). Ambos +2.
  assert.ok(antes([[A, X, 3, 1], [Y, B, 0, 2]]));
});

test('3) goles de visitante (antes que victorias)', () => {
  // A: 2-2 v, 1-1 v, 0-0 l → 3 pts, DG 0, GF 3, GFv 3, 0 victorias
  // B: 3-1 l, 0-2 l → 3 pts, DG 0, GF 3, GFv 0, 1 victoria
  assert.ok(antes([[X, A, 2, 2], [Y, A, 1, 1], [A, Z, 0, 0], [B, W, 3, 1], [B, V, 0, 2]]));
});

test('4) victorias (antes que victorias de visitante)', () => {
  // A: 1-0 l, 1-0 l, 1-3 v → 6 pts, GF 3, GC 3, GFv 1, 2 victorias, 0 de visita
  // B: 0-1 v (gana), 1-1 l, 1-1 l, 0-0 l, 0-1 l (pierde) → 6 pts, GF 3, GC 3, GFv 1, 1 victoria (de visita)
  const ps = [[A, X, 1, 0], [A, Y, 1, 0], [Z, A, 3, 1],
    [W, B, 0, 1], [B, V, 1, 1], [B, U, 1, 1], [B, X, 0, 0], [B, Y, 0, 1]];
  const { stats } = tabla(ps);
  assert.deepEqual([stats.pts[A], stats.dg[A], stats.gf[A], stats.gfv[A], stats.g[A], stats.gvis[A]], [6, 0, 3, 1, 2, 0]);
  assert.deepEqual([stats.pts[B], stats.dg[B], stats.gf[B], stats.gfv[B], stats.g[B], stats.gvis[B]], [6, 0, 3, 1, 1, 1]);
  assert.ok(antes(ps));
});

test('5) victorias de visitante', () => {
  // A: 0-1 v (gana de visita), 1-2 l → 3 pts, GF 2, GC 2, GFv 1, 1 victoria de visita
  // B: 1-0 l, 2-1 v (pierde, marca 1 de visita) → 3 pts, GF 2, GC 2, GFv 1, 1 victoria en casa
  const ps = [[X, A, 0, 1], [A, Y, 1, 2], [B, Z, 1, 0], [W, B, 2, 1]];
  const { stats } = tabla(ps);
  assert.deepEqual([stats.gfv[A], stats.gfv[B], stats.gvis[A], stats.gvis[B]], [1, 1, 1, 0]);
  assert.ok(antes(ps));
});

test('6) puntos de los rivales enfrentados (solo en la tabla final)', () => {
  // A le gana 1-0 a X; B le gana 1-0 a Y. X gana otro partido (3 pts); Y pierde el suyo (0 pts).
  const ps = [[A, X, 1, 0], [B, Y, 1, 0], [X, Z, 2, 0], [W, Y, 1, 0]];
  assert.ok(antes(ps));
});

test('7) diferencia de goles de los rivales', () => {
  // Rivales con los mismos puntos (3) y distinta DG: X +2, Y 0
  const ps = [[A, X, 1, 0], [B, Y, 1, 0], [X, Z, 3, 0], [Y, W, 1, 0]];
  assert.ok(antes(ps));
});

test('8) goles a favor de los rivales', () => {
  // Rivales con 3 pts y DG 0: X marcó 3, Y marcó 1
  const ps = [[A, X, 1, 0], [B, Y, 1, 0], [X, Z, 3, 2], [Y, W, 1, 0]];
  assert.ok(antes(ps));
});

test('9) disciplinario se salta y 10) coeficiente UEFA decide si todos lo tienen', () => {
  // A y B idénticos en todo (rivales simétricos)
  const ps = [[A, X, 1, 0], [B, Y, 1, 0], [X, Z, 1, 0], [Y, W, 1, 0]];
  const coef = [80.5, 60, null, null, null, null, null, null];
  const t = tabla(ps, { coef });
  assert.ok(t.pos(A) < t.pos(B));
  const t2 = tabla(ps, { coef: [60, 80.5, null, null, null, null, null, null] });
  assert.ok(t2.pos(B) < t2.pos(A));
});

test('después del coeficiente: sorteo con el RNG (determinista por semilla, ambos órdenes posibles)', () => {
  const ps = [[A, X, 1, 0], [B, Y, 1, 0], [X, Z, 1, 0], [Y, W, 1, 0]];
  const visto = new Set();
  for (let s = 1; s <= 40; s++) {
    const r1 = tabla(ps, { rng: crearRNG(s) }), r2 = tabla(ps, { rng: crearRNG(s) });
    assert.deepEqual(r1.orden, r2.orden);
    visto.add(r1.pos(A) < r1.pos(B) ? 'AB' : 'BA');
  }
  assert.deepEqual([...visto].sort(), ['AB', 'BA']);
  // Coeficiente incompleto (B sin coef): no se aplica, decide el sorteo
  const visto2 = new Set();
  for (let s = 1; s <= 40; s++) {
    const r = tabla(ps, { rng: crearRNG(s), coef: [99, null, null, null, null, null, null, null] });
    visto2.add(r.pos(A) < r.pos(B) ? 'AB' : 'BA');
  }
  assert.equal(visto2.size, 2);
});

test('jornadas 1–7: solo criterios 1–5 (luego coeficiente y nombre), sin rivales', () => {
  // Igual que el caso 6 (A gana por puntos de rivales en la tabla final)
  const ps = [[A, X, 1, 0], [B, Y, 1, 0], [X, Z, 2, 0], [W, Y, 1, 0]];
  const nombres = ['Zeta', 'Alfa', 'x', 'y', 'z', 'w', 'v', 'u'];
  const fin = tabla(ps, { completo: true });
  assert.ok(fin.pos(A) < fin.pos(B));
  const inter = tabla(ps, { completo: false, nombres });
  assert.ok(inter.pos(B) < inter.pos(A), 'en una tabla intermedia el criterio 6 no se aplica');
  const conCoef = tabla(ps, { completo: false, nombres, coef: [70, 50, 1, 1, 1, 1, 1, 1] });
  assert.ok(conCoef.pos(A) < conCoef.pos(B));
});

test('empate múltiple: el bloque se ordena por criterios 6, 7 y 8 en cascada', () => {
  // A, B, V empatan en 1–5 (cada uno gana 1-0 en casa). Rivales: X (3 pts, DG +1, GF 2),
  // Y (3 pts, DG +1, GF 3), Z (0 pts). Orden esperado: B (rival Y), A (rival X), V (rival Z).
  const ps = [[A, X, 1, 0], [B, Y, 1, 0], [V, Z, 1, 0], [X, W, 2, 0], [Y, U, 3, 1]];
  const t = tabla(ps);
  assert.ok(t.pos(B) < t.pos(A) && t.pos(A) < t.pos(V));
});

test('el orden rápido (empaquetado) coincide con el comparador en tablas aleatorias', () => {
  const r = crearRNG(11);
  for (let caso = 0; caso < 300; caso++) {
    const ps = [];
    for (let k = 0; k < 20; k++) {
      const l = r.randint(0, 7); let v = r.randint(0, 7); if (v === l) v = (v + 1) % 8;
      ps.push([l, v, r.randint(0, 4), r.randint(0, 4)]);
    }
    const { orden, stats } = tabla(ps, { rng: crearRNG(caso) });
    const { pts, dg, gf, gfv, g, gvis } = stats;
    for (let k = 1; k < orden.length; k++) {
      const x = orden[k - 1], y = orden[k];
      const c = (pts[y] - pts[x]) || (dg[y] - dg[x]) || (gf[y] - gf[x]) || (gfv[y] - gfv[x]) || (g[y] - g[x]) || (gvis[y] - gvis[x]);
      assert.ok(c <= 0, `caso ${caso}: ${x} antes que ${y}`);
    }
  }
});
