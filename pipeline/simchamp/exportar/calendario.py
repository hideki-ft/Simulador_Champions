"""public/data/calendario_ucl.json: calendario mínimo de la UCL en curso (CLAUDE.md regla 5).

Solo hechos públicos del calendario (fecha, fase, equipos, marcador) en nuestro propio formato,
más los códigos de 3 letras y colores propios de data/ref/presentacion_equipos.csv (sin escudos,
regla 6). Esquema en docs/esquemas.md.

Uso: python -m simchamp.exportar.calendario [--temporada 2026-27]
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[3]
ESQUEMA = 1


def _entero(v):
    return None if pd.isna(v) else int(v)


def construir(partidos: pd.DataFrame, equipos: pd.DataFrame, presentacion: pd.DataFrame,
              temporada: str) -> dict:
    u = partidos[(partidos["competicion"] == "UCL") & (partidos["temporada"] == temporada)]
    u = u.sort_values(["fecha", "id_partido"])
    ids = sorted(set(u["local_id"]) | set(u["visita_id"]))
    pres = presentacion.set_index("id")
    eq = equipos.set_index("id")
    lista_eq = []
    for i in ids:
        if i in pres.index:  # códigos y colores propios (data/ref/presentacion_equipos.csv)
            lista_eq.append(dict(id=i, nombre=pres.loc[i, "nombre_corto"], codigo=pres.loc[i, "codigo"],
                                 pais=eq.loc[i, "pais"], colores=[pres.loc[i, "color1"], pres.loc[i, "color2"]]))
        else:  # temporadas pasadas (backtest): código provisional y gris neutro
            lista_eq.append(dict(id=i, nombre=eq.loc[i, "nombre"], codigo=i.replace("-", "")[:3].upper(),
                                 pais=eq.loc[i, "pais"], colores=["#9c9c9c", "#ffffff"]))
    partidos_json = []
    for _, r in u.iterrows():
        partidos_json.append(dict(
            id=r["id_partido"], fase=r["fase"], jornada=_entero(r["jornada"]), pierna=int(r["pierna"]),
            fecha=r["fecha"].strftime("%Y-%m-%d"), local=r["local_id"], visita=r["visita_id"],
            neutral=bool(r["neutral"]), estado=r["estado"],
            gl=_entero(r["gl90"]), gv=_entero(r["gv90"]),
            gl120=_entero(r["gl120"]), gv120=_entero(r["gv120"]),
            pen_l=_entero(r["pen_l"]), pen_v=_entero(r["pen_v"])))
    jugados = u[u["estado"] == "jugado"]
    return dict(esquema=ESQUEMA, competicion="UCL", temporada=temporada,
                actualizado=pd.Timestamp.now(tz="UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
                ultimo_jugado=jugados["fecha"].max().strftime("%Y-%m-%d") if len(jugados) else None,
                equipos=lista_eq, partidos=partidos_json)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--temporada", default="2026-27")
    ap.add_argument("--salida", default=str(RAIZ / "public" / "data" / "calendario_ucl.json"))
    a = ap.parse_args(argv)
    partidos = pd.read_parquet(RAIZ / "data" / "interim" / "partidos.parquet")
    equipos = pd.read_csv(RAIZ / "data" / "ref" / "equipos.csv", dtype=str)
    pres = pd.read_csv(RAIZ / "data" / "ref" / "presentacion_equipos.csv", dtype=str)
    cal = construir(partidos, equipos, pres, a.temporada)
    Path(a.salida).parent.mkdir(parents=True, exist_ok=True)
    Path(a.salida).write_text(json.dumps(cal, ensure_ascii=False, indent=1), encoding="utf-8")
    n_j = sum(p["estado"] == "jugado" for p in cal["partidos"])
    print(f"→ {a.salida}: {len(cal['equipos'])} equipos, {len(cal['partidos'])} partidos ({n_j} jugados)")


if __name__ == "__main__":
    main()
