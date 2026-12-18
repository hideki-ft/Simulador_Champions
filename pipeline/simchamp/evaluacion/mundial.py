"""Walk-forward de selecciones: Dixon-Coles internacional en torneos — PLAN Fase 3b, MODELO §3 y §8.

Mismas piezas que en clubes (dixon_coles.py), con dos cambios de datos:
  - la localía h solo se suma cuando el local juega en su país (neutral = False en martj42);
  - la "liga" de cada selección es su confederación (δ por confederación) y el Elo es el de
    selecciones (ratings/elo_selecciones.py).

Protocolo sin fuga (regla 2 de CLAUDE.md):
  - TUNING (se eligen hiperparámetros): fases finales continentales 2014 → 2025 (Euro, Copa
    América, Copa Africana, Copa Asiática, Copa Oro, Copa de Oceanía; categoría CONT).
  - VALIDACIÓN (nunca para elegir hiperparámetros del modelo de partido): Mundiales 2018, 2022 y
    2026, por separado. Única excepción, pre-registrada en docs/decisiones.md: K_sim de la racha
    (MODELO §7.6) se elige con el TRPS de los Mundiales 2018 y 2022; con γ = 0 no cambió nada.
  Un origen por día con partidos objetivo: se ajusta con los partidos de fecha < ese día (entre
  miembros FIFA y con 90' fiable) y se pronostican los de ese día.

Uso:
    python -m simchamp.evaluacion.mundial --conjunto tuning --param neutral=true [--param ...]
    python -m simchamp.evaluacion.mundial --conjunto mundial2018 --param ...
    python -m simchamp.evaluacion.mundial --reporte --conjunto tuning --referencia <etq> --modelos <etq> ...
    python -m simchamp.evaluacion.mundial --conjunto mundial2026 --stats-v1 <selecciones_mundial2026.json>
    python -m simchamp.evaluacion.mundial --metricas      # public/data/backtest/metricas_selecciones.json
    python -m simchamp.evaluacion.mundial --prior-envivo  # data/interim/prior_envivo.parquet (MODELO §6)
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd

from simchamp.evaluacion import metricas
from simchamp.evaluacion.walk_forward import Contexto, _valor, etiqueta
from simchamp.ingesta.internacional import INTERIM, RAIZ, cargar_selecciones
from simchamp.modelos import dixon_coles as DC

PREDS = INTERIM / "preds_int"
CONJUNTOS = {
    "tuning": dict(competicion="CONT", desde="2014-01-01", hasta="2025-12-31"),
    "mundial2018": dict(competicion="MUN", desde="2018-01-01", hasta="2018-12-31"),
    "mundial2022": dict(competicion="MUN", desde="2022-01-01", hasta="2022-12-31"),
    "mundial2026": dict(competicion="MUN", desde="2026-01-01", hasta="2026-12-31"),
}
POR_DEFECTO = dict(ventana_dias=1461, min_partidos=5)  # 4 años: un ciclo mundialista


def cargar_partidos() -> pd.DataFrame:
    """Partidos jugados entre miembros FIFA con marcador a 90' fiable (los que entran al ajuste)."""
    df = pd.read_parquet(INTERIM / "internacional.parquet")
    ok = ((df["estado"] == "jugado") & df["gl90"].notna() & df["gv90"].notna() & df["fiable_90"]
          & ~df["local_id"].str.startswith("x-") & ~df["visita_id"].str.startswith("x-"))
    return df[ok].sort_values(["fecha", "id_partido"], kind="stable").reset_index(drop=True)


def contexto() -> Contexto:
    """Elo de selecciones + confederación de cada selección (la "liga" del δ)."""
    sel = cargar_selecciones()
    return Contexto(elo_hist=pd.read_parquet(INTERIM / "elo_selecciones.parquet"),
                    liga_equipo=dict(zip(sel["id"], sel["confederacion"])))


def objetivo(df: pd.DataFrame, conjunto: str) -> pd.DataFrame:
    c = CONJUNTOS[conjunto]
    m = (df["competicion"] == c["competicion"]) & df["fecha"].between(c["desde"], c["hasta"])
    return df[m]


def modelo(params: dict) -> DC.DixonColes:
    return DC.DixonColes(**{**POR_DEFECTO, **params})


