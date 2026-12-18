# Esquemas de datos y API de Motor2 (contrato entre pipeline, motor, web y Mundial Fighter)

Versión de esquema: **1**. Todo archivo de `public/data/` lleva `"esquema": 1`. Si un campo
cambia de significado, se sube la versión y se documenta aquí.

Convenciones: ids de clubes = slug de `data/ref/equipos.csv` (`real-madrid`); ids de
selecciones = trigrama FIFA en minúsculas (`arg`, `per`). Fechas `AAAA-MM-DD` (UTC). Goles
siempre **a 90'** salvo los campos `*120` y `pen_*` (CLAUDE.md regla 9).

---

## 1. `public/data/params_ucl.json` (lo escribe `pipeline/simchamp/exportar/params.py`)

Sigue el esquema de `docs/PLAN.md` (Fase 3) con algunos campos extra marcados con (+).

```jsonc
{
  "version": "2.0.0",
  "fecha_corte": "2026-12-16",    // solo se usaron partidos con fecha < corte (sin fuga)
  "generado": "2026-12-16T10:00:00Z",       // (+)
  "provisional": false,           // (+) true = params de prueba, no validados
  "competicion": "UCL", "temporada": "2026-27",   // (+)
  "modelo": "dc_elo_liga_mkt",    // etiqueta del modelo (fila de docs/experimentos.md)
  "c": 0.12,                      // escalar: nivel base (log goles)
  "h": 0.25,                      // escalar: localía, solo si el partido no es en sede neutral
  "rho": -0.06,                   // escalar: corrección τ de Dixon-Coles
  "gamma": 0.0,                   // escalar: peso de ΔE = (Elo_i − Elo_j)/100 (0 si no se usa)
  "w_mercado": 0.0,               // peso del mercado en la mezcla log-λ (MODELO §4.3)
  "max_goles": 10,                // (+) matriz 0..10 × 0..10 renormalizada
  "elo_params": { "s": 400, "k": 25, "hfa": 70 },  // (+) para la racha K_sim (MODELO §2, §7.6)
  "k_sim": 0,                     // (+) racha dentro del torneo validada (0 = apagada)
  "ligas": { "ENG": 0.31, "AZE": -0.40 },          // δ por liga (0 si falta)
  "equipos": {
    "real-madrid": { "nombre": "Real Madrid", "codigo": "RMA", "pais": "ESP",
                     "colores": ["#ffffff", "#febe10"],   // (+) codigo, pais, colores
                     "liga": "ESP", "a": 0.35, "d": -0.30, "elo": 1819.0, "coef_uefa": null }
  },
  "cov": {                        // MODELO §7.5; null si no hay covarianza
    "orden": ["c", "h", "a:real-madrid", "d:real-madrid", "l:ESP"],
    "L": [[0.01], [0.002, 0.011]] // Cholesky inferior de Σ̂ (fila i con i+1 elementos)
  },
  "lambdas_mercado": { "<id_partido>": [1.6, 1.1] },  // λ implícitos del mercado (§4.2)
  "prorroga_kappa": 0.90,         // λ_ET = κ·λ_90/3 (MODELO §7.4)
  "penales": { "modo": "50_50", "beta_elo": 0.0005 }
}
```

Intensidades (MODELO §3.1):

    log λ_L = c + h·(1 − neutral) + a_i + d_j + (δ_liga(i) − δ_liga(j)) + γ·(Elo_i − Elo_j)/100
    log λ_V = c                   + a_j + d_i + (δ_liga(j) − δ_liga(i)) − γ·(Elo_i − Elo_j)/100

Si el partido está en `lambdas_mercado`: log λ_mix = (1 − w)·log λ_DC + w·log λ_mkt (§4.3); los
cruces hipotéticos usan λ_DC puro. Matriz de marcadores: algoritmo exacto de
`pipeline/simchamp/modelos/matriz.py` (paridad a 1e-12). Sorteo de parámetros (§7.5):
θ^(s) = θ̂ + L·z, z ~ N(0, I), en el orden de `cov.orden` (prefijos `a:`, `d:`, `l:` y los
escalares `c`, `h`).

