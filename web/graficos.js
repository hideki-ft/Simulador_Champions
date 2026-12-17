// graficos.js — piezas de visualización del Simulador Champions (HTML/SVG, sin dependencias).
// Reglas (skill de dataviz): colores por rol (variables de estilos.css), marcas finas, un solo
// tooltip con valores primero, textos con textContent (nunca innerHTML con datos), y todo valor
// del tooltip también alcanzable sin él (tablas o etiquetas).

const LOCALE = 'es-PE';
const nfPct1 = new Intl.NumberFormat(LOCALE, { style: 'percent', minimumFractionDigits: 1, maximumFractionDigits: 1 });
const nfPct0 = new Intl.NumberFormat(LOCALE, { style: 'percent', maximumFractionDigits: 0 });
const nfFrac = (d) => new Intl.NumberFormat(LOCALE, { minimumFractionDigits: d, maximumFractionDigits: d });
const nfEntero = new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 0 });
const nfFecha = new Intl.DateTimeFormat(LOCALE, { weekday: 'short', day: 'numeric', month: 'short', timeZone: 'UTC' });
const nfFechaLarga = new Intl.DateTimeFormat(LOCALE, { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
const nfFechaMedia = new Intl.DateTimeFormat(LOCALE, { day: 'numeric', month: 'short', year: 'numeric', timeZone: 'UTC' });
const SVGNS = 'http://www.w3.org/2000/svg';

/** Probabilidad como porcentaje legible: 0 → "0%", 1 → "100%", extremos sin falsa precisión. */
export function pct(p, dec = 1) {
  if (p == null || !Number.isFinite(p)) return '—';
  if (p <= 0) return '0%';
  if (p >= 1) return '100%';
  const piso = dec === 0 ? 0.005 : 0.0005;
  if (p < piso) return dec === 0 ? '<1%' : '<0.1%';
  if (p > 1 - piso) return dec === 0 ? '>99%' : '>99.9%';
  return (dec === 0 ? nfPct0 : nfPct1).format(p);
}

export const num = (x, dec = 0) => (x == null || !Number.isFinite(x) ? '—' : dec ? nfFrac(dec).format(x) : nfEntero.format(x));
export const conSigno = (x, dec = 0) => (x > 0 ? '+' : x < 0 ? '−' : '') + num(Math.abs(x), dec);
export const fechaCorta = (iso) => (iso ? nfFecha.format(new Date(`${iso.slice(0, 10)}T12:00:00Z`)) : '—');
export const fechaMedia = (iso) => (iso ? nfFechaMedia.format(new Date(`${iso.slice(0, 10)}T12:00:00Z`)) : '—');
export const fechaLarga = (iso) => (iso ? nfFechaLarga.format(new Date(`${iso.slice(0, 10)}T12:00:00Z`)) : '—');
const colorSeguro = (c, defecto) => (typeof c === 'string' && /^#[0-9a-f]{6}$/i.test(c) ? c : defecto);

// ── DOM ──────────────────────────────────────────────────────────────────

/** Crea un elemento. Los hijos de texto van con createTextNode (seguro con datos externos). */
export function el(tag, attrs = {}, ...hijos) {
  const n = document.createElement(tag);
  aplicar(n, attrs);
  agregar(n, hijos);
  return n;
}

/** Igual que el() pero en el espacio de nombres SVG. */
export function sv(tag, attrs = {}, ...hijos) {
  const n = document.createElementNS(SVGNS, tag);
  aplicar(n, attrs);
  agregar(n, hijos);
  return n;
}

function aplicar(n, attrs) {
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === 'class') n.setAttribute('class', v);
    else if (k === 'tip') tip(n, v);
    else if (k.startsWith('on') && typeof v === 'function') n.addEventListener(k.slice(2), v);
    else n.setAttribute(k, v === true ? '' : String(v));
  }
}

function agregar(n, hijos) {
  for (const h of hijos.flat(Infinity)) {
    if (h == null || h === false) continue;
    n.append(h instanceof Node ? h : document.createTextNode(String(h)));
  }
}

// ── Tooltip: uno solo, delegado; mismo contenido con el foco del teclado ──

const TIPS = new WeakMap();
let caja = null;

/** Asocia un tooltip a un nodo. contenido = { titulo, filas: [{ valor, etiqueta, color }] } o función. */
export function tip(nodo, contenido) {
  TIPS.set(nodo, contenido);
  nodo.setAttribute('data-tip', '');
}

export function iniciarTooltips() {
  caja = document.getElementById('tooltip');
  if (!caja) return;
  const buscar = (t) => (t && t.closest ? t.closest('[data-tip]') : null);
  document.addEventListener('pointermove', (e) => {
    const n = buscar(e.target);
    if (n) mostrar(n, e.clientX, e.clientY); else ocultar();
  });
  document.addEventListener('pointerleave', ocultar);
  document.addEventListener('focusin', (e) => {
    const n = buscar(e.target);
    if (!n) return;
    const r = n.getBoundingClientRect();
    mostrar(n, r.left + r.width / 2, r.top);
  });
  document.addEventListener('focusout', ocultar);
  window.addEventListener('scroll', ocultar, { passive: true, capture: true });
}

function mostrar(nodo, x, y) {
  let c = TIPS.get(nodo);
  if (typeof c === 'function') c = c();
  if (!c) return ocultar();
  caja.replaceChildren();
  if (c.titulo) caja.append(el('div', { class: 't-tit' }, c.titulo));
  for (const f of c.filas || []) {
    caja.append(el('div', { class: 't-fila' },
      f.color ? el('i', { style: `background:${f.color}` }) : null,
      el('b', {}, f.valor), f.etiqueta ? el('span', {}, f.etiqueta) : null));
  }
  caja.hidden = false;
  const r = caja.getBoundingClientRect();
  let left = x + 14, top = y + 14;
  if (left + r.width > window.innerWidth - 8) left = x - r.width - 14;
  if (top + r.height > window.innerHeight - 8) top = y - r.height - 14;
  caja.style.left = `${Math.max(8, left)}px`;
  caja.style.top = `${Math.max(8, top)}px`;
}

function ocultar() { if (caja) caja.hidden = true; }

// ── Equipo: código propio de 3 letras + muestra con los colores propios (regla 6: sin escudos) ──

export function chipEquipo(eq, { enlace = true, nombre = true } = {}) {
  if (!eq) return el('span', { class: 'equipo' }, '—');
  const c1 = colorSeguro(eq.colores?.[0], '#9c9c9c');
  const c2 = colorSeguro(eq.colores?.[1], '#ffffff');
  const hijos = [
    el('span', { class: 'muestra', style: `--c1:${c1};--c2:${c2}`, 'aria-hidden': 'true' }),
    el('span', { class: 'cod' }, eq.codigo),
    nombre ? el('span', { class: 'nom' }, eq.nombre) : null,
  ];
  return enlace
    ? el('a', { class: 'equipo', href: `#/equipo/${encodeURIComponent(eq.id)}`, title: eq.nombre }, hijos)
    : el('span', { class: 'equipo', title: eq.nombre }, hijos);
}

/** Medidor fino (4 px) bajo un número: pista del mismo tono, relleno proporcional. */
export function medidor(p) {
  const v = Number.isFinite(p) ? Math.min(1, Math.max(0, p)) : 0;
  return el('span', { class: 'medidor', 'aria-hidden': 'true' }, el('i', { style: `--p:${v}` }));
}

// ── Barra segmentada 1X2 ─────────────────────────────────────────────────

const NOMBRES_1X2 = ['Gana local', 'Empate', 'Gana visita'];
const observador = typeof ResizeObserver !== 'undefined'
  ? new ResizeObserver((es) => es.forEach((e) => ajustarEtiquetas(e.target))) : null;

/**
 * Un todo (100%) partido en tres: local / empate / visita. Alta (28 px) con el porcentaje adentro
 * si cabe; fina (8 px) sin texto. El tooltip lista las tres partes; aria-label también.
 */
export function barra1x2(p, { fina = false, titulo = '', nombres = NOMBRES_1X2 } = {}) {
  const resumen = nombres.map((n, i) => `${n} ${pct(p[i], 0)}`).join(' · ');
  const filas = p.map((v, i) => ({ valor: pct(v), etiqueta: nombres[i], color: `var(--serie-${i + 1})` }));
  const cont = el('div', { class: `barra-1x2${fina ? ' fina' : ''}`, role: 'img', 'aria-label': `${titulo} ${resumen}`.trim() });
  p.forEach((v, i) => {
    if (!(v > 0)) return;
    cont.append(el('span', { class: `s${i + 1}`, style: `flex:${v} 1 0px`, tip: { titulo, filas } },
      fina ? null : el('b', {}, pct(v, 0))));
  });
  if (!fina && observador) observador.observe(cont);
  return cont;
}

/** Oculta la etiqueta de un segmento si no entra con aire a ambos lados (nunca se recorta). */
export function ajustarEtiquetas(cont) {
  for (const seg of cont.children) {
    const b = seg.querySelector('b');
    if (!b) continue;
    seg.removeAttribute('data-sin-etiqueta');
    if (b.offsetWidth + 12 > seg.clientWidth) seg.setAttribute('data-sin-etiqueta', '');
  }
}

export function leyenda1x2(nombres = NOMBRES_1X2) {
  return el('div', { class: 'leyenda' },
    nombres.map((n, i) => el('span', {}, el('i', { class: `s${i + 1}` }), n)));
}

// ── Mapa de calor del marcador exacto (matriz 11×11, fila = goles del local) ──

export function mapaMarcador(matriz, { nomL = 'Local', nomV = 'Visita', max = 6 } = {}) {
  const dim = Math.round(Math.sqrt(matriz.length));
  let pmax = 0, imax = 0, jmax = 0;
  for (let i = 0; i <= max; i++) {
    for (let j = 0; j <= max; j++) {
      const p = matriz[i * dim + j];
      if (p > pmax) { pmax = p; imax = i; jmax = j; }
    }
  }
  const grid = el('div', { class: 'mapa', style: `grid-template-columns: 1.6rem repeat(${max + 1}, minmax(34px, 1fr))` });
  grid.append(el('div', { class: 'cab' }));
  for (let j = 0; j <= max; j++) grid.append(el('div', { class: 'cab' }, j));
  for (let i = 0; i <= max; i++) {
    grid.append(el('div', { class: 'cab' }, i));
    for (let j = 0; j <= max; j++) {
      const p = matriz[i * dim + j];
      const a = pmax > 0 ? p / pmax : 0;
      const clase = `cel${a < 0.45 ? ' oscura' : ''}${i === imax && j === jmax ? ' max' : ''}`;
      grid.append(el('div', {
        class: clase, style: `--a:${a.toFixed(4)}`,
        tip: { titulo: `${nomL} ${i} – ${j} ${nomV}`, filas: [{ valor: pct(p), etiqueta: 'probabilidad del marcador a 90\'' }] },
      }, p >= 0.03 ? pct(p, 0) : ''));
    }
  }
  return el('div', {},
    el('div', { class: 'mapa-ejes' }, el('div', { class: 'eje-y' }, `Goles de ${nomL}`), grid),
    el('div', { class: 'eje-x' }, `Goles de ${nomV}`));
}

// ── Columnas SVG: distribución de la posición final (36 posiciones) ──────

/** Escala "linda" para el eje y: 1, 2, 2.5 o 5 × 10^k por encima del máximo. */
function techo(x) {
  if (!(x > 0)) return 1;
  const e = Math.pow(10, Math.floor(Math.log10(x)));
  for (const m of [1, 2, 2.5, 5, 10]) if (m * e >= x - 1e-12) return m * e;
  return 10 * e;
}

function columnaRedondeada(x, y, w, h, r = 4) {
  const rr = Math.min(r, h, w / 2);
  const y0 = y + h;
  if (h <= 0) return '';
  return `M${x},${y0}V${y + rr}Q${x},${y} ${x + rr},${y}H${x + w - rr}Q${x + w},${y} ${x + w},${y + rr}V${y0}Z`;
}

export function columnasPosicion(dist, { ancho = 620, alto = 190, cortes = [8, 24], zonas = ['Octavos directo', 'Playoff', 'Eliminado'] } = {}) {
  const n = dist.length;
  const m = { izq: 40, der: 8, arr: 26, aba: 26 };
  const W = ancho - m.izq - m.der, H = alto - m.arr - m.aba;
  const banda = W / n, w = Math.min(24, banda - 3);
  const ymax = techo(Math.max(...dist));
  const y = (p) => m.arr + H * (1 - p / ymax);
  const g = sv('svg', { class: 'grafico', viewBox: `0 0 ${ancho} ${alto}`, width: ancho, role: 'group', 'aria-label': 'Distribución de la posición final' });
  for (const t of [0, ymax / 2, ymax]) {
    g.append(sv('line', { class: t === 0 ? 'base' : 'rejilla', x1: m.izq, x2: ancho - m.der, y1: y(t), y2: y(t) }));
    g.append(sv('text', { x: m.izq - 6, y: y(t) + 4, 'text-anchor': 'end' }, pct(t, 0)));
  }
  dist.forEach((p, k) => {
    const x = m.izq + k * banda + (banda - w) / 2;
    const marca = sv('g', { class: 'marca', tabindex: 0, role: 'img', 'aria-label': `Posición ${k + 1}: ${pct(p)}`,
      tip: { titulo: `Termina ${k + 1}.º`, filas: [{ valor: pct(p), etiqueta: 'probabilidad' }] } });
    marca.append(sv('rect', { class: 'golpe', x: m.izq + k * banda, y: m.arr, width: banda, height: H }));
    const d = columnaRedondeada(x, y(p), w, m.arr + H - y(p));
    if (d) marca.append(sv('path', { class: 'col', d }));
    g.append(marca);
  });
  const bordes = [0, ...cortes, n];
  bordes.slice(1, -1).forEach((c) => {
    const x = m.izq + c * banda;
    g.append(sv('line', { class: 'ref', x1: x, x2: x, y1: m.arr - 6, y2: m.arr + H }));
  });
  zonas.forEach((z, i) => {
    const xm = m.izq + ((bordes[i] + bordes[i + 1]) / 2) * banda;
    g.append(sv('text', { x: xm, y: m.arr - 10, 'text-anchor': 'middle' }, `${z} (${bordes[i] + 1}–${bordes[i + 1]})`));
  });
  for (const k of [1, ...cortes, ...cortes.map((c) => c + 1), n]) {
    g.append(sv('text', { x: m.izq + (k - 0.5) * banda, y: alto - 8, 'text-anchor': 'middle' }, k));
  }
  return g;
}

// ── Probabilidad por etapa (barras horizontales de un solo tono, valor al final) ──

export function barrasEtapas(filas) {
  const cont = el('div', { class: 'etapas', role: 'list' });
  for (const [nombre, p] of filas) {
    cont.append(
      el('div', { role: 'listitem' }, nombre),
      el('div', { 'aria-hidden': 'true', tip: { titulo: nombre, filas: [{ valor: pct(p), etiqueta: 'probabilidad' }] } },
        el('div', { class: 'barra', style: `width:${(Math.max(0, Math.min(1, p)) * 100).toFixed(2)}%` })),
      el('div', { class: 'v' }, pct(p)));
  }
  return cont;
}

// ── Mapa de calor de posiciones: equipos × 36 posiciones ────────────────

export function mapaPosiciones(filas, { cortes = [8, 24] } = {}) {
  const n = filas[0]?.dist.length || 36;
  const grid = el('div', { class: 'mapa mapa-pos', role: 'img', 'aria-label': 'Probabilidad de cada posición final por equipo; los números están en la página de cada equipo' });
  grid.append(el('div', { class: 'cab' }));
  for (let k = 1; k <= n; k++) grid.append(el('div', { class: `cab${cortes.includes(k - 1) ? ' corte-izq' : ''}` }, k));
  for (const f of filas) {
    const pmax = Math.max(...f.dist);
    grid.append(el('div', { class: 'cab fila-eq' }, f.etiqueta));
    f.dist.forEach((p, k) => {
      const a = pmax > 0 ? p / pmax : 0;
      grid.append(el('div', {
        class: `cel${cortes.includes(k) ? ' corte-izq' : ''}`, style: `--a:${a.toFixed(4)}`,
        tip: { titulo: `${f.nombre} termina ${k + 1}.º`, filas: [{ valor: pct(p), etiqueta: 'probabilidad' }] },
      }));
    });
  }
  return grid;
}
