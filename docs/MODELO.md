# MODELO.md — Especificación matemática del motor v2

Fuentes: informe "Rediseño del simulador Champions / Mundial Fighter" (Claude Research,
dic 2026) e "Informe técnico de brechas" (Gemini Deep Research, dic 2026). Los PDF van
en `docs/investigacion/`. Todo valor marcado **[calibrar]** es un punto de partida: se
fija con validación walk-forward (`PLAN.md` Fase 2), nunca mirando el holdout.

Notación: partido k entre local i y visitante j; x, y = goles a 90'; n_k = 1 si sede
neutral; t_k = días entre el partido y el origen del pronóstico. Vectores en **negrita**.

---

## 1. Diagnóstico del motor v1 (`legacy/motor_v1.js`)

v1 calcula, por bloque de 15':

    log λ = ln(mediaXg) + ln(tiros_arco·conversion) + ln(tiros_concedidos_rival/4)
            + (pos/(pos+pos_rival) − 0.5) + 0.20·local + racha        ; λ recortada a [0.1, 5]

| # | Problema | Evidencia | Qué hace v2 |
|---|---|---|---|
| 1 | **No hay estimación**: los coeficientes valen 1 y las 5 stats se pusieron a mano | Sin MLE ni validación, no hay forma de saber si es preciso | MLE con datos reales (§3) |
| 2 | **El efecto marcador va al revés para el que gana**: si A gana por d, λ_A ×(1+0.18d) y λ_B ×(1+0.12d). Suben los dos y el líder sube más | Con Δg = 1: líder ×0.80 y perdedor ×1.20 (arXiv:2611.15378); Maia et al. (arXiv:2312.04338) dan +10% al que pierde por uno y +20% al que pierde por dos. El CLAUDE.md de Mundial Fighter ya midió la inflación: Argentina pasa de 4.19 a 5.25 goles | Multiplicadores con la dirección correcta (§6) |
| 3 | **Prórroga inflada**: 30' a ritmo 1.15× del de 90' | El ritmo cae en la prórroga: κ ≈ 0.90 | λ_ET = κ·(1/3)·λ_90 (§7.4) |
| 4 | Sin decaimiento temporal ni shrinkage | Ambos son estándar en Dixon-Coles | §3 |
| 5 | Sin incertidumbre de parámetros en el Montecarlo | Es lo que produce las sorpresas "honestas" | §7.5 |
| 6 | Penales: randint(3,5) contra randint(3,5) ≈ 50/50 | **Correcto**: no hay ventaja por orden ni localía (Csató y Petróczy 2026, 253 tandas) | Se mantiene (§7.4) |

---

## 2. Etapa 0 — Elo propio (`ratings/elo.py`)

    E_i  = 1 / (1 + 10^(−(R_i − R_j + HFA·(1−n)) / s))
    R_i ← R_i + K · G · (S_i − E_i)        S_i ∈ {1, 0.5, 0}
    G    = sqrt(max(1, |x − y|))

| Parámetro | Clubes | Selecciones (réplica eloratings.net) |
|---|---|---|
| s | 400 | 400 |
| K | liga 20; UEFA 25–30 **[calibrar]** | 60 Mundial · 50 continental · 40 eliminatorias · 30 otros torneos · 20 amistosos |
| HFA | 70 (0 en sede neutral) **[calibrar]** | 100 solo para el anfitrión |
| G | sqrt(max(1, \|Δg\|)) | 1 (\|Δg\| ≤ 1) · 1.5 (2) · (11+N)/8 (N ≥ 3) |
| Entre temporadas | R ← 0.80·R + 0.20·media_liga **[calibrar]** | — |
| Recién llegados | media de los descendidos de su liga; tope 1400 para ligas con < 30 partidos internacionales | — |

- Burn-in: el Elo se considera útil desde unos 30 partidos por equipo. Arrancar en 2011.
- Usar el marcador a 90' para S (una eliminatoria definida en penales cuenta como empate).
- Tests de propiedad: Σ cambios por partido = 0; en sede neutral HFA no participa.

---

## 3. Etapa 1 — Dixon-Coles extendido (`modelos/dixon_coles.py`)

### 3.1 Intensidades

    log λ_L = c + h·(1 − n) + a_i + d_j + (δ_L(i) − δ_L(j)) + γ·ΔE
    log λ_V = c             + a_j + d_i + (δ_L(j) − δ_L(i)) − γ·ΔE
    ΔE = (Elo_i − Elo_j) / 100      (Elo congelado al origen; sin HFA, que ya está en h)

