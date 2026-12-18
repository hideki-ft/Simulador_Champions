// app.js — web del Simulador Champions v2 (PLAN Fase 7). Vanilla, sin build ni dependencias.
// Lee los artefactos de public/data/ y usa Motor2 (motor/index.js) y su Web Worker para el detalle
// de partido y "¿qué pasa si…?". El navegador nunca llama a una API con key (regla 4).

import {
  el, pct, num, conSigno, fechaCorta, fechaMedia, fechaLarga, chipEquipo, medidor, barra1x2, leyenda1x2,
  mapaMarcador, columnasPosicion, barrasEtapas, mapaPosiciones, iniciarTooltips,
} from './graficos.js';
import { CONFIG } from './config.js';

const DATOS = 'public/data/';
const estado = {
  cal: null, prob: null, params: null, metricas: null,
  eq: new Map(), probPartido: new Map(), tabla: new Map(), orden: { k: 'pos', asc: true },
};

// ── Carga ────────────────────────────────────────────────────────────────

async function cargarJSON(nombre) {
  const r = await fetch(DATOS + nombre, { cache: 'no-cache' });
  if (!r.ok) throw new Error(`${nombre}: HTTP ${r.status}`);
  return r.json();
}

let promesaMotor = null;
/** Motor2 se carga solo en las vistas que lo necesitan (la tabla no). */
function motor() {
  promesaMotor ??= (async () => {
    const M = await import('../motor/index.js');
    if (typeof M.cargarParametros !== 'function' || typeof M.probPartido !== 'function') {
      throw new Error('Motor2 todavía no expone cargarParametros/probPartido');
    }
    await M.cargarParametros(estado.params);
    return M;
  })();
  return promesaMotor;
}

// ── Web Worker (simulación de torneo fuera del hilo principal) ───────────

let worker = null;
const pendientes = new Map();
let siguienteId = 1;

function simularEnWorker(calendario, opciones) {
  if (!worker) {
    worker = new Worker(new URL('../motor/worker.js', import.meta.url), { type: 'module' });
    worker.onmessage = (e) => {
      const r = e.data || {};
      const p = pendientes.get(r.id);
      if (!p) return;
      pendientes.delete(r.id);
      if (r.tipo === 'error') p.rechazar(new Error(r.mensaje || 'error en el Worker'));
      else p.resolver(r);
    };
    worker.onerror = (e) => {
      for (const p of pendientes.values()) p.rechazar(new Error(e.message || 'el Worker falló'));
      pendientes.clear();
      worker = null;
    };
  }
  const id = siguienteId++;
  return new Promise((resolver, rechazar) => {
    pendientes.set(id, { resolver, rechazar });
    worker.postMessage({ tipo: 'simular', id, competicion: 'UCL', params: estado.params, calendario, opciones });
  });
}

// ── Tabla actual de la fase de liga (criterios 1–5 del Art. 18.01) ───────

function tablaActual(cal) {
  const t = new Map(cal.equipos.map((e) => [e.id, { id: e.id, pj: 0, g: 0, e: 0, p: 0, gf: 0, gc: 0, gfv: 0, gv: 0, pts: 0 }]));
  for (const m of cal.partidos) {
    if (m.fase !== 'liga' || m.estado !== 'jugado') continue;
    const L = t.get(m.local), V = t.get(m.visita);
    if (!L || !V) continue;
    L.pj++; V.pj++;
    L.gf += m.gl; L.gc += m.gv; V.gf += m.gv; V.gc += m.gl; V.gfv += m.gv;
    if (m.gl > m.gv) { L.g++; L.pts += 3; V.p++; } else if (m.gl < m.gv) { V.g++; V.gv++; V.pts += 3; L.p++; } else { L.e++; V.e++; L.pts++; V.pts++; }
  }
  const orden = [...t.values()].sort((a, b) => b.pts - a.pts || (b.gf - b.gc) - (a.gf - a.gc) || b.gf - a.gf
    || b.gfv - a.gfv || b.g - a.g || b.gv - a.gv || a.id.localeCompare(b.id));
  orden.forEach((f, i) => { f.pos = i + 1; f.dg = f.gf - f.gc; });
  return t;
}

// ── Utilidades de vista ──────────────────────────────────────────────────

const aviso = (texto, error = false) => el('p', { class: `aviso${error ? ' error' : ''}`, role: error ? 'alert' : 'note' }, texto);
const equipo = (id) => estado.eq.get(id) || { id, codigo: id.slice(0, 3).toUpperCase(), nombre: id, colores: [] };
const enlaceDoc = (ruta, texto) => el('a', { href: `${CONFIG.REPO}/blob/${CONFIG.RAMA_DOCS}/${ruta}`, rel: 'noopener' }, texto);

function ficha(etq, val, sub, heroe = false) {
  return el('div', { class: `ficha${heroe ? ' heroe' : ''}` },
    el('div', { class: 'etq' }, etq), el('div', { class: 'val' }, val), sub ? el('div', { class: 'sub' }, sub) : null);
}

function jornadaActual() {
  const jug = estado.cal.partidos.filter((m) => m.fase === 'liga' && m.estado === 'jugado');
  return jug.length ? Math.max(...jug.map((m) => m.jornada)) : 0;
}

// ── Vista: probabilidades (inicio) ───────────────────────────────────────