def correr(params: dict, conjunto: str, partidos: pd.DataFrame | None = None, ctx: Contexto | None = None,
           verbose: bool = True, congelado: bool = False) -> pd.DataFrame:
    """Una fila por partido objetivo: probabilidades congeladas en el origen (el día del partido).

    congelado=True: un solo origen, el primer día del conjunto (lo que se sabía al kickoff del
    torneo); todos los partidos se pronostican con ese ajuste, sin actualizar con los resultados.
    """
    partidos = cargar_partidos() if partidos is None else partidos
    ctx = contexto() if ctx is None else ctx
    m = modelo(params)
    obj = objetivo(partidos, conjunto)
    salida, t0 = [], time.time()
    dias = sorted(obj["fecha"].unique())
    if congelado:
        dias = dias[:1]
    for k, dia in enumerate(dias):
        t = pd.Timestamp(dia)
        pred = m.ajustar(partidos[partidos["fecha"] < t], t, ctx)
        o = obj if congelado else obj[obj["fecha"] == t]
        p = pred(o[["local_id", "visita_id", "neutral"]].copy())
        fila = o[["id_partido", "fecha", "torneo", "local_id", "visita_id", "neutral", "gl90", "gv90"]].copy()
        for c in ("p_l", "p_e", "p_v", "lambda_l", "lambda_v"):
            fila[c] = np.asarray(p[c], dtype=float)
        salida.append(fila)
        if verbose and (k % 50 == 0 or k == len(dias) - 1):
            print(f"  día {k + 1}/{len(dias)} {t.date()}  ({time.time() - t0:.0f} s)", flush=True)
    df = pd.concat(salida, ignore_index=True)
    df["resultado"] = metricas.resultado(df["gl90"].astype(int), df["gv90"].astype(int))
    return df


def ruta(etq: str, conjunto: str) -> Path:
    return PREDS / f"preds_{etq}_{conjunto}.parquet"


def resumen(df: pd.DataFrame) -> dict:
    p = df[["p_l", "p_e", "p_v"]].to_numpy()
    r = metricas.resumen(p, df["resultado"].to_numpy())
    r["goles_pred"] = float((df["lambda_l"] + df["lambda_v"]).mean())
    r["goles_real"] = float((df["gl90"] + df["gv90"]).astype(float).mean())
    return r


def comparar(etqs: list[str], conjunto: str, referencia: str) -> pd.DataFrame:
    """RPS con IC95, log-loss, Brier y ΔRPS pareado contra la referencia, sobre los mismos partidos."""
    preds = {e: pd.read_parquet(ruta(e, conjunto)).set_index("id_partido") for e in etqs}
    comunes = sorted(set.intersection(*(set(p.index) for p in preds.values())))
    filas = []
    ref = preds[referencia].loc[comunes]
    rps_ref = metricas.rps(ref[["p_l", "p_e", "p_v"]].to_numpy(), ref["resultado"].to_numpy())
    for e in etqs:
        d = preds[e].loc[comunes]
        r = resumen(d.reset_index())
        x = metricas.rps(d[["p_l", "p_e", "p_v"]].to_numpy(), d["resultado"].to_numpy())
        if e == referencia:
            dm, lo, hi, pdm = np.nan, np.nan, np.nan, np.nan
        else:
            dm, lo, hi = metricas.bootstrap_diferencia(x, rps_ref)
            pdm = metricas.diebold_mariano(x, rps_ref)[1]
        filas.append(dict(modelo=e, **r, d_rps=dm, d_lo=lo, d_hi=hi, p_dm=pdm))
    return pd.DataFrame(filas)


def tabla(t: pd.DataFrame, conjunto: str, referencia: str) -> str:
    lin = [f"| conjunto | modelo | n | RPS [IC95] | log-loss | Brier | goles pred/real | ΔRPS vs `{referencia}` [IC95] | p DM |",
           "|---|---|---|---|---|---|---|---|---|"]
    for _, x in t.iterrows():
        d = "—" if np.isnan(x["d_rps"]) else f"{x['d_rps']:+.4f} [{x['d_lo']:+.4f}, {x['d_hi']:+.4f}]"
        pdm = "—" if np.isnan(x["p_dm"]) else f"{x['p_dm']:.3g}"
        lin.append(f"| {conjunto} | `{x['modelo']}` | {x['n']} | {x['rps']:.4f} [{x['rps_lo']:.4f}, {x['rps_hi']:.4f}] | "
                   f"{x['log_loss']:.4f} | {x['brier']:.4f} | {x['goles_pred']:.2f}/{x['goles_real']:.2f} | {d} | {pdm} |")
    return "\n".join(lin)