- c (escalar): nivel base de goles. h (escalar): localía.
- **a**, **d** (vectores, uno por equipo): ataque y debilidad defensiva. Con ridge se
  interpretan como "cuánto se desvía el equipo de lo que su Elo predice".
- **δ** (vector, uno por liga doméstica): fuerza de la liga. Solo la identifican los
  partidos entre ligas (UCL/UEL/UECL), que hacen de puente.
- γ (escalar): peso de la diferencia de Elo. Suma en el local y resta en el visitante para
  mantener la simetría.

### 3.2 Matriz de marcadores

    P(x, y) = τ_ρ(x, y) · Pois(x; λ_L) · Pois(y; λ_V),   x, y = 0..10, renormalizada a 1
    τ(0,0) = 1 − λ_L·λ_V·ρ   τ(0,1) = 1 + λ_L·ρ   τ(1,0) = 1 + λ_V·ρ   τ(1,1) = 1 − ρ   resto = 1

ρ se estima. Opcional **[calibrar]**: ρ distinto para la fase de liga y para las eliminatorias.
Restricción: τ > 0 en las 4 celdas (cotas de ρ en el optimizador).

### 3.3 Función objetivo (máxima verosimilitud penalizada con pesos)

    ℓ(θ) = Σ_k φ_k [ log τ + x_k log λ_L,k − λ_L,k + y_k log λ_V,k − λ_V,k ]
           − κ_a Σ a_i² − κ_d Σ d_i² − κ_δ Σ δ_L²
    φ_k = exp(−ξ · t_k),   ξ = ln 2 / vida_media

- vida_media ∈ {90, 180, 270, 365, 540, 730} días **[calibrar]**. Referencia: el ξ original de
  Dixon-Coles (0.0065 por media semana) equivale a una vida media de ~1 año.
- κ_a, κ_d, κ_δ: rejilla log-espaciada **[calibrar]**. El ridge equivale a un prior Normal(0, σ²)
  con κ = 1/(2σ²).
- Datos: partidos de liga de las ligas de los participantes + UCL/UEL/UECL, con fecha < origen.
  Ventana de 5 temporadas (los pesos vuelven irrelevante lo más viejo).
- Optimizador: `scipy.optimize.minimize(method="L-BFGS-B")` con gradiente analítico. Valores
  iniciales en 0 y c = log(goles medios por equipo).
- Covarianza: Σ̂ = (−∇²ℓ(θ̂))⁻¹ (aproximación de Laplace). Se exporta el bloque de los
  equipos del torneo para la Etapa 3.
- Paridad: con γ = δ = 0 y sin ridge, debe coincidir con `penaltyblog` (DixonColesGoalModel)
  dentro de una tolerancia. Es un test obligatorio.

### 3.4 Orden de la ablación (un componente a la vez, medido con RPS)

1. Maher base → 2. + decaimiento ξ → 3. + ridge → 4. + τ/ρ → 5. + sede neutral →
6. + fuerza de liga δ → 7. + ΔElo → 8. + mercado (§4) → 9. (opcional) LightGBM (§5).
Covariables contextuales (descanso, viaje, clima): **no** se agregan. Se prueban solo dentro de
LightGBM y se quedan únicamente si bajan el RPS. Altitud: solo con |Δh| > 1500 m (Mundial),
prior ±0.12–0.15 en log λ por cada 1000 m.

---

## 4. Mercado (`modelos/mercado.py`)

### 4.1 Quitar el margen: método de potencia (Clarke et al. 2017)

    q_m = 1/o_m;   buscar c ≥ 1 tal que Σ_m q_m^c = 1 (bisección);   p_m = q_m^c

Shin (1993) como control de sensibilidad. No usar la normalización proporcional (sesgo
favorito-longshot).

### 4.2 λ implícitos de mercado

Con p_mkt(1X2) y P_mkt(over 2.5), resolver (λ_L^mkt, λ_V^mkt) tal que la matriz Dixon-Coles
(con el ρ̂ del modelo) reproduzca p_L^mkt y P(over 2.5)^mkt (mínimos cuadrados, scipy). Si
no hay O/U: fijar λ_L + λ_V = suma del modelo y resolver solo la diferencia con p_L − p_V.

