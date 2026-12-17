# Racha dentro del torneo (K_sim) — MODELO §7.6

## 1. La idea simple

Antes del torneo estimamos la fuerza de cada equipo con datos. Esa estimación tiene error:
un equipo puede ser algo mejor o algo peor de lo que creemos. Cuando simulamos un torneo,
si en **esa** simulación un equipo gana varios partidos, es una pista de que, en ese "mundo
posible", el equipo era más fuerte de lo estimado. La racha lleva esa pista a los partidos
siguientes de la misma simulación: su Elo sube un poco y, con él, sus goles esperados.

No es "momentum psicológico". Es aprender sobre la fuerza real a medida que el torneo
simulado avanza, igual que haríamos con el torneo real. Cada simulación arranca de los
mismos Elo congelados; la racha solo vive dentro de esa simulación.

Si el modelo final no usa la diferencia de Elo (γ = 0), la racha no cambia nada: el Elo
se movería, pero ningún λ depende de él.

## 2. La fórmula paso a paso

### 2.1 Qué entra y qué se fija

| Símbolo | Tipo | De dónde sale |
|---|---|---|
| R_i | escalar por equipo (en conjunto, un **vector** con un Elo por equipo) | Elo propio congelado en la fecha de corte (`public/data/elo.json`) |
| s = 400 | escalar fijo | escala del Elo (MODELO §2) |
| HFA = 70 | escalar fijo | ventaja de local en puntos Elo; 0 en sede neutral |
| G | escalar por partido | clubes (UCL): G = sqrt(max(1, N)); selecciones (Mundial, réplica de eloratings): G = 1 si N ≤ 1, 1.5 si N = 2, (11 + N)/8 si N ≥ 3; N = \|goles_i − goles_j\| con el marcador **simulado** a 90' |
| K_sim | escalar, **se calibra** | uno de {0, K/2, K} con K = 25 (K de partidos UEFA del Elo de clubes) |
| γ | escalar, **estimado** por el modelo Dixon-Coles | peso de ΔE en log λ (MODELO §3.1) |

Nada de esto se estima dentro de la simulación: γ, s, HFA y K vienen del ajuste; K_sim se
elige una sola vez con el protocolo de la sección 4.

### 2.2 Después de cada partido simulado

1. Probabilidad esperada de ganar para el local i (la misma fórmula del Elo, MODELO §2):

       E_i = 1 / (1 + 10^(−(R_i − R_j + HFA·(1 − n)) / s))        E_j = 1 − E_i

   n = 1 si la sede es neutral.
2. Resultado simulado a 90': S_i = 1 (gana), 0.5 (empata) o 0 (pierde); S_j = 1 − S_i.
   Una llave que se define en penales cuenta como empate.
3. Actualización (suma cero: lo que gana uno lo pierde el otro):

       R_i ← R_i + K_sim · G · (S_i − E_i)
       R_j ← R_j − K_sim · G · (S_i − E_i)

4. En el partido siguiente de cada equipo se recalcula

       ΔE = (R_i − R_j) / 100

   y entra en las intensidades con el mismo γ del ajuste:

       log λ_L = c + h·(1 − n) + a_i + d_j + … + γ·ΔE
       log λ_V = c             + a_j + d_i + … − γ·ΔE

   Es decir, si ΔE cambia en una cantidad u, el λ del local se multiplica por exp(γ·u) y
   el del visitante por exp(−γ·u). Los ataques **a** y defensas **d** (vectores) no cambian.

La "forma" que se muestra en la web y en Mundial Fighter (goles a favor y en contra
recientes) es solo informativa: no entra en λ.

## 3. Ejemplo numérico con un partido real del calendario 2026-27

Jornada 7 de la fase de liga: **Sporting CP – Barcelona** (20 de enero de 2027, en Lisboa).
Elo congelados al 16 de diciembre de 2026: Sporting 1674.4, Barcelona 1854.8.

1. Probabilidad esperada de Sporting:

       E_S = 1 / (1 + 10^(−(1674.4 − 1854.8 + 70) / 400)) = 1 / (1 + 10^0.276) = 0.346