## 2. `public/data/params_mundial.json`

Igual que `params_ucl.json` (ids = trigrama FIFA en minúsculas, `liga` = confederación) con
`"competicion": "MUNDIAL"`, `"temporada": "2026"` y además:

```jsonc
"torneo": {
  "formato": 48,                       // 32 (2018, 2022) o 48 (2026)
  "grupos": { "A": ["mex", "rsa", "kor", "cze"], "...": [] },
  "anfitriones": ["mex", "usa", "can"], // h solo para el anfitrión en su país
  "partidos": [                         // opcional: calendario real con resultados
    { "id": "...", "fase": "grupos", "grupo": "A", "fecha": "2026-06-11", "local": "mex",
      "visita": "rsa", "pais_sede": "MEX", "estado": "jugado", "gl": 2, "gv": 0,
      "gl120": null, "gv120": null, "pen_l": null, "pen_v": null }
  ]
}
```

Localía en el Mundial: `neutral = true` salvo que el anfitrión juegue en su país (`pais_sede`).
Si un partido simulado no tiene sede conocida (cruces hipotéticos), se trata como neutral.

## 3. `public/data/calendario_ucl.json` (lo escribe `pipeline/simchamp/exportar/calendario.py`)

```jsonc
{
  "esquema": 1, "competicion": "UCL", "temporada": "2026-27",
  "actualizado": "2026-12-16T22:08:00Z", "ultimo_jugado": "2026-12-09",
  "equipos": [ { "id": "aek-athen", "nombre": "AEK Atenas", "codigo": "AEK", "pais": "GRE",
                 "colores": ["#f7d117", "#111111"] } ],
  "partidos": [
    { "id": "20260908-aek-athen-lask", "fase": "liga", "jornada": 1, "pierna": 0,
      "fecha": "2026-09-08", "local": "aek-athen", "visita": "lask", "neutral": false,
      "estado": "jugado", "gl": 1, "gv": 0, "gl120": null, "gv120": null,
      "pen_l": null, "pen_v": null }
  ]
}
```

`fase` ∈ liga, playoff, octavos, cuartos, semis, final; `pierna` 1/2 en eliminatorias, 0 en liga
y final; `estado` ∈ jugado, pendiente, en_juego.

## 4. `public/data/probabilidades_ucl.json` (lo escribe `motor/cli/simular.mjs`)

```jsonc
{
  "esquema": 1, "competicion": "UCL", "temporada": "2026-27", "generado": "...", "corte": "...",
  "n_torneos": 10000, "semilla": 2026, "s_sorteos": 200, "m_por_sorteo": 50, "k_sim": 0,
  "equipos": [
    { "id": "arsenal", "p_top8": 0.71, "p_9_24": 0.28, "p_eliminado": 0.01,
      "p_octavos": 0.93, "p_cuartos": 0.55, "p_semis": 0.31, "p_final": 0.18, "p_campeon": 0.10,
      "pts_esperados": 17.4, "dist_posicion": [0.12, 0.10, "... 36 valores"] }
  ],
  "partidos": [ { "id": "20270119-aek-athen-roma", "p_l": 0.31, "p_e": 0.27, "p_v": 0.42,
                  "lambda_l": 1.2, "lambda_v": 1.5, "marcador_mas_probable": "1-1" } ]
}
```

`p_octavos` = pasar a octavos (top 8 directo o ganar el playoff). Chequeos (§7.5):
Σ p_top8 = 8, Σ p_campeon = 1.

(+) `simular()` y `montecarloDesde()` (UCL y Mundial) devuelven además un bloque de chequeos:

```jsonc
"chequeos": {
  "suma_p_top8": 8.0,               // null en el Mundial
  "suma_p_campeon": 1.0, "suma_p_octavos": 16.0,
  "suma_p_dieciseisavos": 32.0,     // solo Mundial de 48 (null en 32); no existe en UCL
  "goles_medios_simulados": 3.36,   // goles a 90' por partido, promedio de los partidos de liga /
                                    // grupos SIMULADOS (no los fijos ya jugados); null si no hay
  "n_partidos_simulados": 360000    // total en los n torneos (= n × partidos de liga/grupos simulados)
}
```

## 5. API pública de Motor2 (`motor/index.js`, ES module sin dependencias)

Compatibilidad con v1 (CLAUDE.md regla 7): mismas firmas y mismo formato de retorno.

```js
import * as Motor2 from './motor/index.js';
Motor2.cargarParametros(urlOObjeto)       // fija los params por defecto (async si es URL)
Motor2.probPartido(idA, idB, { neutral })  // → { pL, pE, pV, matriz, lambdas }
Motor2.simularTorneo({ n, semilla })       // → probabilidades por equipo (MODELO §7.5)
Motor2.simularDuelo(teamA, teamB, { seed, isNeutral = true, params })
  // → { seed, teamA, teamB, golesA, golesB, ganador, perdedor, ganadorIdx, huboProrroga,
  //     huboPenales, marcadorPenales, eventos: [{ minuto, lado: 'home' | 'away' }], marcador }
  // teamA/teamB: { id } de los params cargados, o { ataque, defensa, elo } explícitos.
Motor2.calcularCuotas(teamA, teamB, { nSims, margen = 0.06, isNeutral = true, seed, params })
  // → { nSims, probA, probB, cuotaA, cuotaB, favorito }  (probabilidad exacta: matriz + prórroga + penales)
Motor2.lambdas(params, idL, idV, { neutral, elo })   // → [λ_L, λ_V]
Motor2.matriz(λL, λV, ρ)                              // → Float64Array(121), fila = goles local
Motor2.torneoUCL.simular(params, calendario, { n, semilla, s, m, kSim, desde: 'hoy' | 'cero' })
Motor2.torneoUCL.crear(params, calendario, { semilla, kSim, desde })   // instancia paso a paso:
  //   .rondas · .siguiente() → { ronda, partidos: [...] } · .estado() → { tabla, cuadro, elo, ... }
  //   .terminado() · .instantanea() (serializable, para el Worker)
Motor2.torneoUCL.montecarloDesde(instantanea, n, semilla)   // → { pCampeon: { id: p }, ... }
Motor2.torneoMundial.simular / crear / montecarloDesde      // mismo patrón, con grupos
```

`motor/worker.js` recibe `{ tipo: 'montecarlo', competicion, instantanea, n, semilla }` y responde
`{ tipo: 'resultado', ... }`. `motor/cli/simular.mjs` escribe `probabilidades_ucl.json`.

### 5.1 (+) Agregados de la Fase 4 (pedidos de la web y de Mundial Fighter)

**a) Override de matriz por partido.** Un partido pendiente del calendario (UCL: `calendario.partidos[]`;
Mundial: `torneo.partidos[]`) puede traer `"matriz"`: 121 probabilidades del marcador a 90', fila =
goles del local (misma convención que `Motor2.matriz`). Se valida (no negativas, finitas, suma > 0)
y se normaliza; el simulador muestrea el 90' de ahí en vez de usar los params, y la racha K_sim
actualiza el Elo con ese resultado como con cualquier otro. La prórroga, si hace falta, usa los λ de
los params. Usos: "¿qué pasa si…?" (condicionar a 1/X/2 = poner a cero las demás celdas; fijar un
marcador = matriz delta) y el modo en vivo (distribución del marcador final que da `enVivo.js`).
En `partidos` de la salida, un partido con override reporta su 1X2 y sus goles esperados.

**b) Worker** (`new Worker('motor/worker.js', { type: 'module' })`; en Node, `procesarMensaje(msg)`):