const COLUMNAS = [
  { k: 'pos', t: '#', ayuda: 'Posición actual (criterios 1–5 del Art. 18.01)', v: (f) => f.pos },
  { k: 'equipo', t: 'Equipo', izq: true, v: (f) => equipo(f.id).nombre },
  { k: 'pj', t: 'PJ', ayuda: 'Partidos jugados', v: (f) => f.pj },
  { k: 'pts', t: 'Pts', ayuda: 'Puntos actuales', v: (f) => f.pts },
  { k: 'dg', t: 'DG', ayuda: 'Diferencia de goles', v: (f) => f.dg, fmt: (x) => conSigno(x) },
  { k: 'pts_esperados', t: 'Pts esp.', ayuda: 'Puntos esperados al final de la fase de liga', v: (f) => f.pts_esperados, fmt: (x) => num(x, 1) },
  { k: 'p_top8', t: 'Top 8', ayuda: 'Termina 1.º–8.º: octavos directo', p: true },
  { k: 'p_9_24', t: '9.º–24.º', ayuda: 'Termina 9.º–24.º: juega el playoff', p: true },
  { k: 'p_eliminado', t: 'Fuera', ayuda: 'Termina 25.º–36.º: eliminado', p: true },
  { k: 'p_octavos', t: 'Octavos', ayuda: 'Llega a octavos (directo o ganando el playoff)', p: true },
  { k: 'p_cuartos', t: 'Cuartos', p: true },
  { k: 'p_semis', t: 'Semis', p: true },
  { k: 'p_final', t: 'Final', p: true },
  { k: 'p_campeon', t: 'Campeón', p: true },
];

function filasTabla() {
  return estado.prob.equipos.map((e) => ({ ...estado.tabla.get(e.id), ...e }));
}

function vistaTabla(main) {
  document.title = 'Probabilidades · Simulador Champions v2';
  const { cal, prob } = estado;
  const jugados = cal.partidos.filter((m) => m.estado === 'jugado').length;
  main.append(el('h1', {}, `Champions ${cal.temporada}: probabilidades`),
    el('p', { class: 'sec' }, `Fase de liga después de la jornada ${jornadaActual()} de 8 · ${jugados} de ${cal.partidos.length} partidos jugados · datos al ${fechaLarga(prob?.corte || cal.ultimo_jugado)}`));
  if (!prob) {
    main.append(aviso('Todavía no hay una simulación publicada (public/data/probabilidades_ucl.json).'));
    return;
  }
  const fav = [...prob.equipos].sort((a, b) => b.p_campeon - a.p_campeon)[0];
  main.append(el('div', { class: 'fichas' },
    ficha('Favorito al título', pct(fav.p_campeon), chipEquipo(equipo(fav.id)), true),
    ficha('Partidos jugados', `${jugados} de ${cal.partidos.length}`, 'fase de liga: 8 jornadas, 36 equipos'),
    ficha('Torneos simulados', num(prob.n_torneos), `semilla ${prob.semilla} · ${num(prob.s_sorteos)} sorteos de parámetros × ${num(prob.m_por_sorteo)}`),
    ficha('Corte de datos', fechaMedia(prob.corte), `simulado el ${fechaCorta(prob.generado)}`)));

  const envoltura = el('div', { class: 'tabla-envoltura' });
  const pintar = () => envoltura.replaceChildren(tablaProbabilidades());
  pintar();
  main.append(el('h2', {}, 'Tabla de probabilidades'),
    el('p', { class: 'sec chico' }, 'Ordena con un clic en cada columna. Las líneas gruesas marcan los cortes 8.º/9.º (octavos directo) y 24.º/25.º (playoff) cuando la tabla está en orden de posición.'),
    envoltura);
  envoltura.addEventListener('click', (e) => {
    const b = e.target.closest('button[data-k]');
    if (!b) return;
    const k = b.dataset.k;
    estado.orden = estado.orden.k === k ? { k, asc: !estado.orden.asc } : { k, asc: k === 'pos' || k === 'equipo' };
    pintar();
    envoltura.querySelector(`button[data-k="${k}"]`)?.focus();
  });

  const filas = filasTabla().sort((a, b) => a.pts_esperados === b.pts_esperados ? a.pos - b.pos : b.pts_esperados - a.pts_esperados);
  main.append(el('h2', {}, 'Distribución de la posición final'),
    el('p', { class: 'sec chico' }, 'Cada fila es un equipo (ordenados por puntos esperados); cuanto más intensa la celda, más probable esa posición. Los valores exactos están en la página de cada equipo.'),
    el('div', { class: 'tabla-envoltura', style: 'padding:0.75rem' }, mapaPosiciones(filas.map((f) => ({
      etiqueta: chipEquipo(equipo(f.id), { nombre: false }), nombre: equipo(f.id).nombre, dist: f.dist_posicion,
    })))));
}

