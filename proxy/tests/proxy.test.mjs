// Tests del Worker del modo en vivo con fetch simulado: node --test "proxy/tests/*.test.mjs"
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { manejar, resumirFixture, resumirCuotas, API_FOOTBALL, ODDS_API } from '../src/index.js';
import { estadoDesdeProxy, predecir } from '../../motor/enVivo.js';

const KEY = 'clave-secreta-API-FOOTBALL-123456';
const ODDS = 'clave-secreta-ODDS-987654';
const ENV = { API_FOOTBALL_KEY: KEY, ODDS_API_KEY: ODDS, ORIGENES_PERMITIDOS: 'https://hideki-ft.github.io' };
const ORIGEN = 'https://hideki-ft.github.io';

const FIXTURE = {
  fixture: { id: 1208123, date: '2027-01-20T20:00:00+00:00', status: { long: 'Second Half', short: '2H', elapsed: 67, extra: null } },
  teams: { home: { id: 541, name: 'Real Madrid', logo: 'https://media.example/teams/541.png' },
           away: { id: 157, name: 'Bayern Munich', logo: 'https://media.example/teams/157.png' } },
  goals: { home: 1, away: 1 },
  score: { halftime: { home: 1, away: 0 }, fulltime: { home: null, away: null }, extratime: { home: null, away: null },
           penalty: { home: null, away: null } },
  events: [
    { time: { elapsed: 23, extra: null }, team: { id: 541, logo: 'x.png' }, player: { name: 'Jugador A' }, type: 'Goal', detail: 'Penalty', comments: null },
    { time: { elapsed: 51, extra: null }, team: { id: 157, logo: 'y.png' }, player: { name: 'Jugador B' }, type: 'Goal', detail: 'Normal Goal', comments: null },
    { time: { elapsed: 60, extra: null }, team: { id: 157 }, type: 'Card', detail: 'Red Card', comments: 'Foul' },
    { time: { elapsed: 62, extra: null }, team: { id: 541 }, type: 'Card', detail: 'Yellow Card', comments: null },
  ],
  statistics: [
    { team: { id: 541, logo: 'x.png' }, statistics: [{ type: 'Shots on Goal', value: 5 }, { type: 'Shots insidebox', value: 7 },
      { type: 'Total Shots', value: 11 }, { type: 'Red Cards', value: null }, { type: 'expected_goals', value: '1.42' },
      { type: 'Ball Possession', value: '55%' }] },
    { team: { id: 157 }, statistics: [{ type: 'Shots on Goal', value: 2 }, { type: 'Shots insidebox', value: 3 },
      { type: 'Total Shots', value: 6 }, { type: 'Red Cards', value: 1 }, { type: 'expected_goals', value: null }] },
  ],
};

function respuesta(cuerpo, estado = 200, headers = {}) {
  return new Response(typeof cuerpo === 'string' ? cuerpo : JSON.stringify(cuerpo), { status: estado, headers });
}

function simulador(manejo) {
  const llamadas = [];
  const fetch = async (url, opciones = {}) => {
    llamadas.push({ url: String(url), headers: { ...(opciones.headers ?? {}) } });
    return manejo(String(url), opciones);
  };
  return { fetch, llamadas };
}

function pedir(ruta, { origen = ORIGEN, metodo = 'GET' } = {}) {
  const headers = origen ? { Origin: origen } : {};
  return new Request(`https://simchamp-envivo.ejemplo.workers.dev${ruta}`, { method: metodo, headers });
}

async function sinKeys(res) {
  const texto = await res.clone().text();
  for (const k of [KEY, ODDS]) {
    assert.ok(!texto.includes(k), 'la key apareció en el cuerpo');
    for (const [nombre, valor] of res.headers) assert.ok(!valor.includes(k) && !nombre.includes(k), `la key apareció en el encabezado ${nombre}`);
  }
  return texto;
}

const deps = (sim, extra = {}) => ({ fetch: sim.fetch, cache: null, memoria: new Map(), ...extra });

