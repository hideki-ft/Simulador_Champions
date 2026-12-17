// envivo_vista.js — modo en vivo de la web (PLAN Fase 6/7, MODELO §6).
// Estado manual (minuto, goles, rojas, tiros) o, si hay proxy desplegado, el de API-Football vía
// nuestro Worker de Cloudflare (la key nunca llega al navegador). enVivo.js da el 1X2 a 90' y la
// distribución del marcador final; con esa matriz el Worker re-simula el torneo (P(campeón) en vivo).

import { el, pct, num, chipEquipo, barra1x2, leyenda1x2, mapaMarcador, medidor, fechaCorta } from './graficos.js';

const aviso = (t, error = false) => el('p', { class: `aviso${error ? ' error' : ''}` }, t);

/** Pliega la matriz de enVivo (filas × columnas variables) a 11 × 11, la convención de Motor2. */
export function plegar(res, dim = 11) {
  const out = new Float64Array(dim * dim);
  for (let i = 0; i < res.filas; i++) {
    for (let j = 0; j < res.columnas; j++) {
      const p = res.matriz[i * res.columnas + j];
      if (p) out[Math.min(i, dim - 1) * dim + Math.min(j, dim - 1)] += p;
    }
  }
  return out;
}

function numero(etq, valor, { min = 0, max = 30, paso = 1 } = {}) {
  const input = el('input', { type: 'number', min, max, step: paso, value: valor, 'aria-label': etq });
  return { input, nodo: el('label', { class: 'chico sec', style: 'display:grid;gap:0.15rem' }, etq, input) };
}

