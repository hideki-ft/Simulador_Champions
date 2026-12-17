"""Walk-forward de selecciones: Dixon-Coles internacional en torneos — PLAN Fase 3b, MODELO §3 y §8.

Mismas piezas que en clubes (dixon_coles.py), con dos cambios de datos:
  - la localía h solo se suma cuando el local juega en su país (neutral = False en martj42);
  - la "liga" de cada selección es su confederación (δ por confederación) y el Elo es el de
    selecciones (ratings/elo_selecciones.py).

Protocolo sin fuga (regla 2 de CLAUDE.md):
  - TUNING (se eligen hiperparámetros): fases finales continentales 2014 → 2025 (Euro, Copa
    América, Copa Africana, Copa Asiática, Copa Oro, Copa de Oceanía; categoría CONT).
  - VALIDACIÓN (nunca para elegir): Mundiales 2018, 2022 y 2026, por separado.
  Un origen por día con partidos objetivo: se ajusta con los partidos de fecha < ese día (entre
  miembros FIFA y con 90' fiable) y se pronostican los de ese día.

Uso:
    python -m simchamp.evaluacion.mundial --conjunto tuning --param neutral=true [--param ...]
    python -m simchamp.evaluacion.mundial --conjunto mundial2018 --param ...
    python -m simchamp.evaluacion.mundial --reporte --conjunto tuning --referencia <etq> --modelos <etq> ...
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd

from simchamp.evaluacion import metricas
from simchamp.evaluacion.walk_forward import Contexto, _valor, etiqueta
from simchamp.ingesta.internacional import INTERIM, cargar_selecciones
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


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--conjunto", choices=list(CONJUNTOS), required=True)
    ap.add_argument("--param", action="append", default=[], help="clave=valor de DixonColes")
    ap.add_argument("--reporte", action="store_true")
    ap.add_argument("--congelado", action="store_true", help="un solo ajuste al kickoff del torneo")
    ap.add_argument("--referencia")
    ap.add_argument("--modelos", nargs="+")
    a = ap.parse_args(argv)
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
