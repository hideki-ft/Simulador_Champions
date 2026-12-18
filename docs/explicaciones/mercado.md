# El mercado: qué dicen las cuotas y cómo se mezclan con el modelo

Implementa MODELO §4 (`pipeline/simchamp/modelos/mercado.py`). Ejemplo real: Liverpool – Chelsea,
Premier League, 09-05-2026 (cuotas de cierre de football-data.co.uk, promedio de casas).

## 1. La idea simple

Una cuota decimal o paga o·apuesta si acierta. Si el mercado fuera "justo", 1/o sería la
probabilidad del resultado. Las casas cobran un margen, así que las tres 1/o suman más que 1; quitado
ese margen, las cuotas de cierre son uno de los mejores pronósticos que existen (concentran la
información de mucha gente que arriesga plata). Lo razonable es medir cuánto vale nuestro modelo
frente a ellas y, donde haya cuotas, mezclar los dos.

## 2. De cuotas a probabilidades (sacar el margen)

    q_i = 1 / o_i            i ∈ {local, empate, visita}       Σ q_i = 1 + margen

Método de la potencia (el que usamos; Shin se probó como alternativa en la Fase 2):

    p_i = q_i^k     con el escalar k elegido para que Σ p_i = 1     (k > 1 si hay margen)

k se calcula para cada partido resolviendo esa ecuación (una raíz en una variable). Comparado con
dividir por la suma, la potencia le quita proporcionalmente más a los resultados improbables, que es
donde las casas cargan más margen (el sesgo del favorito-perdedor). Lo mismo con el mercado de
más/menos de 2.5 goles, con dos resultados.

## 3. De probabilidades a goles esperados (λ implícitos, §4.2)

Para mezclar en la escala del modelo hace falta pasar del 1X2 a (λ_L, λ_V): se buscan los dos goles
esperados con los que el mismo modelo de marcadores (Poisson con la corrección ρ del modelo; ρ = 0
en clubes) reproduce el mercado:

    encontrar (λ_L, λ_V) tal que  P_L(λ) ≈ p_L,  P_V(λ) ≈ p_V,  P(más de 2.5 | λ) ≈ p_over

Son tres ecuaciones y dos incógnitas: se resuelven por mínimos cuadrados con Gauss-Newton (linealizar
y corregir, repetir). Si no hay cuota de más/menos, con el 1X2 solo no alcanza para fijar el total de
goles: se fija λ_L + λ_V en el total del modelo y se busca el reparto que da el 1X2 del mercado.

## 4. La mezcla (§4.3) y cómo se eligió w

    log λ_mezcla = (1 − w) · log λ_modelo + w · log λ_mercado          (un escalar w ∈ [0, 1])

y control alternativo ("log-pool"): p ∝ p_modelo^(1−w) · p_mercado^w.

**Cómo se elige w (búsqueda en rejilla, desde cero).** w es un hiperparámetro: no sale de una
fórmula, se elige mirando qué funciona mejor fuera de muestra. Se prueban w = 0, 0.05, 0.10, …, 1
sobre los partidos de liga con cuota de cierre del split de tuning (10 295 partidos, pronósticos
walk-forward del modelo) y se queda el w con menor RPS. Después se aplica ese w, sin tocarlo, una
sola vez en el holdout para ver si la elección se sostiene.

**Resultado.** El RPS baja de forma monótona hasta w = 1: 0.2058 (modelo solo) → 0.1972 (mercado
solo, vía λ implícitos); el log-pool da lo mismo (0.1971). Es decir: en ligas, el modelo no agrega
nada que el mercado no sepa; su "skill" frente al mercado es negativo (+0.0088 de RPS, IC
[+0.0074, +0.0102]). En el holdout se confirma: mezcla con w = 1 → 0.1970, mercado → 0.1968, modelo
→ 0.2063. Por eso `params_ucl.json` lleva w_mercado = 1.0.

**Dónde actúa.** Solo en partidos con cuotas. No tenemos cuotas históricas de la Champions ni de los
Mundiales en fuentes con licencia, así que el modelo de la Champions se evaluó sin mercado; las
cuotas actuales (The Odds API) llegarían a `lambdas_mercado` de `params_ucl.json` cuando esté la key
(TODO(pendiente-hideki) en PENDIENTES). Hoy `lambdas_mercado` está vacío y la simulación usa el modelo.

## 5. Ejemplo: Liverpool – Chelsea (Premier League, 09-05-2026, terminó 1-1)

Cuotas de cierre: local 1.99, empate 3.69, visita 3.48; más de 2.5: 1.58, menos de 2.5: 2.33.

    q = 1/1.99, 1/3.69, 1/3.48 = 0.5025, 0.2710, 0.2874       Σ = 1.0609 (margen 6.1 %)
    potencia: k = 1.0594 → p = 0.4824, 0.2508, 0.2668          (suman 1)
    más/menos: q = 0.6329, 0.4292 → k = 1.0983 → p_over = 0.6051

λ implícitos (Gauss-Newton, ρ = 0):

    λ_L^mercado = 1.810     λ_V^mercado = 1.310

El modelo final (Dixon-Coles con sede neutral, ajustado el lunes anterior al partido) daba:

    λ_L^modelo = 1.983      λ_V^modelo = 1.124      1X2 del modelo: 57.3 % · 21.6 % · 21.1 %

Mezcla en escala log:

    w = 0.5: λ_L = exp(0.5·ln 1.983 + 0.5·ln 1.810) = 1.894     λ_V = 1.213
    w = 1 (el elegido): λ_L = 1.810, λ_V = 1.310 → 1X2 49.2 % · 23.0 % · 27.8 %, P(más de 2.5) = 60.3 %

Con w = 1 el 1X2 no es exactamente el del mercado (48.2 % · 25.1 % · 26.7 %): dos goles esperados
no alcanzan para reproducir a la vez el 1X2 y el más/menos, y Gauss-Newton reparte el error entre las
tres ecuaciones (el Poisson independiente da algo menos de empates que el mercado). Por eso el
log-pool, que mezcla probabilidades directamente, sale apenas mejor en RPS.

El modelo veía al Liverpool bastante más favorito que el mercado (57 % contra 48 %); con el 1-1 final
el RPS del partido es 0.1864 para el modelo, 0.1597 para la mezcla con w = 1 y 0.1519 para el 1X2
del mercado (RPS = ½·[(P_L − 0)² + (P_L + P_E − 1)²], porque ocurrió el empate).
