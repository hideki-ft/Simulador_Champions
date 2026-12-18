#!/usr/bin/env node
// Backtest de torneo: TRPS (RPS de torneo, Ekstrøm et al.) con parámetros congelados al inicio.
//
//   node scripts/backtest_trps.mjs --comp UCL --params public/data/backtest/params_ucl_2024-25.json \
//        --calendario motor/tests/fixtures/calendario_ucl_2024-25.json --n 10000 --semilla 2026 \
//        [--ksim 0,0.5,1] [--salida informe.json] [--agregar public/data/backtest/trps.json]
//        [--orden-vuelta clasificacion|sorteo]
//
// Para cada equipo i se ordenan las etapas finales k = 0..C−1 (UCL: eliminado en la liga, en el
// playoff, en octavos, cuartos, semis, final perdida, campeón). F_ik = P(etapa final ≤ k) según la
// simulación desde cero (nada del torneo es conocido) y O_ik = 1 si la etapa real es ≤ k:
//     TRPS_i = Σ_{k=0}^{C−2} (F_ik − O_ik)² / (C − 1)        TRPS = promedio sobre equipos.
// --ksim recibe fracciones f de K (el K de partidos UEFA de params.elo_params): K_sim = f·K.
// Todas las variantes usan la misma semilla (números aleatorios comunes) y la diferencia se mide
// con bootstrap pareado sobre equipos (2,000 réplicas, semilla 2026). También se reporta un
// modelo nulo (todos los equipos iguales: a = d = 0) como referencia, y los goles medios
// simulados de la fase de liga/grupos frente a los observados (MODELO §7.5).
// Es un reporte: estos torneos no se usan para elegir hiperparámetros (salvo el protocolo de K_sim
// pre-registrado en docs/decisiones.md, que elige solo con los Mundiales 2018 y 2022).
import { readFileSync, writeFileSync } from 'node:fs';
import { performance } from 'node:perf_hooks';
import { crearRNG } from '../motor/rng.js';
import { lambdas } from '../motor/dixonColes.js';

const arg = (nombre, defecto) => {
  const i = process.argv.indexOf(`--${nombre}`);
  return i >= 0 ? process.argv[i + 1] : defecto;
};
const leer = (ruta) => JSON.parse(readFileSync(ruta, 'utf8'));

const comp = arg('comp', 'UCL');
const params = leer(arg('params'));
const calendario = leer(arg('calendario'));
const n = Number(arg('n', 10000));
const semilla = Number(arg('semilla', 2026));
const fracciones = arg('ksim', '0').split(',').map(Number);
const salida = arg('salida');
const agregar = arg('agregar');  // lista JSON para metricas.json (--trps): reemplaza las filas de este torneo
// UCL: quién juega la vuelta en casa en cuartos y semis. 'clasificacion' (Art. 19.04, como 2025-26) o
// 'sorteo' (como 2024-25, donde el orden de cuartos y semis salió del sorteo). Auditoría 2026-12-17.
const ordenVuelta = arg('orden-vuelta', 'clasificacion');
if (!['clasificacion', 'sorteo'].includes(ordenVuelta)) throw new Error(`--orden-vuelta '${ordenVuelta}' no válido`);

// Etapas por competición, de peor a mejor. `fases` = fases eliminatorias en orden.
// `llegar(e)` = probabilidades de llegar al menos a la etapa 1, 2, …, C−1 (la última es campeón).
const FORMATOS = {
  UCL: { primera: 'liga', fases: ['playoff', 'octavos', 'cuartos', 'semis', 'final'],
         llegar: (e) => [1 - e.p_eliminado, e.p_octavos, e.p_cuartos, e.p_semis, e.p_final, e.p_campeon] },
  Mundial32: { primera: 'grupos', fases: ['octavos', 'cuartos', 'semis', 'final'],
               llegar: (e) => [e.p_octavos, e.p_cuartos, e.p_semis, e.p_final, e.p_campeon] },
  Mundial48: { primera: 'grupos', fases: ['dieciseisavos', 'octavos', 'cuartos', 'semis', 'final'],
               llegar: (e) => [e.p_dieciseisavos, e.p_octavos, e.p_cuartos, e.p_semis, e.p_final, e.p_campeon] },
};