### 4.3 Mezcla (decisión de diseño: en espacio log-λ, para conservar marcadores)

    log λ_mix = (1 − w) · log λ_DC + w · log λ_mkt,   w ∈ [0, 1] **[calibrar]** (rejilla 0.05)

Así el simulador sigue teniendo una matriz de marcadores. Como control, reportar también el
log-pool sobre 1X2: p ∝ p_DC^(1−w) · p_mkt^w.
Sin cuotas (cruces hipotéticos de eliminatoria dentro de la simulación) → λ_DC puro.

---

## 5. ML opcional — LightGBM con objetivo Poisson (`modelos/lgbm_poisson.py`)

- Fila = un equipo en un partido (2 filas por partido). Target = goles a 90'.
- Features: Elo propio, Elo rival, ΔE, local/neutral, pi-ratings de ataque/defensa
  (Constantinou y Fenton 2013; implementación de penaltyblog como referencia), forma EWMA de
  goles y tiros a puerta residualizada contra Elo, días de descanso, fase.
- `objective="poisson"` → predice log λ como suma de árboles. Early stopping con validación
  temporal. Los λ resultantes pasan por la matriz Dixon-Coles con ρ̂.
- **Condición para entrar**: mejora el RPS fuera de muestra en ≥ 500 partidos cronológicos y
  el IC bootstrap no se solapa con el de Dixon-Coles + Elo + mercado.

---

## 6. Etapa 2 — En vivo (`motor/enVivo.js`)

Estado: minuto t, marcador (g_L, g_V), rojas (r_L, r_V), xG acumulado (X_L, X_V).

1. **Prior**: λ_0 de la Etapa 1 (mezclado con mercado). Prior Gamma(α_0, β_0) con
   α_0 = β_0·λ_0 y β_0 ∈ [2.5, 4] "partidos equivalentes" **[calibrar]**.
2. **Perfil temporal**: fracción de la intensidad base acumulada hasta t:
   H(t) = (t / T_eff)^γ_w con γ_w = 1.13 (intensidad creciente; Clegg et al., JQAS 2026)
   **[calibrar]**. T_eff = 90 + â_1 + â_2. Descuento inicial: â_1 ≈ 2,
   â_2 ≈ 4.5 + 1.0·[|Δg| ≤ 1] + 0.5·(goles + rojas) **[calibrar]**; reemplazar por el
   oficial cuando la API lo publique.
3. **Actualización Gamma-Poisson** (xG como pseudo-goles):
   λ_post(t) = (β_0·λ_0 + X_t) / (β_0 + H(t))
4. **Multiplicadores** sobre la intensidad restante, según Δg = goles propios − rivales:

   | Δg | +1 | −1 | +2 | −2 | ≥ +3 | ≤ −3 |
   |---|---|---|---|---|---|---|
   | m | 0.80 | 1.20 | 0.96 | 1.10* | 1.00* | 1.00* |

   (*) La evidencia se contradice. Con Δg = −2, arXiv:2611.15378 da ×0.93 y Maia et al. ×1.20.
   Con |Δg| ≥ 3, arXiv:2611.15378 da 1.23 y 0.855. Se arranca en los valores de la tabla y se
   calibra con datos. Rojas: cada roja
   propia ×0.68; cada roja rival ×1.30 (rango 1.25–1.35) **[calibrar]**.
5. **Cálculo**: programación dinámica minuto a minuto sobre (g_L, g_V) hasta T_eff, con
   tasa por minuto λ_post·ΔH·m(Δg)·m(rojas). Así el multiplicador cambia si cambia el
   marcador. Salida: 1X2 final y distribución del marcador final.
6. **xG sintético** (no hay xG en vivo legal y gratis): GLM de Poisson de goles por equipo y
   tramo sobre conteos que da la API en vivo (tiros a puerta, tiros dentro del área,
   penales), ajustado con StatsBomb Open Data (Mundial 2018/2022, Euro 2020/2024). Los pesos
   se exportan a `public/data/xg_sintetico.json`.
7. **Validación**: repetición de partidos StatsBomb. El RPS por tramo (0, 15, …, 90) debe
   bajar en promedio, con calibración razonable en el minuto 60.

---

## 7. Etapa 3 — Torneo (`motor/torneoUCL.js`, `motor/torneoMundial.js`)

### 7.1 Champions 2026-27 (reglamento oficial 2026/27; verificar contra el PDF de UEFA)

