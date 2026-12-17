/**
 * Proxy del modo en vivo — Cloudflare Worker sin dependencias (PLAN Fase 6, CLAUDE.md reglas 4 y 6).
 *
 *   GET /partido?id=:fixtureId  API-Football: fixture + eventos + estadísticas, resumido a lo que usa
 *                            motor/enVivo.js (estadoDesdeProxy). Cache-Control: s-maxage=30.
 *                            Alias: GET /envivo/:fixtureId (PLAN Fase 6). Contrato: docs/esquemas.md §6.
 *   GET /cuotas/:competicion The Odds API: cuotas actuales 1X2 y over/under 2.5 (medianas entre casas).
 *                            competicion ∈ champions | mundial. Caché larga (créditos escasos).
 *
 * Seguridad:
 *   - Las keys viven solo en Workers Secrets (API_FOOTBALL_KEY, ODDS_API_KEY); el navegador nunca las ve.
 *   - La respuesta se ARMA con campos propios: nunca se reenvía el cuerpo, los encabezados ni los
 *     mensajes de error del upstream. Un filtro final reemplaza cualquier aparición de una key por
 *     "[oculto]" en el cuerpo y en los encabezados (defensa en profundidad).
 *   - CORS solo para ORIGENES_PERMITIDOS (por defecto https://hideki-ft.github.io); un Origin ajeno
 *     recibe 403 sin llamar al upstream (cuida la cuota). Sin Origin también 403, salvo
 *     PERMITIR_SIN_ORIGEN = "1" (solo para probar con curl en `wrangler dev`).
 *   - Sin escudos ni imágenes: no se reenvía ningún logo (regla 6).
 *
 * Caché: (1) en memoria por isolate y (2) Cache API de Cloudflare si existe (en *.workers.dev no
 * está disponible: TODO(verificar)); además Cache-Control: s-maxage para cachés compartidas.
 *
 * TODO(verificar) contra la documentación oficial de API-Football v3: host
 * v3.football.api-sports.io, encabezado `x-apisports-key`, que /fixtures?id= traiga `events` y
 * `statistics`, los nombres de las estadísticas ("Shots on Goal", "Shots insidebox", "Total
 * Shots", "Red Cards", "expected_goals") y que score.fulltime sea el marcador a 90'.
 */

export const API_FOOTBALL = 'https://v3.football.api-sports.io';
export const ODDS_API = 'https://api.the-odds-api.com/v4';
export const DEPORTES_ODDS = { champions: 'soccer_uefa_champs_league', mundial: 'soccer_fifa_world_cup' }; // TODO(verificar)
const ORIGEN_DEFECTO = 'https://hideki-ft.github.io';
const OCULTO = '[oculto]';
const MEMORIA = new Map();
const EN_CURSO = new Map();   // consultas al upstream en vuelo (una sola por clave)

const ESTADISTICAS = {
  'Shots on Goal': 'tiros_puerta', 'Shots insidebox': 'tiros_area', 'Total Shots': 'tiros',
  'Red Cards': 'rojas', expected_goals: 'xg',
};
const EN_PRORROGA_O_DESPUES = new Set(['ET', 'BT', 'P', 'AET', 'PEN']);

export default {
  async fetch(request, env, ctx) {
    return manejar(request, env, ctx);
  },
};

/**
 * Atiende una petición. `deps` permite inyectar fetch, caché, memoria y reloj en los tests.
 */
export async function manejar(request, env = {}, ctx = {}, deps = {}) {
  const claves = [env.API_FOOTBALL_KEY, env.ODDS_API_KEY].filter((k) => typeof k === 'string' && k.length >= 4);
  try {
    const r = await rutear(request, env, ctx, deps);
    return await sanear(r, claves);
  } catch {
    // nunca se reenvía el mensaje de la excepción (podría contener la URL con la key)
    return sanear(json({ error: 'error interno' }, 500, { 'Cache-Control': 'no-store' }), claves);
  }
}