# ---------------------------------------------------------------- motor v1 y bloque de metodología

ETQ_V1_MF = "motor_v1_mf"
SALIDA_METRICAS = RAIZ / "public" / "data" / "backtest" / "metricas_selecciones.json"
MODELOS_METRICAS = [  # (nombre en la web, etiqueta de preds, conjuntos)
    ("Maher internacional", "dc_int", ("mundial2018", "mundial2022", "mundial2026")),
    ("Dixon-Coles final (sede neutral + ρ)", "dc_int__neutral=True__rho=True", ("mundial2018", "mundial2022", "mundial2026")),
    ("Elo puro", "dc_int__elo=True__kappa=10000__neutral=True", ("mundial2018", "mundial2022", "mundial2026")),
    ("motor v1 (stats posiblemente posteriores; solo Mundial 2026)", ETQ_V1_MF, ("mundial2026",)),
]


def preds_motor_v1(stats: dict, conjunto: str = "mundial2026", media_xg: float | None = None) -> pd.DataFrame:
    """Línea base B en el Mundial: λ del v1 (modelos/motor_v1.py) con las 5 stats fijas de Mundial Fighter.

    λ_A = clip(exp(ln(mediaXg) + ln(max(0.1, tiros_arco_A·conversion_A)) + ln(max(0.1, tiros_conc_B)/4)
               + (pos_A/(pos_A + pos_B) − 0.5) + 0.20·[A anfitrión en su país] + racha_A), 0.1, 5)
    y el 1X2 sale del play90 del v1 (efecto marcador incluido). mediaXg: la que recomienda el archivo.
    """
    from simchamp.modelos import motor_v1 as V1
    st = {x["code"].lower(): x for x in stats["selecciones"]}
    mx = float(media_xg if media_xg is not None else stats["_meta"].get("media_xg_liga_recomendada", 1.25))
    o = objetivo(cargar_partidos(), conjunto)
    g = lambda col, eq: np.array([st[e][col] for e in eq], dtype=float)  # noqa: E731
    loc, vis = o["local_id"].to_numpy(), o["visita_id"].to_numpy()
    neu = o["neutral"].to_numpy(bool)
    pos_l, pos_v = g("posesion", loc), g("posesion", vis)
    lam_l = V1.lambda_glm(g("tiros_arco", loc) * g("conversion", loc), g("tiros_concedidos", vis),
                          np.ones(len(o), bool), neu, mx, pos_l / (pos_l + pos_v) - 0.5, g("racha", loc))
    lam_v = V1.lambda_glm(g("tiros_arco", vis) * g("conversion", vis), g("tiros_concedidos", loc),
                          np.zeros(len(o), bool), neu, mx, pos_v / (pos_l + pos_v) - 0.5, g("racha", vis))
    p, e_l, e_v = V1.prob_1x2(lam_l, lam_v)
    df = o[["id_partido", "fecha", "torneo", "local_id", "visita_id", "neutral", "gl90", "gv90"]].copy()
    df["p_l"], df["p_e"], df["p_v"] = p[:, 0], p[:, 1], p[:, 2]
    df["lambda_l"], df["lambda_v"] = e_l, e_v
    df["resultado"] = metricas.resultado(df["gl90"].astype(int), df["gv90"].astype(int))
    return df.reset_index(drop=True)


def _rps(df: pd.DataFrame) -> np.ndarray:
    return metricas.rps(df[["p_l", "p_e", "p_v"]].to_numpy(), df["resultado"].to_numpy())