- **Fase de liga**: calendario real (8 jornadas, 36 equipos). Los resultados jugados se fijan
  y solo se simulan los pendientes. Puntos 3/1/0.
- **Desempates (Art. 18.01)**, sin enfrentamiento directo: 1) diferencia de goles,
  2) goles a favor, 3) goles de visitante, 4) victorias, 5) victorias de visitante,
  6) puntos de los 8 rivales, 7) diferencia de goles de los rivales, 8) goles de los rivales,
  9) disciplinario (no se modela: se salta), 10) coeficiente UEFA (`data/ref/coef_uefa_2026.csv`),
  y después sorteo aleatorio. Durante las jornadas 1–7 solo aplican los criterios 1–5.
- **Clasificación**: 1–8 a octavos; 9–24 a playoff; 25–36 eliminados.
- **Playoff**: 9/10 vs 23/24, 11/12 vs 21/22, 13/14 vs 19/20, 15/16 vs 17/18 (sorteo 50/50
  dentro de cada par); el cabeza de serie juega la vuelta en casa.
- **Octavos en adelante**: cuadro fijo por posiciones (Art. 19) **TODO(verificar)**. Vuelta en
  casa del mejor clasificado; en cuartos la juegan los 1–4 y en semis los 1–2; herencia de
  posición si cae un cabeza de serie (Art. 19.04).
- **Ida y vuelta**: global a 90'; si empata tras la vuelta → prórroga → penales. Sin goles de
  visitante.
- **Final**: partido único en sede neutral (h = 0).

### 7.2 Mundial 48 (segunda prioridad)

12 grupos de 4 → los 2 primeros + 8 mejores terceros → dieciseisavos (cuadro FIFA
**TODO(verificar)**). Localía solo para MEX/USA/CAN en casa. Sirve para backtest y para
alimentar Mundial Fighter.

### 7.3 Partido simulado

Muestreo del marcador por búsqueda binaria sobre la CDF de la matriz (121 celdas,
`Float64Array`). Para animar (API compatible con v1) se generan `eventos` con minutos
muestreados del perfil H(t) del §6.

### 7.4 Prórroga y penales

- λ_ET = κ · (1/3) · λ_90 con κ = 0.90 **[calibrar]**. Se puede calibrar directo con
  openfootball: los partidos `a.e.t.` traen marcador a 90' y a 120'.
- Penales: 50/50. Opción para cruces muy desiguales: P = invlogit(0.0005·ΔElo)
  (+200 Elo ≈ 52.5%). Marcador de tanda: 5 tiros por lado con p_gol ≈ 0.75 más muerte súbita
  (solo es cosmético; el ganador ya quedó definido).

### 7.5 Incertidumbre (la "impredecibilidad buena")

- S = 200 sorteos de parámetros θ^(s) ~ N(θ̂, Σ̂) × M = 50 torneos por sorteo = 10,000.
- Por sorteo se precalculan las CDF de los partidos de liga pendientes. Los cruces de
  eliminatoria se calculan bajo demanda con caché (i, j, neutral).
- Fragilidad gamma opcional: ε ~ Gamma(k, k) por equipo y partido multiplicando λ. Activarla
  solo si la validación muestra subdispersión (varianza de puntos observada > simulada).
- Salidas por equipo: P(top 8), P(9–24), P(eliminado), P(octavos), P(cuartos), P(semis),
  P(final), P(campeón), puntos esperados y distribución de posición. Por partido: 1X2 y
  marcador más probable.
- Chequeos: Σ_equipos P(top 8) = 8; goles medios simulados dentro de ±5% de los observados en
  UCL 2024-25 y 2025-26.

### 7.6 Racha dentro del torneo ("hot" simulation; `docs/MUNDIAL_FIGHTER.md` §5)