function tablaProbabilidades() {
  const { k, asc } = estado.orden;
  const col = COLUMNAS.find((c) => c.k === k);
  const val = (f) => (col.v ? col.v(f) : f[k]);
  const filas = filasTabla().sort((a, b) => {
    const va = val(a), vb = val(b);
    const d = typeof va === 'string' ? va.localeCompare(vb) : va - vb;
    return (asc ? d : -d) || a.pos - b.pos;
  });
  const porPos = k === 'pos' && asc;
  const thead = el('thead', {}, el('tr', {}, COLUMNAS.map((c, i) => el('th', {
    scope: 'col', class: `${c.izq ? 'izq' : ''}${i < 2 ? ' fija' : ''}`, title: c.ayuda || null, style: i === 1 ? 'left:2.5rem' : null,
    'aria-sort': c.k === k ? (asc ? 'ascending' : 'descending') : null,
  }, el('button', { type: 'button', 'data-k': c.k }, c.t)))));
  const tbody = el('tbody');
  filas.forEach((f) => {
    const eq = equipo(f.id);
    const tr = el('tr', { class: porPos && (f.pos === 8 || f.pos === 24) ? 'corte' : null });
    for (const c of COLUMNAS) {
      if (c.k === 'pos') tr.append(el('td', { class: 'fija' }, f.pos));
      else if (c.k === 'equipo') tr.append(el('td', { class: 'izq fija', style: 'left:2.5rem' }, chipEquipo(eq)));
      else if (c.p) tr.append(el('td', { class: 'p' }, el('span', { class: 'v' }, pct(f[c.k])), medidor(f[c.k])));
      else tr.append(el('td', {}, (c.fmt || num)(c.v ? c.v(f) : f[c.k])));
    }
    tbody.append(tr);
  });
  return el('table', { class: 'datos' }, el('caption', { class: 'sec', style: 'caption-side:bottom;text-align:left;padding:0.5rem' },
    'Probabilidades de la simulación Montecarlo; "<0.1%" = posible pero muy improbable, "0%" = imposible.'), thead, tbody);
}

// ── Vista: partidos ──────────────────────────────────────────────────────

const NOMBRES_FASE = { liga: 'Jornada', playoff: 'Playoff', octavos: 'Octavos', cuartos: 'Cuartos', semis: 'Semifinal', final: 'Final' };

function filaPartido(m) {
  const L = equipo(m.local), V = equipo(m.visita);
  const pp = estado.probPartido.get(m.id);
  const jugado = m.estado === 'jugado';
  const marcador = jugado
    ? el('a', { class: 'marcador', href: `#/partido/${encodeURIComponent(m.id)}` }, `${m.gl}–${m.gv}`)
    : el('a', { class: 'marcador pend', href: `#/partido/${encodeURIComponent(m.id)}`, title: 'Ver detalle del partido' }, 'detalle');
  return el('div', { class: 'partido' },
    el('span', { class: 'fecha' }, fechaCorta(m.fecha)),
    el('span', { class: 'loc' }, chipEquipo(L)), marcador, chipEquipo(V),
    !jugado && pp ? barra1x2([pp.p_l, pp.p_e, pp.p_v], { titulo: `${L.codigo}–${V.codigo}` }) : el('span'),
    el('span', { class: 'mas-prob', title: 'Marcador más probable a 90\'' }, !jugado && pp ? `más prob. ${String(pp.marcador_mas_probable).replace('-', '–')}` : ''));
}

function vistaPartidos(main) {
  document.title = 'Partidos · Simulador Champions v2';
  const grupos = new Map();
  for (const m of estado.cal.partidos) {
    const clave = `${m.fase}|${m.jornada ?? ''}`;
    if (!grupos.has(clave)) grupos.set(clave, []);
    grupos.get(clave).push(m);
  }
  const lista = [...grupos.entries()].map(([clave, ms]) => {
    const [fase, j] = clave.split('|');
    const pend = ms.filter((m) => m.estado !== 'jugado').length;
    return { fase, j: Number(j) || 0, ms: ms.sort((a, b) => a.fecha.localeCompare(b.fecha) || a.id.localeCompare(b.id)), pend };
  });
  const proximas = lista.filter((g) => g.pend > 0).sort((a, b) => a.j - b.j);
  const jugadas = lista.filter((g) => g.pend === 0).sort((a, b) => b.j - a.j);
  main.append(el('h1', {}, 'Partidos'),
    el('p', { class: 'sec' }, 'Probabilidades a 90 minutos del modelo para cada partido pendiente. El detalle muestra la matriz de marcadores.'),
    leyenda1x2());
  for (const g of [...proximas, ...jugadas]) {
    const titulo = `${NOMBRES_FASE[g.fase] || g.fase}${g.fase === 'liga' ? ` ${g.j}` : ''}`;
    main.append(el('section', { class: 'jornada' },
      el('h2', {}, titulo, el('small', {}, g.pend ? `${g.pend} pendientes` : 'jugada')),
      el('div', { class: 'lista-partidos' }, g.ms.map(filaPartido))));
  }
}

// ── Vista: detalle de partido ────────────────────────────────────────────

