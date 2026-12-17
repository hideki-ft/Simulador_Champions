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
- `torneoUCL.restaurar(instantanea)` / `torneoMundial.restaurar(instantanea)`: retoma una instancia
  paso a paso con la misma secuencia de azar.
- `avisos`: lista de textos cuando el calendario no es consistente con la simulación (p. ej. un
  cruce conocido que el cuadro simulado no reproduce); vacía en el caso normal.
- Instancia del Mundial: `.rondas` = `grupos_1..3`, (`dieciseisavos`), `octavos`, `cuartos`, `semis`,
  `final`; `.estado()` → `{ grupos: { A: [filas] }, terceros (48), cuadro: { fase: [llaves] }, elo,
  equipos (panel), historial, campeon }`; las llaves usan las claves de la UCL (`ida` = marcador a 90'
  del partido único, `unica: true`) más `localia` (id del anfitrión que juega en casa o `null`).
