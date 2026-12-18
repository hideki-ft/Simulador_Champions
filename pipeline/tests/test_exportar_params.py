"""Tests de exportar/params.py: bloque de covarianza, Cholesky y contrato de params_ucl.json."""

import json

import numpy as np
import pandas as pd
import pytest

from simchamp.exportar import params as EX
from simchamp.modelos import dixon_coles as DC

RAIZ = EX.RAIZ


def _partidos(n_equipos=8, n_vueltas=4, semilla=7):
    rng = np.random.default_rng(semilla)
    ids = [f"e{k}" for k in range(n_equipos)]
    a = rng.normal(0, 0.3, n_equipos)
    d = rng.normal(0, 0.3, n_equipos)
    filas, dia = [], pd.Timestamp("2024-01-06")
    for _ in range(n_vueltas):
        for i in range(n_equipos):
            for j in range(n_equipos):
                if i == j:
                    continue
                ll, lv = np.exp(0.1 + 0.25 + a[i] + d[j]), np.exp(0.1 + a[j] + d[i])
                filas.append(dict(fecha=dia, local_id=ids[i], visita_id=ids[j], neutral=False,
                                  gl90=rng.poisson(ll), gv90=rng.poisson(lv), competicion="AAA"))
                dia += pd.Timedelta(days=1)
    return pd.DataFrame(filas)


def test_bloque_cov_y_cholesky():
    df = _partidos()
    p = DC.ajustar(df, df["fecha"].max() + pd.Timedelta(days=1), DC.ConfigDC())
    ids = ["e1", "e3", "e5"]
    orden, B = EX.bloque_cov(p, ids, [])
    assert orden == ["c", "h", "a:e1", "d:e1", "a:e3", "d:e3", "a:e5", "d:e5"]
    assert np.allclose(B, B.T)
    assert np.linalg.eigvalsh(B).min() > 0
    L = EX.cholesky(B)
    assert [len(f) for f in L] == list(range(1, len(orden) + 1))
    M = np.zeros_like(B)
    for i, f in enumerate(L):
        M[i, :len(f)] = f
    assert np.allclose(M @ M.T, B, atol=1e-9)


@pytest.mark.parametrize("ruta", ["public/data/params_ucl.json",
                                  "public/data/backtest/params_ucl_2024-25.json",
                                  "public/data/backtest/params_ucl_2025-26.json"])
def test_contrato_params_ucl(ruta):
    f = RAIZ / ruta
    if not f.exists():
        pytest.skip("sin exportar")
    d = json.loads(f.read_text(encoding="utf-8"), parse_constant=lambda x: pytest.fail(f"{x} en el JSON"))
    for k in ("version", "fecha_corte", "modelo", "c", "h", "rho", "gamma", "w_mercado", "ligas",
              "equipos", "cov", "lambdas_mercado", "prorroga_kappa", "penales"):
        assert k in d, k
    assert d["provisional"] is False
    assert len(d["equipos"]) == 36
    for i, e in d["equipos"].items():
        for k in ("nombre", "codigo", "colores", "liga", "a", "d", "elo", "coef_uefa"):
            assert k in e, (i, k)
        assert e["liga"] in d["ligas"]
    orden, L = d["cov"]["orden"], d["cov"]["L"]
    assert orden[:2] == ["c", "h"] and len(set(orden)) == len(orden)
    assert [len(f) for f in L] == list(range(1, len(orden) + 1))
    assert all(L[i][i] > 0 for i in range(len(L)))