export async function montarEnVivo(main, { estado, motor, equipo, simularEnWorker, EV, CONFIG }) {
  let M;
  try { M = await motor(); } catch (e) { main.append(aviso(`No se pudo cargar Motor2 (${e.message}).`, true)); return; }
  const leerJSON = (url) => fetch(url).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  // Pesos del xG sintético y parámetros calibrados del modo en vivo (MODELO §6; sin archivo → PARAMS_DEFECTO).
  const [pesos, calib] = await Promise.all([leerJSON('public/data/xg_sintetico.json'), leerJSON('public/data/envivo.json')]);
  const paramsEV = calib?.params ?? {};
  // Qué componentes publica envivo.json (regla de activación: solo los que mejoraron el RPS con IC < 0).
  const comps = calib?.calibracion?.componentes;
  const NOMBRES = { 'xG (Gamma-Poisson)': 'corrección con el xG', marcador: 'efecto del marcador', rojas: 'efecto de las rojas' };
  const apagados = comps ? Object.entries(comps).filter(([, c]) => !c.activo).map(([n]) => NOMBRES[n] ?? n) : [];
  const xgActivo = paramsEV.usarXg !== false;
  const notaModelo = el('p', { class: 'sec chico', 'data-prueba': 'envivo-componentes' }, apagados.length
    ? `Configuración publicada: ${apagados.length === 3 ? 'Poisson puro con los goles esperados del modelo pre-partido' : 'parcial'}. `
      + `Implementados pero apagados (no mejoraron el RPS con un IC que no se solape en las repeticiones de StatsBomb): ${apagados.join(', ')}.`
    : 'Configuración de MODELO §6 (xG, marcador y rojas).');
  const pend = estado.cal.partidos.filter((m) => m.estado !== 'jugado')
    .sort((a, b) => a.fecha.localeCompare(b.fecha) || a.id.localeCompare(b.id));
  if (!pend.length) { main.append(aviso('No quedan partidos pendientes para seguir en vivo.')); return; }

  // ── Controles ──
  const selPartido = el('select', { 'aria-label': 'Partido' }, pend.map((m) => el('option', { value: m.id },
    `${fechaCorta(m.fecha)} · ${equipo(m.local).nombre} vs ${equipo(m.visita).nombre}`)));
  const selPeriodo = el('select', { 'aria-label': 'Periodo' },
    [['1T', 'Primer tiempo'], ['DES', 'Descanso'], ['2T', 'Segundo tiempo'], ['FIN', 'Terminó (90\')']].map(([v, t]) => el('option', { value: v }, t)));
  const minuto = el('input', { type: 'range', min: 0, max: 95, value: 0, 'aria-label': 'Minuto' });
  const minutoTxt = el('b', { class: 'num' }, "0'");
  const campos = {};
  const columnaEquipo = (lado) => {
    const g = numero('Goles', 0, { max: 15 }), r = numero('Rojas', 0, { max: 5 });
    const tp = numero('Tiros a puerta', 0, { max: 40 }), ta = numero('Tiros en el área', 0, { max: 60 });
    const pe = numero('Penales', 0, { max: 5 });
    campos[lado] = { g: g.input, r: r.input, tp: tp.input, ta: ta.input, pe: pe.input };
    const xgTxt = el('span', { class: 'num' }, '—');
    campos[lado].xgTxt = xgTxt;
    const cab = el('div', { class: 'cab-equipo' });
    campos[lado].cab = cab;
    return el('div', { class: 'panel', style: 'margin:0' }, cab,
      el('div', { style: 'display:grid;grid-template-columns:repeat(auto-fit,minmax(7rem,1fr));gap:0.6rem;margin-top:0.6rem' },
        g.nodo, r.nodo, tp.nodo, ta.nodo, pe.nodo),
      el('p', { class: 'sec chico', style: 'margin:0.5rem 0 0' }, 'xG sintético acumulado: ', xgTxt));
  };
  const ejemplo = el('button', { class: 'boton', type: 'button', 'data-prueba': 'envivo-escenario' }, 'Ejemplo: 1–0 al 60\'');
  const botonTorneo = el('button', { class: 'boton primario', type: 'button' }, '¿Cómo cambia el torneo?');
  const salida = el('div', { 'aria-live': 'polite' });
  const torneo = el('div', { 'aria-live': 'polite' });

  let conexion = null;
  const proxy = CONFIG.PROXY_URL
    ? (() => {
      const id = el('input', { type: 'text', inputmode: 'numeric', size: 10, 'aria-label': 'ID del partido en API-Football' });
      const b = el('button', { class: 'boton', type: 'button' }, 'Conectar');
      const est = el('span', { class: 'sec chico' }, '');
      b.addEventListener('click', () => conectar(id.value.trim(), est));
      return el('div', { class: 'controles' }, el('span', {}, 'En vivo vía proxy: '), id, b, est);
    })()
    : aviso('El proxy en vivo (Cloudflare Worker) todavía no está desplegado; mientras tanto el estado del partido se carga a mano. Ver docs/PENDIENTES.md.');

  main.append(notaModelo, proxy,
    el('div', { class: 'controles' }, selPartido, selPeriodo, el('label', { class: 'chico sec' }, 'Minuto ', minuto, ' ', minutoTxt), ejemplo),
    el('div', { style: 'display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:1rem;margin-bottom:1rem' },
      columnaEquipo('L'), columnaEquipo('V')),
    salida, el('div', { class: 'controles' }, botonTorneo), torneo);
  main.append(el('span', { 'data-prueba': 'envivo-listo', hidden: true }));

  const partido = () => pend.find((m) => m.id === selPartido.value);
  const leer = (x) => Math.max(0, Number(x.value) || 0);

  function estadoActual() {
    const min = Number(minuto.value);
    const per = selPeriodo.value;
    const minutos = per === 'FIN' ? 90 : Math.min(min, 90);
    const xg = (lado) => (pesos ? EV.xgSintetico({ minutos, tirosPuerta: leer(campos[lado].tp), tirosArea: leer(campos[lado].ta), penales: leer(campos[lado].pe) }, pesos) : null);
    return { minuto: per === 'FIN' ? 90 : per === 'DES' ? 45 : min, periodo: per,
      gL: leer(campos.L.g), gV: leer(campos.V.g), rojasL: leer(campos.L.r), rojasV: leer(campos.V.r), xgL: xg('L'), xgV: xg('V') };
  }

  let ultimo = null;
  function calcular() {
    const m = partido();
    const L = equipo(m.local), V = equipo(m.visita);
    campos.L.cab.replaceChildren(el('span', { class: 'sec chico' }, 'Local '), chipEquipo(L));
    campos.V.cab.replaceChildren(el('span', { class: 'sec chico' }, 'Visita '), chipEquipo(V));
    minutoTxt.textContent = `${minuto.value}'`;
    const pre = M.probPartido(m.local, m.visita, { neutral: !!m.neutral });
    const st = estadoActual();
    campos.L.xgTxt.textContent = st.xgL == null ? 'sin pesos' : num(st.xgL, 2);
    campos.V.xgTxt.textContent = st.xgV == null ? 'sin pesos' : num(st.xgV, 2);
    const r = EV.predecir(st, pre.lambdas, paramsEV);
    const m11 = plegar(r);
    ultimo = { m, m11 };
    const nombres = [`Gana ${L.nombre}`, 'Empate', `Gana ${V.nombre}`];
    salida.replaceChildren(el('section', { class: 'panel', 'data-prueba': 'envivo-resultado' },
      el('h2', { style: 'margin-top:0' }, `${L.codigo} ${st.gL}–${st.gV} ${V.codigo} · ${st.periodo === 'FIN' ? 'final' : `${st.minuto}'`}`),
      el('p', { class: 'sec chico' }, 'Ahora'),
      barra1x2([r.pL, r.pE, r.pV], { titulo: 'Ahora', nombres }),
      el('p', { class: 'sec chico', style: 'margin-top:0.6rem' }, 'Antes del partido'),
      barra1x2([pre.pL, pre.pE, pre.pV], { titulo: 'Antes del partido', nombres }),
      leyenda1x2(nombres),
      el('div', { class: 'fichas' },
        el('div', { class: 'ficha' }, el('div', { class: 'etq' }, 'Marcador final más probable'),
          el('div', { class: 'val' }, `${r.masProbable.gL}–${r.masProbable.gV}`), el('div', { class: 'sub' }, pct(r.masProbable.p))),
        el('div', { class: 'ficha' }, el('div', { class: 'etq' }, 'Goles finales esperados'),
          el('div', { class: 'val' }, `${num(r.golesEsperados[0], 2)} – ${num(r.golesEsperados[1], 2)}`), el('div', { class: 'sub' }, `antes: ${num(pre.lambdas[0], 2)} – ${num(pre.lambdas[1], 2)}`)),
        el('div', { class: 'ficha' }, el('div', { class: 'etq' }, 'Tasa de gol actualizada (λ)'),
          el('div', { class: 'val' }, `${num(r.lambdaPost[0], 2)} – ${num(r.lambdaPost[1], 2)}`), el('div', { class: 'sub' }, `por 90', ${xgActivo ? 'con el xG' : 'sin xG (apagado)'}; consumido ${pct(r.H, 0)} del partido`))),
      el('h3', {}, 'Marcador final a 90\''),
      mapaMarcador(m11, { nomL: L.nombre, nomV: V.nombre })));
  }

  async function impactoTorneo() {
    if (!ultimo) return;
    const opciones = { n: 2000, semilla: estado.prob?.semilla ?? 2026, s: 40, m: 50, kSim: estado.params?.k_sim ?? 0 };
    const cal = structuredClone(estado.cal);
    cal.partidos.find((p) => p.id === ultimo.m.id).matriz = Array.from(ultimo.m11);
    botonTorneo.disabled = true;
    torneo.style.opacity = '0.5';
    try {
      const t0 = performance.now();
      const [base, nuevo] = await Promise.all([simularEnWorker(estado.cal, opciones), simularEnWorker(cal, opciones)]);
      const ms = performance.now() - t0;
      const b = new Map(base.equipos.map((e) => [e.id, e]));
      const top = [...nuevo.equipos].sort((x, y) => y.p_campeon - x.p_campeon).slice(0, 10);
      const ids = new Set([...top.map((e) => e.id), ultimo.m.local, ultimo.m.visita]);
      const filas = nuevo.equipos.filter((e) => ids.has(e.id)).sort((x, y) => y.p_campeon - x.p_campeon);
      const d = (x) => (Math.abs(x) < 0.0005 ? '' : ` ${x > 0 ? '▲ +' : '▼ −'}${num(Math.abs(x) * 100, 1)} pp`);
      torneo.replaceChildren(el('section', { class: 'panel' },
        el('h2', { style: 'margin-top:0' }, 'P(campeón) en vivo'),
        el('p', { class: 'sec chico' }, `2,000 torneos con este partido terminando según la distribución en vivo, en ${num(ms / 1000, 2)} s. Top 10 y los dos equipos del partido; Δ frente a no saber nada del partido.`),
        el('table', { class: 'datos' }, el('thead', {}, el('tr', {}, ['Equipo', 'Top 8', 'Campeón'].map((t, i) => el('th', { scope: 'col', class: i ? null : 'izq' }, t)))),
          el('tbody', {}, filas.map((e) => el('tr', {}, el('td', { class: 'izq' }, chipEquipo(equipo(e.id))),
            el('td', { class: 'p' }, el('span', { class: 'v' }, pct(e.p_top8), el('span', { class: `delta ${e.p_top8 >= b.get(e.id).p_top8 ? 'sube' : 'baja'}` }, d(e.p_top8 - b.get(e.id).p_top8))), medidor(e.p_top8)),
            el('td', { class: 'p' }, el('span', { class: 'v' }, pct(e.p_campeon), el('span', { class: `delta ${e.p_campeon >= b.get(e.id).p_campeon ? 'sube' : 'baja'}` }, d(e.p_campeon - b.get(e.id).p_campeon))), medidor(e.p_campeon))))))));
    } catch (e) {
      torneo.replaceChildren(aviso(`La simulación falló: ${e.message}`, true));
    } finally {
      botonTorneo.disabled = false;
      torneo.style.opacity = '';
    }
  }

  async function conectar(id, est) {
    if (conexion) clearInterval(conexion);
    if (!/^\d+$/.test(id)) { est.textContent = 'ID inválido'; return; }
    const leerProxy = async () => {
      try {
        const r = await fetch(`${CONFIG.PROXY_URL.replace(/\/$/, '')}/partido?id=${encodeURIComponent(id)}`);
        if (!r.ok) throw new Error(`HTTP ${r.status}`);
        const st = EV.estadoDesdeProxy(await r.json(), pesos);
        if (!st) { est.textContent = 'el partido no empezó'; return; }
        selPeriodo.value = st.periodo; minuto.value = String(Math.round(st.minuto));
        campos.L.g.value = st.gL; campos.V.g.value = st.gV; campos.L.r.value = st.rojasL; campos.V.r.value = st.rojasV;
        est.textContent = `actualizado ${new Date().toLocaleTimeString('es-PE')}`;
        calcular();
      } catch (e) { est.textContent = `sin conexión (${e.message})`; }
    };
    await leerProxy();
    conexion = setInterval(leerProxy, 30000);
  }

  for (const x of [selPartido, selPeriodo, minuto]) x.addEventListener('input', calcular);
  for (const lado of ['L', 'V']) for (const k of ['g', 'r', 'tp', 'ta', 'pe']) campos[lado][k].addEventListener('input', calcular);
  selPartido.addEventListener('change', () => { torneo.replaceChildren(); calcular(); });
  botonTorneo.addEventListener('click', impactoTorneo);
  ejemplo.addEventListener('click', () => {
    selPeriodo.value = '2T'; minuto.value = '60';
    campos.L.g.value = 1; campos.V.g.value = 0;
    campos.L.tp.value = 4; campos.L.ta.value = 7; campos.V.tp.value = 2; campos.V.ta.value = 4;
    calcular();
  });
  window.addEventListener('hashchange', () => { if (conexion) clearInterval(conexion); }, { once: true });
  calcular();
}
