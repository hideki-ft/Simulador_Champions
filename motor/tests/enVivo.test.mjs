// Tests de motor/enVivo.js (MODELO §6).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import {
  PARAMS_DEFECTO, perfilH, multiplicadorMarcador, multiplicadorRojas, descuentoSegundo, tiempos,
  lambdaPosterior, predecir, xgSintetico, estadoDesdeProxy,
} from '../enVivo.js';

const SIN_MULT = { multMarcador: { '-3': 1, '-2': 1, '-1': 1, '0': 1, '1': 1, '2': 1, '3': 1 } };
const masa = (r) => r.matriz.reduce((s, x) => s + x, 0);

function poisson(l, k) {
  let p = Math.exp(-l);
  for (let i = 1; i <= k; i++) p = (p * l) / i;
  return p;
}

test('minuto 0 sin multiplicadores ni xG reproduce la matriz Poisson de λ0', () => {
  const [lL, lV] = [1.7, 0.9];
  const r = predecir({ minuto: 0, gL: 0, gV: 0 }, [lL, lV], SIN_MULT);
  let maxErr = 0;
  for (let x = 0; x <= 10; x++) {
    for (let y = 0; y <= 10; y++) {
      maxErr = Math.max(maxErr, Math.abs(r.matriz[x * r.columnas + y] - poisson(lL, x) * poisson(lV, y)));
    }
  }
  assert.ok(maxErr < 1e-10, `error máximo ${maxErr}`);
  assert.ok(Math.abs(r.golesEsperados[0] - lL) < 1e-9 && Math.abs(r.golesEsperados[1] - lV) < 1e-9);
});

test('la masa total es 1 en estados variados', () => {
  const estados = [
    { minuto: 0, gL: 0, gV: 0 },
    { minuto: 33, gL: 2, gV: 0, rojasV: 1, xgL: 1.1, xgV: 0.2 },
    { minuto: 45, periodo: 'DES', gL: 1, gV: 1, xgL: 0.8, xgV: 0.9 },
    { minuto: 78, gL: 0, gV: 3, rojasL: 2, xgL: 0.3, xgV: 2.4 },
    { minuto: 93, periodo: '2T', gL: 4, gV: 4, xgL: 3, xgV: 3 },
  ];
  for (const e of estados) {
    const r = predecir(e, [1.4, 1.1]);
    assert.ok(Math.abs(masa(r) - 1) < 1e-12, `masa ${masa(r)} en ${JSON.stringify(e)}`);
    assert.ok(Math.abs(r.pL + r.pE + r.pV - 1) < 1e-12);
  }
});

test('un gol a favor sube p_L (y baja p_V)', () => {
  for (const minuto of [10, 45, 70, 89]) {
    const base = predecir({ minuto, gL: 0, gV: 0 }, [1.3, 1.3]);
    const gol = predecir({ minuto, gL: 1, gV: 0 }, [1.3, 1.3]);
    assert.ok(gol.pL > base.pL + 0.1 && gol.pV < base.pV, `minuto ${minuto}`);
  }
});

test('al final del partido el resultado es determinista', () => {
  const r = predecir({ minuto: 90, periodo: 'FIN', gL: 2, gV: 1, rojasV: 1, xgL: 1, xgV: 1 }, [1.2, 1.5]);
  assert.deepEqual([r.pL, r.pE, r.pV], [1, 0, 0]);
  assert.deepEqual(r.masProbable, { gL: 2, gV: 1, p: 1 });
  const e = predecir({ minuto: 90, periodo: 'FIN', gL: 0, gV: 0 }, [1.2, 1.5]);
  assert.deepEqual([e.pL, e.pE, e.pV], [0, 1, 0]);
});

test('perfil H: 0 al inicio, 1 al final, creciente y convexo (γ_w > 1)', () => {
  assert.equal(perfilH(0, 96), 0);
  assert.equal(perfilH(96, 96), 1);
  assert.ok(perfilH(48, 96) < 0.5);              // más intensidad al final
  assert.ok(Math.abs(perfilH(48, 96) - Math.pow(0.5, 1.13)) < 1e-15);
});

