"""public/data/params_ucl.json con el modelo final de la Fase 3 — esquema de docs/esquemas.md §1.

Ajusta el Dixon-Coles final (el que dejó la ablación de docs/experimentos.md) con TODOS los
partidos jugados con fecha < fecha_corte (sin fuga) y exporta:
    c, h, ρ, γ (escalares), δ por liga, a y d de los 36 equipos del calendario, Elo al corte,
    cov.L = Cholesky inferior del bloque de Σ̂ = (−∇²ℓ)⁻¹ (c, h, a y d de los 36 y el δ de sus
    ligas si δ está activo), lambdas_mercado (§4.2) de los partidos pendientes con cuotas actuales.

Un equipo del calendario sin datos en el ajuste queda con a = d = 0 y, si hay ridge, entra en la
covarianza con la varianza de su prior 1/(2κ) (es lo que sabemos de él: nada más que el prior).

Uso:
    python -m simchamp.exportar.params                    # params_ucl.json + backtest 2024-25 y 2025-26
    python -m simchamp.exportar.params --cuotas ../data/interim/cuotas_actuales_ucl.parquet
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from simchamp.evaluacion.walk_forward import INTERIM, contexto_por_defecto, jugados
from simchamp.modelos import dixon_coles as DC
from simchamp.modelos import mercado as MK

RAIZ = Path(__file__).resolve().parents[3]
REF = RAIZ / "data" / "ref"
FIXTURES = RAIZ / "motor" / "tests" / "fixtures"
BACKTEST = RAIZ / "public" / "data" / "backtest"

# Modelo final elegido en la ablación (docs/experimentos.md, Fase 3): Maher + sede neutral (lo único
# que entró). w_mercado = 1.00 calibrado en ligas con cuota (tuning); solo actúa donde hay cuotas.
FINAL = dict(etiqueta="dixon_coles__neutral=True", params=dict(neutral=True), w_mercado=1.0)
# K del Elo de cada historial de data/interim (K liga, K UEFA): MODELO §2 y ablación de la Fase 3.
K_ELO = {"elo_diario": (20, 25), "elo_diario_kl20_ku30": (20, 30), "elo_diario_kl15_ku20": (15, 20),
         "elo_diario_kl30_ku35": (30, 35)}
DECIMALES = 10


def _r(x: float) -> float:
    return float(round(float(x), DECIMALES))


def _coef_uefa() -> dict[str, float]:
    ruta = REF / "coef_uefa_2026.csv"
    if not ruta.exists():
        return {}
    df = pd.read_csv(ruta)
    return dict(zip(df["id"], df["coef"].astype(float)))


def ajustar_final(corte: str, params_modelo: dict, partidos: pd.DataFrame | None = None, ctx=None):
    """(θ̂, Elo al corte, modelo) con los partidos jugados antes del corte."""
    partidos = partidos if partidos is not None else pd.read_parquet(INTERIM / "partidos.parquet")
    ctx = ctx or contexto_por_defecto()
    m = DC.DixonColes(**params_modelo)
    t = pd.Timestamp(corte)
    train = jugados(partidos)
    p, elo0 = m.ajustar_params(train[train["fecha"] < t], t, ctx)
    if not elo0:  # sin ΔElo en el modelo: igual se exporta el Elo (racha y penales, MODELO §7.4/§7.6)
        elo0 = m._contexto_elo(ctx).elo(t) if m.elo_hist != "elo_diario" else ctx.elo(t)
    return p, elo0, m, ctx


def bloque_cov(p: DC.ParamsDC, ids: list[str], ligas: list[str]) -> tuple[list[str], np.ndarray]:
    """Bloque de Σ̂ en el orden de esquemas.md: c, h, a:/d: de cada equipo, l: de cada liga."""
    S, nombres = DC.covarianza(p)
    pos = {n: k for k, n in enumerate(nombres)}
    cfg = p.config
    orden = ["c", "h"] + [f"{x}:{i}" for i in ids for x in ("a", "d")]
    if cfg.liga:
        orden += [f"l:{l}" for l in ligas]
    prior = {"a": cfg.kappa_a, "d": cfg.kappa_d, "l": cfg.kappa_l}
    orden = [n for n in orden if n in pos or prior.get(n[0], 0) > 0 and ":" in n]
    B = np.zeros((len(orden), len(orden)))
    dentro = [k for k, n in enumerate(orden) if n in pos]
    idx = [pos[orden[k]] for k in dentro]
    B[np.ix_(dentro, dentro)] = S[np.ix_(idx, idx)]
    for k, n in enumerate(orden):
        if n not in pos:  # sin datos: varianza del prior N(0, 1/(2κ))
            B[k, k] = 1.0 / (2.0 * prior[n[0]])
    return orden, 0.5 * (B + B.T)


def cholesky(B: np.ndarray) -> list[list[float]]:
    """Factor inferior L (B = L Lᵀ) como filas de largo creciente (fila i con i+1 elementos)."""
    try:
        L = np.linalg.cholesky(B)
    except np.linalg.LinAlgError:  # semidefinida por redondeo: mínimo jitter
        L = np.linalg.cholesky(B + np.eye(len(B)) * 1e-12 * np.trace(B) / len(B))
    return [[_r(v) for v in L[i, :i + 1]] for i in range(len(L))]


def lambdas_mercado(p: DC.ParamsDC, cal: dict, cuotas: pd.DataFrame | None, elo: dict,
                    liga_equipo: dict) -> dict[str, list[float]]:
    """λ implícitos (§4.2) de los partidos PENDIENTES del calendario que tienen cuotas actuales."""
    if cuotas is None or cuotas.empty:
        return {}
    pend = pd.DataFrame([x for x in cal["partidos"] if x["estado"] == "pendiente"])
    if pend.empty:
        return {}
    pend["fecha"] = pd.to_datetime(pend["fecha"])
    cu = cuotas.dropna(subset=["local_id", "visita_id"]).copy()
    cu["fecha"] = pd.to_datetime(cu["fecha"]).dt.normalize()
    df = pend.merge(cu, left_on=["local", "visita", "fecha"], right_on=["local_id", "visita_id", "fecha"])
    if df.empty:
        return {}
    ll, lv = DC.lambdas(p, df["local"], df["visita"], df["neutral"].astype(float), elo, liga_equipo)
    p1x2 = MK.potencia(df[["cuota_l", "cuota_e", "cuota_v"]].to_numpy(float))
    pov = MK.prob_over(df["cuota_over25"].to_numpy(float), df["cuota_under25"].to_numpy(float))
    ml, mv = MK.lambdas_implicitas(p1x2, pov, DC.rho_valido(p, ll, lv), ll, lv)
    return {i: [round(float(a), 4), round(float(b), 4)] for i, a, b in zip(df["id"], ml, mv)
            if np.isfinite(a) and np.isfinite(b)}


def construir(corte: str, cal: dict, final: dict = FINAL, cuotas: pd.DataFrame | None = None,
              partidos: pd.DataFrame | None = None, ctx=None) -> dict:
    p, elo, m, ctx = ajustar_final(corte, final["params"], partidos, ctx)
    liga_equipo = ctx.liga_equipo
    pres = pd.read_csv(REF / "presentacion_equipos.csv", dtype=str).set_index("id")
    coef = _coef_uefa()
    idx = p.indice()
    ids = sorted(e["id"] for e in cal["equipos"])
    info = {e["id"]: e for e in cal["equipos"]}
    ligas36 = sorted({liga_equipo.get(i, info[i]["pais"]) for i in ids})
    delta = p.delta_de() if p.config.liga else {}
    ligas = {l: _r(delta.get(l, 0.0)) for l in sorted(set(delta) | set(ligas36))}
    equipos = {}
    for i in ids:
        e = info[i]
        k = idx.get(i)
        codigo, colores = e["codigo"], e["colores"]
        if i in pres.index:
            codigo, colores = pres.at[i, "codigo"], [pres.at[i, "color1"], pres.at[i, "color2"]]
        equipos[i] = dict(nombre=e["nombre"], codigo=codigo, pais=e["pais"], colores=colores,
                          liga=liga_equipo.get(i, e["pais"]),
                          a=_r(p.a[k]) if k is not None else 0.0, d=_r(p.d[k]) if k is not None else 0.0,
                          elo=round(float(elo.get(i, DC.ELO_DESCONOCIDO)), 1), coef_uefa=coef.get(i))
    orden, B = bloque_cov(p, ids, ligas36)
    k_liga, k_uefa = K_ELO.get(m.elo_hist, (20, 25))
    cfg = p.config
    return {
        "esquema": 1, "version": "2.0.0", "fecha_corte": pd.Timestamp(corte).strftime("%Y-%m-%d"),
        "generado": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ"), "provisional": False,
        "competicion": cal.get("competicion", "UCL"), "temporada": cal["temporada"],
        "modelo": final["etiqueta"], "c": _r(p.c), "h": _r(p.h), "rho": _r(p.rho if cfg.rho else 0.0),
        "gamma": _r(p.gamma if cfg.elo else 0.0), "w_mercado": float(final.get("w_mercado", 0.0)),
        "max_goles": 10, "elo_params": {"s": 400, "k": k_uefa, "hfa": 70}, "k_sim": 0,
        "ligas": ligas, "equipos": equipos, "cov": {"orden": orden, "L": cholesky(B)},
        "lambdas_mercado": lambdas_mercado(p, cal, cuotas, elo, liga_equipo),
        "prorroga_kappa": 0.90, "penales": {"modo": "50_50", "beta_elo": 0.0005},
    }


def primera_jornada(cal: dict) -> str:
    return min(x["fecha"] for x in cal["partidos"] if x["fase"] == "liga" and x.get("jornada") == 1)


def escribir(d: dict, ruta: Path) -> None:
    ruta.write_text(json.dumps(d, ensure_ascii=False, indent=1, allow_nan=False), encoding="utf-8")
    print(f"→ {ruta.relative_to(RAIZ)}  ({d['modelo']}, corte {d['fecha_corte']}, {len(d['equipos'])} equipos, "
          f"cov {len(d['cov']['orden'])}×{len(d['cov']['orden'])}, {len(d['lambdas_mercado'])} λ de mercado)")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--corte", default="2026-12-17")
    ap.add_argument("--cuotas", type=Path, default=None, help="parquet de the_odds_api (cuotas actuales)")
    ap.add_argument("--solo-actual", action="store_true", help="no regenerar los fixtures del backtest")
    a = ap.parse_args(argv)
    partidos = pd.read_parquet(INTERIM / "partidos.parquet")
    ctx = contexto_por_defecto()
    cuotas = pd.read_parquet(a.cuotas) if a.cuotas else None
    cal = json.loads((RAIZ / "public" / "data" / "calendario_ucl.json").read_text(encoding="utf-8"))
    escribir(construir(a.corte, cal, FINAL, cuotas, partidos, ctx), RAIZ / "public" / "data" / "params_ucl.json")
    if a.solo_actual:
        return
    BACKTEST.mkdir(parents=True, exist_ok=True)
    for temp in ("2024-25", "2025-26"):  # backtest de torneo: corte = día de la jornada 1 (sin fuga)
        cal_t = json.loads((FIXTURES / f"calendario_ucl_{temp}.json").read_text(encoding="utf-8"))
        escribir(construir(primera_jornada(cal_t), cal_t, FINAL, None, partidos, ctx),
                 BACKTEST / f"params_ucl_{temp}.json")


if __name__ == "__main__":
    main()
