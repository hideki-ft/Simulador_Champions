# xG sintético: qué es, cómo se estima y cómo se valida (MODELO §6.6)

Código: `pipeline/simchamp/modelos/xg_sintetico.py`. Datos: StatsBomb Open Data (Mundial 2018 y
2022, Euro 2020 y 2024), ingeridos por `pipeline/simchamp/ingesta/statsbomb.py`. Salida pública:
`public/data/xg_sintetico.json` (solo 4 coeficientes propios + atribución).

## 1. Para qué sirve

El modelo en vivo (`motor/enVivo.js`, MODELO §6.3) corrige durante el partido la fuerza de cada
equipo: si un equipo genera mucho peligro, su tasa de gol para lo que queda debe subir aunque
todavía no haya marcado. La medida de "peligro" estándar es el **xG** (goles esperados: la suma,
tiro por tiro, de la probabilidad de que cada tiro sea gol). El problema es que no hay xG en vivo
legal y gratis. Lo que sí entrega una API en vivo (API-Football) son **conteos**: tiros a puerta,
tiros dentro del área y penales. El xG sintético es una fórmula que convierte esos conteos en
goles esperados, aprendida con datos donde sí sabemos cuántos goles salieron.

## 2. La idea simple

Si un tiro a puerta termina en gol, en promedio, 3 de cada 10 veces, entonces 5 tiros a puerta
"valen" unos 1.5 goles. La fórmula es

    xG = b_minutos·minutos + b_puerta·tiros_puerta + b_area·tiros_area + b_penal·penales

y lo único que hay que averiguar son los cuatro números b (cuánto vale cada cosa).

## 3. De dónde sale la fórmula: regresión de Poisson (un GLM)

**Los datos.** Cada partido se corta en 6 tramos de 15' (el descuento cae en el último tramo de
cada tiempo). Para cada equipo y tramo k tenemos:

- y_k = goles que marcó (un conteo: 0, 1, 2, …);
- x_k = (minutos del tramo, tiros a puerta, tiros dentro del área, penales) — las *covariables*.

Con 4 torneos son 230 partidos × 2 equipos × 6 tramos = 2 760 observaciones.

**El supuesto.** Los goles de un tramo son una variable de Poisson (la misma distribución que usa
todo el motor para los goles):

    y_k ~ Poisson(μ_k),    P(y_k = n) = μ_k^n · e^(−μ_k) / n!

donde la media μ_k depende de los conteos. Un **GLM** (modelo lineal generalizado) dice que una
función de μ, llamada *enlace*, es lineal en los coeficientes:

- enlace identidad (el elegido): μ_k = b · x_k = b_minutos·minutos_k + b_puerta·tiros_puerta_k + …
- enlace log (comparación): log μ_k = log(minutos_k) + c_0 + c_1·tiros_puerta_k + …

Qué es escalar y qué es vector: **b** es un vector de 4 números (lo que se **estima**); x_k es el
vector de conteos del tramo k (**datos**, fijos); μ_k es un escalar por tramo.

**Cómo se estima: máxima verosimilitud.** Para unos b dados, la probabilidad de haber visto
exactamente los goles observados es el producto de las P(y_k) de cada tramo. Se buscan los b que
hacen máxima esa probabilidad (en la práctica, su logaritmo):

    ℓ(b) = Σ_k [ y_k·log μ_k − μ_k − log(y_k!) ],      b̂ = argmax ℓ(b)

Es la misma idea con la que se ajusta Dixon-Coles (MODELO §3.3); cambia qué explica a μ. El
cálculo lo hace `statsmodels` (algoritmo IRLS: una secuencia de mínimos cuadrados ponderados que
converge al máximo). Con el enlace identidad se exige b ≥ 0 para que μ nunca sea negativa; el
punto de partida sale de mínimos cuadrados no negativos.

**Por qué el enlace identidad.** Porque es *aditivo*: el xG de 0 a t se obtiene aplicando la misma
fórmula a los conteos **acumulados** hasta t, que es exactamente lo que devuelve la API cada vez
que se le pregunta. Con el enlace log habría que guardar la historia tramo por tramo (y si alguien
abre la página en el minuto 60 esa historia no existe). Además ajusta mucho mejor (sección 5): con
el log, cada tiro *multiplica* μ y los tramos con muchos tiros explotan.

## 4. Qué salió (ajuste con los 4 torneos, el que se publica)