async function vistaPartido(main, id) {
  const m = estado.cal.partidos.find((x) => x.id === id);
  if (!m) return vistaNoEncontrada(main);
  const L = equipo(m.local), V = equipo(m.visita);
  document.title = `${L.codigo}–${V.codigo} · Simulador Champions v2`;
  main.append(el('p', { class: 'sec' }, el('a', { href: '#/partidos' }, '← Partidos')),
    el('h1', {}, chipEquipo(L), ' vs ', chipEquipo(V)),
    el('p', { class: 'sec' }, `${NOMBRES_FASE[m.fase] || m.fase}${m.fase === 'liga' ? ` ${m.jornada}` : ''} · ${fechaLarga(m.fecha)}${m.neutral ? ' · cancha neutral' : ''}`));
  if (m.estado === 'jugado') {
    main.append(el('div', { class: 'fichas' }, ficha('Resultado a 90\'', `${m.gl}–${m.gv}`, 'partido jugado'), ...(m.gl120 != null
      ? [ficha('Tras la prórroga', `${m.gl120}–${m.gv120}`, m.pen_l != null ? `penales ${m.pen_l}–${m.pen_v}` : '')] : [])),
    aviso('Para partidos ya jugados no se muestra un pronóstico: los parámetros actuales ya incluyen ese resultado.'));
    return;
  }
  const cont = el('div', {}, el('p', { class: 'cargando' }, 'Calculando con Motor2…'));
  main.append(cont);
  let r = null;
  try {
    const M = await motor();
    r = M.probPartido(m.local, m.visita, { neutral: !!m.neutral });
  } catch (e) {
    const pp = estado.probPartido.get(m.id);
    cont.replaceChildren(aviso(`No se pudo cargar Motor2 (${e.message}).`, true));
    if (pp) cont.append(barra1x2([pp.p_l, pp.p_e, pp.p_v], { titulo: `${L.codigo}–${V.codigo}` }), leyenda1x2());
    return;
  }
  const [lamL, lamV] = r.lambdas;
  const mat = r.matriz;
  const dim = Math.round(Math.sqrt(mat.length));
  let over25 = 0, ambos = 0, cero = 0;
  for (let i = 0; i < dim; i++) for (let j = 0; j < dim; j++) {
    const p = mat[i * dim + j];
    if (i + j >= 3) over25 += p;
    if (i > 0 && j > 0) ambos += p;
    if (j === 0) cero += p;
  }
  let imax = 0;
  for (let k = 1; k < mat.length; k++) if (mat[k] > mat[imax]) imax = k;
  cont.replaceChildren(
    el('section', { class: 'panel' }, el('h2', { style: 'margin-top:0' }, 'Resultado a 90 minutos'),
      barra1x2([r.pL, r.pE, r.pV], { titulo: `${L.codigo}–${V.codigo}`, nombres: [`Gana ${L.nombre}`, 'Empate', `Gana ${V.nombre}`] }),
      leyenda1x2([`Gana ${L.nombre}`, 'Empate', `Gana ${V.nombre}`])),
    el('div', { class: 'fichas' },
      ficha(`Goles esperados ${L.codigo}`, num(lamL, 2), 'λ del local'),
      ficha(`Goles esperados ${V.codigo}`, num(lamV, 2), 'λ de la visita'),
      ficha('Marcador más probable', `${Math.floor(imax / dim)}–${imax % dim}`, pct(mat[imax])),
      ficha('Más de 2.5 goles', pct(over25), `ambos marcan: ${pct(ambos)}`),
      ficha(`${L.codigo} sin recibir goles`, pct(cero), 'valla invicta del local')),
    el('section', { class: 'panel' }, el('h2', { style: 'margin-top:0' }, 'Probabilidad de cada marcador'),
      el('p', { class: 'sec chico' }, 'Matriz Dixon-Coles (MODELO §3). La celda con borde amarillo es la más probable; se muestran los marcadores hasta 6 goles por lado.'),
      mapaMarcador(mat, { nomL: L.nombre, nomV: V.nombre })));
}

// ── Vista: equipo ────────────────────────────────────────────────────────

function vistaEquipo(main, id) {
  const eq = estado.eq.get(id);
  const pe = estado.prob?.equipos.find((e) => e.id === id);
  if (!eq || !pe) return vistaNoEncontrada(main);
  document.title = `${eq.nombre} · Simulador Champions v2`;
  const t = estado.tabla.get(id);
  const pr = estado.params?.equipos?.[id];
  main.append(el('p', { class: 'sec' }, el('a', { href: '#/' }, '← Probabilidades')),
    el('h1', {}, chipEquipo(eq, { enlace: false })),
    el('div', { class: 'fichas' },
      ficha('Campeón', pct(pe.p_campeon), `octavos: ${pct(pe.p_octavos)}`, true),
      ficha('Posición actual', `${t.pos}.º`, `${t.pts} pts · DG ${conSigno(t.dg)} · ${t.pj} PJ`),
      ficha('Puntos esperados', num(pe.pts_esperados, 1), 'al final de la fase de liga'),
      pr ? ficha('Elo', num(pr.elo, 0), `ataque ${conSigno(pr.a, 2)} · defensa ${conSigno(pr.d, 2)} (en defensa, menos es mejor)`) : null),
    el('section', { class: 'panel' }, el('h2', { style: 'margin-top:0' }, 'Hasta dónde llega'),
      barrasEtapas([['Top 8', pe.p_top8], ['Octavos', pe.p_octavos], ['Cuartos', pe.p_cuartos],
        ['Semifinal', pe.p_semis], ['Final', pe.p_final], ['Campeón', pe.p_campeon]])),
    el('section', { class: 'panel' }, el('h2', { style: 'margin-top:0' }, 'Posición final en la fase de liga'),
      columnasPosicion(pe.dist_posicion, { ancho: Math.max(420, Math.min(1000, main.clientWidth - 60)) }),
      el('details', {}, el('summary', { class: 'sec chico' }, 'Ver como tabla'),
        el('table', { class: 'datos', style: 'max-width:320px' },
          el('thead', {}, el('tr', {}, el('th', { scope: 'col' }, 'Posición'), el('th', { scope: 'col' }, 'Probabilidad'))),
          el('tbody', {}, pe.dist_posicion.map((p, k) => el('tr', {}, el('td', {}, `${k + 1}.º`), el('td', {}, pct(p)))))))));
  const prox = estado.cal.partidos.filter((m) => m.estado !== 'jugado' && (m.local === id || m.visita === id));
  if (prox.length) {
    main.append(el('h2', {}, 'Próximos partidos'), leyenda1x2(), el('div', { class: 'lista-partidos' }, prox.map(filaPartido)));
  }
}

// ── Vista: ¿qué pasa si…? ────────────────────────────────────────────────

const N_OPCIONES = [2000, 10000];
const baseCache = new Map();

