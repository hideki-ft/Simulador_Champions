# Dixon-Coles: de la fuerza de cada equipo a las probabilidades de un partido

Implementa MODELO §3 (`pipeline/simchamp/modelos/dixon_coles.py`). Números reales de
`public/data/params_ucl.json` (corte 2026-12-17) y `public/data/params_mundial.json` (corte
2026-06-11).

## 1. La idea simple

Los goles de un equipo en un partido se parecen mucho a un proceso de Poisson: son eventos raros
e independientes que ocurren a una tasa media λ (goles esperados en 90'). Si sabemos λ_L (goles
esperados del local) y λ_V (del visitante), sabemos la probabilidad de cada marcador y, sumando
marcadores, la de ganar, empatar o perder.

Toda la gracia está en cómo se arma λ: el local mete más goles si ataca bien, si el rival defiende
mal y si juega en su cancha. Eso es una suma de efectos en escala logarítmica (para que λ quede
siempre positiva y los efectos se multipliquen):

    λ_L = exp( c + h·(1 − n) + a_i + d_j )
    λ_V = exp( c + a_j + d_i )

Dixon y Coles (1997) agregaron dos cosas a este modelo de Maher (1982): una corrección para los
marcadores bajos (ρ) y un peso que da más importancia a los partidos recientes (ξ).

## 2. La fórmula paso a paso

### 2.1 Qué es cada símbolo

| símbolo | tipo | qué es | ¿se estima o se fija? | valor en el modelo final (clubes) |
|---|---|---|---|---|
| c | escalar | nivel de goles de un partido promedio en cancha neutral | se estima | 0.1528 (e^c = 1.17 goles) |
| h | escalar | ventaja de local | se estima | 0.2154 (×1.24 goles) |
| n | dato del partido | 1 si la sede es neutral (finales), 0 si no | dato | — |
| a | vector, un valor por equipo | ataque: cuánto más (o menos) mete el equipo que el promedio | se estima | 526 equipos (30 495 partidos) |
| d | vector, un valor por equipo | defensa: cuánto más deja meter (negativo = defiende bien) | se estima | ídem |
| ρ | escalar | corrección de marcadores bajos | se estimaría | **fuera** en clubes (0); −0.066 en selecciones |
| δ | vector, uno por liga | fuerza de la liga | se estimaría | **fuera** (0) |
| γ | escalar | peso de la diferencia de Elo | se estimaría | **fuera** (0) |
| ventana, mín. partidos | escalares | 5 años de partidos; equipos con ≥ 5 partidos | se fijan | 1825 días, 5 |
| ξ = ln 2 / vida media | escalar | decaimiento de los partidos viejos | se fija (se probó) | **fuera** (todos pesan 1) |
| κ_a, κ_d | escalares | ridge (ver §3.3) | se fijan (se probó) | **fuera** (0) |

"Estimar" = el valor sale de los datos (§3). "Fijar" = lo decidimos nosotros antes de ajustar; los
fijos de esta tabla se eligieron comparando versiones en el split de tuning (§4). "Fuera" = se
probó y no le ganó al modelo anterior con la regla de aceptación, así que vale 0.

### 2.2 De λ a la probabilidad de un marcador

La distribución de Poisson da la probabilidad de x goles cuando se esperan λ:

    P(X = x) = λ^x · e^(−λ) / x!

Si los goles de los dos equipos fueran independientes:

    P(x, y) = Pois(x; λ_L) · Pois(y; λ_V)

Dixon-Coles corrige solo las cuatro casillas 0-0, 1-0, 0-1 y 1-1 con un factor τ:

    τ(0,0) = 1 − λ_L·λ_V·ρ     τ(0,1) = 1 + λ_L·ρ
    τ(1,0) = 1 + λ_V·ρ          τ(1,1) = 1 − ρ          τ = 1 en el resto
    P(x, y) = τ(x, y) · Pois(x; λ_L) · Pois(y; λ_V)

Con ρ < 0 sube la probabilidad de 0-0 y 1-1 y baja la de 1-0 y 0-1 (en el fútbol real los
empates bajos son algo más frecuentes que lo que da la independencia). La suma total sigue
siendo 1: lo que se agrega en una casilla se quita en otra.

