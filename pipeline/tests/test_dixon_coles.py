import math

import numpy as np
import pandas as pd
import pytest

from simchamp.evaluacion import walk_forward as WF
from simchamp.modelos import dixon_coles as DC
from simchamp.modelos import maher
from simchamp.modelos import matriz as MZ
from simchamp.ratings import elo as ELO


def _muestrear(lam_l, lam_v, rho, rng):
    """Marcador (x, y) muestreado de la matriz Dixon-Coles de cada partido."""
    m = MZ.matriz(lam_l, lam_v, rho).reshape(len(lam_l), -1)
    u = rng.random(len(lam_l))
    k = (m.cumsum(axis=1) < u[:, None]).sum(axis=1)
    k = np.minimum(k, m.shape[1] - 1)
    return k // 11, k % 11


def _mundo(n_ligas=3, por_liga=8, temporadas=3, uefa=60, semilla=0, rho=-0.08, gamma=0.25,
           h=0.27, neutral=0.08):
    """Ligas sintéticas + partidos 'UEFA' entre ligas, con Elo que varía en el tiempo.

    Devuelve (partidos, verdad, elo_l, elo_v): el Elo es una covariable exógena conocida antes
    de cada partido (camina al azar), así γ se identifica por la variación dentro de cada equipo.
    """
    rng = np.random.default_rng(semilla)
    eq = [f"l{l}e{k}" for l in range(n_ligas) for k in range(por_liga)]
    liga = {e: f"L{e[1]}" for e in eq}
    n = len(eq)
    a = rng.normal(0, 0.25, n); a -= a.mean()
    d = rng.normal(0, 0.2, n); d -= d.mean()
    dl = np.linspace(-0.3, 0.3, n_ligas); dl -= dl.mean()
    lig = np.array([int(e[1]) for e in eq])
    c = math.log(1.25)
    elo0 = 1500 + rng.normal(0, 60, n)
    elo = elo0.copy()
    filas, dia = [], pd.Timestamp("2014-08-01")
    for t in range(temporadas):
        pares = [(i, j, f"L{lig[i]}", False) for i in range(n) for j in range(n)
                 if i != j and lig[i] == lig[j]]
        for _ in range(uefa):
            i, j = rng.choice(n, 2, replace=False)
            while lig[i] == lig[j]:
                i, j = rng.choice(n, 2, replace=False)
            pares.append((i, j, "UCL", bool(rng.random() < neutral)))
        rng.shuffle(pares)
        for i, j, comp, neu in pares:
            for k in (i, j):  # el Elo de los dos equipos se mueve (paseo con reversión a su media)
                elo[k] = elo0[k] + 0.97 * (elo[k] - elo0[k]) + rng.normal(0, 10)
            de = (elo[i] - elo[j]) / 100
            el = c + h * (not neu) + a[i] + d[j] + dl[lig[i]] - dl[lig[j]] + gamma * de
            ev = c + a[j] + d[i] + dl[lig[j]] - dl[lig[i]] - gamma * de
            filas.append(dict(fecha=dia, competicion=comp, local_id=eq[i], visita_id=eq[j],
                              neutral=neu, lam_l=math.exp(el), lam_v=math.exp(ev),
                              elo_l=elo[i], elo_v=elo[j], temporada=f"{2014 + t}-{15 + t}"))
            dia += pd.Timedelta(hours=8)
    df = pd.DataFrame(filas)
    x, y = _muestrear(df.lam_l.to_numpy(), df.lam_v.to_numpy(), rho, rng)
    df["gl90"], df["gv90"] = x, y
    verdad = dict(c=c, h=h, rho=rho, gamma=gamma, a=dict(zip(eq, a)), d=dict(zip(eq, d)),
                  delta=dict(zip([f"L{l}" for l in range(n_ligas)], dl)), liga=liga)
    return df, verdad


def _todo(**kw):
    base = dict(vida_media=400, kappa_a=0.5, kappa_d=0.7, kappa_l=0.3, rho=True, neutral=True,
                liga=True, elo=True)
    base.update(kw)
    return DC.ConfigDC(**base)