/** Matriz condicionada: deja solo las celdas del resultado elegido y renormaliza; o un marcador exacto. */
function matrizCondicionada(mat, eleccion, gl, gv) {
  const dim = Math.round(Math.sqrt(mat.length));
  const out = new Array(mat.length).fill(0);
  if (eleccion === 'exacto') {
    out[Math.min(gl, dim - 1) * dim + Math.min(gv, dim - 1)] = 1;
    return out;
  }
  let s = 0;
  for (let i = 0; i < dim; i++) for (let j = 0; j < dim; j++) {
    const ok = eleccion === '1' ? i > j : eleccion === 'X' ? i === j : i < j;
    if (ok) { out[i * dim + j] = mat[i * dim + j]; s += mat[i * dim + j]; }
  }
  return out.map((p) => p / s);
}

async function vistaQuePasaSi(main) {
  document.title = '¿Qué pasa si…? · Simulador Champions v2';
  main.append(el('h1', {}, '¿Qué pasa si…?'),
    el('p', { class: 'sec' }, 'Fija el resultado de partidos pendientes y vuelve a simular el torneo en tu navegador (Web Worker). "1/X/2" condiciona el partido a ese resultado manteniendo la probabilidad relativa de cada marcador; "Marcador" lo fija exacto.'));
  const pend = estado.cal.partidos.filter((m) => m.estado !== 'jugado').sort((a, b) => a.fecha.localeCompare(b.fecha) || a.id.localeCompare(b.id));
  if (!pend.length) { main.append(aviso('No quedan partidos pendientes.')); return; }
  let M;
  try { M = await motor(); } catch (e) { main.append(aviso(`No se pudo cargar Motor2 (${e.message}).`, true)); return; }

  const elecciones = new Map();
  const filas = el('div', { class: 'lista-partidos' });
  for (const m of pend) {
    const L = equipo(m.local), V = equipo(m.visita);
    const nombre = `qps-${m.id}`;
    const exacto = el('span', { class: 'exacto', hidden: true },
      el('input', { type: 'number', min: 0, max: 10, value: 1, 'aria-label': `Goles de ${L.nombre}` }), '–',
      el('input', { type: 'number', min: 0, max: 10, value: 0, 'aria-label': `Goles de ${V.nombre}` }));
    const opciones = el('span', { class: 'segmentado opciones', role: 'radiogroup', 'aria-label': `${L.nombre} vs ${V.nombre}` },
      [['sim', 'Simular'], ['1', '1'], ['X', 'X'], ['2', '2'], ['exacto', 'Marcador']].map(([v, t], i) => el('label', {},
        el('input', { type: 'radio', name: nombre, value: v, checked: i === 0 }), el('span', {}, t))));
    opciones.addEventListener('change', (e) => {
      elecciones.set(m.id, e.target.value);
      exacto.hidden = e.target.value !== 'exacto';
    });
    filas.append(el('div', { class: 'fila-qps' }, el('span', { class: 'loc' }, chipEquipo(L)),
      el('span', { class: 'sec chico' }, `J${m.jornada} · ${fechaCorta(m.fecha)}`), chipEquipo(V),
      el('span', {}, opciones, ' ', exacto)));
    elecciones.set(m.id, 'sim');
    filas.lastChild.dataset.id = m.id;
  }
  const selN = el('select', { 'aria-label': 'Torneos a simular' }, N_OPCIONES.map((n) => el('option', { value: n }, `${num(n)} torneos`)));
  const boton = el('button', { class: 'boton primario', type: 'button' }, 'Re-simular');
  const limpiar = el('button', { class: 'boton', type: 'button' }, 'Limpiar');
  const salida = el('div', { 'aria-live': 'polite' });
  main.append(el('div', { class: 'controles' }, boton, selN, limpiar), filas, el('h2', {}, 'Resultado'), salida);

  limpiar.addEventListener('click', () => {
    for (const r of filas.querySelectorAll('input[type="radio"][value="sim"]')) r.checked = true;
    for (const x of filas.querySelectorAll('.exacto')) x.hidden = true;
    for (const id of elecciones.keys()) elecciones.set(id, 'sim');
    salida.replaceChildren();
  });

  boton.addEventListener('click', async () => {
    const n = Number(selN.value);
    const opciones = { n, semilla: estado.prob?.semilla ?? 2026, s: Math.max(1, Math.round(n / 50)), m: 50, kSim: estado.params?.k_sim ?? 0 };
    const cal = structuredClone(estado.cal);
    const fijados = [];
    for (const p of cal.partidos) {
      const e = elecciones.get(p.id);
      if (!e || e === 'sim') continue;
      const fila = filas.querySelector(`[data-id="${CSS.escape(p.id)}"]`);
      const [gl, gv] = [...fila.querySelectorAll('input[type="number"]')].map((x) => Math.max(0, Math.min(10, Math.round(Number(x.value) || 0))));
      const r = M.probPartido(p.local, p.visita, { neutral: !!p.neutral });
      p.matriz = matrizCondicionada(r.matriz, e, gl, gv);
      fijados.push(`${equipo(p.local).codigo}–${equipo(p.visita).codigo}: ${e === 'exacto' ? `${gl}–${gv}` : e}`);
    }
    if (!fijados.length) { salida.replaceChildren(aviso('Elige al menos un resultado (1, X, 2 o marcador).')); return; }
    boton.disabled = true;
    salida.style.opacity = '0.5';
    try {
      const clave = JSON.stringify(opciones);
      if (!baseCache.has(clave)) baseCache.set(clave, simularEnWorker(estado.cal, opciones));
      const t0 = performance.now();
      const [base, nuevo] = await Promise.all([baseCache.get(clave), simularEnWorker(cal, opciones)]);
      salida.replaceChildren(tablaComparada(base, nuevo, n, fijados, performance.now() - t0));
    } catch (e) {
      baseCache.clear();
      salida.replaceChildren(aviso(`La simulación falló: ${e.message}`, true));
    } finally {
      boton.disabled = false;
      salida.style.opacity = '';
    }
  });
}