test('GET /envivo/:id → formato propio, s-maxage=30, CORS y key solo hacia el upstream', async () => {
  const sim = simulador(() => respuesta({ errors: [], results: 1, response: [FIXTURE] }, 200,
                                        { 'x-ratelimit-requests-remaining': '93' }));
  const res = await manejar(pedir('/envivo/1208123'), ENV, {}, deps(sim));
  assert.equal(res.status, 200);
  assert.match(res.headers.get('Cache-Control'), /s-maxage=30/);
  assert.equal(res.headers.get('Access-Control-Allow-Origin'), ORIGEN);
  assert.equal(res.headers.get('Vary'), 'Origin');
  assert.equal(sim.llamadas.length, 1);
  assert.equal(sim.llamadas[0].url, `${API_FOOTBALL}/fixtures?id=1208123`);
  assert.equal(sim.llamadas[0].headers['x-apisports-key'], KEY);
  const texto = await sinKeys(res);
  assert.ok(!/logo|\.png/i.test(texto), 'no se reenvían logos (regla 6)');
  const d = JSON.parse(texto);
  assert.deepEqual(d.fixture, { id: 1208123, estado: '2H', minuto: 67, extra: null, inicio: '2027-01-20T20:00:00+00:00' });
  assert.deepEqual(d.goles, { local: 1, visita: 1 });
  assert.deepEqual(d.goles90, { local: 1, visita: 1 });
  assert.deepEqual(d.rojas, { local: 0, visita: 1 });
  assert.deepEqual(d.penales, { local: 1, visita: 0 });
  assert.deepEqual(d.estadisticas.local, { tiros_puerta: 5, tiros_area: 7, tiros: 11, rojas: null, xg: 1.42 });
  assert.equal(d.estadisticas.visita.xg, null);
  assert.equal(d.limite_restante, 93);
  assert.equal(d.eventos.length, 4);
  assert.ok(!('player' in d.eventos[0]));
});

test('la key nunca sale, aunque el upstream la devuelva en el cuerpo o en los encabezados', async () => {
  const eco = structuredClone(FIXTURE);
  eco.teams.home.name = `Equipo ${KEY}`;
  eco.events[0].detail = `Penalty ${KEY}`;
  const sim = simulador(() => respuesta({ errors: [], response: [eco], eco: KEY }, 200,
                                        { 'x-eco-key': KEY, 'x-ratelimit-requests-remaining': '5' }));
  const res = await manejar(pedir('/envivo/77'), ENV, {}, deps(sim));
  assert.equal(res.status, 200);
  const texto = await sinKeys(res);
  assert.ok(texto.includes('[oculto]'));
});

test('errores del upstream: 500, red caída, JSON roto y `errors` de API-Football, sin filtrar la key', async () => {
  const casos = [
    [() => respuesta(`Internal error for key ${KEY}`, 500, { 'x-debug': KEY }), 502],
    [() => { throw new Error(`fetch failed: ${API_FOOTBALL}/fixtures?id=1&key=${KEY}`); }, 502],
    [() => respuesta('<html>no es json</html>', 200), 502],
    [() => respuesta({ errors: { token: `Error/Missing application key ${KEY}` }, response: [] }), 502],
    [() => respuesta({ errors: { requests: 'You have reached the request limit for the day' }, response: [] }), 429],
    [() => respuesta('Too Many Requests', 429), 429],
    [() => respuesta({ errors: [], response: [] }), 404],
  ];
  for (const [manejo, estado] of casos) {
    const res = await manejar(pedir('/envivo/1'), ENV, {}, deps(simulador(manejo)));
    assert.equal(res.status, estado);
    assert.equal(res.headers.get('Cache-Control'), 'no-store');
    const texto = await sinKeys(res);
    assert.ok(!/Missing application|Internal error|request limit|fetch failed/.test(texto), texto);
  }
});

