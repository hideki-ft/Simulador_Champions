"""Tests de propiedades del Elo de selecciones (MODELO §2)."""

import numpy as np
import pandas as pd
import pytest

from simchamp.ratings import elo_selecciones as E


def _partidos(filas):
    df = pd.DataFrame(filas, columns=["fecha", "local_id", "visita_id", "neutral", "gl90", "gv90", "competicion"])
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["estado"] = "jugado"
    df["k_elo"] = df["competicion"].map(E.K_CATEGORIA)
    df["id_partido"] = [f"p{i:03d}" for i in range(len(df))]
    return df


def _aleatorios(n=400, semilla=3):
    rng = np.random.default_rng(semilla)
    eq = [f"e{i}" for i in range(12)]
    filas = []
    for t in range(n):
        i, j = rng.choice(len(eq), 2, replace=False)
        filas.append((pd.Timestamp("2010-01-01") + pd.Timedelta(days=t), eq[i], eq[j], bool(rng.random() < 0.4),
                      int(rng.poisson(1.4)), int(rng.poisson(1.1)), rng.choice(list(E.K_CATEGORIA))))
    return _partidos(filas)


def test_suma_cero_por_partido_y_total():
    h = E.calcular(_aleatorios())
    d = (h["elo_post"] - h["elo_pre"]).groupby(h["id_partido"]).sum()
    assert np.abs(d).max() < 1e-9
    final = h.groupby("equipo")["elo_post"].last()
    assert abs(final.mean() - 1500.0) < 1e-6


def test_hfa_no_participa_en_sede_neutral():
    # iguales y empate: en neutral nadie se mueve; con localía el local pierde puntos
    h_neu = E.calcular(_partidos([("2020-01-01", "a", "b", True, 1, 1, "AMI")]))
    assert np.allclose(h_neu["elo_post"], 1500.0)
    h_loc = E.calcular(_partidos([("2020-01-01", "a", "b", False, 1, 1, "AMI")]))
    a = h_loc[h_loc["equipo"] == "a"].iloc[0]
    e = 1.0 / (1.0 + 10 ** (-100 / 400))
    assert a["elo_post"] - a["elo_pre"] == pytest.approx(20 * (0.5 - e))


@pytest.mark.parametrize("dg, g", [(0, 1.0), (1, 1.0), (-1, 1.0), (2, 1.5), (3, 14 / 8), (-4, 15 / 8), (7, 18 / 8)])
def test_factor_g(dg, g):
    assert E.factor_g(dg) == pytest.approx(g)


def test_k_por_categoria():
    cambios = {}
    for cat in E.K_CATEGORIA:
        h = E.calcular(_partidos([("2020-01-01", "a", "b", True, 1, 0, cat)]))
        cambios[cat] = float(h.loc[h["equipo"] == "a", "elo_post"].iloc[0] - 1500.0)
    assert cambios == pytest.approx({c: k * 0.5 for c, k in E.K_CATEGORIA.items()})
    assert E.K_CATEGORIA == {"MUN": 60, "CONT": 50, "ELIM": 40, "OTRO": 30, "AMI": 20}


def test_penales_y_prorroga_cuentan_como_empate():
    # 1-1 a los 90' (luego 2-1 en la prórroga): para el Elo es empate
    df = _partidos([("2020-01-01", "a", "b", True, 1, 1, "MUN")])
    df["gl120"], df["gv120"] = 2.0, 1.0
    h = E.calcular(df)
    assert np.allclose(h["elo_post"], 1500.0)


def test_sin_fuga_el_pre_no_depende_del_futuro():
    df = _aleatorios()
    h1 = E.calcular(df)
    df2 = df.copy()
    df2.loc[df2.index[-50:], ["gl90", "gv90"]] = df2.loc[df2.index[-50:], ["gv90", "gl90"]].to_numpy() + 3
    h2 = E.calcular(df2)
    corte = df["fecha"].iloc[-50]
    a, b = h1[h1["fecha"] <= corte], h2[h2["fecha"] <= corte]
    assert np.allclose(a["elo_pre"], b["elo_pre"])