Idea: si un equipo gana partidos en la simulación, es evidencia de que podría ser más fuerte de
lo que creíamos. Su Elo **dentro de esa simulación** sube y su λ en los partidos siguientes
también. No es momentum psicológico: es aprendizaje sobre la fuerza real.

    Tras cada partido simulado (resultado a 90'):
      Elo_i ← Elo_i + K_sim · G · (S_i − E_i)        (fórmulas de §2, con el resultado simulado)
      ΔE se recalcula con el Elo actualizado → entra en log λ con el mismo γ de §3.1
      Forma mostrada: EWMA de goles a favor y en contra (solo para mostrar, no entra en λ)

- K_sim ∈ {0, K/2, K} **[calibrar]** con TRPS (UCL 2024-25 y 2025-26; Mundiales 2018 y 2022).
  Si K_sim > 0 no mejora el TRPS, queda en 0 por defecto y se documenta.
- Solo tiene efecto si γ > 0 (si el modelo final no usa ΔElo, la racha no cambia λ).
- Reemplaza al `racha` manual del motor v1.
- Nota de implementación (auditoría 2026-12-17): el protocolo pre-registrado eligió K_sim solo con
  los Mundiales 2018 y 2022 (las temporadas UCL 2024-25 y 2025-26 son holdout y solo se reportan).
  Con γ = 0 el TRPS sale idéntico con 0, K/2 y K → K_sim = 0. En el Mundial el G de la racha es
  el de selecciones de §2. Ver `docs/decisiones.md`.

---

## 8. Evaluación (`evaluacion/`)

- **RPS** (r = 3, orden L/E/V): RPS = ½[(p_L − o_L)² + (p_L + p_E − o_L − o_E)²].
  Test unitario: (0.5, 0.3, 0.2) con victoria local → 0.145; con victoria visitante → 0.445.
- Log-loss, Brier (Σ(p − o)², rango 0–2), curva de calibración por deciles, IC bootstrap 95%
  (2000 remuestreos por partido). Diebold-Mariano opcional.
- **Walk-forward**: un origen por jornada (UCL) o por semana (ligas); se reajusta en cada
  origen con datos < origen.
- **Splits**: tuning UCL 2016-17 → 2020-21 (para elegir ξ, κ, w y K del Elo). Holdout UCL
  2021-22 → 2025-26 (unos 800 partidos), que se toca solo al cerrar cada fase.
- Métrica principal: RPS sobre el resultado a 90' en partidos UCL. Secundaria: ligas.
- Benchmark: mercado sin margen. Skill = 100·(1 − RPS_modelo / RPS_mercado). La meta realista
  es acercarse al mercado, no ganarle.
- Torneo: TRPS (Ekstrøm et al.) en 2024-25 y 2025-26 (las únicas temporadas con formato suizo).

---

## 9. Fuentes y licencias

| Fuente | Uso | Condición |
|---|---|---|
| openfootball/champions-league (GitHub) | UCL/UEL/UECL 2011-12 → 2025-26 con marcador a 90', a.e.t. y pen. | **CC0** (verificado). Formato: `3-2 a.e.t. (3-0, 1-0)` = 120' (90', descanso); `4-3 pen. 1-1 a.e.t. (1-1, 0-1)` |
| openfootball (ligas) | resultados domésticos | CC0, verificar por repo |
| Football-Data.co.uk | ligas: goles, tiros, tiros a puerta, cuotas de cierre (desde 2019/20) | gratis; revisar términos; no redistribuir CSV |
| football-data.org (gratis) | calendario y resultados de la CL 2026-27 y de 11 competiciones más; 10 req/min | key; no comercial en el plan gratis |
| OddsPapi (250 req/mes gratis) | cuotas de cierre históricas UCL/Mundial (Pinnacle) | key; revisar ToS |
| The Odds API (500 créditos/mes gratis) | cuotas actuales 1X2 + O/U | key |
| API-Football (100 req/día gratis; Pro 16–19 USD) | en vivo, eventos, estadísticas, alineaciones (**solo vía proxy**) | key; imágenes con derechos de terceros: no usarlas |
| eloratings.net | validar el Elo de selecciones | citar |
| StatsBomb Open Data | calibrar el xG sintético | User Agreement: atribución + logo; no redistribuir los JSON |

**Prohibidas**: SofaScore, FotMob, Transfermarkt, Understat (caído desde nov 2026), FBref (sin
stats avanzadas desde ene 2026), WhoScored, ClubElo API (502; se reemplaza con Elo propio).

## 10. Pendientes que se verifican durante la implementación

1. Cuadro de octavos (Art. 19) y desempates (Art. 18.01) contra el PDF oficial 2026/27.
2. Si `expected_goals` de API-Football se actualiza en vivo y qué cobertura tiene en la UCL
   (probar con la key gratis en las jornadas de enero de 2027).
3. κ de la prórroga en la UCL moderna (calibrar con los `a.e.t.` de openfootball).
4. Términos de uso de Football-Data.co.uk y de OddsPapi.
5. Tabla de coeficientes UEFA 2026 (criterio 10 y bombos): CSV manual.