test('descuento â2 y tiempos por periodo', () => {
  assert.equal(descuentoSegundo({ gL: 0, gV: 0 }), 5.5);                 // 4.5 + 1.0
  assert.equal(descuentoSegundo({ gL: 3, gV: 0, rojasL: 1 }), 4.5 + 0.5 * 4);
  assert.equal(descuentoSegundo({ gL: 0, gV: 0, descuento2: 8 }), 8);    // oficial
  const t1 = tiempos({ minuto: 30, gL: 0, gV: 0 });
  assert.equal(t1.tau, 30);
  assert.equal(t1.tEff, 90 + 2 + 5.5);
  assert.equal(tiempos({ minuto: 45, periodo: 'DES', gL: 0, gV: 0 }).tau, 47);
  assert.equal(tiempos({ minuto: 60, gL: 0, gV: 0 }).tau, 62);
  assert.equal(tiempos({ minuto: 47, periodo: '1T', gL: 0, gV: 0 }).tau, 47);
  const largo = tiempos({ minuto: 99, periodo: '2T', gL: 0, gV: 0 });     // descuento más largo de lo esperado
  assert.ok(largo.tEff - largo.tau >= 1 - 1e-12);
  assert.throws(() => tiempos({ minuto: 10, periodo: 'XX' }));
});

test('multiplicadores de la tabla §6.4', () => {
  assert.deepEqual([-5, -2, -1, 0, 1, 2, 7].map((d) => multiplicadorMarcador(d)), [1, 1.1, 1.2, 1, 0.8, 0.96, 1]);
  assert.ok(Math.abs(multiplicadorRojas(1, 0) - 0.68) < 1e-15);
  assert.ok(Math.abs(multiplicadorRojas(0, 2) - 1.69) < 1e-12);
});

test('posterior Gamma-Poisson y xG nulo', () => {
  assert.equal(lambdaPosterior(1.2, null, 0.5, 3), 1.2);
  assert.ok(Math.abs(lambdaPosterior(1.2, 1.5, 0.5, 3) - (3 * 1.2 + 1.5) / 3.5) < 1e-15);
  const sinDato = predecir({ minuto: 50, gL: 0, gV: 0 }, [1.2, 1.2]);
  const mucho = predecir({ minuto: 50, gL: 0, gV: 0, xgL: 2.0, xgV: 0.2 }, [1.2, 1.2]);
  assert.ok(mucho.pL > sinDato.pL && mucho.lambdaPost[0] > 1.2 && mucho.lambdaPost[1] < 1.2);
  assert.deepEqual(sinDato.lambdaPost, [1.2, 1.2]);
  // usarXg: false (lo que publica envivo.json si el xG no pasa la regla de activación) = sin dato
  const apagado = predecir({ minuto: 50, gL: 0, gV: 0, xgL: 2.0, xgV: 0.2 }, [1.2, 1.2], { usarXg: false });
  assert.equal(apagado.pL, sinDato.pL);
  assert.deepEqual(apagado.lambdaPost, [1.2, 1.2]);
});

test('simetría: invertir local y visita invierte p_L y p_V', () => {
  const a = predecir({ minuto: 64, gL: 1, gV: 2, rojasL: 1, xgL: 0.9, xgV: 1.6 }, [1.5, 1.0]);
  const b = predecir({ minuto: 64, gL: 2, gV: 1, rojasV: 1, xgL: 1.6, xgV: 0.9 }, [1.0, 1.5]);
  assert.ok(Math.abs(a.pL - b.pV) < 1e-12 && Math.abs(a.pE - b.pE) < 1e-12);
});

test('una roja propia baja p_L', () => {
  const base = predecir({ minuto: 20, gL: 0, gV: 0 }, [1.4, 1.2]);
  const roja = predecir({ minuto: 20, gL: 0, gV: 0, rojasL: 1 }, [1.4, 1.2]);
  assert.ok(roja.pL < base.pL - 0.05 && roja.pV > base.pV);
});

