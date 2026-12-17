"""Tests del walk-forward de selecciones (evaluacion/mundial.py) y de su exportación."""

import json

import numpy as np
import pandas as pd
import pytest

from simchamp.evaluacion import mundial as WM
from simchamp.evaluacion.walk_forward import Contexto
from simchamp.exportar import params_mundial as PM
from simchamp.ratings import elo_selecciones as ES


def _mundo(semilla=5):
    """Selecciones sintéticas: amistosos todo el año y un torneo continental de 6 días."""
    rng = np.random.default_rng(semilla)
    eq = [f"s{i:02d}" for i in range(12)]
    fuerza = rng.normal(0, 0.35, len(eq))
    filas, dia = [], pd.Timestamp("2013-01-05")
    for k in range(700):
        i, j = rng.choice(len(eq), 2, replace=False)
        torneo = k >= 670
        neutral = torneo or bool(rng.random() < 0.3)
        ll = np.exp(0.1 + (0 if neutral else 0.3) + fuerza[i] - fuerza[j] / 2)
        lv = np.exp(0.1 + fuerza[j] - fuerza[i] / 2)
        filas.append(dict(id_partido=f"p{k:04d}", fecha=dia, local_id=eq[i], visita_id=eq[j], neutral=neutral,
                          gl90=int(rng.poisson(ll)), gv90=int(rng.poisson(lv)), estado="jugado",
                          competicion="CONT" if torneo else "AMI", torneo="Copa" if torneo else "Friendly"))
        dia += pd.Timedelta(days=1 if not torneo else (1 if k % 5 == 0 else 0))
    df = pd.DataFrame(filas)
    df["k_elo"] = df["competicion"].map(ES.K_CATEGORIA)
    df["fecha"] = df["fecha"].mask(df["fecha"] > "2015-12-31", pd.Timestamp("2015-12-31"))
    return df


def test_walk_forward_sin_fuga(monkeypatch):
    df = _mundo()
    monkeypatch.setitem(WM.CONJUNTOS, "prueba", dict(competicion="CONT", desde="2014-01-01", hasta="2015-12-31"))
    ctx = Contexto(elo_hist=ES.calcular(df), liga_equipo={})
    params = dict(neutral=True, elo=True, min_partidos=3)
    a = WM.correr(params, "prueba", df, ctx, verbose=False)
    assert len(a) == (df["competicion"] == "CONT").sum()
    assert np.allclose(a[["p_l", "p_e", "p_v"]].sum(axis=1), 1.0)
    # alterar los resultados de un día del torneo no cambia lo pronosticado ese día ni antes
    # (el Elo y el ajuste se congelan en el origen) y sí cambia lo de después
    dias = sorted(a["fecha"].unique())
    medio = dias[len(dias) // 2]
    df2 = df.copy()
    m = df2["fecha"] == medio
    df2.loc[m, "gl90"] = df2.loc[m, "gl90"] + 4
    ctx2 = Contexto(elo_hist=ES.calcular(df2), liga_equipo={})
    b = WM.correr(params, "prueba", df2, ctx2, verbose=False)
    hasta = a["fecha"] <= medio
    cols = ["p_l", "p_e", "p_v"]
    assert np.allclose(a.loc[hasta, cols], b.loc[hasta, cols])
    assert not np.allclose(a.loc[~hasta, cols], b.loc[~hasta, cols])


def _sin_nan(x):
    raise ValueError(f"JSON inválido para el navegador: {x}")


@pytest.mark.parametrize("anio, n_sel, n_grupos", [(2018, 32, 8), (2022, 32, 8), (2026, 48, 12)])
def test_contrato_params_mundial(anio, n_sel, n_grupos):
    f = PM.BACKTEST / f"params_mundial_{anio}.json"
    c = PM.BACKTEST / f"calendario_mundial_{anio}.json"
    if not f.exists() or not c.exists():
        pytest.skip("sin exportar")
    d = json.loads(f.read_text(encoding="utf-8"), parse_constant=_sin_nan)
    cal = json.loads(c.read_text(encoding="utf-8"), parse_constant=_sin_nan)
    assert d["competicion"] == "MUNDIAL" and d["temporada"] == str(anio)
    assert len(d["equipos"]) == n_sel and len(d["torneo"]["grupos"]) == n_grupos
    assert d["torneo"]["formato"] == n_sel
    primero = min(x["fecha"] for x in cal["partidos"])
    assert d["fecha_corte"] == primero  # solo partidos con fecha < primer partido
    assert all(x["estado"] == "pendiente" and x["gl"] is None for x in d["torneo"]["partidos"])
    assert len(cal["partidos"]) == {2018: 64, 2022: 64, 2026: 104}[anio]
    assert all(x["estado"] == "jugado" and x["gl"] is not None for x in cal["partidos"])
    for x in cal["partidos"]:
        if not x["neutral"]:
            assert x["local"] in d["torneo"]["anfitriones"] and x["pais_sede"] == x["local"].upper()
    orden, L = d["cov"]["orden"], d["cov"]["L"]
    assert [len(f) for f in L] == list(range(1, len(orden) + 1))


def test_bloque_metricas_selecciones():
    f = WM.SALIDA_METRICAS
    if not f.exists():
        pytest.skip("sin exportar")
    d = json.loads(f.read_text(encoding="utf-8"), parse_constant=_sin_nan)
    assert set(d) == {"descripcion", "n", "referencia_nombre", "modelos"}
    assert d["n"] == 232 and d["modelos"][0]["nombre"] == d["referencia_nombre"]
    for m in d["modelos"]:
        assert {"nombre", "rps", "rps_ic", "log_loss", "brier", "delta_rps", "delta_ic", "dm_p"} <= set(m)
        assert m["rps_ic"][0] <= m["rps"] <= m["rps_ic"][1]
    assert all(m["delta_rps"] is not None for m in d["modelos"][1:])


def test_prior_envivo():
    f = WM.INTERIM / "prior_envivo.parquet"
    if not f.exists():
        pytest.skip("sin generar")
    pr = pd.read_parquet(f)
    assert list(pr.columns) == ["match_id", "lambda_l", "lambda_v"]
    assert pr["match_id"].is_unique and len(pr) == 230
    assert (pr[["lambda_l", "lambda_v"]] > 0).all().all()