async function modulo() {
  if (comp.toUpperCase() === 'UCL') return import('../motor/torneoUCL.js');
  return import('../motor/torneoMundial.js');
}

/** Etapa real de cada equipo: índice de la fase más avanzada que jugó (+1 si ganó la final). */
function etapasReales(cal, formato) {
  const orden = [formato.primera, ...formato.fases];
  const etapa = {};
  for (const e of cal.equipos) etapa[e.id] = 0;
  for (const m of cal.partidos) {
    const k = orden.indexOf(m.fase);
    if (k < 0) continue;  // p. ej. tercer puesto: no cambia la etapa
    for (const id of [m.local, m.visita]) etapa[id] = Math.max(etapa[id] ?? 0, k);
  }
  const final = cal.partidos.find((m) => m.fase === 'final');
  if (!final || final.gl == null) throw new Error('El calendario no trae el resultado de la final');
  const g = (a, b) => (a != null && b != null && a !== b ? (a > b ? 'L' : 'V') : null);
  const gana = g(final.gl, final.gv) ?? g(final.gl120, final.gv120) ?? g(final.pen_l, final.pen_v);
  etapa[gana === 'L' ? final.local : final.visita] = orden.length;  // campeón
  return etapa;
}

/** F_ik acumuladas: F_k = P(etapa ≤ k) = 1 − P(llegar al menos a la etapa k+1). */
function acumuladas(e, formato) {
  return formato.llegar(e).map((p) => 1 - p);
}

function trpsPorEquipo(res, reales, formato) {
  const C = formato.fases.length + 2;
  const out = {};
  for (const e of res.equipos) {
    const F = acumuladas(e, formato);
    let s = 0;
    for (let k = 0; k < C - 1; k++) {
      const O = reales[e.id] <= k ? 1 : 0;
      s += (F[k] - O) ** 2;
    }
    out[e.id] = s / (C - 1);
  }
  return out;
}

function bootstrap(valores, B = 2000, sem = 2026) {
  const rng = crearRNG(sem);
  const m = valores.length, medias = new Float64Array(B);
  for (let b = 0; b < B; b++) {
    let s = 0;
    for (let i = 0; i < m; i++) s += valores[Math.floor(rng() * m)];
    medias[b] = s / m;
  }
  medias.sort();
  return [medias[Math.floor(0.025 * B)], medias[Math.ceil(0.975 * B) - 1]];
}

const media = (v) => v.reduce((a, b) => a + b, 0) / v.length;

/** Goles medios por partido de la primera fase: observados y esperados por el modelo (λ). */
function goles(cal, prm, formato) {
  const ms = cal.partidos.filter((m) => m.fase === formato.primera && m.gl != null);
  let obs = 0, esp = 0;
  for (const m of ms) {
    obs += m.gl + m.gv;
    const [l, v] = lambdas(prm, m.local, m.visita, { neutral: !!m.neutral });
    esp += l + v;
  }
  return { n: ms.length, observados: obs / ms.length, esperados_lambda: esp / ms.length };
}

// Mundial: se simula el torneo tal como se conocía al kickoff (params.torneo: solo los grupos) y la
// etapa real sale del calendario con resultados. UCL: desde 'cero' el motor ignora resultados y
// cruces del calendario (comprobado: mismas probabilidades que con un calendario sin fases KO).
const esMundial = comp.toLowerCase() === 'mundial';
const formato = esMundial ? FORMATOS[calendario.equipos.length > 32 ? 'Mundial48' : 'Mundial32'] : FORMATOS[comp];
if (!formato) throw new Error(`Competición sin formato de etapas: ${comp}`);
const entradaSim = esMundial ? params.torneo : calendario;
const T = await modulo();
const reales = etapasReales(calendario, formato);
const K = params.elo_params?.k ?? 25;
const nulo = structuredClone(params);
for (const e of Object.values(nulo.equipos)) { e.a = 0; e.d = 0; }
delete nulo.cov;