```js
{ tipo: 'simular', id, competicion: 'UCL' | 'Mundial', params, calendario, opciones: { n, semilla, s, m, kSim, desde } }
{ tipo: 'montecarlo', id, competicion, instantanea, n = 2000, semilla, opciones }  // competicion: por defecto instantanea.tipo
// → { tipo: 'resultado', id, ...salida de simular()/montecarloDesde() (equipos, partidos, chequeos,
//     avisos, pCampeon, n_torneos, …), ms }
// → { tipo: 'error', id, mensaje }      (el id del pedido vuelve siempre; la web puede lanzar varios)
```

En el Mundial `calendario` es el objeto `torneo` (§2); si falta se usa `params.torneo`.

**c) `montecarloDesde(instantanea, n = 2000, semilla = 2026, opciones)`** devuelve por equipo las
mismas probabilidades de etapa que `simular()` (UCL: el formato de §4; Mundial: el de abajo), más
`pCampeon`, `partidos`, `chequeos` y `avisos`.

**Salida del Mundial** (`torneoMundial.simular` / `montecarloDesde`), análoga a §4:

```jsonc
{ "esquema": 1, "competicion": "MUNDIAL", "formato": 48, "n_torneos": 10000, "...": "igual que §4",
  "equipos": [ { "id": "arg", "grupo": "J", "p_mejor_tercero": 0.05, "p_dieciseisavos": 0.97,
                 "p_octavos": 0.80, "p_cuartos": 0.55, "p_semis": 0.35, "p_final": 0.21, "p_campeon": 0.12,
                 "pts_esperados": 6.6, "dist_posicion": [0.62, 0.25, 0.10, 0.03] } ],
  "partidos": [ { "id": "...", "fase": "grupos", "grupo": "A", "jornada": 1, "p_l": 0.5, "...": "§4" } ] }
```

`p_mejor_tercero` y `p_dieciseisavos` son `null` en el formato de 32. Chequeos: Σ p_dieciseisavos
= 32, Σ p_mejor_tercero = 8, Σ p_octavos = 16, Σ p_campeon = 1, Σ dist_posicion[k] = n.º de grupos.
Fases aceptadas en `torneo.partidos[].fase`: `grupos`, `dieciseisavos`, `octavos`, `cuartos`, `semis`,
`tercer_puesto` (se ignora) y `final`. Desempates: `torneo.desempates` u `opciones.desempates`
(`'fifa2018'` por defecto en 32, `'fifa2026'` en 48).

**Otros agregados.**
- `opciones.desde`: `'hoy'` (por defecto), `'cero'` o `'AAAA-MM-DD'`. Con fecha solo cuentan los
  resultados, los cruces y `calendario.cuadro` anteriores a esa fecha (sin fuga, CLAUDE.md regla 2).
- UCL: `calendario.cuadro` opcional, `{ "fecha": "2027-02-26", "octavos": [8 ids] }` = los 8 cabezas
  de serie de octavos en orden de cuadro, una vez sorteado (si falta, las mitades se sortean de modo
  compatible con los cruces de cuartos y semis que ya estén en el calendario).
- UCL: `opciones.ordenVuelta`: `'clasificacion'` (por defecto, 2025-26) o `'sorteo'` (2024-25).
- UCL, orden de los pares en las llaves (`.estado().cuadro`, `llaves` del registro): `a` es el que
  juega la ida de local y `b` el que juega la vuelta de local. `ida` y `global` van como [a, b];
  `vuelta`, `prorroga` y `penales` van en el orden del partido de vuelta, [b, a] (como en el registro
  de `partidos`, donde cada partido es [local, visita]). En un partido único (`unica: true`, la final)
  todo va como [a, b]. Mundial Fighter reorienta `prorroga` y `penales` a [a, b] para mostrarlos.
- `torneoUCL.restaurar(instantanea)` / `torneoMundial.restaurar(instantanea)`: retoma una instancia
  paso a paso con la misma secuencia de azar.
- `avisos`: lista de textos cuando el calendario no es consistente con la simulación (p. ej. un
  cruce conocido que el cuadro simulado no reproduce); vacía en el caso normal.
