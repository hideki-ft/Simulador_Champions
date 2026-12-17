# Pendientes manuales (para Hideki)

Pasos que no se pueden hacer desde la sesión de Claude (faltan keys, cuentas o permisos). Cada
uno tiene su `TODO(pendiente-hideki)` en el código. Solo se agregan entradas al final.

## OddsPapi — cuotas de cierre históricas de la UCL
- La key va como parámetro `apiKey` en la URL; el proxy de la nube de Claude solo inyecta keys en
  encabezados, así que no puede correr en la sesión.
- Paso: crear la key gratis en OddsPapi y guardarla como Secret `ODDSPAPI_KEY` en GitHub
  (Settings → Secrets and variables → Actions), o en `.env` local para correr la ingesta a mano.

## Coeficientes UEFA 2026 (`data/ref/coef_uefa_2026.csv`)
- Criterio 10 de desempate (Art. 18.01). Hay que copiarlos a mano de la fuente oficial de UEFA.
- Mientras falte, el criterio 10 se resuelve por sorteo (es rarísimo llegar a él).

## Secrets de GitHub para `actualizar.yml`
- Settings → Secrets and variables → Actions → New repository secret:
  `FOOTBALL_DATA_ORG_KEY` (obligatorio: calendario y resultados de la Champions en curso),
  `ODDS_API_KEY` y `ODDSPAPI_KEY` (opcionales: sin ellos el modelo corre sin mezcla de mercado).
- TODO(pendiente-hideki). Sin `FOOTBALL_DATA_ORG_KEY` el paso de ingesta falla con 403.

## Activar el workflow programado y GitHub Pages
- El `schedule` de Actions solo corre en la rama por defecto: hay que fusionar la rama de trabajo
  en `main` (PR normal) para que `actualizar.yml` corra cada 6 h.
- Pages: Settings → Pages → Source "Deploy from a branch" → `main` / raíz (`/`). La web queda en
  `https://hideki-ft.github.io/Simulador_Champions/`.
- Settings → Actions → General → Workflow permissions: "Read and write" (el workflow hace commit de
  `public/data`).

## Logo de StatsBomb (atribución obligatoria)
- El README de StatsBomb Open Data pide indicar la fuente y usar su logo del Media Pack
  (statsbomb.com/media-pack), dominio fuera de la red de la sesión.
- Paso: bajar el logo y guardarlo como `public/img/statsbomb.png`; la página "Fuentes y
  atribuciones" ya lo referencia (si falta, muestra solo el texto).

## Verificar términos de uso (TODO(verificar))
- football-data.org (texto de atribución del plan gratis), The Odds API, OddsPapi y API-Football
  (redistribución de datos derivados). Sus páginas de términos no son accesibles desde la sesión.
  Criterio aplicado mientras tanto: solo se publican derivados propios (ver `docs/fuentes.md`).

## Recalibrar el modo en vivo con el prior de Dixon-Coles internacional
- La calibración de β0 y de la tabla de marcador (`public/data/envivo.json`) se hizo con un prior
  CONSTANTE (λ0 = 1.309 para los dos equipos). Con un prior sin fuerza de equipos, ir ganando es
  evidencia de ser más fuerte y la tabla de marcador empuja en contra: por eso salieron s = 0 y
  β0 = 2.5 (borde inferior del rango). Cuando exista el modelo internacional (params de selecciones
  con `fecha_corte` antes de cada torneo, o una tabla walk-forward de λ por partido), repetir:
  `python -m simchamp.evaluacion.repeticion_envivo --prior params:<json>` (o `--prior tabla:<csv>`)
  `--figuras --exportar` y revisar si vuelven a entrar el efecto marcador y un β0 mayor.