def test_gradiente_analitico_igual_a_diferencias_finitas():
    df, v = _mundo(2, 5, 1, uefa=30, semilla=3)
    cfg = _todo()
    D = DC.preparar(df, df.fecha.max() + pd.Timedelta(days=1), cfg, v["liga"], df.elo_l, df.elo_v)
    rng = np.random.default_rng(1)
    th = rng.normal(0, 0.15, 4 + 2 * D.n_eq + D.n_lig)
    th[3] = -0.05  # ρ dentro de la región τ > 0
    f, g = DC.neg_loglik(th, D, cfg)
    num = np.empty_like(th)
    for k in range(len(th)):
        e = np.zeros_like(th); e[k] = 1e-6
        num[k] = (DC.neg_loglik(th + e, D, cfg)[0] - DC.neg_loglik(th - e, D, cfg)[0]) / 2e-6
    np.testing.assert_allclose(g, num, rtol=1e-6, atol=1e-6)


def test_todo_apagado_reproduce_maher():
    df, _ = _mundo(2, 6, 2, semilla=5)
    pm = maher.ajustar(df)
    pd_ = DC.ajustar(df, df.fecha.max() + pd.Timedelta(days=1))
    assert pd_.equipos == pm.equipos
    assert pd_.c == pytest.approx(pm.c, abs=1e-6) and pd_.h == pytest.approx(pm.h, abs=1e-6)
    np.testing.assert_allclose(pd_.a, pm.a, atol=1e-5)
    np.testing.assert_allclose(pd_.d, pm.d, atol=1e-5)
    assert pd_.rho == 0 and pd_.gamma == 0


def test_adaptador_apagado_reproduce_maher_en_walk_forward():
    df, _ = _mundo(2, 6, 3, semilla=6)
    df["id_partido"] = [f"p{k}" for k in range(len(df))]
    df["estado"], df["fase"], df["jornada"], df["pierna"] = "jugado", "liga", np.nan, 0
    for c in ["cuota_l", "cuota_e", "cuota_v", "cuota_over25", "cuota_under25"]:
        df[c] = np.nan
    df["casa_cuota"] = None
    temps = ["2016-17"]
    a = WF.correr(maher.Maher(ventana_dias=1825, min_partidos=5), df, temps, WF.Contexto(), verbose=False)
    b = WF.correr(DC.DixonColes(), df, temps, WF.Contexto(), verbose=False)
    np.testing.assert_allclose(a[WF.COLS_PRED].to_numpy(), b[WF.COLS_PRED].to_numpy(), atol=1e-6)


def test_recupera_parametros_con_todo_activo():
    df, v = _mundo(3, 10, 4, uefa=300, semilla=11)
    cfg = DC.ConfigDC(rho=True, neutral=True, liga=True, elo=True, kappa_a=0.01, kappa_d=0.01, kappa_l=0.01)
    p = DC.ajustar(df, df.fecha.max() + pd.Timedelta(days=1), cfg, v["liga"], df.elo_l, df.elo_v)
    assert p.convergio
    assert p.h == pytest.approx(v["h"], abs=0.05)
    assert p.c == pytest.approx(v["c"], abs=0.06)
    assert p.rho == pytest.approx(v["rho"], abs=0.06)
    assert p.gamma == pytest.approx(v["gamma"], abs=0.08)
    # δ_L solo se identifica junto con la media de a y d de su liga: (a_i + k, d_i − k, δ_L − k)
    # da la misma verosimilitud para todos los i de la liga L (el ridge decide el reparto). Lo
    # identificado es la fuerza de liga en ataque A_L = media(a) + δ_L y en defensa D_L = media(d) − δ_L.
    dl = p.delta_de()
    for liga in sorted(v["delta"]):
        miembros = [e for e in p.equipos if v["liga"][e] == liga]
        idx = [p.equipos.index(e) for e in miembros]
        A = p.a[idx].mean() + dl[liga]
        D = p.d[idx].mean() - dl[liga]
        A_v = np.mean([v["a"][e] for e in miembros]) + v["delta"][liga]
        D_v = np.mean([v["d"][e] for e in miembros]) - v["delta"][liga]
        assert A == pytest.approx(A_v, abs=0.08) and D == pytest.approx(D_v, abs=0.08)
    ar = np.array([v["a"][e] for e in p.equipos])
    assert np.corrcoef(p.a, ar)[0, 1] > 0.9


def test_cotas_de_rho_dejan_tau_positivo_en_las_4_celdas():
    df, v = _mundo(2, 8, 2, semilla=2, rho=-0.15)
    cfg = DC.ConfigDC(rho=True)
    p = DC.ajustar(df, df.fecha.max() + pd.Timedelta(days=1), cfg)
    ll, lv = DC.lambdas(p, df.local_id, df.visita_id)
    lo, hi = MZ.cotas_rho(ll, lv)
    assert (lo < p.rho).all() and (p.rho < hi).all()
    assert (MZ.matriz(ll, lv, DC.rho_valido(p, ll, lv)) >= 0).all()