test('xG sintético con los pesos publicados y estado desde el proxy', () => {
  const pesos = JSON.parse(readFileSync(new URL('../../public/data/xg_sintetico.json', import.meta.url)));
  assert.equal(pesos.atribucion, 'StatsBomb Open Data');
  const c = pesos.coeficientes;
  const x = xgSintetico({ minutos: 60, tirosPuerta: 4, tirosArea: 6, penales: 1 }, pesos);
  assert.ok(Math.abs(x - (60 * c.minutos + 4 * c.tiros_puerta + 6 * c.tiros_area + c.penales)) < 1e-12);
  const datos = {
    fixture: { id: 1, estado: '2H', minuto: 67, extra: null },
    goles: { local: 1, visita: 0 }, goles90: { local: 1, visita: 0 },
    rojas: { local: 0, visita: 1 }, penales: { local: 1, visita: 0 },
    estadisticas: { local: { tiros_puerta: 4, tiros_area: 6, xg: 1.9 }, visita: { tiros_puerta: 1, tiros_area: 2, xg: null } },
  };
  const e = estadoDesdeProxy(datos, pesos);
  assert.deepEqual([e.minuto, e.periodo, e.gL, e.gV, e.rojasL, e.rojasV], [67, '2T', 1, 0, 0, 1]);
  assert.ok(Math.abs(e.xgL - xgSintetico({ minutos: 67, tirosPuerta: 4, tirosArea: 6, penales: 1 }, pesos)) < 1e-12);
  assert.equal(estadoDesdeProxy(datos, pesos, { usarXgApi: true }).xgL, 1.9);
  assert.equal(estadoDesdeProxy({ fixture: { estado: 'NS' } }, pesos), null);
  const fin = estadoDesdeProxy({ ...datos, fixture: { estado: 'PEN', minuto: 120 }, goles: { local: 3, visita: 3 },
                                 goles90: { local: 2, visita: 2 } }, pesos);
  assert.deepEqual([fin.periodo, fin.gL, fin.gV], ['FIN', 2, 2]);   // marcador a 90' (regla 9)
});

test('rendimiento: una predicción desde el minuto 0 en menos de 50 ms', () => {
  predecir({ minuto: 0, gL: 0, gV: 0 }, [1.5, 1.1]);
  const t0 = performance.now();
  for (let i = 0; i < 10; i++) predecir({ minuto: 0, gL: 0, gV: 0, xgL: 0, xgV: 0 }, [1.5, 1.1]);
  const ms = (performance.now() - t0) / 10;
  assert.ok(ms < 50, `${ms.toFixed(1)} ms`);
});

test('paridad con la referencia Python a 1e-12 (fixtures/envivo_paridad.json)', () => {
  const { casos } = JSON.parse(readFileSync(new URL('./fixtures/envivo_paridad.json', import.meta.url)));
  assert.ok(casos.length >= 10);
  for (const c of casos) {
    const r = predecir(c.estado, c.lambda0, c.params);
    const s = c.salida;
    assert.equal(r.filas, s.filas);
    assert.equal(r.columnas, s.columnas);
    for (const k of ['pL', 'pE', 'pV', 'tau', 'tEff', 'H']) {
      assert.ok(Math.abs(r[k] - s[k]) < 1e-12, `${k}: ${r[k]} vs ${s[k]} en ${JSON.stringify(c.estado)}`);
    }
    let maxErr = 0;
    for (let i = 0; i < s.matriz.length; i++) maxErr = Math.max(maxErr, Math.abs(r.matriz[i] - s.matriz[i]));
    assert.ok(maxErr < 1e-12, `matriz: error ${maxErr} en ${JSON.stringify(c.estado)}`);
  }
});

test('los parámetros por defecto son los de MODELO §6', () => {
  assert.equal(PARAMS_DEFECTO.gammaW, 1.13);
  assert.ok(PARAMS_DEFECTO.beta0 >= 2.5 && PARAMS_DEFECTO.beta0 <= 4);
  assert.deepEqual([PARAMS_DEFECTO.rojaPropia, PARAMS_DEFECTO.rojaRival], [0.68, 1.3]);
  assert.throws(() => { PARAMS_DEFECTO.beta0 = 9; });
});
