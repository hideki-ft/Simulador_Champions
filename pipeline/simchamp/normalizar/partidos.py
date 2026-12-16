"""Esquema unificado de partidos → data/interim/partidos.parquet — PLAN Fase 1.

Una fila por partido, con ids canónicos (normalizar/equipos.py). El marcador del modelo de
goles es gl90/gv90 (CLAUDE.md regla 9); gl120/gv120 y pen_* solo para prórroga y penales.
Tiros y cuotas quedan vacíos hasta que entre Football-Data.co.uk (ligas) y OddsPapi (UCL).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from simchamp.normalizar import equipos

COLUMNAS = [
    "id_partido", "fecha", "competicion", "temporada", "fase", "jornada", "pierna",
    "local_id", "visita_id", "neutral", "estado",
    "gl90", "gv90", "gl120", "gv120", "pen_l", "pen_v",
    "tiros_arco_l", "tiros_arco_v",              # tiros a puerta (HST/AST)
    "cuota_l", "cuota_e", "cuota_v",              # cierre 1X2
    "cuota_over25", "cuota_under25",              # cierre O/U 2.5
    "fuente",
]


def id_partido(fecha: pd.Series, local: pd.Series, visita: pd.Series) -> pd.Series:
    """'AAAAMMDD-local-visita': estable entre corridas y legible (clave de lambdas_mercado)."""
    return pd.to_datetime(fecha).dt.strftime("%Y%m%d") + "-" + local + "-" + visita


def desde_openfootball(of: pd.DataFrame, alias: pd.DataFrame) -> pd.DataFrame:
    """Convierte la salida de ingesta/openfootball al esquema unificado.

    Falla si queda algún nombre sin id (criterio de aceptación de la Fase 1).
    """
    df, sin = equipos.mapear(of, "openfootball", alias)
    if sin:
        raise ValueError(f"{len(sin)} equipos sin id: {sin[:10]} … corre normalizar.equipos")
    df["id_partido"] = id_partido(df["fecha"], df["local_id"], df["visita_id"])
    df["fuente"] = "openfootball"
    for c in COLUMNAS:
        if c not in df:
            df[c] = pd.NA
    for c in ["tiros_arco_l", "tiros_arco_v"]:
        df[c] = df[c].astype("Int64")
    for c in ["cuota_l", "cuota_e", "cuota_v", "cuota_over25", "cuota_under25"]:
        df[c] = df[c].astype("Float64")
    if df["id_partido"].duplicated().any():
        raise ValueError(f"id_partido duplicado: {df.loc[df['id_partido'].duplicated(), 'id_partido'].tolist()}")
    return df[COLUMNAS].sort_values(["fecha", "id_partido"]).reset_index(drop=True)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Construye data/interim/partidos.parquet")
    ap.add_argument("--openfootball", type=Path, default=Path("../data/interim/openfootball.parquet"))
    ap.add_argument("--salida", type=Path, default=Path("../data/interim/partidos.parquet"))
    a = ap.parse_args()
    _, al = equipos.cargar_ref()
    df = desde_openfootball(pd.read_parquet(a.openfootball), al)
    df.to_parquet(a.salida, index=False)
    print(f"{len(df)} partidos → {a.salida}")
