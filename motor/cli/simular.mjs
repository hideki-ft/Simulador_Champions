#!/usr/bin/env node
// cli/simular.mjs — Montecarlo del torneo en Node (lo corre GitHub Actions; misma implementación que
// la web, CLAUDE.md regla 8). Escribe probabilidades_ucl.json con el esquema de docs/esquemas.md §4.
//
//   node motor/cli/simular.mjs --params public/data/params_ucl.json [--calendario public/data/calendario_ucl.json]
//        [--n 10000] [--semilla 2026] [--salida public/data/probabilidades_ucl.json]
//        [--s 200] [--m 50] [--k-sim 0] [--desde hoy|cero|AAAA-MM-DD] [--competicion UCL|MUNDIAL]
//
// Sin --calendario, la UCL usa calendario_ucl.json en la carpeta de los params y el Mundial usa
// params.torneo. Sin --salida solo imprime el resumen (chequeos de MODELO §7.5).
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import * as torneoUCL from '../torneoUCL.js';
import * as torneoMundial from '../torneoMundial.js';

const r4 = (x) => (x == null ? x : Math.round(x * 1e4) / 1e4);
const r3 = (x) => (x == null ? x : Math.round(x * 1e3) / 1e3);

function argumentos(argv) {
  const a = {};
  for (let k = 0; k < argv.length; k++) {
    const t = argv[k];
    if (!t.startsWith('--')) throw new Error(`argumento inesperado '${t}'`);
    const v = argv[k + 1];
    if (v === undefined || v.startsWith('--')) throw new Error(`falta el valor de ${t}`);
    a[t.slice(2)] = v; k++;
  }
  return a;
}
const entero = (v, nombre) => {
  if (v === undefined) return undefined;
  const x = Number(v);
  if (!Number.isFinite(x)) throw new Error(`--${nombre} debe ser un número`);
  return x;
};

/** Redondea y ordena la salida del Montecarlo para el archivo (docs/esquemas.md §4). */
export function paraArchivo(r, generado = new Date().toISOString()) {
  const equipos = r.equipos.map((e) => {
    const o = {};
    for (const [k, v] of Object.entries(e)) {
      o[k] = k === 'dist_posicion' ? v.map(r4) : k === 'pts_esperados' ? Math.round(v * 100) / 100 : typeof v === 'number' ? r4(v) : v;
    }
    return o;
  }).sort((x, y) => y.p_campeon - x.p_campeon || y.pts_esperados - x.pts_esperados);
  const partidos = r.partidos.map((p) => ({ ...p, p_l: r4(p.p_l), p_e: r4(p.p_e), p_v: r4(p.p_v),
    lambda_l: r3(p.lambda_l), lambda_v: r3(p.lambda_v) }));
  const c = r.chequeos;
  return {
    esquema: r.esquema, competicion: r.competicion, temporada: r.temporada, ...(r.formato ? { formato: r.formato } : {}),
    generado, corte: r.corte, n_torneos: r.n_torneos, semilla: r.semilla, s_sorteos: r.s_sorteos,
    m_por_sorteo: r.m_por_sorteo, k_sim: r.k_sim, desde: r.desde,
    chequeos: Object.fromEntries(Object.entries(c).map(([k, v]) => [k, k === 'n_partidos_simulados' ? v : r4(v)])),
    avisos: r.avisos, equipos, partidos,
  };
}

/** JSON legible y compacto: un equipo / partido por línea. */
export function serializar(o) {
  const { equipos, partidos, ...cab } = o;
  const lineas = (xs) => xs.map((x) => `    ${JSON.stringify(x)}`).join(',\n');
  const enc = Object.entries(cab).map(([k, v]) => `  ${JSON.stringify(k)}: ${JSON.stringify(v)}`).join(',\n');
  return `{\n${enc},\n  "equipos": [\n${lineas(equipos)}\n  ],\n  "partidos": [\n${lineas(partidos)}\n  ]\n}\n`;
}

function principal() {
  const a = argumentos(process.argv.slice(2));
  if (!a.params) throw new Error('falta --params (p. ej. public/data/params_ucl.json)');
  const params = JSON.parse(readFileSync(a.params, 'utf8'));
  const comp = String(a.competicion ?? params.competicion ?? 'UCL').toUpperCase();
  const opciones = {
    n: entero(a.n, 'n') ?? 10000, semilla: entero(a.semilla, 'semilla') ?? 2026,
    s: entero(a.s, 's'), m: entero(a.m, 'm'), kSim: entero(a['k-sim'], 'k-sim'), desde: a.desde ?? 'hoy',
  };
  let rutaCal = a.calendario ?? null;
  if (!rutaCal && comp === 'UCL') {
    rutaCal = join(dirname(a.params), 'calendario_ucl.json');
    if (!existsSync(rutaCal)) throw new Error(`falta --calendario (no existe ${rutaCal})`);
  }
  const calendario = rutaCal ? JSON.parse(readFileSync(rutaCal, 'utf8')) : null;
  const t0 = performance.now();
  let r;
  if (comp === 'UCL') r = torneoUCL.simular(params, calendario, opciones);
  else if (comp === 'MUNDIAL') r = torneoMundial.simular(params, calendario, opciones);
  else throw new Error(`competición '${comp}' desconocida (UCL o MUNDIAL)`);
  const ms = performance.now() - t0;
  const salida = paraArchivo(r);
  const c = r.chequeos, pct = (x) => `${(100 * x).toFixed(1)}%`;
  console.log(`${r.competicion} ${r.temporada ?? ''} · ${r.n_torneos} torneos (S=${r.s_sorteos} × M=${r.m_por_sorteo})`
    + ` · semilla ${r.semilla} · desde ${r.desde} · K_sim ${r.k_sim} · ${ms.toFixed(0)} ms`);
  console.log(`Σ P(top 8) = ${c.suma_p_top8?.toFixed(4) ?? '—'} · Σ P(octavos) = ${c.suma_p_octavos.toFixed(4)}`
    + ` · Σ P(campeón) = ${c.suma_p_campeon.toFixed(4)} · goles medios simulados `
    + `${c.goles_medios_simulados?.toFixed(3) ?? '—'} (${c.n_partidos_simulados} partidos)`);
  console.log(`P(campeón): ${salida.equipos.slice(0, 10).map((e) => `${e.id} ${pct(e.p_campeon)}`).join(' · ')}`);
  console.log(`partidos pendientes: ${r.partidos.length} · avisos: ${r.avisos.length ? r.avisos.join(' | ') : 'ninguno'}`);
  if (a.salida) {
    writeFileSync(a.salida, serializar(salida));
    console.log(`escrito: ${a.salida}`);
  }
}

if (process.argv[1] && fileURLToPath(import.meta.url) === resolve(process.argv[1])) {
  try { principal(); } catch (e) { console.error(`Error: ${e.message}`); process.exit(1); }
}
