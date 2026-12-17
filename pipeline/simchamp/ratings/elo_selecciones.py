"""Elo de selecciones — MODELO §2, columna "Selecciones" (réplica de eloratings.net).

Idea simple: cada selección tiene un número R. Antes del partido, la diferencia de R da el
resultado esperado; después, cada una sube o baja en proporción a la sorpresa (real − esperado).
Lo que gana una lo pierde la otra: la suma de cambios de cada partido es cero.

Fórmulas (s = 400):
    E_L = 1 / (1 + 10^(−(R_L − R_V + HFA·(1 − n)) / s))        resultado esperado del local
    R_L ← R_L + K·G·(S_L − E_L)        R_V ← R_V − K·G·(S_L − E_L)
    S_L ∈ {1, ½, 0} con el marcador a 90' (una serie definida por penales cuenta como empate)
    K   = 60 Mundial · 50 continental · 40 eliminatorias · 30 otros torneos · 20 amistosos
    HFA = 100 solo si el local juega en su país (n = 0); en sede neutral (n = 1) no participa
    G   = 1 si |Δg| ≤ 1 · 1.5 si |Δg| = 2 · (11 + N)/8 si N = |Δg| ≥ 3

Qué se fija y qué cambia: s, HFA, los K y el rating inicial (1500) son escalares fijos; lo único
que se actualiza es el vector R, una componente por selección, partido a partido y en orden de
fecha (el R previo a un partido solo depende de partidos anteriores: sin fuga).

Salida data/interim/elo_selecciones.parquet con el esquema de elo_diario.parquet
(fecha, equipo, elo_pre, elo_post, competicion, id_partido), que es lo que lee el Contexto del
walk-forward (ΔElo del Dixon-Coles internacional).

Uso:
    python -m simchamp.ratings.elo_selecciones
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from simchamp.ingesta.internacional import INTERIM, K_CATEGORIA


@dataclass(frozen=True)
class ParamsEloSel:
    s: float = 400.0
    hfa: float = 100.0
    inicial: float = 1500.0  # TODO(verificar): rating inicial de eloratings.net (no publicado)


def factor_g(dg: int) -> float:
    """G de MODELO §2 (selecciones): 1 (|Δg| ≤ 1) · 1.5 (|Δg| = 2) · (11 + N)/8 (N ≥ 3)."""
    n = abs(int(dg))
    if n <= 1:
        return 1.0
    if n == 2:
        return 1.5
    return (11.0 + n) / 8.0


def esperado(r_l: float, r_v: float, neutral: bool, p: ParamsEloSel = ParamsEloSel()) -> float:
    """E_L = 1 / (1 + 10^(−(R_L − R_V + HFA·(1 − n)) / s))."""
    dr = r_l - r_v + (0.0 if neutral else p.hfa)
    return 1.0 / (1.0 + 10.0 ** (-dr / p.s))


def calcular(partidos: pd.DataFrame, p: ParamsEloSel = ParamsEloSel()) -> pd.DataFrame:
    """Historial completo: dos filas por partido jugado (local y visita) con elo_pre y elo_post.

    `partidos` necesita fecha, id_partido, local_id, visita_id, neutral, gl90, gv90 y k_elo (o
    competicion, que se traduce con K_CATEGORIA).
    """
    df = partidos[(partidos["estado"] == "jugado") & partidos["gl90"].notna() & partidos["gv90"].notna()]
    df = df.sort_values(["fecha", "id_partido"], kind="stable")
    k = df["k_elo"].to_numpy(float) if "k_elo" in df else df["competicion"].map(K_CATEGORIA).to_numpy(float)
    R: dict[str, float] = {}
    n = len(df)
    pre_l, pre_v, cambio = np.empty(n), np.empty(n), np.empty(n)
    for t, (loc, vis, neu, gl, gv) in enumerate(zip(df["local_id"], df["visita_id"], df["neutral"],
                                                      df["gl90"].astype(int), df["gv90"].astype(int))):
        rl, rv = R.get(loc, p.inicial), R.get(vis, p.inicial)
        s_l = 1.0 if gl > gv else (0.5 if gl == gv else 0.0)
        d = k[t] * factor_g(gl - gv) * (s_l - esperado(rl, rv, bool(neu), p))
        R[loc], R[vis] = rl + d, rv - d
        pre_l[t], pre_v[t], cambio[t] = rl, rv, d
    base = dict(fecha=df["fecha"].to_numpy(), competicion=df["competicion"].to_numpy(),
                id_partido=df["id_partido"].to_numpy())
    h = pd.concat([pd.DataFrame(dict(base, equipo=df["local_id"].to_numpy(), elo_pre=pre_l, elo_post=pre_l + cambio)),
                   pd.DataFrame(dict(base, equipo=df["visita_id"].to_numpy(), elo_pre=pre_v, elo_post=pre_v - cambio))])
    h = h.sort_values(["fecha", "id_partido"], kind="stable").reset_index(drop=True)
    return h[["fecha", "equipo", "elo_pre", "elo_post", "competicion", "id_partido"]]


def al_corte(hist: pd.DataFrame, corte) -> pd.Series:
    """Elo de cada selección con los partidos de fecha < corte (último elo_post)."""
    h = hist[hist["fecha"] < pd.Timestamp(corte)]
    return h.groupby("equipo")["elo_post"].last().sort_values(ascending=False)


def main() -> None:
    partidos = pd.read_parquet(INTERIM / "internacional.parquet")
    hist = calcular(partidos)
    hist.to_parquet(INTERIM / "elo_selecciones.parquet", index=False)
    print(f"→ data/interim/elo_selecciones.parquet  ({len(hist) // 2} partidos)")
    for corte in ("2018-06-14", "2022-11-20", "2026-06-11", "2026-12-17"):
        top = al_corte(hist, corte)
        top = top[~top.index.str.startswith("x-")].head(10)
        print(f"  {corte}: " + "  ".join(f"{e} {v:.0f}" for e, v in top.items()))


if __name__ == "__main__":
    main()
