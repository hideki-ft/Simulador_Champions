// cli/simular.mjs: escribe el esquema de docs/esquemas.md §4 (lo corre GitHub Actions con Node).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { simular } from '../torneoUCL.js';
import { fixture, paramsSinteticos } from './ayudas.mjs';

const CLI = fileURLToPath(new URL('../cli/simular.mjs', import.meta.url));
const FIX = (n) => fileURLToPath(new URL(`./fixtures/${n}`, import.meta.url));
const correr = (args) => spawnSync(process.execPath, [CLI, ...args], { encoding: 'utf8' });

test('UCL: escribe probabilidades con el esquema §4, ordenadas por P(campeón) y redondeadas', () => {
  const dir = mkdtempSync(join(tmpdir(), 'motor2-cli-'));
  try {
    const salida = join(dir, 'probabilidades_ucl.json');
    const p = correr(['--params', FIX('params_prueba.json'), '--calendario', FIX('calendario_prueba.json'),
      '--n', '600', '--semilla', '7', '--salida', salida]);
    assert.equal(p.status, 0, p.stderr);
    assert.match(p.stdout, /Σ P\(top 8\) = 8\.0000/);
    const o = JSON.parse(readFileSync(salida, 'utf8'));
    for (const k of ['esquema', 'competicion', 'temporada', 'generado', 'corte', 'n_torneos', 'semilla', 's_sorteos',
      'm_por_sorteo', 'k_sim', 'equipos', 'partidos', 'chequeos']) assert.ok(k in o, k);
    assert.equal(o.competicion, 'UCL'); assert.equal(o.n_torneos, 600); assert.equal(o.semilla, 7);
    assert.ok(!Number.isNaN(Date.parse(o.generado)));
    assert.equal(o.equipos.length, 36); assert.equal(o.partidos.length, 36);
    for (let k = 1; k < 36; k++) assert.ok(o.equipos[k - 1].p_campeon >= o.equipos[k].p_campeon);
    const sum = (key) => o.equipos.reduce((a, e) => a + e[key], 0);
    assert.ok(Math.abs(sum('p_top8') - 8) < 36 * 5e-5 && Math.abs(sum('p_campeon') - 1) < 36 * 5e-5);
    // Mismo resultado que la API (redondeado a 4 decimales)
    const r = simular(fixture('params_prueba.json'), fixture('calendario_prueba.json'), { n: 600, semilla: 7 });
    for (const e of r.equipos) {
      const x = o.equipos.find((y) => y.id === e.id);
      assert.ok(Math.abs(x.p_campeon - e.p_campeon) <= 5e-5 && Math.abs(x.p_octavos - e.p_octavos) <= 5e-5);
      assert.equal(x.dist_posicion.length, 36);
    }
    for (const q of o.partidos) for (const k of ['id', 'p_l', 'p_e', 'p_v', 'lambda_l', 'lambda_v', 'marcador_mas_probable']) assert.ok(k in q, k);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test('Mundial con params.torneo y errores con código de salida 1', () => {
  const dir = mkdtempSync(join(tmpdir(), 'motor2-cli-'));
  try {
    const grupos = {};
    'ABCDEFGH'.split('').forEach((g) => { grupos[g] = [1, 2, 3, 4].map((k) => `${g.toLowerCase()}${k}`); });
    const pm = { ...paramsSinteticos(Object.values(grupos).flat(), { competicion: 'MUNDIAL' }),
      torneo: { formato: 32, grupos, anfitriones: [] } };
    const rutaP = join(dir, 'params_mundial.json'), salida = join(dir, 'prob_mundial.json');
    writeFileSync(rutaP, JSON.stringify(pm));
    const p = correr(['--params', rutaP, '--n', '300', '--semilla', '1', '--desde', 'cero', '--salida', salida]);
    assert.equal(p.status, 0, p.stderr);
    const o = JSON.parse(readFileSync(salida, 'utf8'));
    assert.equal(o.competicion, 'MUNDIAL'); assert.equal(o.formato, 32); assert.equal(o.equipos.length, 32);
    assert.equal(correr(['--n', '5']).status, 1);
    const sinCal = correr(['--params', FIX('params_prueba.json'), '--n', '5']); // no hay calendario_ucl.json al lado
    assert.equal(sinCal.status, 1); assert.match(sinCal.stderr, /calendario/);
    assert.equal(correr(['--params', rutaP, '--desde', 'ayer']).status, 1);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
