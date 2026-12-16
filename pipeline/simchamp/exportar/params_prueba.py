"""Params PROVISIONALES con el esquema 1 (docs/esquemas.md), para desarrollar el motor JS y la web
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
    equipos = []
    for e in cal["equipos"]:
        k = idx.get(e["id"])
        equipos.append(dict(e, elo=round(float(elo_eq.get(e["id"], 1500.0)), 1),
                            ataque=float(p.a[k]) if k is not None else 0.0,
                            defensa=float(p.d[k]) if k is not None else 0.0))
    orden = ["c", "h"] + [f"ataque:{e['id']}" for e in equipos] + [f"defensa:{e['id']}" for e in equipos]
    n = len(orden)
    L = [sigma if i == j else 0.0 for i in range(n) for j in range(i + 1)]
    return dict(esquema=1, competicion="UCL", temporada=cal["temporada"], corte=corte,
                generado=pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ"), provisional=True,
                modelo=dict(nombre="maher", etiqueta="maher__min_partidos=5__ventana_dias=1825",
                            c=p.c, h=p.h, rho=0.0, gamma=0.0, max_goles=10, prorroga_kappa=0.90,
                            elo=dict(s=400, k=25, hfa=70)),
                k_sim=0, equipos=equipos,
                incertidumbre=dict(orden=orden, n=n, L=L), coef_uefa=None)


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