def test_equipo_sin_datos_usa_delta_de_su_liga():
    df, v = _mundo(2, 6, 2, uefa=80, semilla=4)
    cfg = DC.ConfigDC(liga=True, kappa_a=1.0, kappa_d=1.0, kappa_l=0.1)
    p = DC.ajustar(df, df.fecha.max() + pd.Timedelta(days=1), cfg, v["liga"])
    dl = p.delta_de()
    ll, lv = DC.lambdas(p, ["nuevo"], ["otro"], liga_equipo={"nuevo": "L0", "otro": "L1"})
    assert ll[0] == pytest.approx(math.exp(p.c + p.h + dl["L0"] - dl["L1"]))
    assert lv[0] == pytest.approx(math.exp(p.c + dl["L1"] - dl["L0"]))
    ll, lv = DC.lambdas(p, ["nuevo"], ["otro"])  # liga desconocida → δ = 0
    assert ll[0] == pytest.approx(math.exp(p.c + p.h)) and lv[0] == pytest.approx(math.exp(p.c))


def test_hessiano_igual_al_analitico_sin_rho():
    df, v = _mundo(2, 4, 1, uefa=20, semilla=8)
    cfg = _todo(rho=False)
    p = DC.ajustar(df, df.fecha.max() + pd.Timedelta(days=1), cfg, v["liga"], df.elo_l, df.elo_v)
    H, nombres = DC.hessiano(p)
    D, th = p._datos, p._theta
    el, ev = DC._eta(th, D, cfg)
    ll, lv = np.exp(el), np.exp(ev)
    pos = {nm: k for k, nm in enumerate(nombres)}
    zl = np.zeros((len(D.x), len(nombres)))
    zv = np.zeros_like(zl)
    for k in range(len(D.x)):
        i, j = D.equipos[D.il[k]], D.equipos[D.iv[k]]
        zl[k, pos["c"]] = zv[k, pos["c"]] = 1
        zl[k, pos["h"]] = 1 - D.n[k]
        zl[k, pos["gamma"]], zv[k, pos["gamma"]] = D.de[k], -D.de[k]
        zl[k, pos[f"a:{i}"]] += 1; zl[k, pos[f"d:{j}"]] += 1
        zv[k, pos[f"a:{j}"]] += 1; zv[k, pos[f"d:{i}"]] += 1
        li, lj = D.ligas[D.li[k]], D.ligas[D.lj[k]]
        zl[k, pos[f"l:{li}"]] += 1; zl[k, pos[f"l:{lj}"]] -= 1
        zv[k, pos[f"l:{lj}"]] += 1; zv[k, pos[f"l:{li}"]] -= 1
    Ha = (zl * (D.w * ll)[:, None]).T @ zl + (zv * (D.w * lv)[:, None]).T @ zv
    for nm, k in pos.items():
        kap = {"a": cfg.kappa_a, "d": cfg.kappa_d, "l": cfg.kappa_l}.get(nm[0]) if ":" in nm else None
        if kap is not None:
            Ha[k, k] += 2 * (kap + cfg.eps)
    np.testing.assert_allclose(H, Ha, rtol=1e-5, atol=1e-5)


def test_covarianza_de_laplace_coincide_con_montecarlo():
    """La sd de Laplace ≈ la dispersión real de θ̂ al re-simular los datos (MLE sin ridge)."""
    rng = np.random.default_rng(21)
    eq = [f"e{k}" for k in range(8)]
    a = rng.normal(0, 0.25, 8); a -= a.mean()
    d = rng.normal(0, 0.2, 8); d -= d.mean()
    c, h, rho = math.log(1.3), 0.3, -0.1
    pares = [(i, j) for _ in range(6) for i in range(8) for j in range(8) if i != j]
    il, iv = np.array([p[0] for p in pares]), np.array([p[1] for p in pares])
    lam_l, lam_v = np.exp(c + h + a[il] + d[iv]), np.exp(c + a[iv] + d[il])
    cfg = DC.ConfigDC(rho=True)
    base = pd.DataFrame(dict(fecha=pd.Timestamp("2020-01-01"), local_id=[eq[i] for i in il],
                             visita_id=[eq[j] for j in iv]))
    est, sds = [], []
    for r in range(60):
        x, y = _muestrear(lam_l, lam_v, rho, rng)
        p = DC.ajustar(base.assign(gl90=x, gv90=y), "2020-02-01", cfg)
        S, nombres = DC.covarianza(p)
        est.append([p.c, p.h, p.rho, p.a[0], p.d[0]])
        pos = {n: k for k, n in enumerate(nombres)}
        sds.append(np.sqrt(np.diag(S)[[pos["c"], pos["h"], pos["rho"], pos["a:e0"], pos["d:e0"]]]))
    emp = np.std(est, axis=0, ddof=1)
    lap = np.mean(sds, axis=0)
    np.testing.assert_allclose(lap / emp, 1.0, atol=0.3)