function delta(d) {
  const pp = d * 100;
  if (Math.abs(pp) < 0.05) return null;
  return el('span', { class: `delta ${pp > 0 ? 'sube' : 'baja'}` }, `${pp > 0 ? '▲ +' : '▼ −'}${num(Math.abs(pp), 1)} pp`);
}

function tablaComparada(base, nuevo, n, fijados, ms) {
  const b = new Map(base.equipos.map((e) => [e.id, e]));
  const filas = nuevo.equipos.map((e) => ({ e, o: b.get(e.id) })).sort((x, y) => y.e.p_top8 - x.e.p_top8 || y.e.p_campeon - x.e.p_campeon);
  const se = Math.sqrt(0.25 / n) * 100;
  const tbody = el('tbody', {}, filas.map(({ e, o }) => {
    const cambia = Math.abs(e.p_top8 - o.p_top8) >= 0.01 || Math.abs(e.p_octavos - o.p_octavos) >= 0.01 || Math.abs(e.p_campeon - o.p_campeon) >= 0.005;
    return el('tr', { class: cambia ? 'cambio' : null },
      el('td', { class: 'izq' }, chipEquipo(equipo(e.id))),
      ...['p_top8', 'p_octavos', 'p_campeon'].map((k) => el('td', { class: 'p' }, el('span', { class: 'v' }, pct(e[k]), delta(e[k] - o[k])), medidor(e[k]))));
  }));
  return el('div', {},
    el('p', { class: 'sec chico' }, `Fijados: ${fijados.join(' · ')}. ${num(n)} torneos en ${num(ms / 1000, 2)} s (con la misma semilla que la línea base). Error típico de una probabilidad de 50%: ±${num(se, 1)} pp; diferencias menores son ruido de simulación.`),
    el('div', { class: 'tabla-envoltura' }, el('table', { class: 'datos' },
      el('thead', {}, el('tr', {}, ['Equipo', 'Top 8', 'Octavos', 'Campeón'].map((t, i) => el('th', { scope: 'col', class: i ? null : 'izq' }, t)))), tbody)));
}

// ── Vista: en vivo ───────────────────────────────────────────────────────

async function vistaEnVivo(main) {
  document.title = 'En vivo · Simulador Champions v2';
  main.append(el('h1', {}, 'En vivo'),
    el('p', { class: 'sec' }, 'Probabilidades durante el partido: Poisson no homogéneo que parte de los goles esperados del modelo pre-partido y descuenta el tiempo ya jugado, con el descuento esperado de cada tiempo (MODELO §6).'));
  let EV = null;
  try { EV = await import('../motor/enVivo.js'); } catch { EV = null; }
  if (!EV) { main.append(aviso('El modelo en vivo (motor/enVivo.js) todavía no está publicado.')); return; }
  const { montarEnVivo } = await import('./envivo_vista.js');
  await montarEnVivo(main, { estado, motor, equipo, simularEnWorker, EV, CONFIG });
}

// ── Vista: metodología ───────────────────────────────────────────────────

function tablaMetricas(bloque) {
  // Valor arriba y su IC 95 % debajo, en letra chica: así la tabla entra en el ancho de la prosa.
  const ic = (a, b, f) => el('span', { class: 'ic' }, `[${f(a, 4)}, ${f(b, 4)}]`);
  const celda = (x, rango, f = num) => el('td', {}, f(x, 4), rango ? ic(rango[0], rango[1], f) : null);
  return el('div', { class: 'tabla-envoltura' }, el('table', { class: 'datos metricas' },
    el('caption', { class: 'sec chico' }, 'Debajo de cada valor, su intervalo de confianza del 95 % (bootstrap).'),
    el('thead', {}, el('tr', {}, ['Modelo', 'RPS', 'Log-loss', 'Brier', `Δ RPS vs ${bloque.referencia_nombre || 'referencia'}`]
      .map((t, i) => el('th', { scope: 'col', class: i ? null : 'izq' }, t)))),
    el('tbody', {}, bloque.modelos.map((m) => el('tr', {},
      el('td', { class: 'izq' }, m.nombre), celda(m.rps, m.rps_ic), celda(m.log_loss, m.log_loss_ic), celda(m.brier, m.brier_ic),
      m.delta_rps == null ? el('td', {}, '—') : celda(m.delta_rps, m.delta_ic, conSigno))))));
}

