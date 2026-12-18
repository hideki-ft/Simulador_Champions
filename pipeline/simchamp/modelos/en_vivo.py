"""Implementación Python de referencia de motor/enVivo.js — MODELO §6 (Etapa 2, en vivo).

La simulación vive en JS (CLAUDE.md regla 8); esta copia existe solo para CALIBRAR y VALIDAR
con las repeticiones de StatsBomb (simchamp.evaluacion.repeticion_envivo) sin llamar a Node
miles de veces. Replica el algoritmo de enVivo.js operación por operación; la paridad a 1e-12
se prueba con motor/tests/fixtures/envivo_paridad.json (lo genera tests/test_en_vivo.py).

Fórmulas (las mismas del encabezado de enVivo.js):
    T_eff  = 90 + a_1 + a_2,   a_2 = 4.5 + 1.0·[|Δg| ≤ 1] + 0.5·(goles + rojas)          (§6.2)
    H(t)   = (t / T_eff)^γ_w,  γ_w = 1.13                                              (§6.2)
    λ_post = (β_0·λ_0 + X_t) / (β_0 + H(t))       media Gamma a posteriori               (§6.3)
    r      = λ_post · (H(t+1) − H(t)) · m(Δg) · 0.68^(rojas propias) · 1.30^(rojas rival)  (§6.4–6.5)
    goles del minuto ~ Poisson(r_L) × Poisson(r_V), con Δg del inicio del minuto

Por qué Gamma-Poisson (idea simple): λ_0 es lo que creíamos antes del partido, con un peso de
β_0 "partidos equivalentes". Lo que vemos en el partido (X_t goles esperados en una fracción
H(t) del partido) es evidencia nueva. La media a posteriori es un promedio ponderado entre la
tasa previa λ_0 y la tasa observada X_t/H(t), con pesos β_0 y H(t): al final del partido
(H = 1) el dato pesa 1/(β_0 + 1). Es la fórmula exacta de la conjugación Gamma-Poisson
(prior Gamma(α_0, β_0) + "conteo" X en exposición H → Gamma(α_0 + X, β_0 + H)).

Parámetros: claves en camelCase IGUALES a las de enVivo.js (el dict es el contrato con JS y se
exporta tal cual a public/data/envivo.json).
"""

from __future__ import annotations

import math

import numpy as np

PARAMS_DEFECTO: dict = {
    "beta0": 3.25, "gammaW": 1.13, "a1": 2.0, "a2Base": 4.5, "a2Cerrado": 1.0, "a2PorEvento": 0.5,
    "multMarcador": {"-3": 1.0, "-2": 1.10, "-1": 1.20, "0": 1.0, "1": 0.80, "2": 0.96, "3": 1.0},
    "rojaPropia": 0.68, "rojaRival": 1.30, "golesMax": 15, "golesPorPaso": 5, "paso": 1,
    "usarXg": True,   # §6.3: corregir λ con el xG (False → λ_0 fijo, como "sin xG")
}
PERIODOS = ("1T", "DES", "2T", "FIN")


def _p(params: dict | None) -> dict:
    return {**PARAMS_DEFECTO, **(params or {})}


# ----------------------------------------------------------------------------- piezas (escalares)

def perfil_h(t: float, t_eff: float, gamma_w: float = 1.13) -> float:
    """H(t) = (t/T_eff)^γ_w acotado a [0, 1]."""
    if t <= 0:
        return 0.0
    if t >= t_eff:
        return 1.0
    return (t / t_eff) ** gamma_w


def multiplicador_marcador(dg: int, params: dict | None = None) -> float:
    """m(Δg) de MODELO §6.4; |Δg| ≥ 3 usa la entrada de ±3."""
    return _p(params)["multMarcador"][str(int(max(-3, min(3, dg))))]


def multiplicador_rojas(propias: int, rivales: int, params: dict | None = None) -> float:
    p = _p(params)
    return p["rojaPropia"] ** propias * p["rojaRival"] ** rivales