| coeficiente | valor | error estándar | lectura |
|---|---|---|---|
| b_puerta | 0.295 | 0.014 | cada tiro a puerta vale 0.30 goles |
| b_area | 0.002 | 0.003 | estar dentro del área no agrega nada **una vez que se sabe si fue a puerta** |
| b_penal | 0.403 | 0.103 | un penal suma 0.40 a lo que ya vale como tiro a puerta: ≈ 0.70 en total |
| b_minutos | 0.0006 | 0.0002 | goles que no son tiros (autogoles): ≈ 0.05 por equipo y partido |

b_area ≈ 0 no es un error: los goles salen casi siempre de tiros a puerta, y el conteo "a puerta"
ya contiene la información útil. Se deja en la fórmula porque MODELO §6.6 la pide y no estorba.

## 5. Cómo se valida (fuera de muestra)

Para medir si la fórmula funciona con partidos que **no vio**, se ajusta solo con Mundial 2018 +
Euro 2020 (115 partidos, 301 goles) y se evalúa en Mundial 2022 + Euro 2024 (115 partidos, 283
goles). Coeficientes del ajuste de entrenamiento: b_puerta 0.310, b_area 0.001, b_penal 0.422,
b_minutos 0.0008.

Métricas en la prueba:

- **Devianza de Poisson** por equipo-tramo, 2·[y·log(y/μ) − (y − μ)]: cuánto se aleja μ de lo que
  pasó, en la escala de la verosimilitud. Menor es mejor; 0 sería adivinar exacto.
- Por equipo y partido: correlación con los goles reales y con el xG de StatsBomb (el xG "de
  verdad", hecho tiro a tiro con la posición de todos los jugadores), y **calibración**
  Σ goles / Σ xG (1 = ni infla ni achica).

| modelo | devianza media | corr. con goles | corr. con xG StatsBomb | Σ goles / Σ xG |
|---|---|---|---|---|
| nulo (tasa media × minutos) | 0.691 | 0.24 | 0.19 | 0.91 |
| **GLM identidad (el elegido)** | **0.410** | **0.56** | **0.76** | **0.90** |
| GLM log | 0.543 | 0.29 | 0.51 | 0.83 |
| xG de StatsBomb (referencia) | 0.479 | 0.55 | 1.00 | 0.99 |

Lectura:

1. El GLM baja la devianza un 41% frente al modelo nulo: los conteos sí informan.
2. Le gana al propio xG de StatsBomb en devianza y empata en correlación con los goles. **Ojo**:
   no es mejor xG; es que "tiros a puerta" incluye los goles (todo gol es un tiro a puerta), así
   que el xG sintético ya ve parte del resultado. Para el modo en vivo eso no es un problema: los
   goles ya están en el marcador y lo que se busca es medir la presión.
3. Infla un 10% los goles de la prueba (0.90): en la Euro 2024 los tiros a puerta se convirtieron
   menos que en 2018-2020 (0.28 goles por tiro a puerta contra 0.35). Es la variación normal
   entre torneos, y el modelo en vivo la amortigua porque al final del partido el xG entra con
   peso 1/(β_0 + 1): entre 0.20 (β_0 = 4) y 0.29 (β_0 = 2.5, el valor calibrado).

La figura `docs/figuras/envivo_xg_sintetico.png` muestra, en la prueba, el xG sintético contra el
de StatsBomb (r = 0.76) y la calibración por octiles (los puntos siguen la diagonal dentro del
IC95).

Para producción se reajusta con los 4 torneos: el procedimiento ya está validado y así cada
coeficiente tiene el doble de datos. Los coeficientes de entrenamiento y las métricas quedan
guardados en el mismo JSON (`validacion`) para auditar.

## 6. Qué sigue

En el partido en vivo, con los conteos acumulados del equipo hasta el minuto t:

    X_t = 0.0006·t + 0.295·tiros_puerta + 0.002·tiros_area + 0.403·penales

y ese X_t entra en la actualización Gamma-Poisson de `motor/enVivo.js` (MODELO §6.3):
λ_post = (β_0·λ_0 + X_t)/(β_0 + H(t)). La validación de esa parte (repeticiones de partidos) está
en `docs/experimentos.md`, sección "Fase 6".

Pendientes: TODO(verificar) que los "Shots on Goal" y "Shots insidebox" de API-Football cuenten
los penales como tiros (StatsBomb sí los cuenta) y que sus definiciones de área y "a puerta"
coincidan con las de la sección 3 (ver `docs/PENDIENTES.md`).

Regenerar: `python -m simchamp.ingesta.statsbomb && python -m simchamp.modelos.xg_sintetico --figura`
(desde `pipeline/`). Datos de StatsBomb Open Data; atribución en "Fuentes y atribuciones".