test('CORS: origen ajeno o ausente → 403 sin llamar al upstream; preflight OPTIONS', async () => {
  const sim = simulador(() => respuesta({ errors: [], response: [FIXTURE] }));
  for (const origen of ['https://evil.example', 'http://hideki-ft.github.io', null]) {
    const res = await manejar(pedir('/envivo/5', { origen }), ENV, {}, deps(sim));
    assert.equal(res.status, 403);
    assert.equal(res.headers.get('Access-Control-Allow-Origin'), null);
  }
  assert.equal(sim.llamadas.length, 0);
  const pre = await manejar(pedir('/envivo/5', { metodo: 'OPTIONS' }), ENV, {}, deps(sim));
  assert.equal(pre.status, 204);
  assert.equal(pre.headers.get('Access-Control-Allow-Origin'), ORIGEN);
  assert.match(pre.headers.get('Access-Control-Allow-Methods'), /GET/);
  const curl = await manejar(pedir('/envivo/5', { origen: null }), { ...ENV, PERMITIR_SIN_ORIGEN: '1' }, {}, deps(sim));
  assert.equal(curl.status, 200);
  assert.equal(curl.headers.get('Access-Control-Allow-Origin'), null);
});

test('rutas y validación: id inválido, método, ruta desconocida y secret faltante sin llamar al upstream', async () => {
  const sim = simulador(() => respuesta({ errors: [], response: [FIXTURE] }));
  for (const ruta of ['/envivo/abc', '/envivo/12345678901', '/envivo/', '/partido', '/partido?id=', '/partido?id=1e5',
                      '/partido?id=-3', '/partido?id=12345678901']) {
    const r = await manejar(pedir(ruta), ENV, {}, deps(sim));
    assert.equal(r.status, 400, ruta);
    assert.equal(r.headers.get('Cache-Control'), 'no-store', ruta);
  }
  assert.equal((await manejar(pedir('/envivo/1', { metodo: 'POST' }), ENV, {}, deps(sim))).status, 405);
  assert.equal((await manejar(pedir('/otra'), ENV, {}, deps(sim))).status, 404);
  const sinSecret = await manejar(pedir('/envivo/1'), { ORIGENES_PERMITIDOS: ORIGEN }, {}, deps(sim));
  assert.equal(sinSecret.status, 500);
  assert.equal(sim.llamadas.length, 0);
});

test('caché: dentro del TTL no se vuelve a llamar al upstream; vencido sí; los errores no se cachean', async () => {
  let reloj = 1_000_000;
  const sim = simulador(() => respuesta({ errors: [], response: [FIXTURE] }));
  const d = deps(sim, { ahora: () => reloj });
  assert.equal((await manejar(pedir('/envivo/9'), ENV, {}, d)).headers.get('X-Cache'), 'no');
  reloj += 29_000;
  assert.equal((await manejar(pedir('/envivo/9'), ENV, {}, d)).headers.get('X-Cache'), 'memoria');
  assert.equal(sim.llamadas.length, 1);
  reloj += 2_000;
  await manejar(pedir('/envivo/9'), ENV, {}, d);
  assert.equal(sim.llamadas.length, 2);
  const malo = simulador(() => respuesta('x', 500));
  const dm = deps(malo);
  await manejar(pedir('/envivo/9'), ENV, {}, dm);
  await manejar(pedir('/envivo/9'), ENV, {}, dm);
  assert.equal(malo.llamadas.length, 2);
});

test('caché de borde (Cache API simulada): se guarda sin CORS y se sirve a otra instancia', async () => {
  const almacen = new Map();
  const cache = { match: async (u) => almacen.get(u)?.clone() ?? undefined, put: async (u, r) => { almacen.set(u, r.clone()); } };
  const sim = simulador(() => respuesta({ errors: [], response: [FIXTURE] }));
  const esperas = [];
  await manejar(pedir('/envivo/3'), ENV, { waitUntil: (p) => esperas.push(p) }, deps(sim, { cache }));
  await Promise.all(esperas);
  const guardada = [...almacen.values()][0];
  assert.equal(guardada.headers.get('Access-Control-Allow-Origin'), null);
  assert.ok(!(await guardada.clone().text()).includes(KEY));
  const otra = await manejar(pedir('/envivo/3'), ENV, {}, deps(sim, { cache }));
  assert.equal(otra.headers.get('X-Cache'), 'borde');
  assert.equal(otra.headers.get('Access-Control-Allow-Origin'), ORIGEN);
  assert.equal(sim.llamadas.length, 1);
});