async function rutear(request, env, ctx, deps) {
  const permitidos = String(env.ORIGENES_PERMITIDOS ?? ORIGEN_DEFECTO).split(',').map((s) => s.trim()).filter(Boolean);
  const origen = request.headers.get('Origin');
  if (origen ? !permitidos.includes(origen) : env.PERMITIR_SIN_ORIGEN !== '1') {
    return json({ error: 'origen no permitido' }, 403, { 'Cache-Control': 'no-store' });
  }
  const cors = origen ? { 'Access-Control-Allow-Origin': origen, Vary: 'Origin' } : {};
  if (request.method === 'OPTIONS') {
    return new Response(null, { status: 204, headers: { ...cors, 'Access-Control-Allow-Methods': 'GET, OPTIONS',
                                                        'Access-Control-Max-Age': '86400' } });
  }
  if (request.method !== 'GET') return json({ error: 'método no permitido' }, 405, { ...cors, Allow: 'GET, OPTIONS' });

  const url = new URL(request.url);
  const ruta = url.pathname;
  let m;
  // Partido en vivo: GET /partido?id=<fixtureId> (lo que usa la web) o el alias /envivo/<fixtureId>.
  let id = null;
  if (/^\/partido\/?$/.test(ruta)) id = url.searchParams.get('id') ?? '';
  else if ((m = ruta.match(/^\/envivo\/([^/]*)\/?$/))) id = m[1];
  if (id !== null) {
    if (!/^\d{1,10}$/.test(id)) {
      return json({ error: 'id de partido inválido (de 1 a 10 dígitos)' }, 400, { ...cors, 'Cache-Control': 'no-store' });
    }
    if (!env.API_FOOTBALL_KEY) return json({ error: 'falta configurar API_FOOTBALL_KEY' }, 500, cors);
    const fid = String(Number(id));   // "007" y "7" comparten la entrada de caché (no gastan cuota extra)
    const ttl = Number(env.CACHE_SEGUNDOS ?? 30);
    return conCache(`envivo/${fid}`, ttl, cors, ctx, deps, () => enVivo(fid, env, deps));
  }
  if ((m = ruta.match(/^\/cuotas\/([a-z]+)\/?$/))) {
    const deporte = DEPORTES_ODDS[m[1]];
    if (!deporte) return json({ error: 'competición desconocida' }, 404, cors);
    if (!env.ODDS_API_KEY) return json({ error: 'falta configurar ODDS_API_KEY' }, 500, cors);
    const ttl = Number(env.CACHE_CUOTAS_SEGUNDOS ?? 21600);
    return conCache(`cuotas/${m[1]}`, ttl, cors, ctx, deps, () => cuotas(deporte, env, deps));
  }
  return json({ error: 'ruta desconocida', rutas: ['/partido?id=:fixtureId', '/envivo/:fixtureId', '/cuotas/champions',
                                                    '/cuotas/mundial'] }, 404, cors);
}

/**
 * Respuesta cacheada (memoria del isolate + Cache API). Solo se cachean respuestas 200.
 * Si varias peticiones fallan la caché a la vez, comparten UNA consulta al upstream (cuida la cuota).
 */
async function conCache(clave, ttl, cors, ctx, deps, producir) {
  const memoria = deps.memoria ?? MEMORIA;
  const ahora = (deps.ahora ?? Date.now)();
  const cache = deps.cache !== undefined ? deps.cache : (globalThis.caches?.default ?? null);
  const url = `https://cache.simchamp.invalid/${clave}`;
  const cc = { 'Cache-Control': `public, max-age=0, s-maxage=${ttl}` };

  const enMemoria = memoria.get(clave);
  if (enMemoria && enMemoria.vence > ahora) return json(enMemoria.cuerpo, 200, { ...cors, ...cc, 'X-Cache': 'memoria' });
  if (cache) {
    const hit = await cache.match(url);
    if (hit) {
      const cuerpo = await hit.json();
      memoria.set(clave, { cuerpo, vence: ahora + ttl * 1000 });
      return json(cuerpo, 200, { ...cors, ...cc, 'X-Cache': 'borde' });
    }
  }
  const enCurso = deps.enCurso ?? EN_CURSO;
  let pendiente = enCurso.get(clave);
  if (!pendiente) {
    pendiente = producir().finally(() => enCurso.delete(clave));
    enCurso.set(clave, pendiente);
  }
  const { estado, cuerpo } = await pendiente;
  if (estado !== 200) return json(cuerpo, estado, { ...cors, 'Cache-Control': 'no-store' });
  memoria.set(clave, { cuerpo, vence: ahora + ttl * 1000 });
  if (cache) {
    const guardar = cache.put(url, json(cuerpo, 200, cc));
    if (ctx?.waitUntil) ctx.waitUntil(guardar); else await guardar;
  }
  return json(cuerpo, 200, { ...cors, ...cc, 'X-Cache': 'no' });
}

