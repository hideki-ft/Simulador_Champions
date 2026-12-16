"""Reporte de cobertura de datos (PLAN Fase 1) en Markdown, para docs/experimentos.md."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from simchamp.normalizar.equipos import cargar_ref

UEFA = ["UCL", "UEL", "UECL"]


def reporte(partidos: pd.DataFrame) -> str:
    df = partidos
    eq, al = cargar_ref()
    l: list[str] = []
    u = df[df["competicion"].isin(UEFA)]
    t = (u.groupby(["temporada", "competicion"]).size().unstack(fill_value=0)
         .reindex(columns=UEFA, fill_value=0))
    t["UCL 90'"] = (u[u["competicion"].eq("UCL") & u["estado"].eq("jugado")].groupby("temporada")["gl90"]
                    .apply(lambda s: f"{s.notna().mean():.0%}"))
    t["UCL pendientes"] = u[u["competicion"].eq("UCL") & u["estado"].eq("pendiente")].groupby("temporada").size()
    t["UCL con cuota"] = (u[u["competicion"].eq("UCL")].groupby("temporada")["cuota_l"]
                          .apply(lambda s: f"{s.notna().mean():.0%}"))
    t = t.fillna(0).astype({"UCL pendientes": int})
    l += ["### Partidos UEFA por temporada", "", t.to_markdown(), ""]
    d = df[~df["competicion"].isin(UEFA)]
    g = d.groupby("competicion").agg(
        partidos=("id_partido", "size"), desde=("temporada", "min"), hasta=("temporada", "max"),
        tiros=("tiros_arco_l", lambda s: f"{s.notna().mean():.0%}"),
        cuota_1x2=("cuota_l", lambda s: f"{s.notna().mean():.0%}"),
        cuota_ou=("cuota_over25", lambda s: f"{s.notna().mean():.0%}"),
        pinnacle=("casa_cuota", lambda s: f"{s.eq('pinnacle').mean():.0%}"))
    l += ["### Ligas domésticas (Football-Data.co.uk)", "", g.to_markdown(), ""]
    ids_ucl = set(u.loc[u["competicion"].eq("UCL"), "local_id"]) | set(u.loc[u["competicion"].eq("UCL"), "visita_id"])
    ligas_cub = set(d["competicion"])
    sin_liga = eq[eq["id"].isin(ids_ucl) & ~eq["liga"].isin(ligas_cub)]
    l += ["### Equipos", "",
          f"- {len(eq)} equipos, {len(al)} alias, {int((al['revisar'] == 1).sum())} por revisar.",
          f"- Equipos UCL sin id: {int(u['local_id'].isna().sum() + u['visita_id'].isna().sum())}.",
          f"- Equipos UCL 2011-12 → hoy: {len(ids_ucl)}; de ligas sin datos domésticos: {len(sin_liga)} "
          f"({', '.join(sorted(sin_liga['liga'].unique()))}).", ""]
    return "\n".join(l)


if __name__ == "__main__":
    print(reporte(pd.read_parquet(Path("../data/interim/partidos.parquet"))))