- Instancia del Mundial: `.rondas` = `grupos_1..3`, (`dieciseisavos`), `octavos`, `cuartos`, `semis`,
  `final`; `.estado()` → `{ grupos: { A: [filas] }, terceros (48), cuadro: { fase: [llaves] }, elo,
  equipos (panel), historial, campeon }`; las llaves usan las claves de la UCL (`ida` = marcador a 90'
  del partido único, `unica: true`) más `localia` (id del anfitrión que juega en casa o `null`).

## 6. `public/data/metricas.json` (lo escribe `simchamp.exportar.metricas`)

Agregados fuera de muestra para la página de metodología (nunca predicciones ni crudos).

```jsonc
{
  "esquema": 1, "generado": "...", "split": "holdout",
  "ucl": { "n": 753, "desde": "2021-22", "hasta": "2025-26", "referencia_nombre": "Maher",
           "modelos": [ { "nombre": "Dixon-Coles final", "rps": 0.19, "rps_ic": [0.18, 0.20],
                          "log_loss": 0.91, "log_loss_ic": [0.88, 0.95], "brier": 0.53, "brier_ic": [0.51, 0.56],
                          "delta_rps": -0.003, "delta_ic": [-0.006, 0.0], "dm_p": 0.04 } ] },
  "ligas": { "...": "igual, subconjunto ligas con cuota; referencia = mercado" },
  "selecciones": { "descripcion": "...", "n": 128, "referencia_nombre": "...", "modelos": [] },
  "trps": [ { "torneo": "Mundial 2018", "k_sim": 0, "trps": 0.12 } ],
  "figuras": [ { "src": "docs/figuras/...png", "alt": "..." } ]
}
```

## 7. `public/data/backtest/` (backtest de torneo; reporte, no tuning)

`params_<comp>_<temporada>.json` (p. ej. `params_ucl_2024-25.json`, `params_mundial_2018.json`):
mismo esquema que §1/§2, modelo final con los hiperparámetros elegidos en tuning, ajustado solo
con partidos de fecha < primer partido del torneo (`fecha_corte` = ese día); los calendarios de
los Mundiales con resultados reales a 90' van al lado como `calendario_mundial_<año>.json` (§3).
En `params_mundial_<año>.json` el bloque `torneo.partidos` trae solo los partidos de grupos como
`pendiente` (lo que se sabía al kickoff); `public/data/params_mundial.json` (2026) trae los 104 reales.

## 8. Modo en vivo: proxy (`proxy/src/index.js`) y archivos que usa `motor/enVivo.js`

### 8.1 `GET ${PROXY_URL}/partido?id=<fixtureId>`

- `PROXY_URL`: URL del Worker de Cloudflare (`https://simchamp-envivo.<subdominio>.workers.dev`).
  TODO(pendiente-hideki): todavía no está desplegado (pasos en `docs/PENDIENTES.md`).
  Alias con el mismo contrato y la misma caché: `GET ${PROXY_URL}/envivo/<fixtureId>`.
- `id`: fixture id de **API-Football**, de 1 a 10 dígitos (los ceros a la izquierda se ignoran).
  `calendario_ucl.json` no lo trae (sale de otra fuente): el cruce partido → fixture id queda para
  la Fase 7 (TODO).
- Solo responde a `Origin: https://hideki-ft.github.io` (`ORIGENES_PERMITIDOS` en
  `proxy/wrangler.toml`). Otro origen, o ninguno, recibe 403 sin consultar a API-Football. La key
  vive solo en el Workers Secret `API_FOOTBALL_KEY`: nunca aparece en la respuesta.
- Respuesta 200 con los encabezados `Cache-Control: public, max-age=0, s-maxage=30`,
  `Access-Control-Allow-Origin: <origen>`, `Vary: Origin` y `X-Cache: no | memoria | borde`.
  Todos los usuarios comparten la caché, así que la web puede refrescar cada 30 s.