def metricas_selecciones(modelos=MODELOS_METRICAS) -> dict:
    """Bloque `selecciones` de la página de metodología (esquemas.md §6): Mundiales 2018 + 2022 + 2026."""
    ref_nombre, ref_etq, ref_conj = modelos[0]
    ref = pd.concat([pd.read_parquet(ruta(ref_etq, c)) for c in ref_conj]).set_index("id_partido")
    salida = []
    for nombre, etq, conjs in modelos:
        d = pd.concat([pd.read_parquet(ruta(etq, c)) for c in conjs]).set_index("id_partido")
        r = d.join(ref[["p_l", "p_e", "p_v"]].add_suffix("_ref"), how="inner")
        x = _rps(r)
        res = metricas.resumen(r[["p_l", "p_e", "p_v"]].to_numpy(), r["resultado"].to_numpy())
        fila = dict(nombre=nombre, n=int(res["n"]), rps=round(res["rps"], 4),
                    rps_ic=[round(res["rps_lo"], 4), round(res["rps_hi"], 4)],
                    log_loss=round(res["log_loss"], 4),
                    log_loss_ic=[round(res["log_loss_lo"], 4), round(res["log_loss_hi"], 4)],
                    brier=round(res["brier"], 4), brier_ic=[round(res["brier_lo"], 4), round(res["brier_hi"], 4)],
                    delta_rps=None, delta_ic=None, dm_p=None)
        if etq != ref_etq:
            xr = metricas.rps(r[["p_l_ref", "p_e_ref", "p_v_ref"]].to_numpy(), r["resultado"].to_numpy())
            dm, lo, hi = metricas.bootstrap_diferencia(x, xr)
            fila.update(delta_rps=round(dm, 4), delta_ic=[round(lo, 4), round(hi, 4)],
                        dm_p=round(float(metricas.diebold_mariano(x, xr)[1]), 4))
        salida.append(fila)
    return {
        "descripcion": (
            "Validación fuera de muestra en los Mundiales 2018, 2022 y 2026 (232 partidos, marcador a 90'). "
            "Ninguno de estos partidos se usó para elegir hiperparámetros: el tuning fue con las fases finales "
            "continentales 2014-2025. Cada partido se pronostica con un ajuste hecho solo con partidos anteriores "
            "a ese día. ΔRPS: diferencia pareada contra Maher internacional en los mismos partidos, con IC95 "
            "bootstrap y p de Diebold-Mariano. El motor v1 usa las 5 estadísticas fijas del dataset de Mundial "
            "Fighter (selecciones_mundial2026.json), que se publicó después del Mundial 2026: pueden incluir "
            "información posterior a los partidos, así que su fila se evalúa solo en el Mundial 2026 y no es "
            "una comparación limpia. No hay fila de mercado: nuestras fuentes con licencia no tienen cuotas "
            "históricas de los Mundiales."),
        "n": int(len(ref)), "referencia_nombre": ref_nombre, "modelos": salida,
    }


# ---------------------------------------------------------------- prior pre-partido del modo en vivo

FINAL_INT = dict(neutral=True, rho=True)  # dc_int__neutral=True__rho=True (Fase 3b)