def descuento_segundo(estado: dict, params: dict | None = None) -> float:
    """â_2 = a2Base + a2Cerrado·[|Δg| ≤ 1] + a2PorEvento·(goles + rojas), o el oficial."""
    p = _p(params)
    d2 = estado.get("descuento2")
    if d2 is not None and math.isfinite(d2):
        return float(d2)
    gl, gv = estado.get("gL", 0), estado.get("gV", 0)
    eventos = gl + gv + estado.get("rojasL", 0) + estado.get("rojasV", 0)
    return p["a2Base"] + (p["a2Cerrado"] if abs(gl - gv) <= 1 else 0.0) + p["a2PorEvento"] * eventos


def tiempos(estado: dict, params: dict | None = None) -> tuple[float, float]:
    """(τ, T_eff): 1T τ = min(minuto, 45 + a_1) · DES 45 + a_1 · 2T max(minuto, 45) + a_1 · FIN T_eff."""
    p = _p(params)
    minuto = estado.get("minuto", 0)
    periodo = estado.get("periodo") or ("1T" if minuto <= 45 else "2T")
    if periodo not in PERIODOS:
        raise ValueError(f"periodo desconocido: {periodo}")
    d1 = estado.get("descuento1")
    a1 = float(d1) if d1 is not None and math.isfinite(d1) else p["a1"]
    t_eff = 90.0 + a1 + descuento_segundo(estado, p)
    if periodo == "FIN":
        tau = t_eff
    elif periodo == "DES":
        tau = 45.0 + a1
    elif periodo == "1T":
        tau = min(max(minuto, 0.0), 45.0 + a1)
    else:
        tau = max(minuto, 45.0) + a1
        if tau > t_eff - 1:
            t_eff = tau + 1.0
    return float(tau), float(t_eff)


def lambda_posterior(lambda0: float, xg, h: float, beta0: float) -> float:
    """(β_0·λ_0 + X)/(β_0 + H); sin dato de xG (None) devuelve λ_0."""
    if xg is None or (isinstance(xg, float) and math.isnan(xg)):
        return lambda0
    return (beta0 * lambda0 + xg) / (beta0 + h)


def _nucleo(r: float, k_max: int) -> list[float]:
    w = [0.0] * (k_max + 1)
    w[0] = math.exp(-r)
    s = w[0]
    for k in range(1, k_max):
        w[k] = w[k - 1] * r / k
        s += w[k]
    w[k_max] = max(1.0 - s, 0.0)
    return w


# ----------------------------------------------------------------------------- un estado (como el JS)

