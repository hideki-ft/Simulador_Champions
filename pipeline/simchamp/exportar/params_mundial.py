"""params_mundial.json y backtest de los Mundiales 2018, 2022 y 2026 — docs/esquemas.md §2, §3 y §6.

Ajusta el Dixon-Coles internacional final (hiperparámetros elegidos en el tuning de
evaluacion/mundial.py, nunca con un Mundial) con los partidos de fecha < primer partido del
Mundial (fecha_corte = ese día, sin fuga) y exporta, con el mismo esquema que params_ucl.json:
    c, h, ρ, γ, δ por confederación (la "liga" de una selección), a y d de las selecciones del
    Mundial, Elo de selecciones al corte, cov.L (Cholesky del bloque de Σ̂ de esas selecciones)
y además el bloque "torneo" (formato, grupos reales, anfitriones y partidos).

Archivos:
    public/data/params_mundial.json                 Mundial 2026, con los 104 partidos reales
    public/data/backtest/params_mundial_<año>.json  2018, 2022, 2026: solo los partidos de grupos
                                                    como pendientes (lo que se sabía al kickoff)
    public/data/backtest/calendario_mundial_<año>.json  calendario real con resultados a 90' (§3)

Uso:
    python -m simchamp.exportar.params_mundial
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from simchamp.evaluacion import mundial as WM
from simchamp.exportar.params import BACKTEST, RAIZ, _r, bloque_cov, cholesky
from simchamp.ingesta import internacional as I
from simchamp.modelos import dixon_coles as DC

# Modelo final de selecciones (docs/experimentos.md, Fase 3b). Se actualiza al cerrar el tuning.
FINAL_INT = dict(etiqueta="dc_int__neutral=True__rho=True", params=dict(neutral=True, rho=True))
TORNEOS = {2018: dict(formato=32, anfitriones=["rus"]), 2022: dict(formato=32, anfitriones=["qat"]),
           2026: dict(formato=48, anfitriones=["mex", "usa", "can"])}


def _n(x):
    """Entero o None (para JSON)."""
    return None if x is None or pd.isna(x) else int(x)


def partidos_json(wc: pd.DataFrame, con_resultados: bool) -> list[dict]:
    """Partidos del Mundial en el formato de esquemas.md §2/§3 (goles a 90'; prórroga y penales aparte)."""
    wc = wc.copy()
    wc["jornada"] = None
    g = wc[wc["fase"] == "grupos"].sort_values(["grupo", "fecha"], kind="stable")
    wc.loc[g.index, "jornada"] = g.groupby("grupo").cumcount() // 2 + 1
    out = []
    for _, x in wc.iterrows():
        if not con_resultados and x["fase"] != "grupos":
            continue
        grupo = x["grupo"] if isinstance(x["grupo"], str) else None
        d = dict(id=f"{x['fecha']:%Y%m%d}-{x['local_id']}-{x['visita_id']}", fase=x["fase"], grupo=grupo,
                 jornada=_n(x["jornada"]), pierna=0, num=_n(x["num"]), fecha=f"{x['fecha']:%Y-%m-%d}",
                 local=x["local_id"], visita=x["visita_id"], neutral=bool(x["neutral"]), pais_sede=x["pais_sede"],
                 estado="pendiente", gl=None, gv=None, gl120=None, gv120=None, pen_l=None, pen_v=None)
        if con_resultados and x["estado"] == "jugado":
            d.update(estado="jugado", gl=_n(x["gl90"]), gv=_n(x["gv90"]), gl120=_n(x["gl120"]),
                     gv120=_n(x["gv120"]), pen_l=_n(x["pen_l"]), pen_v=_n(x["pen_v"]))
        out.append(d)
    return out


def info_selecciones(ids: list[str]) -> dict[str, dict]:
    sel = I.cargar_selecciones().set_index("id")
    # colores: null hasta que el front (Fase 7) defina una paleta propia (regla 6 de CLAUDE.md)
    return {i: dict(nombre=sel.at[i, "nombre"], codigo=i.upper(), pais=i.upper(), colores=None,
                    confederacion=sel.at[i, "confederacion"]) for i in ids}


def construir(anio: int, final: dict = FINAL_INT, partidos: pd.DataFrame | None = None, ctx=None,
              con_resultados: bool = False) -> tuple[dict, dict]:
    """(params del Mundial congelados al kickoff, calendario real con resultados)."""
    partidos = WM.cargar_partidos() if partidos is None else partidos
    ctx = WM.contexto() if ctx is None else ctx
    grupos, wc = I.leer_mundial(anio, I.mapa_nombres())
    corte = wc["fecha"].min()
    m = WM.modelo(final["params"])
    p, elo = m.ajustar_params(partidos[partidos["fecha"] < corte], corte, ctx)
    elo = elo or ctx.elo(corte)
    ids = sorted({i for v in grupos.values() for i in v})
    info = info_selecciones(ids)
    confs = sorted({info[i]["confederacion"] for i in ids})
    delta = p.delta_de() if p.config.liga else {}
    idx = p.indice()
    equipos = {}
    for i in ids:
        k = idx.get(i)
        e = info[i]
        equipos[i] = dict(nombre=e["nombre"], codigo=e["codigo"], pais=e["pais"], colores=e["colores"],
                          liga=e["confederacion"], a=_r(p.a[k]) if k is not None else 0.0,
                          d=_r(p.d[k]) if k is not None else 0.0,
                          elo=round(float(elo.get(i, DC.ELO_DESCONOCIDO)), 1), coef_uefa=None)
    orden, B = bloque_cov(p, ids, confs)
    cfg = p.config
    params = {
        "esquema": 1, "version": "2.0.0", "fecha_corte": f"{corte:%Y-%m-%d}",
        "generado": pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ"), "provisional": False,
        "competicion": "MUNDIAL", "temporada": str(anio), "modelo": final["etiqueta"],
        "c": _r(p.c), "h": _r(p.h), "rho": _r(p.rho if cfg.rho else 0.0), "gamma": _r(p.gamma if cfg.elo else 0.0),
        "w_mercado": 0.0, "max_goles": 10, "elo_params": {"s": 400, "k": 60, "hfa": 100}, "k_sim": 0,
        "ligas": {c: _r(delta.get(c, 0.0)) for c in confs}, "equipos": equipos,
        "cov": {"orden": orden, "L": cholesky(B)}, "lambdas_mercado": {},
        "prorroga_kappa": 0.90, "penales": {"modo": "50_50", "beta_elo": 0.0005},
        "torneo": dict(formato=TORNEOS[anio]["formato"], grupos=grupos, anfitriones=TORNEOS[anio]["anfitriones"],
                       partidos=partidos_json(wc, con_resultados)),
    }
    jugados = wc[wc["estado"] == "jugado"]
    cal = {
        "esquema": 1, "competicion": "MUNDIAL", "temporada": str(anio),
        "actualizado": params["generado"],
        "ultimo_jugado": f"{jugados['fecha'].max():%Y-%m-%d}" if len(jugados) else None,
        "equipos": [dict(id=i, **{k: v for k, v in info[i].items()}) for i in ids],
        "partidos": partidos_json(wc, True),
    }
    return params, cal


def escribir(d: dict, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(d, ensure_ascii=False, indent=1, allow_nan=False), encoding="utf-8")
    extra = (f"{d['modelo']}, corte {d['fecha_corte']}, {len(d['equipos'])} selecciones, "
             f"{len(d['torneo']['partidos'])} partidos") if "modelo" in d else f"{len(d['partidos'])} partidos"
    print(f"→ {ruta.relative_to(RAIZ)}  ({extra})")


def main() -> None:
    partidos, ctx = WM.cargar_partidos(), WM.contexto()
    for anio in TORNEOS:
        params, cal = construir(anio, FINAL_INT, partidos, ctx, con_resultados=False)
        escribir(params, BACKTEST / f"params_mundial_{anio}.json")
        escribir(cal, BACKTEST / f"calendario_mundial_{anio}.json")
    params, _ = construir(2026, FINAL_INT, partidos, ctx, con_resultados=True)
    escribir(params, RAIZ / "public" / "data" / "params_mundial.json")


if __name__ == "__main__":
    main()