const variantes = [...fracciones.map((f) => ({ nombre: `k_sim=${f}·K`, prm: params, kSim: f * K, f })),
                   { nombre: 'nulo (todos iguales)', prm: nulo, kSim: 0, f: null }];
const resultados = [];
for (const v of variantes) {
  const t0 = performance.now();
  const r = T.simular(v.prm, entradaSim, { n, semilla, kSim: v.kSim, desde: 'cero',
                                           ...(esMundial ? {} : { ordenVuelta }) });
  const ms = performance.now() - t0;
  const porEquipo = trpsPorEquipo(r, reales, formato);
  const ids = Object.keys(porEquipo).sort();
  const vals = ids.map((id) => porEquipo[id]);
  resultados.push({ ...v, r, ids, vals, ms,
                    trps: media(vals), ic: bootstrap(vals),
                    goles_simulados: r.chequeos?.goles_medios_simulados ?? null });
}

const base = resultados[0];
const g = goles(calendario, params, formato);
const filas = resultados.map((x) => {
  const d = x.vals.map((v, i) => v - base.vals[i]);
  return { torneo: `${comp} ${calendario.temporada}`, variante: x.nombre, k_sim: x.kSim,
           trps: x.trps, trps_ic: x.ic, n_equipos: x.vals.length,
           delta_vs_primera: x === base ? 0 : media(d), delta_ic: x === base ? [0, 0] : bootstrap(d),
           goles_medios_simulados: x.goles_simulados, ms: Math.round(x.ms) };
});
const informe = { comp, temporada: calendario.temporada, params: arg('params'), n, semilla,
                  orden_vuelta: esMundial ? null : ordenVuelta,
                  fecha_corte: params.fecha_corte, gamma: params.gamma ?? 0, goles: g, filas };

const f4 = (x) => (x == null ? '—' : x.toFixed(4));
console.log(`${comp} ${calendario.temporada} · params ${params.fecha_corte} · γ = ${params.gamma ?? 0} · n = ${n}`
  + (esMundial ? '' : ` · vuelta: ${ordenVuelta}`));
for (const f of filas) {
  console.log(`  ${f.variante.padEnd(22)} TRPS ${f4(f.trps)} [${f4(f.trps_ic[0])}, ${f4(f.trps_ic[1])}]`
    + `  Δ ${f4(f.delta_vs_primera)} [${f4(f.delta_ic[0])}, ${f4(f.delta_ic[1])}]  (${f.ms} ms)`);
}
const gs = filas[0].goles_medios_simulados;
console.log(`  goles/partido ${formato.primera}: observados ${g.observados.toFixed(3)} · esperados (λ) `
  + `${g.esperados_lambda.toFixed(3)}${gs == null ? '' : ` · simulados ${gs.toFixed(3)}`}`
  + ` · desvío ${(100 * ((gs ?? g.esperados_lambda) / g.observados - 1)).toFixed(1)}%`);
if (salida) writeFileSync(salida, JSON.stringify(informe, null, 1) + '\n');
if (agregar) {
  let lista = [];
  try { lista = leer(agregar); } catch { /* archivo nuevo */ }
  const torneo = `${comp} ${calendario.temporada}`;
  const nul = filas[filas.length - 1];
  const nuevas = filas.slice(0, -1).map((f) => ({
    torneo, k_sim: f.k_sim, trps: f.trps, trps_ic: f.trps_ic, trps_nulo: nul.trps,
    delta_vs_k0: f.delta_vs_primera, delta_ic: f.delta_ic, n_equipos: f.n_equipos,
    fecha_corte: params.fecha_corte, n_torneos: n, semilla,
    ...(esMundial ? {} : { orden_vuelta: ordenVuelta }) }));
  lista = lista.filter((r) => r.torneo !== torneo).concat(nuevas);
  writeFileSync(agregar, JSON.stringify(lista, null, 1) + '\n');
}
