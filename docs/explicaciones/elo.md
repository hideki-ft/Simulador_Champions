# Elo: un número por equipo que sube y baja con cada partido

Implementa MODELO §2: clubes en `pipeline/simchamp/ratings/elo.py`, selecciones en
`pipeline/simchamp/ratings/elo_selecciones.py`. Los ejemplos usan los historiales reales
`data/interim/elo_diario.parquet` y `data/interim/elo_selecciones.parquet`.

## 1. La idea simple

Cada equipo tiene un número R (su "rating"). Antes de un partido, la diferencia de ratings dice qué
resultado se espera; después del partido, cada equipo se corrige en proporción a la sorpresa:

    cambio = K · G · (resultado real − resultado esperado)

Si el favorito gana, sube poco (ya se esperaba); si pierde, baja mucho. Lo que gana uno lo pierde el
otro, así que la suma de los cambios de cada partido es cero. No hay nada que "ajustar" de una vez
con todos los datos: el rating se actualiza partido a partido, en orden de fecha, y el valor previo a
un partido solo depende de partidos anteriores (sin fuga).

## 2. La fórmula paso a paso

    E_L = 1 / (1 + 10^(−(R_L − R_V + HFA·(1 − n)) / s))      resultado esperado del local (entre 0 y 1)
    R_L ← R_L + K · G · (S_L − E_L)
    R_V ← R_V − K · G · (S_L − E_L)

| símbolo | tipo | qué es | clubes | selecciones |
|---|---|---|---|---|
| R | vector, uno por equipo | el rating; es lo único que cambia | arranca en 1500 (2011) | arranca en 1500 en el primer partido (1872 →) |
| S_L | dato | 1 gana, ½ empata, 0 pierde, con el marcador a 90' | ídem | ídem (penales o prórroga = empate) |
| E_L | escalar calculado | resultado esperado: una "probabilidad" de ganar contando el empate como medio | | |
| s | escalar fijo | escala: 400 puntos de diferencia = el favorito espera 10 a 1 | 400 | 400 |
| HFA | escalar fijo | ventaja de local en puntos de rating | 70 (0 en sede neutral) | 100 solo si el local juega en su país |
| n | dato | 1 si la sede es neutral | | |
| K | escalar fijo por tipo de partido | cuánto se mueve el rating | liga 20, UEFA 25 | Mundial 60 · continental 50 · eliminatorias 40 · otros torneos 30 · amistosos 20 |
| G | escalar calculado | premio por goleada (Δg = diferencia de goles) | √max(1, \|Δg\|) | 1 (\|Δg\| ≤ 1) · 1.5 (2) · (11 + N)/8 (N ≥ 3) |

Nada se estima por máxima verosimilitud: s, HFA, K y la forma de G son reglas fijas (las de
eloratings.net para selecciones; las de MODELO §2 para clubes). En clubes hay dos reglas más: entre
temporadas R ← 0.80·R + 0.20·(media de su liga), y un recién llegado arranca con la media de los
descendidos de su liga.

De dónde sale E: es una curva logística en la diferencia de ratings. Con diferencia 0, E = ½; con
+400, E = 1/(1 + 10⁻¹) = 0.909. Es la misma forma que el modelo de Bradley-Terry: si cada equipo
tuviera una "fuerza" 10^(R/400), E sería la fuerza propia sobre la suma de las dos.

## 3. Ejemplos reales

### 3.1 Clubes: Arsenal 2-4 Real Madrid (Champions, 09-12-2026)

    R_Arsenal = 1805.38    R_Real Madrid = 1793.43    juega en Londres → HFA = 70
    E_Arsenal = 1 / (1 + 10^(−(1805.38 − 1793.43 + 70)/400)) = 1 / (1 + 10^(−0.2049)) = 0.616
    S_Arsenal = 0 (perdió)     Δg = 2 → G = √2 = 1.414     K = 25 (partido UEFA)
    cambio = 25 · 1.414 · (0 − 0.616) = −21.77
    Arsenal 1805.38 → 1783.61       Real Madrid 1793.43 → 1815.20

El Arsenal era favorito sobre todo por jugar en casa (sin los 70 puntos de localía, E = 0.517).

### 3.2 Selecciones: Alemania 7-1 Curazao (Mundial 2026, Houston, 14-06-2026)

    R_Alemania = 2015.59    R_Curazao = 1607.37    sede neutral → HFA = 0
    E_Alemania = 1 / (1 + 10^(−408.22/400)) = 0.913
    S = 1     N = 6 → G = (11 + 6)/8 = 2.125     K = 60 (Mundial)
    cambio = 60 · 2.125 · (1 − 0.913) = +11.10
    Alemania 2015.59 → 2026.69       Curazao 1607.37 → 1596.27

Ganar era lo esperado (91 %), así que aun goleando Alemania sube solo 11 puntos.

### 3.3 Selecciones: la final del Mundial 2026, España – Argentina (19-07-2026)

0-0 a los 90' y 1-0 de España en la prórroga. Para el Elo (marcador a 90', MODELO §2) es un empate:

    R_España = 2285.29    R_Argentina = 2205.50    sede neutral
    E_España = 1 / (1 + 10^(−79.79/400)) = 0.613
    S = ½     G = 1     K = 60
    cambio = 60 · (0.5 − 0.613) = −6.77
    España 2285.29 → 2278.52       Argentina 2205.50 → 2212.28

(eloratings.net cuenta la prórroga y le habría dado la victoria a España: es una diferencia
deliberada, para que el Elo use la misma convención que el modelo de goles.)

## 4. Para qué se usa y qué se validó

- **Como variable del Dixon-Coles** (γ·ΔElo, MODELO §3): se probó en clubes con cuatro juegos de K
  (liga/UEFA 20/25, 20/30, 15/20, 30/35) y en selecciones. En ligas domésticas ayuda (−0.0009 de RPS,
  IC [−0.0011, −0.0007]); en la Champions y en las finales continentales no le gana al modelo sin Elo
  con la regla de aceptación, así que el modelo final no lo usa (γ = 0).
- **Como "Elo puro"** (goles esperados que dependen solo de la diferencia de Elo): es peor que el
  Dixon-Coles en los Mundiales 2018-2026 (RPS 0.1932 contra 0.1840).
- **Se exporta igual** en `params_ucl.json` y `params_mundial.json` (campo `elo` de cada equipo, al
  corte): la web lo muestra, y el simulador lo tiene disponible para dos cosas que hoy están
  apagadas: la racha dentro del torneo (K_sim, `docs/explicaciones/racha.md`; con γ = 0 no mueve λ)
  y los penales con `modo: "elo"`. Los params publicados usan `modo: "50_50"` (MODELO §7.4).
- **Tests de propiedades** (`tests/test_elo_selecciones.py`): suma cero por partido; el HFA no actúa
  en sede neutral; G y K según la tabla; penales y prórroga cuentan como empate; el rating previo a un
  partido no cambia si se alteran resultados posteriores.
- **Pendiente**: cotejar el Elo de selecciones con eloratings.net (TODO(verificar) en PENDIENTES; el
  top 10 antes de cada Mundial está anotado allí).
