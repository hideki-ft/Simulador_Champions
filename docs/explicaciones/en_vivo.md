# Modo en vivo (MODELO §6, `motor/enVivo.js`)

## 1. La idea simple

Antes del partido el modelo pre-partido (Dixon-Coles) da a cada equipo una tasa de goles para los
90 minutos, λ_0. Durante el partido ya sabemos el marcador y cuánto tiempo queda. La pregunta es:
**¿cuántos goles más va a hacer cada equipo en lo que falta?** Si en un partido completo se esperan
1.3 goles de un equipo y ya pasó el 60 % del "partido efectivo", en lo que falta se esperan
1.3 × 0.40 ≈ 0.52. Con eso, la distribución del marcador final es el marcador actual más los goles
que faltan, y de ahí salen P(local), P(empate) y P(visita) a 90'.

MODELO §6 agrega tres correcciones posibles: (1) el xG acumulado, para corregir λ si un equipo
está generando más o menos de lo esperado; (2) el marcador, porque el que gana suele bajar el ritmo
y el que pierde lo sube; (3) las rojas. Las tres están programadas, pero **ninguna pasó la regla
de activación** (sección 4), así que la versión publicada es la más simple: "Poisson puro".

## 2. La fórmula paso a paso

**Datos del momento (el "estado")**: minuto t, goles (g_L, g_V), rojas (r_L, r_V) y xG acumulado
(X_L, X_V). Son números que se leen; no se estiman.

**Paso 1 — duración efectiva.** Un partido dura más de 90 minutos por el descuento:

    T_eff = 90 + a_1 + a_2,   a_1 = 2 (1T),   a_2 = 4.5 + 1.0·[|g_L − g_V| ≤ 1] + 0.5·(goles + rojas)

a_1 y a_2 son escalares **fijados** (fórmula de MODELO §6.2; si la API publica el descuento real,
se usa ese). El tiempo jugado τ cuenta el descuento del 1T: en el minuto 60, τ = 60 + 2 = 62.

**Paso 2 — perfil temporal.** Los goles no caen parejos: hay más al final. La fracción de la
intensidad del partido ya consumida hasta τ es

    H(τ) = (τ / T_eff)^γ_w,   γ_w = 1.13

H es un escalar entre 0 y 1; γ_w es **fijo** (de la literatura, Clegg et al.). Con γ_w = 1 los
goles serían uniformes en el tiempo; con 1.13, la segunda mitad tiene un poco más.

**Paso 3 — tasa que falta.** λ_0 = (λ_L, λ_V) es un **vector de 2** que viene **estimado** por el
Dixon-Coles antes del partido (congelado: no se reajusta durante el partido). Los goles que faltan
de cada equipo son Poisson con media

    λ_resto = λ · (1 − H(τ))

**Paso 4 (apagado) — corrección con xG (Gamma-Poisson).** Se trata λ como desconocido, con una
creencia previa Gamma centrada en λ_0 que "vale" β_0 partidos; el xG acumulado X cuenta como goles
observados en una exposición H(τ). La media a posteriori es

    λ_post = (β_0·λ_0 + X) / (β_0 + H(τ))

Es un promedio ponderado: con β_0 grande manda λ_0; con mucho partido jugado y mucho xG, manda X.
β_0 = 4 es un escalar **elegido en entrenamiento** (sección 4).

**Paso 5 (apagado) — marcador y rojas.** La tasa de cada minuto se multiplicaría por m(Δg) (tabla de
MODELO §6.4: ganando por 1, ×0.80; perdiendo por 1, ×1.20; …) y por 0.68 por cada roja propia y
1.30 por cada roja rival. En lo publicado, todos estos multiplicadores valen 1.

**Paso 6 — cálculo exacto (programación dinámica).** Se avanza minuto a minuto desde τ hasta
T_eff. En cada minuto, cada equipo hace k goles con probabilidad Poisson de media
λ·(H(t+1) − H(t))·(multiplicadores). Se va llevando la tabla P(goles extra del local = a, goles
extra de la visita = b). Se hace por minutos (y no de una sola vez) para que, si se activa el
efecto del marcador, el multiplicador cambie en cuanto cambia el marcador. Con todos los
multiplicadores en 1, el resultado es exactamente Poisson(λ_L·(1 − H)) × Poisson(λ_V·(1 − H)).

## 3. Resumen: qué es qué

| símbolo | tipo | de dónde sale |
|---|---|---|
| t, g_L, g_V, r_L, r_V, X_L, X_V | escalares (datos) | estado del partido (API o carga a mano) |
| λ_0 = (λ_L, λ_V) | vector de 2 (estimado) | Dixon-Coles pre-partido, congelado al kickoff |
| γ_w = 1.13, a_1 = 2, fórmula de a_2 | escalares fijos | MODELO §6.2 |
| β_0 = 4, escala s = 1 de la tabla de marcador | escalares elegidos en entrenamiento | rejilla (sección 4) |
| m(Δg), 0.68, 1.30 | escalares fijos | MODELO §6.4; apagados por la regla de activación |
| P(g_L, g_V) final | matriz (resultado) | programación dinámica |

## 4. Cómo se calibró, explicado desde cero (la parte de "aprendizaje")

