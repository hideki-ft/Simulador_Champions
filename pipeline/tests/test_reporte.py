import numpy as np
import pandas as pd

from simchamp.evaluacion import reporte as R


def _preds(p, comp, ids, res):
    n = len(ids)
    return pd.DataFrame(dict(id_partido=ids, origen=pd.Timestamp("2020-01-06"), competicion=comp,
                             p_l=[p[0]] * n, p_e=[p[1]] * n, p_v=[p[2]] * n, lambda_l=1.5, lambda_v=1.0,
                             gl90=[1 if r == 0 else 0 for r in res], gv90=[1 if r == 2 else 0 for r in res],
                             resultado=res))


def test_comparar_pareado_y_sobre_interseccion():
    ids = [f"m{k}" for k in range(200)]
    res = [0] * 100 + [1] * 50 + [2] * 50
    a = _preds((0.5, 0.25, 0.25), "UCL", ids, res)
    b = _preds((0.4, 0.3, 0.3), "UCL", ids, res)
    b.loc[:9, ["p_l", "p_e", "p_v"]] = np.nan  # b no predice 10 partidos → se comparan 190
    t = R.comparar({"a": a, "b": b}, "UCL", "a")
    assert set(t["n"]) == {190}
    fb = t[t.modelo == "b"].iloc[0]
    assert fb["d_lo"] <= fb["d_rps"] <= fb["d_hi"]
    md = R.tabla_markdown(t, "a")
    assert "| UCL | `b` | 190 |" in md


def test_mercado_sin_cuotas_en_ucl_se_omite():
    ids = [f"m{k}" for k in range(20)]
    a = _preds((0.5, 0.25, 0.25), "UCL", ids, [0] * 20)
    m = _preds((0.5, 0.25, 0.25), "UCL", ids, [0] * 20)
    m[["p_l", "p_e", "p_v"]] = np.nan
    t = R.comparar({"a": a, "mercado": m}, "UCL", "a")
    assert list(t["modelo"]) == ["a"]