/** Llama al upstream y devuelve { ok, estado, datos, restantes } sin propagar textos del upstream. */
async function pedir(url, opciones, deps) {
  const f = deps.fetch ?? globalThis.fetch;
  let r;
  try {
    r = await f(url, opciones);
  } catch {
    return { ok: false, estado: 502, error: 'sin conexión con el proveedor' };
  }
  if (!r.ok) return { ok: false, estado: r.status === 429 ? 429 : 502, error: `el proveedor respondió ${r.status}` };
  let datos;
  try {
    datos = await r.json();
  } catch {
    return { ok: false, estado: 502, error: 'respuesta ilegible del proveedor' };
  }
  const restantes = r.headers.get('x-ratelimit-requests-remaining') ?? r.headers.get('x-requests-remaining');
  return { ok: true, estado: 200, datos, restantes: restantes === null ? null : Number(restantes) };
}

/** Errores de API-Football (campo `errors`) → categoría propia, sin el texto original. */
function errorApiFootball(errors) {
  const claves = Array.isArray(errors) ? [] : Object.keys(errors ?? {});
  if (!claves.length) return null;
  if (claves.some((k) => /request|rate|limit/i.test(k))) return { estado: 429, error: 'límite de la API alcanzado' };
  if (claves.some((k) => /token|key|access|subscription/i.test(k))) return { estado: 502, error: 'credencial rechazada por el proveedor' };
  return { estado: 502, error: 'el proveedor devolvió un error' };
}

async function enVivo(id, env, deps) {
  const opciones = { headers: { 'x-apisports-key': env.API_FOOTBALL_KEY, Accept: 'application/json' } };
  const r = await pedir(`${API_FOOTBALL}/fixtures?id=${id}`, opciones, deps);
  if (!r.ok) return { estado: r.estado, cuerpo: { error: r.error } };
  const err = errorApiFootball(r.datos?.errors);
  if (err) return { estado: err.estado, cuerpo: { error: err.error } };
  const fx = r.datos?.response?.[0];
  if (!fx) return { estado: 404, cuerpo: { error: 'partido no encontrado' } };
  let { events: eventos, statistics: estadisticas } = fx;
  let restantes = r.restantes;
  // Si /fixtures?id= no trajo eventos o estadísticas, se piden aparte (TODO(verificar) si hace falta).
  if (eventos === undefined || estadisticas === undefined) {
    const [re, rs] = await Promise.all([
      eventos === undefined ? pedir(`${API_FOOTBALL}/fixtures/events?fixture=${id}`, opciones, deps) : null,
      estadisticas === undefined ? pedir(`${API_FOOTBALL}/fixtures/statistics?fixture=${id}`, opciones, deps) : null,
    ]);
    if (re) eventos = re.ok ? re.datos?.response ?? [] : [];
    if (rs) estadisticas = rs.ok ? rs.datos?.response ?? [] : [];
    const nums = [restantes, re?.ok ? re.restantes : null, rs?.ok ? rs.restantes : null].filter(Number.isFinite);
    restantes = nums.length ? Math.min(...nums) : null;
  }
  return { estado: 200, cuerpo: resumirFixture(fx, eventos ?? [], estadisticas ?? [], restantes) };
}

const num = (v) => {
  if (v === null || v === undefined || v === '') return null;
  const x = Number.parseFloat(String(v));
  return Number.isFinite(x) ? x : null;
};

/** Fixture de API-Football → formato propio (lo consume motor/enVivo.js: estadoDesdeProxy). */
export function resumirFixture(fx, eventos, estadisticas, restantes = null) {
  const idLocal = fx.teams?.home?.id, idVisita = fx.teams?.away?.id;
  const lado = (equipo) => (equipo?.id === idLocal ? 'local' : equipo?.id === idVisita ? 'visita' : null);
  const estado = fx.fixture?.status?.short ?? null;
  const goles = { local: fx.goals?.home ?? null, visita: fx.goals?.away ?? null };
  const ft = fx.score?.fulltime;
  const goles90 = EN_PRORROGA_O_DESPUES.has(estado) && ft && ft.home !== null && ft.home !== undefined
    ? { local: ft.home, visita: ft.away } : goles;

  const evs = [];
  const rojas = { local: 0, visita: 0 }, penales = { local: 0, visita: 0 };
  for (const e of eventos) {
    const l = lado(e.team);
    const minuto = num(e.time?.elapsed), extra = num(e.time?.extra);
    const tipo = String(e.type ?? ''), detalle = String(e.detail ?? '');
    if (!l || minuto === null) continue;
    evs.push({ minuto, extra, equipo: l, tipo, detalle });
    if (minuto > 90) continue;                          // el modelo en vivo es a 90' (regla 9)
    if (tipo === 'Card' && /red|second yellow/i.test(detalle)) rojas[l] += 1;
    if (tipo === 'Goal' && /^(penalty|missed penalty)$/i.test(detalle) && !/shootout/i.test(String(e.comments ?? ''))) penales[l] += 1;
  }
  const est = { local: {}, visita: {} };
  for (const bloque of estadisticas) {
    const l = lado(bloque.team);
    if (!l) continue;
    for (const s of bloque.statistics ?? []) {
      const clave = ESTADISTICAS[s.type];
      if (clave) est[l][clave] = num(s.value);
    }
  }
  for (const l of ['local', 'visita']) {
    for (const c of Object.values(ESTADISTICAS)) if (!(c in est[l])) est[l][c] = null;
    if (!eventos.length && est[l].rojas !== null) rojas[l] = est[l].rojas;
  }
  return {
    fuente: 'API-Football', actualizado: new Date().toISOString(),
    fixture: { id: fx.fixture?.id ?? null, estado, minuto: num(fx.fixture?.status?.elapsed),
               extra: num(fx.fixture?.status?.extra), inicio: fx.fixture?.date ?? null },
    local: { id: idLocal ?? null, nombre: fx.teams?.home?.name ?? null },
    visita: { id: idVisita ?? null, nombre: fx.teams?.away?.name ?? null },
    goles, goles90, rojas, penales, estadisticas: est, eventos: evs, limite_restante: restantes,
  };
}

