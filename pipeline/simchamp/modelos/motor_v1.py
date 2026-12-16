"""Línea base B — el motor v1 (`legacy/motor_v1.js`) reproducido · MODELO §1 · PLAN Fase 2.

λ del v1 (computeLambdaGlm) para el equipo A contra B:

    α_A     = ln(max(0.1, tiros_arco_A · conversion_A) / 1.0)
    β_B     = ln(max(0.1, tiros_concedidos_B) / 4.0)
    control = pos_A / (pos_A + pos_B) − 0.5                 (= 0 con posesion = 0.5)
    λ_A     = clip(exp(ln(mediaXg) + α_A + β_B + control + 0.20·[A local y no neutral] + racha_A), 0.1, 5)

Partido a 90' (play90): 6 bloques de 15'. En cada bloque los goles de cada lado ~ Poisson(λ/6)
truncada en 10 (la cola se acumula en 10, igual que poissonGoles). Efecto marcador con
dif = |goles_L − goles_V| > 0: λ del que gana × (1 + 0.18·dif), λ del que pierde × (1 + 0.12·dif).

Aquí NO se simula: como el efecto marcador depende solo de dif = goles_L − goles_V, la
distribución exacta de dif a los 90' sale con programación dinámica (DP) bloque por bloque:

    P_0(dif) = 1{dif = 0}
    P_{b+1}(s + k) = Σ_s P_b(s) · Q_s(k),   Q_s(k) = Σ_{n_L − n_V = k} pmf_L,s(n_L) · pmf_V,s(n_V)
    p_L = Σ_{s>0} P_6(s),  p_E = P_6(0),  p_V = Σ_{s<0} P_6(s)

y los goles esperados E[goles_L] = Σ_b Σ_s P_b(s)·E[n_L | s] (λ que se reporta).

Las 5 stats se derivan de datos (aproximaciones documentadas, PLAN Fase 2):
    ventana            últimos 10 partidos de LIGA doméstica del equipo con fecha < origen
    tiros_arco·conversion = goles a favor por partido (exacto: (SoT/p)·(goles/SoT) = goles/p)
    tiros_concedidos   tiros a puerta del rival por partido; si el partido no tiene tiros, goles en
                       contra × r, con r = tiros a puerta por gol de las ligas con tiros antes del
                       2016-07-01 (constante fija, anterior a todo origen: sin fuga)
    posesion = 0.5 (no hay dato) · racha = 0
    equipo sin partidos de liga doméstica → últimos 10 partidos de cualquier competición
    equipo sin partidos → α = β = 0 (el "equipo de referencia" del v1)
    mediaXg = 1.25 (comentario del v1: "UCL ≈ 1.25"); se puede cambiar con media_xg
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from simchamp.modelos import matriz as MZ

ATTACK_REF = 1.0
DEFENSE_REF = 4.0
GAMMA_LOCAL = 0.20
BLOQUES = 6
MAX_GOLES_BLOQUE = 10
FX_GANA, FX_PIERDE = 0.18, 0.12
LIGAS_NO = ("UCL", "UEL", "UECL", "UCL_Q", "UEL_Q", "UECL_Q")
CORTE_RATIO = pd.Timestamp("2016-07-01")


def lambda_glm(ataque_gf, tiros_conc_rival, local, neutral, media_xg=1.25, control=0.0, racha=0.0):
    """computeLambdaGlm del v1, vectorizado. ataque_gf = tiros_arco·conversion = goles/partido."""
    alpha = np.log(np.maximum(0.1, ataque_gf) / ATTACK_REF)
    beta = np.log(np.maximum(0.1, tiros_conc_rival) / DEFENSE_REF)
    gamma = np.where(np.asarray(local) & ~np.asarray(neutral, dtype=bool), GAMMA_LOCAL, 0.0)
    expo = np.log(max(0.1, media_xg)) + alpha + beta + control + gamma + racha
    return np.clip(np.exp(expo), 0.1, 5.0)


def _pmf_bloque(lam: np.ndarray) -> np.ndarray:
    """pmf de poissonGoles(λ): Poisson 0..9 y la cola entera en 10."""
    p = MZ.poisson_pmf(lam, MAX_GOLES_BLOQUE)
    p[..., MAX_GOLES_BLOQUE] = 1.0 - p[..., :MAX_GOLES_BLOQUE].sum(axis=-1)
    return p


def distribucion_90(lam_l, lam_v) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """DP exacta del play90 del v1. Devuelve (P(dif) con dif = −60..60, E[goles_L], E[goles_V])."""
    lam_l = np.atleast_1d(np.asarray(lam_l, dtype=float))
    lam_v = np.atleast_1d(np.asarray(lam_v, dtype=float))
    n = len(lam_l)
    D = BLOQUES * MAX_GOLES_BLOQUE
    s = np.arange(-D, D + 1)                       # estados de dif
    ventaja = np.abs(s)
    # multiplicadores por estado: el que gana ×(1+0.18 dif), el que pierde ×(1+0.12 dif)
    m_l = np.where(s > 0, 1 + FX_GANA * ventaja, np.where(s < 0, 1 + FX_PIERDE * ventaja, 1.0))
    m_v = np.where(s < 0, 1 + FX_GANA * ventaja, np.where(s > 0, 1 + FX_PIERDE * ventaja, 1.0))
    bl = lam_l[:, None] * m_l[None, :] / BLOQUES   # (n, S)
    bv = lam_v[:, None] * m_v[None, :] / BLOQUES
    pl, pv = _pmf_bloque(bl), _pmf_bloque(bv)      # (n, S, 11)
    g = np.arange(MAX_GOLES_BLOQUE + 1)
    el_s, ev_s = pl @ g, pv @ g                    # E[n | estado]
    K = MAX_GOLES_BLOQUE
    q = np.zeros((n, len(s), 2 * K + 1))           # Q_s(k), k = −10..10
    for nv in range(K + 1):
        q[:, :, K - nv:2 * K + 1 - nv] += pl * pv[:, :, nv:nv + 1]
    P = np.zeros((n, len(s)))
    P[:, D] = 1.0
    e_l = np.zeros(n)
    e_v = np.zeros(n)
    for _ in range(BLOQUES):
        e_l += (P * el_s).sum(axis=1)
        e_v += (P * ev_s).sum(axis=1)
        nuevo = np.zeros_like(P)
        for k in range(-K, K + 1):
            contrib = P * q[:, :, k + K]
            if k >= 0:
                nuevo[:, k:] += contrib[:, :len(s) - k]
            else:
                nuevo[:, :k] += contrib[:, -k:]
        P = nuevo
    return P, e_l, e_v


def prob_1x2(lam_l, lam_v) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(p (n, 3), E[goles_L], E[goles_V]) del play90 del v1."""
    P, e_l, e_v = distribucion_90(lam_l, lam_v)
    D = BLOQUES * MAX_GOLES_BLOQUE
    p = np.stack([P[:, D + 1:].sum(axis=1), P[:, D], P[:, :D].sum(axis=1)], axis=1)
    return p, e_l, e_v