### 2.3 De los marcadores al 1X2

    P(gana local) = Σ_{x > y} P(x, y)    P(empate) = Σ_x P(x, x)    P(gana visita) = Σ_{x < y} P(x, y)

En la práctica se suma la matriz hasta 10 goles por lado (con λ ≤ 2.5 la masa que queda fuera es < 10⁻⁴).

## 3. Cómo se estiman a, d, c y h

### 3.1 Máxima verosimilitud (MLE), desde cero

Tenemos miles de partidos ya jugados, cada uno con su marcador. Para unos valores dados de
(c, h, a, d), el modelo le asigna a cada marcador observado una probabilidad P(x_k, y_k). La
**verosimilitud** es el producto de esas probabilidades: qué tan probable era, según el modelo,
ver exactamente lo que pasó. **Máxima verosimilitud** = elegir los parámetros que hacen máxima esa
probabilidad. Como un producto de miles de números chicos es incómodo, se maximiza su logaritmo
(misma solución, porque el log es creciente):

    ℓ(θ) = Σ_k φ_k · log P(x_k, y_k | θ)         θ = (c, h, a, d, ...)

φ_k es el peso del partido k (φ = 1 en el modelo final; con decaimiento sería e^(−ξ·antigüedad)).
No hay fórmula cerrada para el máximo, así que se busca numéricamente con L-BFGS-B: un método que,
parado en un θ, calcula hacia dónde sube ℓ (el gradiente, que programamos exacto) y da pasos en esa
dirección hasta que ya no sube. Es "subir la montaña" con un mapa local de la pendiente.

Un detalle: si se suma k a todos los a y se resta k a c, los λ no cambian. Para que la solución sea
única se impone Σ a = 0 y Σ d = 0 (el equipo promedio tiene a = d = 0 y c absorbe el nivel).

### 3.2 Incertidumbre de los parámetros (aproximación de Laplace)

La montaña ℓ(θ) tiene una cima en θ̂. Si la cima es puntiaguda, los datos determinan bien θ; si es
chata, muchos θ explican casi igual de bien los datos. La curvatura en la cima es la matriz de
segundas derivadas H (hessiano), y la covarianza aproximada de θ̂ es Σ̂ = (−H)⁻¹. En
`params_ucl.json` va el factor de Cholesky L (Σ̂ = L·Lᵀ) del bloque de los 36 equipos de la
Champions: el simulador JS puede sortear parámetros plausibles como θ = θ̂ + L·z con z normal
estándar, y así la incertidumbre de las fuerzas entra en las probabilidades del torneo.

### 3.3 Ridge (se probó y no entró)

Ridge agrega a ℓ una penalización −κ·Σ a_i² − κ·Σ d_i²: tira los a y d hacia 0 (hacia el equipo
promedio), más fuerte cuanto menos datos tiene un equipo. Equivale a suponer de antemano que cada
a_i viene de una normal N(0, 1/(2κ)). Sirve cuando hay muchos parámetros y pocos partidos; aquí,
con 5 años de partidos por equipo, encoger empeoró el RPS de la Champions (κ ≥ 1 claramente peor).

## 4. Cómo decidimos qué entra

**Validación walk-forward.** Para juzgar un modelo hay que medirlo en partidos que no vio. Cada
lunes de las temporadas de Champions 2016-17 → 2020-21 (el split de tuning) se ajusta el modelo
solo con partidos anteriores a ese lunes y se pronostican los partidos de esa semana; nunca se mira
el futuro. Las temporadas 2021-22 → 2025-26 (holdout) se guardaron sin tocar y se corrieron una
sola vez al final.

**RPS.** El puntaje de cada pronóstico es el Ranked Probability Score: compara las probabilidades
acumuladas (local, local+empate) con el resultado; 0 es perfecto y castiga más equivocarse "por
dos" (dar ganador al local cuando gana la visita) que "por uno".

    RPS = ½ · [ (P_L − O_L)² + (P_L + P_E − O_L − O_E)² ]      O = 1 en el resultado ocurrido