test('si /fixtures?id= no trae eventos ni estadísticas, se piden aparte', async () => {
  const sinDetalle = structuredClone(FIXTURE);
  delete sinDetalle.events;
  delete sinDetalle.statistics;
  const sim = simulador((url) => {
    if (url.includes('/fixtures/events')) return respuesta({ errors: [], response: FIXTURE.events }, 200, { 'x-ratelimit-requests-remaining': '40' });
    if (url.includes('/fixtures/statistics')) return respuesta({ errors: [], response: FIXTURE.statistics });
    return respuesta({ errors: [], response: [sinDetalle] }, 200, { 'x-ratelimit-requests-remaining': '41' });
  });
  const res = await manejar(pedir('/envivo/1208123'), ENV, {}, deps(sim));
  const d = JSON.parse(await sinKeys(res));
  assert.equal(sim.llamadas.length, 3);
  assert.deepEqual(d.rojas, { local: 0, visita: 1 });
  assert.equal(d.estadisticas.local.tiros_puerta, 5);
  assert.equal(d.limite_restante, 40);
});

test('marcador a 90 en la prórroga y en los penales (regla 9)', () => {
  const fx = structuredClone(FIXTURE);
  fx.fixture.status = { short: 'PEN', elapsed: 120, extra: null };
  fx.goals = { home: 3, away: 3 };
  fx.score.fulltime = { home: 2, away: 2 };
  fx.events.push({ time: { elapsed: 120, extra: null }, team: { id: 541 }, type: 'Goal', detail: 'Penalty', comments: 'Penalty Shootout' },
                 { time: { elapsed: 105, extra: null }, team: { id: 541 }, type: 'Card', detail: 'Red Card' });
  const d = resumirFixture(fx, fx.events, fx.statistics);
  assert.deepEqual(d.goles90, { local: 2, visita: 2 });
  assert.deepEqual(d.goles, { local: 3, visita: 3 });
  assert.deepEqual(d.penales, { local: 1, visita: 0 });   // la tanda y la prórroga no cuentan
  assert.deepEqual(d.rojas, { local: 0, visita: 1 });
});

test('GET /cuotas/champions: key en la URL solo del lado del Worker; medianas; competición desconocida', async () => {
  const eventos = [{ id: 'abc', commence_time: '2027-01-20T20:00:00Z', home_team: 'Real Madrid', away_team: 'Bayern Munich',
    bookmakers: [
      { key: 'b1', markets: [{ key: 'h2h', outcomes: [{ name: 'Real Madrid', price: 2.1 }, { name: 'Bayern Munich', price: 3.4 }, { name: 'Draw', price: 3.6 }] },
                             { key: 'totals', outcomes: [{ name: 'Over', price: 1.8, point: 2.5 }, { name: 'Under', price: 2.0, point: 2.5 }] }] },
      { key: 'b2', markets: [{ key: 'h2h', outcomes: [{ name: 'Real Madrid', price: 2.2 }, { name: 'Bayern Munich', price: 3.2 }, { name: 'Draw', price: 3.5 }] },
                             { key: 'totals', outcomes: [{ name: 'Over', price: 1.7, point: 3.5 }] }] },
    ] }];
  const sim = simulador(() => respuesta(eventos, 200, { 'x-requests-remaining': '480' }));
  const res = await manejar(pedir('/cuotas/champions'), ENV, {}, deps(sim));
  assert.equal(res.status, 200);
  assert.ok(sim.llamadas[0].url.startsWith(`${ODDS_API}/sports/soccer_uefa_champs_league/odds?`));
  assert.ok(sim.llamadas[0].url.includes(`apiKey=${ODDS}`));
  assert.match(res.headers.get('Cache-Control'), /s-maxage=21600/);
  const d = JSON.parse(await sinKeys(res));
  const h2h = d.partidos[0].h2h;
  for (const [k, v] of Object.entries({ local: 2.15, empate: 3.55, visita: 3.3 })) assert.ok(Math.abs(h2h[k] - v) < 1e-12, k);
  assert.deepEqual(d.partidos[0].over_under_25, { over: 1.8, under: 2.0 });
  assert.equal(d.creditos_restantes, 480);
  const err = await manejar(pedir('/cuotas/champions'), ENV, {}, deps(simulador(() => {
    throw new Error(`${ODDS_API}/sports/x/odds?apiKey=${ODDS}`);
  })));
  assert.equal(err.status, 502);
  await sinKeys(err);
  assert.equal((await manejar(pedir('/cuotas/premier'), ENV, {}, deps(sim))).status, 404);
  assert.equal(resumirCuotas({ bookmakers: [] }).h2h.local, null);
});