def predecir(estado: dict, lambda0, params: dict | None = None) -> dict:
    """Réplica directa de enVivo.predecir (bucles en el mismo orden). Devuelve pL, pE, pV,
    matriz (filas = goles finales del local), golesEsperados, lambdaPost, tau, tEff, H."""
    p = _p(params)
    gl0, gv0 = estado.get("gL", 0), estado.get("gV", 0)
    rl, rv = estado.get("rojasL", 0), estado.get("rojasV", 0)
    tau, t_eff = tiempos(estado, p)
    h0 = perfil_h(tau, t_eff, p["gammaW"])
    con_xg = p.get("usarXg", True) is not False
    lam_l = lambda_posterior(lambda0[0], estado.get("xgL") if con_xg else None, h0, p["beta0"])
    lam_v = lambda_posterior(lambda0[1], estado.get("xgV") if con_xg else None, h0, p["beta0"])
    G, K = int(p["golesMax"]), int(p["golesPorPaso"])
    n = G + 1
    m_roj_l, m_roj_v = multiplicador_rojas(rl, rv, p), multiplicador_rojas(rv, rl, p)
    ml = [[multiplicador_marcador(gl0 + a - gv0 - b, p) * m_roj_l for b in range(n)] for a in range(n)]
    mv = [[multiplicador_marcador(-(gl0 + a - gv0 - b), p) * m_roj_v for b in range(n)] for a in range(n)]
    P = [[0.0] * n for _ in range(n)]
    P[0][0] = 1.0
    t, ht = tau, h0
    while t < t_eff - 1e-9:
        t1 = min(t + p["paso"], t_eff)
        h1 = perfil_h(t1, t_eff, p["gammaW"])
        dh = h1 - ht
        Q = [[0.0] * n for _ in range(n)]
        for a in range(n):
            for b in range(n):
                pr = P[a][b]
                if pr == 0.0:
                    continue
                wl = _nucleo(lam_l * dh * ml[a][b], K)
                wv = _nucleo(lam_v * dh * mv[a][b], K)
                for i in range(K + 1):
                    ai = min(a + i, G)
                    pi = pr * wl[i]
                    for j in range(K + 1):
                        Q[ai][min(b + j, G)] += pi * wv[j]
        P, t, ht = Q, t1, h1
    filas, columnas = gl0 + n, gv0 + n
    matriz = np.zeros((filas, columnas))
    pl = pe = pv = el = ev = 0.0
    for a in range(n):
        for b in range(n):
            pr = P[a][b]
            gl, gv = gl0 + a, gv0 + b
            matriz[gl, gv] = pr
            if gl > gv:
                pl += pr
            elif gl == gv:
                pe += pr
            else:
                pv += pr
            el += gl * pr
            ev += gv * pr
    return dict(pL=pl, pE=pe, pV=pv, matriz=matriz, golesEsperados=[el, ev],
                lambdaPost=[lam_l, lam_v], tau=tau, tEff=t_eff, H=h0)


# ----------------------------------------------------------------------------- muchos estados (vectorizado)

def _tabla_mult(params: dict) -> np.ndarray:
    return np.array([params["multMarcador"][str(k)] for k in range(-3, 4)], dtype=float)


def _perfil_h_vec(t, t_eff, gamma_w):
    t, t_eff = np.asarray(t, dtype=float), np.asarray(t_eff, dtype=float)
    x = np.clip(t / t_eff, 0.0, 1.0)
    return np.where(t <= 0, 0.0, np.where(t >= t_eff, 1.0, x ** gamma_w))


def _nucleo_vec(r: np.ndarray, k_max: int) -> np.ndarray:
    w = np.empty(r.shape + (k_max + 1,))
    w[..., 0] = np.exp(-r)
    s = w[..., 0].copy()
    for k in range(1, k_max):
        w[..., k] = w[..., k - 1] * r / k
        s += w[..., k]
    w[..., k_max] = np.maximum(1.0 - s, 0.0)
    return w


