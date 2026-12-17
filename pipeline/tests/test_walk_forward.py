import numpy as np
import pandas as pd
import pytest

from simchamp.evaluacion import walk_forward as WF


def _datos(semilla=0):
    """Liga diaria sintética + un partido 'UCL' cada martes entre los mismos equipos."""
    rng = np.random.default_rng(semilla)
    eq = [f"e{k}" for k in range(8)]
    filas = []
    for k, dia in enumerate(pd.date_range("2015-01-01", "2017-06-30", freq="D")):
        i, j = rng.choice(8, 2, replace=False)
        comp = "UCL" if dia.weekday() == 1 else "ENG"
        temp = f"{dia.year if dia.month >= 7 else dia.year - 1}-{str((dia.year if dia.month >= 7 else dia.year - 1) + 1)[2:]}"
        filas.append(dict(id_partido=f"{dia:%Y%m%d}-{eq[i]}-{eq[j]}", fecha=dia, competicion=comp,
                          temporada=temp, fase="liga", jornada=np.nan, pierna=0, local_id=eq[i],
                          visita_id=eq[j], neutral=False, estado="jugado",
                          gl90=int(rng.poisson(1.5)), gv90=int(rng.poisson(1.1)),
                          cuota_l=np.nan, cuota_e=np.nan, cuota_v=np.nan, cuota_over25=np.nan,
                          cuota_under25=np.nan, casa_cuota=None))
    df = pd.DataFrame(filas)
    df["gl90"] = df["gl90"].astype("Int64"); df["gv90"] = df["gv90"].astype("Int64")
    return df


def test_origenes_son_lunes_de_semanas_ucl():
    df = _datos()
    o = WF.origenes(df, ["2016-17"])
    assert all(t.weekday() == 0 and t == t.normalize() for t in o)
    assert len(o) == df[(df.competicion == "UCL") & (df.temporada == "2016-17")].shape[0]


class _Espia:
    """Modelo trivial que registra lo que ve y verifica que no recibe goles del objetivo."""
    nombre = "espia"

    def __init__(self):
        self.vistos = []

    def config(self):
        return {}

    def ajustar(self, train, origen, ctx):
        assert train["fecha"].max() < origen
        media = train["gl90"].astype(float).mean()

        def pred(obj):
            assert "gl90" not in obj.columns and "estado" not in obj.columns
            assert (obj["fecha"] >= origen).all()
            self.vistos.append(origen)
            n = len(obj)
            return pd.DataFrame(dict(p_l=[0.45] * n, p_e=[0.27] * n, p_v=[0.28] * n,
                                     lambda_l=[media] * n, lambda_v=[1.0] * n), index=obj.index)
        return pred


def test_sin_fuga_el_futuro_no_cambia_el_pasado():
    """Perturbar todos los resultados desde t0 no puede cambiar ninguna predicción con origen ≤ t0."""
    from simchamp.modelos.maher import Maher

    df = _datos()
    temps = ["2016-17"]
    t0 = WF.origenes(df, temps)[20]
    a = WF.correr(Maher(ventana_dias=365), df, temps, WF.Contexto(), verbose=False)
    df2 = df.copy()
    fut = df2["fecha"] >= t0
    df2.loc[fut, "gl90"] = df2.loc[fut, "gl90"] + 3
    b = WF.correr(Maher(ventana_dias=365), df2, temps, WF.Contexto(), verbose=False)
    pa, pb = a[a.origen <= t0], b[b.origen <= t0]
    np.testing.assert_allclose(pa[WF.COLS_PRED].to_numpy(), pb[WF.COLS_PRED].to_numpy(), rtol=0, atol=1e-9)
    assert not np.allclose(a[a.origen > t0]["lambda_l"], b[b.origen > t0]["lambda_l"])


def test_el_predictor_no_ve_goles_y_objetivo_semanal():
    df = _datos()
    esp = _Espia()
    out = WF.correr(esp, df, ["2016-17"], WF.Contexto(), verbose=False)
    assert ((out["fecha"] - out["origen"]).dt.days.between(0, 6)).all()
    assert set(out["resultado"]) <= {0, 1, 2}


def test_elo_congelado_en_el_origen():
    hist = pd.DataFrame(dict(fecha=pd.to_datetime(["2016-01-01", "2016-01-05", "2016-01-11"]),
                             equipo=["x", "x", "x"], elo_pre=[1500, 1510, 1520],
                             elo_post=[1510.0, 1520.0, 1530.0], competicion=["ENG"] * 3))
    ctx = WF.Contexto(elo_hist=hist)
    assert ctx.elo(pd.Timestamp("2016-01-11"))["x"] == 1520.0  # el partido del mismo día no cuenta


def test_holdout_exige_confirmacion():
    with pytest.raises(SystemExit):
        WF.main(["--modelo", "maher", "--split", "holdout"])


def test_holdout_exige_arbol_limpio(monkeypatch):
    """Con cambios sin commit (fuera de docs/) el holdout no corre, ni el walk-forward ni la mezcla."""
    from simchamp.modelos import mercado as MK

    monkeypatch.setattr(WF, "cambios_sin_commit", lambda: ["pipeline/simchamp/modelos/maher.py"])
    with pytest.raises(SystemExit, match="árbol limpio"):
        WF.main(["--modelo", "maher", "--split", "holdout", "--confirmar-holdout"])
    with pytest.raises(SystemExit, match="árbol limpio"):
        MK.main(["--base", "maher", "--split", "holdout", "--w", "0.3", "--confirmar-holdout"])


def test_cambios_sin_commit_ignora_docs():
    """docs/ no cuenta (la corrida escribe ahí); la lista sale de git status."""
    assert all(not r.startswith("docs/") for r in WF.cambios_sin_commit())
