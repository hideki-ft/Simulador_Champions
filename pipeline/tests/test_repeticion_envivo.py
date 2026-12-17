"""Tests de simchamp.evaluacion.repeticion_envivo con datos sintéticos (sin StatsBomb)."""

import numpy as np
import pandas as pd
import pytest

from simchamp.evaluacion import repeticion_envivo as rep
from simchamp.modelos import en_vivo

LADOS = ("goles", "goles_penal", "tiros", "tiros_puerta", "tiros_area", "penales", "rojas", "xg_sb")


def _partido_ficticio():
    """Un partido: gol local en el minuto 10, gol visitante en el 50; 1T hasta 46:30 y 2T hasta 93:10."""
    partidos = pd.DataFrame([dict(match_id=1, torneo="mundial_2018", fecha=pd.Timestamp("2018-06-20"),
                                  codigo_local="rus", codigo_visita="ksa", gl90=1, gv90=1)])
    filas = []
    for periodo, minutos in ((1, range(0, 47)), (2, range(45, 94))):
        for m in minutos:
            fila = dict(match_id=1, periodo=periodo, minuto=m)
            for c in LADOS:
                fila[f"{c}_l"] = fila[f"{c}_v"] = 0.0
            fila["goles_l"] = float(periodo == 2 or m >= 10)
            fila["goles_v"] = float(periodo == 2 and m >= 50)
            filas.append(fila)
    return partidos, pd.DataFrame(filas)


def test_estados_toma_la_fila_del_reloj_correcta():
    partidos, minutos = _partido_ficticio()
    est = rep.estados(partidos, minutos).set_index("t")
    assert list(est.index) == list(rep.TIEMPOS)
    assert est.loc[0, ["goles_l", "goles_v"]].tolist() == [0, 0]
    assert est.loc[15, ["goles_l", "goles_v"]].tolist() == [1, 0] and est.loc[15, "periodo"] == "1T"
    assert est.loc[45, "periodo"] == "DES"                  # descanso: última fila del 1T
    assert est.loc[60, ["goles_l", "goles_v"]].tolist() == [1, 1] and est.loc[60, "periodo"] == "2T"
    assert est.loc[90, "minuto"] == 90.0
    assert (est["resultado"] == 1).all()                     # 1-1 a 90' → empate


def test_prior_desde_params_rechaza_fuga_y_aplica_formula():
    partidos, _ = _partido_ficticio()
    params = {"fecha_corte": "2018-06-20", "c": 0.1, "h": 0.3, "gamma": 0.05,
              "equipos": {"rus": {"a": 0.2, "d": -0.1, "elo": 1700}, "ksa": {"a": -0.3, "d": 0.2, "elo": 1500}}}
    with pytest.raises(ValueError, match="fuga"):
        rep.prior_desde_params(params, partidos)            # corte el mismo día del partido = fuga
    params["fecha_corte"] = "2018-06-13"
    ll, lv = rep.prior_desde_params(params, partidos)
    # Rusia es anfitrión del Mundial 2018: lleva la localía h; ΔE = 2
    assert ll[0] == pytest.approx(np.exp(0.1 + 0.3 + 0.2 + 0.2 + 0.05 * 2))
    assert lv[0] == pytest.approx(np.exp(0.1 - 0.3 - 0.1 - 0.05 * 2))


def test_escalar_marcador_extremos():
    base = en_vivo.PARAMS_DEFECTO["multMarcador"]
    assert rep.escalar_marcador(1.0) == {k: float(v) for k, v in base.items()}
    assert set(rep.escalar_marcador(0.0).values()) == {1.0}
