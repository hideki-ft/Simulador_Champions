// Prueba de punta a punta de la web del simulador con Playwright (PLAN Fase 7).
// Uso (desde la raíz):  node scripts/probar_web.mjs [--salida docs/figuras] [--sin-capturas]
// Sirve el repo con un servidor estático propio, recorre todas las vistas, juega "¿qué pasa si…?"
// hasta ver el resultado y falla si hay errores de consola, excepciones o requests con error.

import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { createRequire } from 'node:module';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url);
const { chromium, devices } = require('playwright');

const RAIZ = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const SALIDA = path.resolve(RAIZ, args.includes('--salida') ? args[args.indexOf('--salida') + 1] : 'docs/figuras');
const CAPTURAS = !args.includes('--sin-capturas');
const TIPOS = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript', '.mjs': 'text/javascript', '.css': 'text/css',
  '.json': 'application/json', '.png': 'image/png', '.svg': 'image/svg+xml', '.md': 'text/markdown; charset=utf-8' };

function servidor() {
  return new Promise((ok) => {
    const s = http.createServer((q, r) => {
      const rel = decodeURIComponent(q.url.split('?')[0]).replace(/\/$/, '/index.html');
      const f = path.join(RAIZ, rel);
      if (!f.startsWith(RAIZ) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) { r.writeHead(404); r.end('no existe'); return; }
      r.writeHead(200, { 'content-type': TIPOS[path.extname(f)] || 'application/octet-stream' });
      fs.createReadStream(f).pipe(r);
    });
    s.listen(0, '127.0.0.1', () => ok(s));
  });
}

const fallas = [];
function comprobar(cond, msj) { if (!cond) fallas.push(msj); console.log(`${cond ? '✓' : '✗'} ${msj}`); }