- **Entrenamiento y prueba.** Con datos de StatsBomb Open Data se "repiten" partidos reales: en
  los minutos 0, 15, …, 90 se le da al modelo el estado de ese momento y se compara su pronóstico
  con el resultado final. Los partidos se dividen en dos grupos: **entrenamiento** (Mundial 2018 y
  Euro 2020, 115 partidos), donde se permite elegir cosas, y **prueba** (Mundial 2022 y Euro 2024,
  115 partidos), que se mira una sola vez al final, para medir sin trampa.
- **Rejilla.** "Elegir" quiere decir probar una lista de valores (β_0 de 1.5 a 4, escala de la
  tabla de marcador s de 0 a 1.5, dos fórmulas de a_2) y quedarse con la de menor RPS promedio en
  entrenamiento. Salió β_0 = 4, s = 1, a_2 de MODELO.
- **Regla de activación** (regla 1 de CLAUDE.md). Cada corrección (xG, marcador, rojas) se agrega
  sola a Poisson puro y se mide, partido por partido, cuánto cambia el RPS. Con un bootstrap (volver
  a sortear los 115 partidos con reposición 2,000 veces) se obtiene un intervalo de confianza del
  95 % para esa diferencia. Entra solo si el intervalo queda entero bajo 0 (mejora segura):

  | componente | Δ RPS en entrenamiento [IC 95 %] | ¿entra? |
  |---|---|---|
  | xG (Gamma-Poisson) | +0.00023 [−0.00129, +0.00172] | no |
  | marcador | −0.00013 [−0.00208, +0.00174] | no |
  | rojas | −0.00092 [−0.00276, +0.00004] | no |

  Ninguno entra. En prueba, "todo activado" quedó −0.0016 [−0.0037, +0.0003] frente a lo publicado:
  quizá ayude un poco, pero con 115 partidos no se puede distinguir de cero.

## 5. Ejemplo con un partido real: final del Mundial 2022, Argentina–Francia

Prior congelado antes del partido (Dixon-Coles de selecciones con datos anteriores al 18 de
diciembre de 2022): λ_ARG = 1.295, λ_FRA = 0.844 (sede neutral).

**Minuto 0, 0-0.** H = 0: los goles que faltan son todos. Con Poisson independiente: Argentina
47.1 %, empate 28.6 %, Francia 24.3 %.

**Minuto 60, Argentina 2-0** (goles al 23' y al 36'; sin rojas).
1. a_2 = 4.5 + 0 (la diferencia es 2) + 0.5·2 goles = 5.5 → T_eff = 90 + 2 + 5.5 = 97.5; τ = 62.
2. H = (62 / 97.5)^1.13 = 0.6359^1.13 = 0.5996 → falta 1 − H = 0.4004 del partido.
3. Goles que faltan: Argentina Poisson(1.295 × 0.4004 = 0.519); Francia Poisson(0.844 × 0.4004 = 0.338).
4. Para que termine empatado, Francia tiene que hacer exactamente 2 goles más que Argentina:

       P(empate) = Σ_k P(ARG = k)·P(FRA = k + 2)
                 = e^−(0.519+0.338) · [0.338²/2 + 0.519·0.338³/6 + …]
                 = 0.425 · [0.0571 + 0.0033 + 0.0001] ≈ 0.026

   La programación dinámica da lo mismo: **Argentina 97.1 %, empate 2.6 %, Francia 0.3 %**; goles
   finales esperados 2.52 a 0.34.

**Lo que pasó:** Francia marcó al 80' y al 81' y el partido terminó 2-2 a los 90 (después, 3-3 y
penales; el modelo de goles mira solo los 90', regla 9). En el **minuto 82 con 2-2**: a_2 = 4.5 + 1
+ 0.5·4 = 7.5, T_eff = 99.5, τ = 84, H = 0.826, y queda: Argentina 17.7 %, **empate 71.2 %**,
Francia 11.1 %.

¿Estuvo mal el 2.6 %? Un pronóstico así se juzga en muchos partidos, no en uno: algo de 2.6 % pasa
más o menos 1 vez cada 38 partidos. Eso es lo que mide la calibración en el minuto 60
(`docs/figuras/envivo_calibracion_60.png`). Con la tabla de marcador de MODELO activada (Francia
perdiendo por 2 ataca ×1.10, Argentina ganando por 2 ×0.96), el empate habría subido a 3.4 %:
va en la dirección de lo que pasó, pero en los 115 partidos de entrenamiento esa corrección no
mejoró el RPS con un intervalo entero bajo 0, así que no se activó.

## 6. Resultados y límites

- RPS en prueba (lo publicado): 0.2099 en t = 0 → 0.1196 en t = 60 → 0.0516 en t = 90. Baja en
  cada tramo, que es el criterio de aceptación de la Fase 6.
- El prior hereda el sesgo de goles del modelo de selecciones en los Mundiales (−10 % de λ medio;
  `docs/PENDIENTES.md`).
- Falta probarlo en una jornada real con el proxy (latencia, xG en vivo): necesita la cuenta de
  Cloudflare y la key de API-Football (`docs/PENDIENTES.md`).
- Para reproducir: `python -m simchamp.evaluacion.repeticion_envivo --prior tabla:data/interim/prior_envivo.parquet --exportar`
  (detalle en `docs/experimentos.md`, sección "Fase 6 — En vivo con prior de Dixon-Coles internacional").