def prior_envivo(sb: pd.DataFrame, params: dict = FINAL_INT, partidos: pd.DataFrame | None = None,
                 ctx: Contexto | None = None) -> pd.DataFrame:
    """λ pre-partido del modelo final de selecciones para los partidos de StatsBomb (prior de MODELO §6).

    Cada partido se pronostica con un ajuste hecho solo con partidos de fecha < día del partido
    (congelado la víspera). Localía: la sede y el anfitrión salen de martj42 (neutral = False solo si
    el local juega en su país); si el anfitrión figura como visita en StatsBomb, se calcula con él de
    local y se devuelve en el orden de StatsBomb. sb: match_id, fecha, codigo_local, codigo_visita.
    """
    partidos = cargar_partidos() if partidos is None else partidos
    ctx = contexto() if ctx is None else ctx
    todos = pd.read_parquet(INTERIM / "internacional.parquet")
    idx: dict = {}
    for f, l, v, n in zip(todos["fecha"], todos["local_id"], todos["visita_id"], todos["neutral"]):
        idx.setdefault(frozenset((l, v)), []).append((f, l, bool(n)))
    m = modelo(params)
    filas = []
    for dia, g in sb.sort_values("fecha").groupby("fecha", sort=True):
        t = pd.Timestamp(dia)
        p, elo = m.ajustar_params(partidos[partidos["fecha"] < t], t, ctx)
        for _, x in g.iterrows():
            l, v = x["codigo_local"], x["codigo_visita"]
            cand = [(abs((f - t).days), loc, neu) for f, loc, neu in idx.get(frozenset((l, v)), [])]
            cand = [c for c in cand if c[0] <= 1]
            if not cand:
                raise ValueError(f"{x['match_id']} {l}-{v} {t.date()}: no está en internacional.parquet")
            _, loc, neu = min(cand)
            girar = (not neu) and loc == v  # el anfitrión es la visita de StatsBomb
            a, b = (v, l) if girar else (l, v)
            la, lb = DC.lambdas(p, pd.Series([a]), pd.Series([b]), np.array([float(neu)]), elo, ctx.liga_equipo)
            la, lb = float(la[0]), float(lb[0])
            filas.append(dict(match_id=int(x["match_id"]), lambda_l=lb if girar else la, lambda_v=la if girar else lb))
    return pd.DataFrame(filas)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--conjunto", choices=list(CONJUNTOS), default="mundial2026")
    ap.add_argument("--param", action="append", default=[], help="clave=valor de DixonColes")
    ap.add_argument("--reporte", action="store_true")
    ap.add_argument("--congelado", action="store_true", help="un solo ajuste al kickoff del torneo")
    ap.add_argument("--stats-v1", type=Path, help="selecciones_mundial2026.json de Mundial Fighter (línea base B)")
    ap.add_argument("--metricas", action="store_true", help="escribe public/data/backtest/metricas_selecciones.json")
    ap.add_argument("--prior-envivo", action="store_true",
                    help="data/interim/prior_envivo.parquet (λ pre-partido de los partidos de StatsBomb)")
    ap.add_argument("--referencia")
    ap.add_argument("--modelos", nargs="+")
    a = ap.parse_args(argv)
    if a.stats_v1:
        import json
        df = preds_motor_v1(json.loads(a.stats_v1.read_text(encoding="utf-8")), a.conjunto)
        PREDS.mkdir(parents=True, exist_ok=True)
        df.to_parquet(ruta(ETQ_V1_MF, a.conjunto), index=False)
        r = resumen(df)
        print(f"→ {ruta(ETQ_V1_MF, a.conjunto).name}: n={r['n']} RPS={r['rps']:.4f} [{r['rps_lo']:.4f}, {r['rps_hi']:.4f}]")
        return
    if a.prior_envivo:
        sb = pd.read_parquet(INTERIM / "statsbomb_partidos.parquet")
        pr = prior_envivo(sb)
        pr.to_parquet(INTERIM / "prior_envivo.parquet", index=False)
        print(f"→ data/interim/prior_envivo.parquet ({len(pr)} partidos; λ medio {pr['lambda_l'].mean():.3f} / "
              f"{pr['lambda_v'].mean():.3f}; goles reales {sb['gl90'].mean():.3f} / {sb['gv90'].mean():.3f})")
        return
    if a.metricas:
        import json
        bloque = metricas_selecciones()
        SALIDA_METRICAS.parent.mkdir(parents=True, exist_ok=True)
        SALIDA_METRICAS.write_text(json.dumps(bloque, ensure_ascii=False, indent=1, allow_nan=False), encoding="utf-8")
        for m in bloque["modelos"]:
            print(f"  {m['nombre']}: n={m['n']} RPS {m['rps']} {m['rps_ic']} Δ {m['delta_rps']} {m['delta_ic']} p {m['dm_p']}")
        print(f"→ {SALIDA_METRICAS}")
        return
    if a.reporte:
        print(tabla(comparar(a.modelos, a.conjunto, a.referencia or a.modelos[0]), a.conjunto,
                    a.referencia or a.modelos[0]))
        return
    params = {k: _valor(v) for k, v in (x.split("=", 1) for x in a.param)}
    etq = etiqueta("dc_int", params)
    t0 = time.time()
    df = correr(params, a.conjunto, congelado=a.congelado)
    if a.congelado:
        etq += "__congelado"
    PREDS.mkdir(parents=True, exist_ok=True)
    df.to_parquet(ruta(etq, a.conjunto), index=False)
    r = resumen(df)
    print(f"→ {ruta(etq, a.conjunto).name} ({len(df)} partidos, {time.time() - t0:.0f} s)\n"
          f"  {a.conjunto} n={r['n']}  RPS={r['rps']:.4f} [{r['rps_lo']:.4f}, {r['rps_hi']:.4f}]  "
          f"log-loss={r['log_loss']:.4f}  Brier={r['brier']:.4f}")


if __name__ == "__main__":
    main()
