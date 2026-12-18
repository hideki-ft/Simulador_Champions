"""public/data/forma.json — forma reciente (últimos 5 resultados) de cada equipo de los params.

Para la ficha de Mundial Fighter (docs/MUNDIAL_FIGHTER.md §3). Es un artefacto derivado: solo
guarda la letra del resultado, sin marcadores, rivales ni fechas (los datos crudos no se publican).

    forma(equipo) = resultados a 90' de sus últimos n partidos jugados con fecha < corte,
                    del más antiguo al más reciente: V (ganó), E (empató), D (perdió)

El corte es el de cada archivo de params (sin fuga: lo que se sabía en ese origen):
    clubes      params_ucl.json      → todos los partidos de clubes (ligas + UEFA)
    selecciones params_mundial.json  → todos los partidos internacionales (Elo de selecciones)

Uso:
    python -m simchamp.exportar.forma
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[3]
INTERIM = RAIZ / "data" / "interim"
PUBLIC = RAIZ / "public" / "data"


def forma(partidos: pd.DataFrame, ids: list[str], corte: str, n: int = 5) -> dict[str, str]:
    """{id: 'VVEDV'} con los últimos n resultados a 90' (fecha < corte), del más antiguo al más reciente.

    `partidos` necesita fecha, local_id, visita_id, estado, gl90 y gv90. Un equipo sin partidos
    previos queda con cadena vacía.
    """
    p = partidos[(partidos["estado"] == "jugado") & (partidos["fecha"] < pd.Timestamp(corte))]
    p = p.dropna(subset=["gl90", "gv90"]).sort_values("fecha", kind="stable")
    letra = lambda gf, gc: "V" if gf > gc else ("E" if gf == gc else "D")
    hist: dict[str, list[str]] = {i: [] for i in ids}
    for loc, vis, gl, gv in zip(p["local_id"], p["visita_id"], p["gl90"].astype(int), p["gv90"].astype(int)):
        if loc in hist:
            hist[loc].append(letra(gl, gv))
        if vis in hist:
            hist[vis].append(letra(gv, gl))
    return {i: "".join(h[-n:]) for i, h in hist.items()}


def construir(params_ucl: dict, params_mundial: dict | None, clubes: pd.DataFrame,
              intl: pd.DataFrame | None) -> dict:
    out = {"esquema": 1, "n": 5, "marcador": "90'",
           "clubes": {"corte": params_ucl["fecha_corte"],
                      "equipos": forma(clubes, list(params_ucl["equipos"]), params_ucl["fecha_corte"])}}
    if params_mundial is not None and intl is not None:
        out["selecciones"] = {"corte": params_mundial["fecha_corte"],
                              "equipos": forma(intl, list(params_mundial["equipos"]), params_mundial["fecha_corte"])}
    return out


def main() -> None:
    pu = json.loads((PUBLIC / "params_ucl.json").read_text(encoding="utf-8"))
    ruta_m = PUBLIC / "params_mundial.json"
    pm = json.loads(ruta_m.read_text(encoding="utf-8")) if ruta_m.exists() else None
    ruta_i = INTERIM / "internacional.parquet"
    intl = pd.read_parquet(ruta_i) if ruta_i.exists() else None
    d = construir(pu, pm, pd.read_parquet(INTERIM / "partidos.parquet"), intl)
    ruta = PUBLIC / "forma.json"
    ruta.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    vacios = [i for b in ("clubes", "selecciones") if b in d for i, f in d[b]["equipos"].items() if len(f) < 5]
    print(f"→ {ruta.relative_to(RAIZ)}  ({len(d['clubes']['equipos'])} clubes"
          f"{', %d selecciones' % len(d['selecciones']['equipos']) if 'selecciones' in d else ''}; "
          f"con menos de 5 partidos: {vacios or 'ninguno'})")


if __name__ == "__main__":
    main()