```jsonc
{
  "fuente": "API-Football", "actualizado": "2027-01-20T21:08:00.000Z",
  "fixture": { "id": 1208123, "estado": "2H", "minuto": 67, "extra": null, "inicio": "2027-01-20T20:00:00+00:00" },
  "local":  { "id": 541, "nombre": "Real Madrid" },
  "visita": { "id": 157, "nombre": "Bayern Munich" },
  "goles":   { "local": 1, "visita": 1 },
  "goles90": { "local": 1, "visita": 1 },
  "rojas":   { "local": 0, "visita": 1 },
  "penales": { "local": 1, "visita": 0 },
  "estadisticas": {
    "local":  { "tiros_puerta": 5, "tiros_area": 7, "tiros": 11, "rojas": null, "xg": 1.42 },
    "visita": { "tiros_puerta": 2, "tiros_area": 3, "tiros": 6,  "rojas": 1,    "xg": null }
  },
  "eventos": [ { "minuto": 23, "extra": null, "equipo": "local", "tipo": "Goal", "detalle": "Penalty" } ],
  "limite_restante": 93
}
```

| campo | qué es | cómo lo usa `estadoDesdeProxy` |
|---|---|---|
| `fixture.estado` | estado corto de API-Football (NS, 1H, HT, 2H, ET, BT, P, AET, PEN, FT, SUSP, INT, PST, CANC, ABD…) | 1H → `1T`, HT → `DES`, 2H → `2T`; ET, BT, P, AET, PEN y FT → `FIN` (a 90'). Cualquier otro → `null` (sin predicción) |
| `fixture.minuto`, `fixture.extra` | minuto del reloj (`elapsed`) y descuento ya jugado (`extra`) | `minuto = minuto + extra`; en `FIN`, 90 |
| `goles90` | marcador al minuto 90 (regla 9): igual a `goles` hasta el 90'; desde la prórroga, `score.fulltime` | `gL`, `gV` |
| `goles` | marcador actual (incluye la prórroga) | solo si falta `goles90` |
| `rojas` | rojas directas y segundas amarillas con minuto ≤ 90 (de los eventos; sin eventos, de "Red Cards") | `rojasL`, `rojasV` |
| `penales` | penales del tiempo regular, convertidos y errados (sin la tanda) | término `penales` del xG sintético |
| `estadisticas.<lado>` | `tiros_puerta` ("Shots on Goal"), `tiros_area` ("Shots insidebox"), `tiros` ("Total Shots"), `rojas` ("Red Cards"), `xg` ("expected_goals"); `null` si la API no los trae | `tiros_puerta` y `tiros_area` alimentan el xG sintético; `xg` solo se usa con `{ usarXgApi: true }` |
| `local`, `visita` | id y nombre de API-Football, sin logos (regla 6) | no se usa (la web los cruza con sus ids) |
| `eventos[]` | `{ minuto, extra, equipo: "local" \| "visita", tipo, detalle }`, sin jugadores | no se usa (solo se muestra) |
| `limite_restante` | consultas que le quedan al plan de API-Football (encabezado del upstream) o `null` | no se usa |

Los nombres de las estadísticas y de los estados son TODO(verificar) contra la documentación de
API-Football v3 (ver `docs/PENDIENTES.md`).

Si hay error, el cuerpo es `{ "error": "<texto propio>" }` con `Cache-Control: no-store`. Nunca se
reenvía el texto del proveedor.

| código | cuándo |
|---|---|
| 400 | `id` ausente o inválido |
| 403 | origen no permitido |
| 404 | API-Football no encuentra el partido, o la ruta no existe |
| 405 | método distinto de GET u OPTIONS (OPTIONS responde 204 para el preflight) |
| 429 | se alcanzó el límite de API-Football |
| 500 | falta el Secret `API_FOOTBALL_KEY`, o hubo un error interno |
| 502 | el proveedor no responde, devuelve algo ilegible o rechaza la credencial |

Uso en la web (Fase 7):

```js
import { estadoDesdeProxy, predecir } from './motor/enVivo.js';
const [pesos, envivo] = await Promise.all(['public/data/xg_sintetico.json', 'public/data/envivo.json']
  .map((u) => fetch(u).then((r) => r.json())));
const datos = await fetch(`${PROXY_URL}/partido?id=${fixtureId}`).then((r) => r.json());
const estado = estadoDesdeProxy(datos, pesos);   // null: no empezó, suspendido o estado desconocido
if (estado) {
  const r = predecir(estado, [lambdaL0, lambdaV0], envivo.params);   // λ0 pre-partido: Motor2.lambdas
  // r.pL, r.pE, r.pV (1X2 a 90'), r.matriz (marcador final), r.golesEsperados, r.masProbable
}
```

### 8.2 `GET ${PROXY_URL}/cuotas/<champions|mundial>`

Devuelve las cuotas actuales de The Odds API. La key va en la URL, pero solo del lado del Worker
(Secret `ODDS_API_KEY`). `Cache-Control: s-maxage=21600`, porque los créditos del plan gratis son
escasos.

```jsonc
{ "fuente": "The Odds API", "actualizado": "...", "deporte": "soccer_uefa_champs_league",
  "partidos": [ { "id": "...", "inicio": "2027-01-20T20:00:00Z", "local": "Real Madrid", "visita": "Bayern Munich",
                  "casas": 12, "h2h": { "local": 2.15, "empate": 3.6, "visita": 3.2 },
                  "over_under_25": { "over": 1.7, "under": 2.15 } } ],
  "creditos_restantes": 480 }
```

Las cuotas son decimales: la mediana entre casas, sin publicar la lista de casas.

### 8.3 `public/data/envivo.json` (lo escribe `python -m simchamp.evaluacion.repeticion_envivo --exportar`)

```jsonc
{ "esquema": 1, "version": "1.0.0", "fecha": "2026-12-17", "modelo": "envivo_gamma_poisson_dp",
  "params": { "beta0": 2.5, "gammaW": 1.13, "a1": 2.0, "a2Base": 4.5, "a2Cerrado": 1.0, "a2PorEvento": 0.5,
              "multMarcador": { "-3": 1.0, "...": 1.0, "3": 1.0 }, "rojaPropia": 0.68, "rojaRival": 1.3,
              "golesMax": 15, "golesPorPaso": 5, "paso": 1 },
  "calibracion": { "entrenamiento": ["Mundial 2018", "Euro 2020"], "prior": "...", "criterio": "...",
                   "elegido": { "beta0": 2.5, "s": 0.0, "a2": "MODELO" } },
  "validacion": { "prueba": ["Mundial 2022", "Euro 2024"], "partidos": 115, "rps_por_minuto": { "0": 0.2284, "...": 0 } },
  "atribucion": "StatsBomb Open Data", "fuente": "https://github.com/statsbomb/open-data" }
```

`params` usa exactamente las claves de `PARAMS_DEFECTO` de `motor/enVivo.js` y se pasa tal cual
como tercer argumento de `predecir`. Sin este archivo, el motor usa los valores iniciales de
MODELO §6.

### 8.4 `public/data/xg_sintetico.json` (lo escribe `python -m simchamp.modelos.xg_sintetico`)

`coeficientes` = `{ minutos, tiros_puerta, tiros_area, penales }`. Son los coeficientes del GLM de
Poisson con enlace identidad: X_t = Σ coeficiente · conteo acumulado hasta t
(`docs/explicaciones/xg_sintetico.md`). El archivo trae además `formula`, `uso`,
`errores_estandar`, `entrenamiento`, `validacion` (coeficientes y métricas de la validación fuera
de muestra), `atribucion: "StatsBomb Open Data"` y `fuente`. `xgSintetico(conteos, pesos)` de
`enVivo.js` acepta el JSON completo, porque lee `pesos.coeficientes`.
