"""Params PROVISIONALES con el esquema de docs/esquemas.md (PLAN Fase 3), para desarrollar el motor JS y la web
mientras la Fase 3 entrega los params validados. Usa la línea base Maher (ventana 5 años) al corte y
una covarianza diagonal sintética (σ = 0.08). Quedan marcados con "provisional": true.

Uso: python -m simchamp.exportar.params_prueba [--corte 2026-12-16] [--salida ...]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from simchamp.evaluacion.walk_forward import jugados
from simchamp.modelos import maher

RAIZ = Path(__file__).resolve().parents[3]


def construir(corte: str, sigma: float = 0.08) -> dict:
    t = pd.Timestamp(corte)
    partidos = pd.read_parquet(RAIZ / "data" / "interim" / "partidos.parquet")
    cal = json.loads((RAIZ / "public" / "data" / "calendario_ucl.json").read_text(encoding="utf-8"))
    elo = json.loads((RAIZ / "public" / "data" / "elo.json").read_text(encoding="utf-8"))
    elo_eq = {k: v["elo"] for k, v in elo["equipos"].items()}
    train = jugados(partidos)
    train = train[(train["fecha"] < t) & (train["fecha"] >= t - pd.Timedelta(days=1825))]
    p = maher.ajustar(maher.filtrar_min_partidos(train, 5))
    idx = p.indice()
    equipos = {}
    for e in cal["equipos"]:
        k = idx.get(e["id"])
        liga = e["pais"]
        equipos[e["id"]] = dict(nombre=e["nombre"], codigo=e["codigo"], pais=e["pais"], colores=e["colores"],
                                liga=liga, a=float(p.a[k]) if k is not None else 0.0,
                                d=float(p.d[k]) if k is not None else 0.0,
                                elo=round(float(elo_eq.get(e["id"], 1500.0)), 1), coef_uefa=None)
    orden = ["c", "h"] + [f"{x}:{i}" for i in equipos for x in ("a", "d")]
    L = [[sigma if i == j else 0.0 for j in range(i + 1)] for i in range(len(orden))]
    return dict(version="2.0.0", fecha_corte=corte,
                generado=pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ"), provisional=True,
                competicion="UCL", temporada=cal["temporada"],
                modelo="maher__min_partidos=5__ventana_dias=1825", c=p.c, h=p.h, rho=0.0, gamma=0.0,
                w_mercado=0.0, max_goles=10, elo_params=dict(s=400, k=25, hfa=70), k_sim=0, ligas={},
                equipos=equipos, cov=dict(orden=orden, L=L), lambdas_mercado={}, prorroga_kappa=0.90,
                penales=dict(modo="50_50", beta_elo=0.0005))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--corte", default="2026-12-16")
    ap.add_argument("--salida", action="append", default=None)
    a = ap.parse_args(argv)
    salidas = a.salida or [str(RAIZ / "motor" / "tests" / "fixtures" / "params_prueba.json"),
                           str(RAIZ / "public" / "data" / "params_ucl.json")]
    d = construir(a.corte)
    for s in salidas:
        Path(s).write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"→ {s}")


if __name__ == "__main__":
    main()