2. Supongamos que en una simulación Sporting gana 2–0: S_S = 1, G = sqrt(2) = 1.414.
3. Cambio de Elo:

   | K_sim | Cambio = K_sim · 1.414 · (1 − 0.346) | Sporting | Barcelona |
   |---|---|---|---|
   | 0 | 0 | 1674.4 | 1854.8 |
   | K/2 = 12.5 | 11.6 | 1686.0 | 1843.2 |
   | K = 25 | 23.1 | 1697.5 | 1831.7 |

4. Efecto en la jornada 8 de esa misma simulación, **Barcelona – Como** (Como: 1684.1):
   antes ΔE = (1854.8 − 1684.1)/100 = 1.707. Con K_sim = K, ΔE = 1.476 (u = −0.231). El λ de
   Barcelona se multiplica por exp(−0.231·γ) y el de Como por exp(+0.231·γ).
   Con el modelo final, γ = 0 (la diferencia de Elo no pasó la ablación), así que
   exp(−0.231·0) = 1: los λ de Barcelona y Como no cambian. Si γ fuera, por ejemplo, 0.10, el λ de
   Barcelona bajaría un 2.3% (exp(−0.0231) = 0.977) y el de Como subiría un 2.3%.

En las otras simulaciones, donde Barcelona gana en Lisboa, pasa lo contrario. En promedio,
la racha casi no mueve las probabilidades de cada partido; lo que cambia es la **dispersión**:
los equipos que arrancan bien en una simulación tienden a seguir bien en esa misma
simulación, y la distribución de posiciones finales se ensancha un poco.

## 4. Cómo se decide si queda activada (protocolo pre-registrado)

El protocolo se fijó antes de mirar resultados (`docs/decisiones.md`, 2026-12-17):

1. Medida: TRPS (RPS de torneo, Ekstrøm et al.). Para cada equipo se ordenan las etapas
   (eliminado en la fase de liga/grupos, …, campeón). F_ik es la probabilidad pronosticada
   acumulada de terminar como mucho en la etapa k y O_ik la observada (0 o 1). Entonces

       TRPS_i = Σ_k (F_ik − O_ik)² / (C − 1)      y      TRPS = promedio sobre equipos.

   Igual que el RPS de un partido, más bajo es mejor y castiga más los errores "lejanos".
2. Se elige K_sim ∈ {0, K/2, K} **solo** con los Mundiales 2018 y 2022 (10,000 torneos,
   semilla 2026, parámetros congelados al inicio de cada Mundial).
3. Se activa solo si el IC bootstrap pareado 95% de ΔTRPS(K_sim elegido − 0) queda entero
   por debajo de 0. Si no, K_sim = 0 por defecto.
4. UCL 2024-25 y 2025-26 (temporadas de holdout) y el Mundial 2026 se reportan después de
   fijar K_sim, sin cambiar nada.

## 5. Resultado

Corrida del 17 de diciembre de 2026 (`docs/experimentos.md`, sección "Mundiales y protocolo de
K_sim"):

| Torneo | K_sim = 0 | K_sim = K/2 = 30 | K_sim = K = 60 |
|---|---|---|---|
| Mundial 2018 | 0.0974 | 0.0974 | 0.0974 |
| Mundial 2022 | 0.1073 | 0.1073 | 0.1073 |

Los tres valores son idénticos, número por número, y no por casualidad: el modelo final de
selecciones (y también el de clubes) tiene γ = 0, porque la diferencia de Elo no mejoró el RPS con
un IC entero por debajo de cero en la ablación. Con γ = 0 el Elo se mueve dentro de la simulación,
pero ningún λ depende de él, así que los partidos se juegan igual. El Δ pareado es exactamente 0,
su IC no queda por debajo de 0 y la regla dice que **K_sim queda en 0**.

La racha queda implementada en Motor2 (`kSim` en `torneoUCL` y `torneoMundial`) y apagada. Si en
el futuro un modelo con γ > 0 pasa la ablación, el mismo protocolo decide si se enciende.