function vistaMetodologia(main) {
  document.title = 'Metodología · Simulador Champions v2';
  const met = estado.metricas;
  const p = el('div', { class: 'prosa' },
    el('h1', {}, 'Metodología'),
    el('p', {}, 'El motor v1 era un Poisson log-lineal con cinco estadísticas estimadas a mano y coeficientes fijos, sin validar. El v2 estima la fuerza de cada equipo con datos y solo incorpora un componente si mejora el RPS fuera de muestra con un intervalo de confianza que no se solapa.'),
    el('h2', {}, 'Qué cambió frente al motor v1'),
    el('ul', {},
      el('li', {}, 'Goles: Poisson con ataque y defensa por equipo (modelo de Maher) y ventaja de local que se anula en sede neutral, ajustado por máxima verosimilitud con los últimos 5 años de partidos de ligas y copas europeas (MODELO §3). Se probaron uno por uno la corrección de marcadores bajos de Dixon-Coles (ρ), el decaimiento temporal, la penalización ridge, la fuerza de liga y la diferencia de Elo: ninguno bajó el RPS en la Champions con un IC entero por debajo de cero, así que quedaron apagados.'),
      el('li', {}, 'Validación walk-forward: cada pronóstico usa solo datos anteriores al partido; métrica principal RPS sobre el resultado a 90\' (MODELO §8). Temporadas 2016-17 a 2020-21 para elegir hiperparámetros y 2021-22 a 2025-26 como prueba final, tocada una sola vez por fase.'),
      el('li', {}, 'Torneo: calendario real de la fase de liga, desempates del Art. 18.01, playoff, cuadro, ida y vuelta, prórroga y penales; 10,000 torneos con incertidumbre en los parámetros (MODELO §7).'),
      el('li', {}, 'Mercado: en las ligas las cuotas de cierre pronostican mejor que el modelo (tabla de abajo), así que, cuando hay cuotas de un partido, se usan. Para la Champions todavía no hay cuotas cargadas.'),
      el('li', {}, 'Racha dentro del torneo (K_sim): solo actúa a través de la diferencia de Elo; como el modelo final no la usa, queda en 0.'),
      el('li', {}, 'En vivo: Poisson no homogéneo que parte de los goles esperados del modelo pre-partido (MODELO §6). La corrección con xG sintético y los efectos del marcador y de las rojas están implementados, pero en las repeticiones de partidos de StatsBomb ninguno mejoró el RPS con un IC que no se solape, así que quedan apagados.')),
    el('h2', {}, 'Resultados fuera de muestra'));
  if (met?.ucl) {
    p.append(el('p', { class: 'sec chico' }, `Partidos UCL ${met.ucl.desde}–${met.ucl.hasta}, n = ${num(met.ucl.n)}. RPS: menor es mejor.`), tablaMetricas(met.ucl));
    if (met.ligas) p.append(el('h3', {}, 'Ligas con cuotas de cierre'), el('p', { class: 'sec chico' }, `n = ${num(met.ligas.n)}.`), tablaMetricas(met.ligas));
    if (met.selecciones) p.append(el('h3', {}, 'Selecciones'), el('p', { class: 'sec chico' }, met.selecciones.descripcion || ''), tablaMetricas(met.selecciones));
    if (met.trps?.length) {
      const ic = (r) => (r.trps_ic ? `[${num(r.trps_ic[0], 4)}, ${num(r.trps_ic[1], 4)}]` : '—');
      p.append(el('h3', {}, 'Torneos completos (TRPS)'),
        el('p', { class: 'sec chico' }, 'Simulación desde cero con los parámetros congelados el día del primer partido. Menor es mejor. "Todos iguales" = mismo modelo con todos los equipos de igual fuerza, como referencia.'),
        el('div', { class: 'tabla-envoltura' }, el('table', { class: 'datos' },
          el('thead', {}, el('tr', {}, ['Torneo', 'K_sim', 'TRPS', 'IC 95%', 'Todos iguales'].map((t, i) => el('th', { scope: 'col', class: i ? null : 'izq' }, t)))),
          el('tbody', {}, met.trps.map((r) => el('tr', {}, el('td', { class: 'izq' }, r.torneo), el('td', {}, num(r.k_sim, 1)),
            el('td', {}, num(r.trps, 4)), el('td', {}, ic(r)), el('td', {}, r.trps_nulo == null ? '—' : num(r.trps_nulo, 4))))))));
    }
    for (const f of met.figuras || []) p.append(el('figure', {}, el('img', { src: f.src, alt: f.alt, loading: 'lazy' }), el('figcaption', {}, f.alt)));
  } else {
    p.append(aviso('Las métricas del modelo final se publican al cerrar la Fase 3 (public/data/metricas.json).'));
  }
  p.append(el('h2', {}, 'Documentación'), el('ul', {},
    el('li', {}, enlaceDoc('docs/MODELO.md', 'Especificación matemática (MODELO.md)')),
    el('li', {}, enlaceDoc('docs/experimentos.md', 'Registro de experimentos con IC')),
    el('li', {}, enlaceDoc('docs/decisiones.md', 'Decisiones y alternativas descartadas')),
    el('li', {}, enlaceDoc('docs/explicaciones', 'Explicaciones paso a paso (Dixon-Coles, Elo, mercado, racha, en vivo, xG sintético)'))));
  main.append(p);
}

// ── Vista: fuentes y atribuciones (regla 6) ──────────────────────────────

