import numpy as np
import pandas as pd
import pytest

from simchamp.modelos import maher


def _liga_sintetica(n_equipos=16, vueltas=6, semilla=0):
    rng = np.random.default_rng(semilla)
    eq = [f"e{k:02d}" for k in range(n_equipos)]
    a = rng.normal(0, 0.3, n_equipos); a -= a.mean()
    d = rng.normal(0, 0.25, n_equipos); d -= d.mean()
    c, h = np.log(1.3), 0.25
    filas, dia = [], pd.Timestamp("2015-08-01")
    for _ in range(vueltas):
        for i in range(n_equipos):
            for j in range(n_equipos):
                if i != j:
                    ll, lv = np.exp(c + h + a[i] + d[j]), np.exp(c + a[j] + d[i])
                    filas.append(dict(fecha=dia, local_id=eq[i], visita_id=eq[j],
                                      gl90=rng.poisson(ll), gv90=rng.poisson(lv)))
                    dia += pd.Timedelta(hours=6)
    return pd.DataFrame(filas), dict(c=c, h=h, a=a, d=d, equipos=eq)


def test_gradiente_analitico_igual_a_diferencias_finitas():
    df, _ = _liga_sintetica(6, 1)
    eq = sorted(set(df.local_id))
    idx = {e: k for k, e in enumerate(eq)}
    il, iv = df.local_id.map(idx).to_numpy(), df.visita_id.map(idx).to_numpy()
    x, y = df.gl90.to_numpy(float), df.gv90.to_numpy(float)
    th = np.random.default_rng(1).normal(0, 0.2, 2 + 2 * len(eq))
    f, g = maher.neg_loglik(th, il, iv, x, y, len(eq))
    num = np.empty_like(th)
    for k in range(len(th)):
        e = np.zeros_like(th); e[k] = 1e-6
        num[k] = (maher.neg_loglik(th + e, il, iv, x, y, len(eq))[0]
                  - maher.neg_loglik(th - e, il, iv, x, y, len(eq))[0]) / 2e-6
    np.testing.assert_allclose(g, num, rtol=1e-6, atol=1e-6)


def test_recupera_parametros_y_centra():
    df, real = _liga_sintetica(16, 12)
    p = maher.ajustar(df)
    assert p.a.sum() == pytest.approx(0, abs=1e-10) and p.d.sum() == pytest.approx(0, abs=1e-10)
    assert p.h == pytest.approx(real["h"], abs=0.05)
    assert p.c == pytest.approx(real["c"], abs=0.05)
    orden = [p.equipos.index(e) for e in real["equipos"]]
    assert np.corrcoef(p.a[orden], real["a"])[0, 1] > 0.9
    assert np.corrcoef(p.d[orden], real["d"])[0, 1] > 0.85


def test_equipo_desconocido_es_promedio():
    df, _ = _liga_sintetica(6, 2)
    p = maher.ajustar(df)
    ll, lv = maher.lambdas(p, ["nuevo"], ["otro"])
    assert ll[0] == pytest.approx(np.exp(p.c + p.h)) and lv[0] == pytest.approx(np.exp(p.c))


def test_arranque_en_caliente_da_lo_mismo():
    df, _ = _liga_sintetica(10, 4)
    p1 = maher.ajustar(df)
    p2 = maher.ajustar(df, inicial=maher.ajustar(df.iloc[: len(df) // 2]))
    np.testing.assert_allclose(p1.a, p2.a, atol=1e-5)
    assert p1.c == pytest.approx(p2.c, abs=1e-6)


def test_min_partidos_excluye_equipos_con_pocos_datos():
    df, _ = _liga_sintetica(6, 2)
    extra = pd.DataFrame([dict(fecha=df.fecha.max(), local_id="raro", visita_id="e00", gl90=0, gv90=0)])
    f = maher.filtrar_min_partidos(pd.concat([df, extra]), 5)
    assert "raro" not in set(f.local_id) and len(f) == len(df)