def tabla_equipo_partido(partidos: pd.DataFrame) -> pd.DataFrame:
    """Una fila por (equipo, partido): goles a favor/en contra y tiros a puerta del rival."""
    base = partidos[["fecha", "competicion", "id_partido"]]
    loc = base.assign(equipo=partidos["local_id"], gf=partidos["gl90"], gc=partidos["gv90"],
                      sot_c=partidos["tiros_arco_v"])
    vis = base.assign(equipo=partidos["visita_id"], gf=partidos["gv90"], gc=partidos["gl90"],
                      sot_c=partidos["tiros_arco_l"])
    t = pd.concat([loc, vis], ignore_index=True)
    t["es_liga"] = ~t["competicion"].isin(LIGAS_NO)
    for c in ("gf", "gc", "sot_c"):
        t[c] = t[c].astype(float)
    return t.sort_values(["equipo", "fecha", "id_partido"]).reset_index(drop=True)


def ratio_tiros_por_gol(partidos: pd.DataFrame, corte=CORTE_RATIO) -> float:
    """r = Σ tiros a puerta / Σ goles en partidos de liga con tiros, antes del corte."""
    d = partidos[(partidos["fecha"] < corte) & partidos["tiros_arco_l"].notna()
                 & partidos["tiros_arco_v"].notna() & ~partidos["competicion"].isin(LIGAS_NO)]
    tiros = d["tiros_arco_l"].astype(float).sum() + d["tiros_arco_v"].astype(float).sum()
    goles = d["gl90"].astype(float).sum() + d["gv90"].astype(float).sum()
    return float(tiros / goles)