def _df_wf(semilla=0):
    df, v = _mundo(2, 6, 3, uefa=40, semilla=semilla)
    df["id_partido"] = [f"p{k}" for k in range(len(df))]
    df["estado"], df["fase"], df["jornada"], df["pierna"] = "jugado", "liga", np.nan, 0
    for c in ["cuota_l", "cuota_e", "cuota_v", "cuota_over25", "cuota_under25"]:
        df[c] = np.nan
    df["casa_cuota"] = None
    df["gl90"] = df["gl90"].astype("Int64"); df["gv90"] = df["gv90"].astype("Int64")
    return df.drop(columns=["lam_l", "lam_v", "elo_l", "elo_v"]), v["liga"]


def test_sin_fuga_con_elo_el_futuro_no_cambia_el_pasado():
    """Con ΔElo: perturbar los resultados desde t0 (y por lo tanto el Elo futuro) no cambia nada
    con origen ≤ t0; el Elo de entrenamiento es el previo a cada partido y el de predicción el del origen."""
    df, liga = _df_wf(9)
    temps = ["2016-17"]
    t0 = WF.origenes(df, temps)[len(WF.origenes(df, temps)) // 2]

    def correr(datos):
        hist, _ = ELO.calcular(datos, liga)
        ctx = WF.Contexto(elo_hist=hist, liga_equipo=liga)
        m = DC.DixonColes(vida_media=300, kappa=1.0, rho=True, neutral=True, liga=True, elo=True,
                          kappa_l=0.5)
        return WF.correr(m, datos, temps, ctx, verbose=False)

    a = correr(df)
    df2 = df.copy()
    fut = df2["fecha"] >= t0
    df2.loc[fut, "gl90"] = df2.loc[fut, "gl90"] + 2
    b = correr(df2)
    pa, pb = a[a.origen <= t0], b[b.origen <= t0]
    np.testing.assert_allclose(pa[WF.COLS_PRED].to_numpy(), pb[WF.COLS_PRED].to_numpy(), rtol=0, atol=1e-9)
    assert not np.allclose(a[a.origen > t0]["lambda_l"], b[b.origen > t0]["lambda_l"])


def test_elo_previo_es_el_elo_pre_de_cada_partido():
    hist = pd.DataFrame(dict(fecha=pd.to_datetime(["2016-01-01", "2016-01-01", "2016-01-05", "2016-01-05"]),
                             equipo=["x", "y", "x", "y"], elo_pre=[1500.0, 1480.0, 1510.0, 1470.0],
                             elo_post=[1510.0, 1470.0, 1505.0, 1475.0], competicion=["ENG"] * 4))
    ctx = WF.Contexto(elo_hist=hist)
    part = pd.DataFrame(dict(fecha=pd.to_datetime(["2016-01-05"]), local_id=["y"], visita_id=["x"],
                             competicion=["ENG"]))
    el, ev = ctx.elo_previo(part)
    assert el[0] == 1470.0 and ev[0] == 1510.0


def test_predictor_devuelve_columnas_y_probabilidades_validas():
    df, liga = _df_wf(13)
    hist, _ = ELO.calcular(df, liga)
    ctx = WF.Contexto(elo_hist=hist, liga_equipo=liga)
    m = DC.DixonColes(vida_media=365, kappa=2, rho=True, neutral=True, liga=True, elo=True, kappa_l=1)
    t = df.fecha.iloc[len(df) // 2].normalize()
    pred = m.ajustar(df[df.fecha < t], t, ctx)(df[df.fecha >= t].drop(columns=["gl90", "gv90"]).head(30))
    assert set(WF.COLS_PRED) <= set(pred.columns)
    np.testing.assert_allclose(pred[["p_l", "p_e", "p_v"]].sum(axis=1), 1.0, atol=1e-12)
    assert (pred[["p_l", "p_e", "p_v"]] > 0).all().all()
