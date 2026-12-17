"""Exportador de metricas.json: estructura y coherencia con reporte.comparar."""

import numpy as np
import pandas as pd

from simchamp.exportar import metricas


def _preds(semilla: int, sesgo: float, n: int = 300) -> pd.DataFrame:
    rng = np.random.default_rng(semilla)
    res = rng.integers(0, 3, n)
    p = rng.dirichlet([2, 1.5, 2], n)
    p[np.arange(n), res] += sesgo  # el modelo con más sesgo hacia el resultado real es mejor
    p /= p.sum(1, keepdims=True)
    return pd.DataFrame(dict(id_partido=[f"m{i}" for i in range(n)], origen=pd.Timestamp("2022-01-03"),
                             competicion="UCL", p_l=p[:, 0], p_e=p[:, 1], p_v=p[:, 2], resultado=res,
                             lambda_l=1.4, lambda_v=1.1, gl90=1, gv90=1))


def test_bloque_estructura_y_referencia():
    preds = {"Malo": _preds(1, 0.0), "Bueno": _preds(1, 0.4)}
    b = metricas.bloque(preds, "UCL", "Malo")
    assert b["n"] == 300 and b["referencia_nombre"] == "Malo"
    por = {m["nombre"]: m for m in b["modelos"]}
    assert por["Malo"]["delta_rps"] is None
    bueno = por["Bueno"]
    assert bueno["rps_ic"][0] <= bueno["rps"] <= bueno["rps_ic"][1]
    assert bueno["delta_rps"] < 0 and bueno["delta_ic"][1] < 0  # mejora clara frente a la referencia
    assert 0 <= bueno["dm_p"] < 0.05


def test_bloque_vacio_si_no_hay_partidos():
    preds = {"X": _preds(2, 0.1).assign(competicion="ENG")}
    assert metricas.bloque(preds, "UCL", None) is None