def predecir_lote(gl, gv, rojas_l, rojas_v, xg_l, xg_v, minuto, periodo, lam_l0, lam_v0,
                  params: dict | None = None, matriz: bool = False) -> dict:
    """Mismo cálculo que predecir() para n estados a la vez (arrays de largo n; xG NaN = sin dato).

    Devuelve arrays pL, pE, pV, eL, eV (goles finales esperados), lamL, lamV, tau, tEff y, con
    matriz=True, P de forma (n, G+1, G+1) en goles ADICIONALES (fila = local).
    """
    p = _p(params)
    gl, gv = np.asarray(gl, dtype=float), np.asarray(gv, dtype=float)
    rl, rv = np.asarray(rojas_l, dtype=float), np.asarray(rojas_v, dtype=float)
    xg_l, xg_v = np.asarray(xg_l, dtype=float), np.asarray(xg_v, dtype=float)
    if p.get("usarXg", True) is False:   # λ_0 fijo: como si no hubiera dato de xG
        xg_l, xg_v = np.full(len(xg_l), np.nan), np.full(len(xg_v), np.nan)
    minuto = np.asarray(minuto, dtype=float)
    periodo = np.asarray(periodo, dtype=object)
    lam_l0, lam_v0 = np.asarray(lam_l0, dtype=float), np.asarray(lam_v0, dtype=float)
    n = len(gl)
    for x in (gv, rl, rv, xg_l, xg_v, minuto, periodo, lam_l0, lam_v0):
        if len(x) != n:
            raise ValueError("todos los arrays deben tener el mismo largo")

    # tiempos (descuento1 = a1 por defecto; â2 desde el estado)
    a1 = p["a1"]
    a2 = p["a2Base"] + np.where(np.abs(gl - gv) <= 1, p["a2Cerrado"], 0.0) + p["a2PorEvento"] * (gl + gv + rl + rv)
    t_eff = 90.0 + a1 + a2
    tau = np.select([periodo == "FIN", periodo == "DES", periodo == "1T"],
                    [t_eff, np.full(n, 45.0 + a1), np.minimum(np.maximum(minuto, 0.0), 45.0 + a1)],
                    np.maximum(minuto, 45.0) + a1)
    estira = (periodo == "2T") & (tau > t_eff - 1)
    t_eff = np.where(estira, tau + 1.0, t_eff)
    h0 = _perfil_h_vec(tau, t_eff, p["gammaW"])
    beta0 = p["beta0"]
    lam_l = np.where(np.isnan(xg_l), lam_l0, (beta0 * lam_l0 + np.nan_to_num(xg_l)) / (beta0 + h0))
    lam_v = np.where(np.isnan(xg_v), lam_v0, (beta0 * lam_v0 + np.nan_to_num(xg_v)) / (beta0 + h0))

    G, K = int(p["golesMax"]), int(p["golesPorPaso"])
    ng = G + 1
    tabla = _tabla_mult(p)
    a = np.arange(ng)[None, :, None]
    b = np.arange(ng)[None, None, :]
    dg = (gl[:, None, None] + a) - (gv[:, None, None] + b)
    m_roj_l = p["rojaPropia"] ** rl * p["rojaRival"] ** rv
    m_roj_v = p["rojaPropia"] ** rv * p["rojaRival"] ** rl
    ml = tabla[np.clip(dg, -3, 3).astype(int) + 3] * m_roj_l[:, None, None]
    mv = tabla[np.clip(-dg, -3, 3).astype(int) + 3] * m_roj_v[:, None, None]

    P = np.zeros((n, ng, ng))
    P[:, 0, 0] = 1.0
    t, ht = tau.copy(), h0.copy()
    while True:
        activo = t < t_eff - 1e-9
        if not activo.any():
            break
        t1 = np.where(activo, np.minimum(t + p["paso"], t_eff), t)
        h1 = _perfil_h_vec(t1, t_eff, p["gammaW"])
        dh = np.where(activo, h1 - ht, 0.0)
        wl = _nucleo_vec(lam_l[:, None, None] * dh[:, None, None] * ml, K)
        wv = _nucleo_vec(lam_v[:, None, None] * dh[:, None, None] * mv, K)
        Q = np.zeros((n, ng + K, ng + K))
        for i in range(K + 1):
            pi = P * wl[..., i]
            for j in range(K + 1):
                Q[:, i:i + ng, j:j + ng] += pi * wv[..., j]
        Q[:, G, :] += Q[:, G + 1:, :].sum(axis=1)
        Q = Q[:, :ng, :]
        Q[:, :, G] += Q[:, :, G + 1:].sum(axis=2)
        P = Q[:, :, :ng]
        t, ht = t1, h1

    final_l = gl[:, None, None] + a
    final_v = gv[:, None, None] + b
    out = dict(pL=(P * (final_l > final_v)).sum(axis=(1, 2)), pE=(P * (final_l == final_v)).sum(axis=(1, 2)),
               pV=(P * (final_l < final_v)).sum(axis=(1, 2)), eL=(P * final_l).sum(axis=(1, 2)),
               eV=(P * final_v).sum(axis=(1, 2)), lamL=lam_l, lamV=lam_v, tau=tau, tEff=t_eff)
    if matriz:
        out["P"] = P
    return out