async function cuotas(deporte, env, deps) {
  const q = new URLSearchParams({ apiKey: env.ODDS_API_KEY, regions: 'eu', markets: 'h2h,totals', oddsFormat: 'decimal' });
  const r = await pedir(`${ODDS_API}/sports/${deporte}/odds?${q}`, { headers: { Accept: 'application/json' } }, deps);
  if (!r.ok) return { estado: r.estado, cuerpo: { error: r.error } };
  if (!Array.isArray(r.datos)) return { estado: 502, cuerpo: { error: 'respuesta inesperada del proveedor' } };
  return { estado: 200, cuerpo: { fuente: 'The Odds API', actualizado: new Date().toISOString(), deporte,
                                 partidos: r.datos.map(resumirCuotas), creditos_restantes: r.restantes } };
}

const mediana = (xs) => {
  const v = xs.filter(Number.isFinite).sort((a, b) => a - b);
  if (!v.length) return null;
  const k = Math.floor(v.length / 2);
  return v.length % 2 ? v[k] : (v[k - 1] + v[k]) / 2;
};

/** Evento de The Odds API → medianas entre casas (1X2 y O/U 2.5). Solo derivados, sin la lista de casas. */
export function resumirCuotas(ev) {
  const h2h = { local: [], empate: [], visita: [] }, ou = { over: [], under: [] };
  for (const casa of ev.bookmakers ?? []) {
    for (const mercado of casa.markets ?? []) {
      for (const o of mercado.outcomes ?? []) {
        if (mercado.key === 'h2h') {
          const k = o.name === ev.home_team ? 'local' : o.name === ev.away_team ? 'visita' : /draw/i.test(o.name) ? 'empate' : null;
          if (k) h2h[k].push(num(o.price));
        } else if (mercado.key === 'totals' && num(o.point) === 2.5) {
          if (/over/i.test(o.name)) ou.over.push(num(o.price));
          if (/under/i.test(o.name)) ou.under.push(num(o.price));
        }
      }
    }
  }
  return { id: ev.id ?? null, inicio: ev.commence_time ?? null, local: ev.home_team ?? null, visita: ev.away_team ?? null,
           casas: (ev.bookmakers ?? []).length,
           h2h: { local: mediana(h2h.local), empate: mediana(h2h.empate), visita: mediana(h2h.visita) },
           over_under_25: { over: mediana(ou.over), under: mediana(ou.under) } };
}

function json(cuerpo, estado, encabezados = {}) {
  return new Response(JSON.stringify(cuerpo), {
    status: estado,
    headers: { 'Content-Type': 'application/json; charset=utf-8', 'X-Content-Type-Options': 'nosniff', ...encabezados },
  });
}

/** Último filtro: ninguna key sale en el cuerpo ni en los encabezados. */
async function sanear(respuesta, claves) {
  if (!claves.length) return respuesta;
  const reemplazar = (s) => claves.reduce((acc, k) => acc.split(k).join(OCULTO), s);
  const cuerpo = respuesta.body === null ? null : reemplazar(await respuesta.text());
  const headers = new Headers();
  for (const [k, v] of respuesta.headers) headers.set(k, reemplazar(v));
  return new Response(cuerpo, { status: respuesta.status, headers });
}