test('integración: la salida del proxy alimenta motor/enVivo.js', async () => {
  const sim = simulador(() => respuesta({ errors: [], response: [FIXTURE] }));
  const d = await (await manejar(pedir('/envivo/1208123'), ENV, {}, deps(sim))).json();
  const pesos = { coeficientes: { minutos: 0.0006, tiros_puerta: 0.3, tiros_area: 0.002, penales: 0.4 } };
  const estado = estadoDesdeProxy(d, pesos);
  assert.deepEqual([estado.minuto, estado.periodo, estado.gL, estado.gV, estado.rojasV], [67, '2T', 1, 1, 1]);
  const p = predecir(estado, [1.4, 1.3]);
  assert.ok(Math.abs(p.pL + p.pE + p.pV - 1) < 1e-12 && p.pL > p.pV);
});

test('GET /partido?id= (ruta que usa la web): mismo contrato que /envivo/:id y caché compartida', async () => {
  const sim = simulador(() => respuesta({ errors: [], results: 1, response: [FIXTURE] }));
  const d = deps(sim);
  const res = await manejar(pedir('/partido?id=1208123'), ENV, {}, d);
  assert.equal(res.status, 200);
  assert.match(res.headers.get('Cache-Control'), /s-maxage=30/);
  assert.equal(res.headers.get('Access-Control-Allow-Origin'), ORIGEN);
  assert.equal(sim.llamadas[0].url, `${API_FOOTBALL}/fixtures?id=1208123`);
  const cuerpo = JSON.parse(await sinKeys(res));
  const alias = await (await manejar(pedir('/envivo/1208123'), ENV, {}, deps(simulador(() => respuesta({ errors: [],
    results: 1, response: [FIXTURE] }))))).json();
  for (const c of ['fixture', 'local', 'visita', 'goles', 'goles90', 'rojas', 'penales', 'estadisticas', 'eventos']) {
    assert.deepEqual(cuerpo[c], alias[c], c);
  }
  // ceros a la izquierda, barra final y parámetros extra no abren otra entrada de caché (cuidan la cuota)
  for (const ruta of ['/partido/?id=0001208123', '/envivo/1208123/', '/partido?id=1208123&x=1']) {
    const r = await manejar(pedir(ruta), ENV, {}, d);
    assert.equal(r.headers.get('X-Cache'), 'memoria', ruta);
  }
  assert.equal(sim.llamadas.length, 1);
  // origen ajeno: 403 también en esta ruta, sin llamar al upstream
  assert.equal((await manejar(pedir('/partido?id=5', { origen: 'https://otro.example' }), ENV, {}, d)).status, 403);
  assert.equal(sim.llamadas.length, 1);
});

test('peticiones simultáneas con la caché vacía comparten una sola consulta al upstream', async () => {
  let soltar;
  const espera = new Promise((r) => { soltar = r; });
  const sim = simulador(async () => { await espera; return respuesta({ errors: [], results: 1, response: [FIXTURE] }); });
  const d = deps(sim);
  const enVuelo = [1, 2, 3].map(() => manejar(pedir('/partido?id=1208123'), ENV, {}, d));
  soltar();
  const res = await Promise.all(enVuelo);
  assert.deepEqual(res.map((r) => r.status), [200, 200, 200]);
  assert.equal(sim.llamadas.length, 1);
  // un error tampoco queda "en vuelo": la siguiente petición vuelve a consultar
  const sim2 = simulador(() => respuesta('caído', 500));
  const d2 = deps(sim2);
  assert.equal((await manejar(pedir('/partido?id=44'), ENV, {}, d2)).status, 502);
  assert.equal((await manejar(pedir('/partido?id=44'), ENV, {}, d2)).status, 502);
  assert.equal(sim2.llamadas.length, 2);
});