def stats_en(tabla: pd.DataFrame, origen, ratio: float, n: int = 10) -> pd.DataFrame:
    """Stats del v1 por equipo al origen (solo partidos con fecha < origen)."""
    t = tabla[tabla["fecha"] < pd.Timestamp(origen)]
    t = t.assign(sot_est=t["sot_c"].fillna(t["gc"] * ratio))
    liga = t[t["es_liga"]].groupby("equipo").tail(n)
    resto = t[~t["equipo"].isin(liga["equipo"].unique())].groupby("equipo").tail(n)
    u = pd.concat([liga.assign(fuente="liga"), resto.assign(fuente="cualquiera")])
    return u.groupby("equipo").agg(gf=("gf", "mean"), sot_conc=("sot_est", "mean"),
                                   n=("gf", "size"), fuente=("fuente", "first"))


class MotorV1:
    """Adaptador para el walk-forward."""

    nombre = "motor_v1"

    def __init__(self, media_xg: float = 1.25, n_partidos: int = 10):
        self.media_xg = float(media_xg)
        self.n_partidos = int(n_partidos)
        self._tabla = None
        self._ratio = None

    def config(self) -> dict:
        return dict(media_xg=self.media_xg, n_partidos=self.n_partidos, ratio_sot_gol=self._ratio)

    def ajustar(self, train: pd.DataFrame, origen, ctx=None):
        if self._ratio is None:
            self._ratio = ratio_tiros_por_gol(train)
        # tabla por equipo-partido de todo lo anterior al origen (se reconstruye: train ya filtra)
        st = stats_en(tabla_equipo_partido(train), origen, self._ratio, self.n_partidos)
        gf = st["gf"].to_dict()
        sc = st["sot_conc"].to_dict()

        def predecir(obj: pd.DataFrame) -> pd.DataFrame:
            # sin datos → α = β = 0 (ataque 1.0, tiros concedidos 4.0)
            ga_l = obj["local_id"].map(gf).fillna(ATTACK_REF).to_numpy(float)
            ga_v = obj["visita_id"].map(gf).fillna(ATTACK_REF).to_numpy(float)
            sc_l = obj["local_id"].map(sc).fillna(DEFENSE_REF).to_numpy(float)
            sc_v = obj["visita_id"].map(sc).fillna(DEFENSE_REF).to_numpy(float)
            neutral = obj["neutral"].to_numpy(bool)
            lam_l = lambda_glm(ga_l, sc_v, np.ones(len(obj), bool), neutral, self.media_xg)
            lam_v = lambda_glm(ga_v, sc_l, np.zeros(len(obj), bool), neutral, self.media_xg)
            p, e_l, e_v = prob_1x2(lam_l, lam_v)
            return pd.DataFrame(dict(p_l=p[:, 0], p_e=p[:, 1], p_v=p[:, 2], lambda_l=e_l,
                                     lambda_v=e_v, lambda_l_base=lam_l, lambda_v_base=lam_v),
                                index=obj.index)

        return predecir