function vistaFuentes(main) {
  document.title = 'Fuentes y atribuciones · Simulador Champions v2';
  // El logo de StatsBomb es obligatorio al publicar análisis con sus datos; el archivo lo agrega Hideki
  // (docs/PENDIENTES.md) y entonces se activa CONFIG.LOGO_STATSBOMB. Sin él, queda la atribución en texto.
  const logo = CONFIG.LOGO_STATSBOMB ? el('img', { class: 'logo-fuente', src: 'public/img/statsbomb.png', alt: 'StatsBomb' }) : null;
  const fuente = (nombre, url, texto) => el('li', {}, el('a', { href: url, rel: 'noopener' }, nombre), ` — ${texto}`);
  main.append(el('div', { class: 'prosa' },
    el('h1', {}, 'Fuentes y atribuciones'),
    el('p', {}, 'Solo usamos archivos con licencia o APIs oficiales; nada de scraping. Los datos crudos no se publican: aquí solo hay parámetros, Elo y probabilidades calculados por nosotros, y el calendario mínimo.'),
    el('ul', {},
      fuente('openfootball/champions-league', 'https://github.com/openfootball/champions-league', 'resultados históricos de competiciones UEFA (CC0 1.0).'),
      fuente('Football-Data.co.uk', 'https://www.football-data.co.uk', 'ligas domésticas: goles, tiros a puerta y cuotas de cierre.'),
      fuente('football-data.org', 'https://www.football-data.org', 'calendario y resultados de la temporada en curso (plan gratuito).'),
      el('li', {}, el('a', { href: 'https://github.com/statsbomb/open-data', rel: 'noopener' }, 'StatsBomb Open Data'),
        ' — datos de StatsBomb, usados para calibrar el xG sintético del modo en vivo. ', logo),
      fuente('World Football Elo Ratings', 'https://www.eloratings.net', 'referencia para validar nuestro Elo de selecciones.'),
      fuente('The Odds API', 'https://the-odds-api.com', 'cuotas actuales (si hay key configurada).'),
      fuente('OddsPapi', 'https://oddspapi.io', 'cuotas de cierre históricas (si hay key configurada).'),
      fuente('API-Football', 'https://www.api-football.com', 'datos en vivo, solo a través de nuestro proxy (la key nunca llega al navegador).')),
    el('h2', {}, 'Identidad visual'),
    el('p', {}, 'Sin escudos ni logos de clubes, UEFA o FIFA. Los códigos de 3 letras y los colores de cada equipo son propios del proyecto.'),
    el('h2', {}, 'Aviso'),
    el('p', {}, 'Las probabilidades son estimaciones de un modelo estadístico, no consejos de apuesta.'),
    el('p', {}, 'Detalle de licencias y de qué se publica: ', enlaceDoc('docs/fuentes.md', 'docs/fuentes.md'), '.')));
}

function vistaNoEncontrada(main) {
  document.title = 'No encontrado · Simulador Champions v2';
  main.append(el('h1', {}, 'No encontrado'), el('p', {}, el('a', { href: '#/' }, 'Volver a las probabilidades')));
}

// ── Enrutador, pie e inicio ──────────────────────────────────────────────

const RUTAS = {
  '': vistaTabla, partidos: vistaPartidos, partido: vistaPartido, equipo: vistaEquipo,
  'que-pasa-si': vistaQuePasaSi, 'en-vivo': vistaEnVivo, metodologia: vistaMetodologia, fuentes: vistaFuentes,
};
const NAV_DE = { '': 'tabla', equipo: 'tabla', partido: 'partidos' };

async function enrutar() {
  const [, ruta = '', arg = ''] = (location.hash || '#/').match(/^#\/?([^/]*)\/?(.*)$/) || [];
  const main = document.getElementById('vista');
  const activo = NAV_DE[ruta] ?? ruta;
  for (const a of document.querySelectorAll('#nav a')) {
    if (a.dataset.ruta === activo) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  }
  main.replaceChildren();
  if (estado.params?.provisional) {
    main.append(aviso('Parámetros provisionales: el modelo validado todavía no está publicado; estos números son de prueba.'));
  }
  try {
    await (RUTAS[ruta] || vistaNoEncontrada)(main, decodeURIComponent(arg));
  } catch (e) {
    main.append(aviso(`Error al mostrar esta vista: ${e.message}`, true));
    console.error(e);
  }
  main.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}

function pintarPie() {
  const { prob, params } = estado;
  const pie = document.getElementById('pie');
  pie.replaceChildren(
    el('p', {}, `Modelo: ${params?.modelo ?? '—'}${params?.provisional ? ' (provisional)' : ''} · parámetros al ${params ? fechaLarga(params.fecha_corte) : '—'}`
      + (prob ? ` · ${num(prob.n_torneos)} torneos, semilla ${prob.semilla}, K_sim ${prob.k_sim}` : '')),
    el('p', {}, 'Simulador Champions v2 · Hideki Fukuhara, Angel Vargas y Leonardo Abanto · software registrado ante INDECOPI · ',
      el('a', { href: '#/fuentes' }, 'Fuentes y atribuciones'), ' · ', el('a', { href: CONFIG.REPO, rel: 'noopener' }, 'código')),
    el('p', {}, 'Probabilidades de un modelo estadístico, no consejos de apuesta.'));
}

async function iniciar() {
  iniciarTooltips();
  const main = document.getElementById('vista');
  const [cal, prob, params, metricas] = await Promise.allSettled(
    ['calendario_ucl.json', 'probabilidades_ucl.json', 'params_ucl.json', 'metricas.json'].map(cargarJSON));
  if (cal.status !== 'fulfilled') {
    main.replaceChildren(aviso(`No se pudo leer el calendario: ${cal.reason?.message}`, true));
    return;
  }
  estado.cal = cal.value;
  estado.prob = prob.status === 'fulfilled' ? prob.value : null;
  estado.params = params.status === 'fulfilled' ? params.value : null;
  estado.metricas = metricas.status === 'fulfilled' ? metricas.value : null;
  estado.eq = new Map(estado.cal.equipos.map((e) => [e.id, e]));
  estado.tabla = tablaActual(estado.cal);
  for (const p of estado.prob?.partidos || []) estado.probPartido.set(p.id, p);
  pintarPie();
  window.addEventListener('hashchange', enrutar);
  await enrutar();
}

iniciar();
