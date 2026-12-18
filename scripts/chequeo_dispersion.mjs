#!/usr/bin/env node
// Chequeo de subdispersión de MODELO §7.5: ¿la tabla real de la fase de liga está más estirada que
// las tablas simuladas? Si la varianza de puntos observada entre equipos supera a la simulada, el
// modelo es "demasiado parejo" y haría falta la fragilidad gamma (ε ~ Gamma(k, k) multiplicando λ).
//
//   node scripts/chequeo_dispersion.mjs --params public/data/backtest/params_ucl_2024-25.json \
//        --calendario motor/tests/fixtures/calendario_ucl_2024-25.json [--orden-vuelta sorteo] \
//        [--n 10000] [--semilla 2026]
//
// Estadístico (escalar por torneo): V = (1/N) Σ_i (pts_i − media)², con pts_i los puntos del equipo i
// en las 8 jornadas de la liga. Se simulan n torneos desde cero (params congelados el día del primer
// partido, con la incertidumbre S × M del motor) y se compara la V observada con la distribución de
// V simulada: percentil de la observada y p = P(V_sim ≥ V_obs). Es un reporte sobre temporadas de
// holdout: no se elige nada con él (si mostrara subdispersión, la fragilidad se calibraría en tuning).
import { readFileSync } from 'node:fs';
import { crearRNG } from '../motor/rng.js';
import { repartir } from '../motor/modelo.js';
import { _interno } from '../motor/torneoUCL.js';

const arg = (nombre, defecto) => {
  const i = process.argv.indexOf(`--${nombre}`);
  return i >= 0 ? process.argv[i + 1] : defecto;
};
const leer = (ruta) => JSON.parse(readFileSync(ruta, 'utf8'));
const params = leer(arg('params'));
const calendario = leer(arg('calendario'));
const n = Number(arg('n', 10000));
const semilla = Number(arg('semilla', 2026));
const ordenVuelta = arg('orden-vuelta', 'clasificacion');

const varianza = (x) => {
  const m = x.reduce((a, b) => a + b, 0) / x.length;
  return x.reduce((a, b) => a + (b - m) * (b - m), 0) / x.length;
};

// Observada: puntos 3/1/0 con el marcador a 90' de los partidos de liga jugados.
const pts = Object.fromEntries(calendario.equipos.map((e) => [e.id, 0]));
for (const p of calendario.partidos) {
  if (p.fase !== 'liga' || p.estado !== 'jugado') continue;
  pts[p.local] += p.gl > p.gv ? 3 : p.gl === p.gv ? 1 : 0;
  pts[p.visita] += p.gv > p.gl ? 3 : p.gl === p.gv ? 1 : 0;
}
const vObs = varianza(Object.values(pts));

// Simulada: el mismo bucle S × M de montecarlo() en motor/torneoUCL.js, guardando V de cada torneo.
const { prepararContexto, estadoInicial, jugarRonda, Modelo } = _interno;
const ctx = prepararContexto(params, calendario, { desde: 'cero', ordenVuelta });
const conCov = !!ctx.base.cov;
const { S, M } = repartir(n, { conCov });
const mod = new Modelo(ctx.base, { dinamico: false });
const rng = crearRNG(semilla);
const vs = [];
for (let s = 0; s < S && vs.length < n; s++) {
  mod.fijarTheta(conCov ? rng : null);
  for (let k = 0; k < M && vs.length < n; k++) {
    const e = estadoInicial(ctx);
    while (e.ronda < ctx.rondas.length) jugarRonda(ctx, mod, e, rng, null);
    vs.push(varianza(Array.from(e.ptsLiga)));
  }
}
vs.sort((a, b) => a - b);
const q = (p) => vs[Math.min(vs.length - 1, Math.floor(p * vs.length))];
const mayores = vs.filter((v) => v >= vObs).length;
const f2 = (x) => x.toFixed(2);
console.log(`UCL ${calendario.temporada} · params ${params.fecha_corte} · n = ${vs.length} · vuelta: ${ordenVuelta}`);
console.log(`  varianza de puntos entre equipos: observada ${f2(vObs)} (DE ${f2(Math.sqrt(vObs))})`);
console.log(`  simulada: media ${f2(vs.reduce((a, b) => a + b, 0) / vs.length)} · mediana ${f2(q(0.5))}`
  + ` · IC 95 % [${f2(q(0.025))}, ${f2(q(0.975))}]`);
console.log(`  percentil de la observada ${(100 * (1 - mayores / vs.length)).toFixed(1)} · p = P(V_sim ≥ V_obs) = ${(mayores / vs.length).toFixed(3)}`);