**IC bootstrap, desde cero.** Con 619 partidos, el RPS medio tiene ruido. Para saber cuánto, se
remuestrea: se sortean 619 partidos con reposición de la lista (algunos salen dos veces, otros
ninguna), se calcula el RPS medio, y se repite 2000 veces (semilla fija). El 95 % central de esos promedios es
el intervalo de confianza. Para comparar dos modelos se remuestrea la **diferencia** partido a
partido (IC pareado): el ruido común (partidos difíciles para todos) se cancela.

**Regla.** Un componente entra solo si el IC95 pareado de ΔRPS contra el modelo anterior queda
entero bajo 0 en la Champions (tuning). Resultado (docs/experimentos.md): solo entró la sede
neutral (−0.0009 [−0.0018, −0.0001]); decaimiento, ridge, ρ, δ de liga y ΔElo no. En el holdout el
modelo final empata con Maher (0.1931 los dos) y le gana por lejos al motor v1 (0.2393).

## 5. Ejemplo: Inter – Liverpool, Champions 2026-27, jornada 7 (19-01-2027)

Partido todavía no jugado; parámetros de `public/data/params_ucl.json` (todo lo jugado hasta el
16-12-2026):

    c = 0.1528    h = 0.2154    n = 0 (San Siro, no es sede neutral)
    Inter:     a = 0.8660    d = −0.7755
    Liverpool: a = 0.9927    d = −0.8003

    log λ_L = c + h + a_Inter + d_Liverpool = 0.1528 + 0.2154 + 0.8660 − 0.8003 = 0.4339 → λ_L = 1.543
    log λ_V = c + a_Liverpool + d_Inter      = 0.1528 + 0.9927 − 0.7755          = 0.3700 → λ_V = 1.448

Marcadores (ρ = 0 en el modelo final de clubes, así que τ = 1):

    P(0-0) = e^(−1.543) · e^(−1.448) = 0.0502
    P(1-0) = 1.543 · e^(−1.543) · e^(−1.448) = 0.0775      P(0-1) = 0.0727
    P(1-1) = 0.1122 (el marcador más probable)   P(2-1) = 0.0866   P(1-2) = 0.0812

Sumando la matriz: **Inter 39.9 % · empate 24.3 % · Liverpool 35.7 %**.

Incertidumbre: del bloque cov.L, la desviación estándar de log λ_L es 0.083 (a de Inter ±0.058,
d de Liverpool ±0.069, correlación −0.15), así que un intervalo de 95 % para λ_L va de
1.543·e^(−0.163) = 1.31 a 1.543·e^(0.163) = 1.82 goles.

## 6. Ejemplo de selecciones (con ρ): la final del Mundial 2026

España – Argentina, 19-07-2026, MetLife Stadium (sede neutral: h no se suma). Parámetros de
`public/data/params_mundial.json`, congelados al kickoff del Mundial (11-06-2026), modelo
`dc_int__neutral=True__rho=True`:

    c = 0.0233    ρ = −0.0659
    España:    a = 1.4687   d = −1.2690
    Argentina: a = 1.3093   d = −1.6578

    λ_España    = exp(0.0233 + 1.4687 − 1.6578) = exp(−0.1658) = 0.847
    λ_Argentina = exp(0.0233 + 1.3093 − 1.2690) = exp( 0.0636) = 1.066

Correcciones τ: τ(0,0) = 1 − 0.847·1.066·(−0.0659) = 1.0595; τ(0,1) = 1 + 0.847·(−0.0659) = 0.944;
τ(1,0) = 1 + 1.066·(−0.0659) = 0.930; τ(1,1) = 1.0659. P(0-0) pasa de 0.1477 a 0.1565.

| | España | empate | Argentina |
|---|---|---|---|
| sin ρ (Poisson independiente) | 28.5 % | 31.4 % | 40.1 % |
| con ρ (modelo final) | 27.6 % | 33.2 % | 39.2 % |

Resultado real: 0-0 a los 90' (España ganó 1-0 en la prórroga); para el modelo de goles cuenta el
0-0 (regla 9 de CLAUDE.md). Nota: este pronóstico es con lo que se sabía antes del Mundial; con un
ajuste del día de la final (walk-forward diario) el modelo ya habría visto el torneo de los dos.