async function main() {
  const srv = await servidor();
  const base = `http://127.0.0.1:${srv.address().port}/index.html`;
  const nav = await chromium.launch();
  const ctx = await nav.newContext({ viewport: { width: 1360, height: 900 }, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  const errores = [];
  page.on('console', (m) => { if (m.type() === 'error') errores.push(`consola: ${m.text()}`); });
  page.on('pageerror', (e) => errores.push(`excepción: ${e.message}`));
  page.on('response', (r) => { if (r.status() >= 400) errores.push(`HTTP ${r.status()}: ${r.url()}`); });
  const captura = async (nombre, completa = false) => {
    if (CAPTURAS) await page.screenshot({ path: path.join(SALIDA, `web_${nombre}.png`), fullPage: completa });
  };
  const ir = async (ruta, esperar) => {
    await page.goto(`${base}${ruta}`);
    if (esperar) await page.waitForSelector(esperar, { timeout: 30000 });
  };

  // 1. Probabilidades
  await ir('#/', 'table.datos tbody tr');
  const filas = await page.locator('table.datos tbody tr').count();
  comprobar(filas === 36, `tabla con 36 equipos (hay ${filas})`);
  const suma = await page.evaluate(async () => {
    const d = await (await fetch('public/data/probabilidades_ucl.json')).json();
    const s = (k) => d.equipos.reduce((a, e) => a + e[k], 0);
    return { top8: s('p_top8'), campeon: s('p_campeon'), octavos: s('p_octavos') };
  });
  comprobar(Math.abs(suma.top8 - 8) < 1e-6, `Σ P(top 8) = 8 (${suma.top8.toFixed(6)})`);
  comprobar(Math.abs(suma.campeon - 1) < 1e-6, `Σ P(campeón) = 1 (${suma.campeon.toFixed(6)})`);
  comprobar(Math.abs(suma.octavos - 16) < 1e-6, `Σ P(octavos) = 16 (${suma.octavos.toFixed(6)})`);
  await captura('tabla');
  await page.click('button[data-k="p_campeon"]');
  const campeones = await page.$$eval('table.datos tbody tr td:last-child .v', (ns) => ns.slice(0, 3).map((n) => n.textContent));
  comprobar(campeones.length === 3, `orden por P(campeón): ${campeones.join(', ')}`);
  await page.locator('h2', { hasText: 'Distribución de la posición final' }).scrollIntoViewIfNeeded();
  await captura('posiciones');

  // 2. Equipo (el favorito)
  const fav = await page.$eval('.ficha.heroe a.equipo', (a) => a.getAttribute('href'));
  await ir(fav, 'svg.grafico');
  comprobar(await page.locator('svg.grafico g.marca').count() === 36, 'gráfico de posiciones con 36 columnas');
  await captura('equipo', true);

  // 3. Partidos y detalle
  await ir('#/partidos', '.partido');
  comprobar(await page.locator('.partido .barra-1x2').count() > 0, 'barras 1X2 de partidos pendientes');
  await captura('partidos');
  const detalle = await page.$eval('.partido a.marcador.pend', (a) => a.getAttribute('href'));
  await ir(detalle, '.mapa .cel');
  const pTotal = await page.$$eval('.barra-1x2 > span', (ns) => ns.length);
  comprobar(pTotal === 3, 'detalle con 1X2 de tres partes');
  await captura('partido', true);

  // 4. ¿Qué pasa si…? jugado hasta ver el resultado
  await ir('#/que-pasa-si', '.fila-qps');
  const opciones = page.locator('.fila-qps');
  await opciones.nth(0).locator('label', { hasText: /^1$/ }).click();
  await opciones.nth(1).locator('label', { hasText: /^2$/ }).click();
  await opciones.nth(2).locator('label', { hasText: 'Marcador' }).click();
  await opciones.nth(2).locator('input[type="number"]').first().fill('3');
  const t0 = Date.now();
  await page.click('button.primario');
  await page.waitForSelector('text=Fijados:', { timeout: 60000 });
  console.log(`   re-simulación (línea base + escenario) en ${Date.now() - t0} ms`);
  comprobar(await page.locator('.delta').count() > 0, 'la re-simulación muestra cambios (Δ) frente a la línea base');
  await captura('que_pasa_si', true);

  // 5. En vivo
  await ir('#/en-vivo', 'h1');
  await page.waitForTimeout(500);
  if (await page.locator('[data-prueba="envivo-listo"]').count()) {
    await page.click('[data-prueba="envivo-escenario"]');
    await page.waitForSelector('[data-prueba="envivo-resultado"]', { timeout: 30000 });
    comprobar(true, 'modo en vivo calcula con un estado de partido');
    const nota = (await page.locator('[data-prueba="envivo-componentes"]').textContent()) ?? '';
    comprobar(/apagados|MODELO §6/.test(nota), `modo en vivo dice qué componentes están activos (${nota.slice(0, 60)}…)`);
  } else {
    comprobar(false, 'modo en vivo disponible');
  }
  await captura('en_vivo', true);

  // 6. Metodología y fuentes
  await ir('#/metodologia', 'h1');
  comprobar(await page.locator('table.datos').count() > 0, 'metodología con tabla de RPS');
  await captura('metodologia', true);
  await ir('#/fuentes', 'h1');
  await captura('fuentes', true);

  // 7. Móvil
  const movil = await nav.newContext({ ...devices['iPhone 13'] });
  const pm = await movil.newPage();
  pm.on('pageerror', (e) => errores.push(`excepción (móvil): ${e.message}`));
  await pm.goto(`${base}#/`);
  await pm.waitForSelector('table.datos tbody tr');
  if (CAPTURAS) await pm.screenshot({ path: path.join(SALIDA, 'web_movil.png') });

  comprobar(errores.length === 0, `sin errores de consola ni requests fallidos${errores.length ? `:\n   ${errores.join('\n   ')}` : ''}`);
  await nav.close();
  srv.close();
  if (fallas.length) { console.log(`\n${fallas.length} comprobación(es) fallida(s)`); process.exit(1); }
  console.log('\nweb OK');
}

main().catch((e) => { console.error(e); process.exit(1); });
