# Esquemas de datos y API de Motor2 (contrato entre pipeline, motor, web y Mundial Fighter)

Versión de esquema: **1**. Todo archivo de `public/data/` lleva `"esquema": 1`. Si un campo
cambia de significado, se sube la versión y se documenta aquí.

Convenciones: ids de clubes = slug de `data/ref/equipos.csv` (`real-madrid`); ids de
selecciones = trigrama FIFA en minúsculas (`arg`, `per`). Fechas `AAAA-MM-DD` (UTC). Goles
siempre **a 90'** salvo los campos `*120` y `pen_*` (CLAUDE.md regla 9).

---

## 1. `public/data/params_ucl.json` (lo escribe `pipeline/simchamp/exportar/params.py`)

```jsonc
{
  "esquema": 1,
  "competicion": "UCL",
  "temporada": "2026-27",
  "corte": "2026-12-14",          // solo se usaron partidos con fecha < corte (sin fuga)
  "generado": "2026-12-16T10:00:00Z",
  "provisional": false,           // true = params de prueba (no validados)
  "modelo": {
    "nombre": "dixon_coles",
    "etiqueta": "dixon_coles__...", // etiqueta del experimento en docs/experimentos.md
    "c": 0.12,                    // escalar: nivel base (log goles)
    "h": 0.25,                    // escalar: localía (log), solo si no es sede neutral
    "rho": -0.06,                 // escalar: corrección τ de Dixon-Coles
    "gamma": 0.0,                 // escalar: peso de ΔElo = (Elo_i − Elo_j)/100; 0 si no se usa
    "max_goles": 10,              // matriz 0..10 × 0..10 renormalizada
    "prorroga_kappa": 0.90,       // λ_ET = κ·λ_90/3 (MODELO §7.4)
    "elo": { "s": 400, "k": 25, "hfa": 70 }  // para la racha K_sim (MODELO §2 y §7.6)
  },
  "k_sim": 0,                     // racha dentro del torneo validada (0 = apagada)
  "equipos": [
    { "id": "real-madrid", "nombre": "Real Madrid", "codigo": "RMA", "pais": "ESP",
      "colores": ["#ffffff", "#febe10"],
      "elo": 1819.0,              // Elo al corte
      "ataque": 0.35,             // a_i + δ_liga(i)
      "defensa": -0.30 }          // d_i − δ_liga(i)
  ],
  "incertidumbre": {              // MODELO §7.5; null si no hay covarianza
    "orden": ["c", "h", "ataque:aek-athen", "...", "defensa:aek-athen", "..."],
    "n": 74,
    "L": [0.01, 0.002, 0.011, "..."]  // Cholesky inferior de Σ̂ empaquetado por filas:
                                      // L[i][j] (j ≤ i) está en la posición i(i+1)/2 + j
  },
  "coef_uefa": null               // {id: coeficiente} para el desempate 10 del Art. 18.01; null → sorteo
}
```

Intensidades (MODELO §3.1, con ataque/defensa ya combinados con la fuerza de liga):

    log λ_L = c + h·(1 − neutral) + ataque_i + defensa_j + γ·(Elo_i − Elo_j)/100
    log λ_V = c                   + ataque_j + defensa_i − γ·(Elo_i − Elo_j)/100

Matriz de marcadores: algoritmo exacto de `pipeline/simchamp/modelos/matriz.py` (paridad a 1e-12).
Sorteo de parámetros (§7.5): θ^(s) = θ̂ + L·z, z ~ N(0, I), en el orden de `incertidumbre.orden`.

## 2. `public/data/params_mundial.json`

Igual que `params_ucl.json` con `"competicion": "MUNDIAL"`, `"temporada": "2026"` y además:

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

## 5. API pública de Motor2 (`motor/index.js`, ES module sin dependencias)

Compatibilidad con v1 (CLAUDE.md regla 7): mismas firmas y mismo formato de retorno.

```js
import * as Motor2 from './motor/index.js';
Motor2.cargarParams(json)                 // fija los params por defecto y los devuelve normalizados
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
