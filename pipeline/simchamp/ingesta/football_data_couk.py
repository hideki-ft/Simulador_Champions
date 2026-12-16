"""Ingesta de Football-Data.co.uk (ligas domésticas) — PLAN Fase 1, MODELO §9.

Dos formatos (verificados dic 2026):
  · Ligas principales: /mmz4281/<AABB>/<DIV>.csv, un archivo por temporada.
    Goles FTHG/FTAG (90'; en liga no hay prórroga), tiros a puerta HST/AST,
    cuotas de cierre PSCH/PSCD/PSCA (Pinnacle) y PC>2.5 / PC<2.5 desde 2019-20.
    En 2026-27 ya no vienen columnas de Pinnacle: se usa el promedio de cierre
    AvgCH/AvgCD/AvgCA y AvgC>2.5 / AvgC<2.5. La columna casa_cuota dice cuál se usó.
    Fechas dd/mm/aa (hasta ~2017) o dd/mm/aaaa.
  · Ligas extra: /new/<PAIS>.csv, todas las temporadas en un archivo. Sin tiros ni O/U.
    Season '2012/2013' → '2012-13'; las ligas de año calendario traen '2012' → '2012'.

Condiciones: gratis; no redistribuir los CSV (quedan en data/raw/, gitignored).
TODO(verificar): términos de uso completos (MODELO §10, pendiente 4).
"""

from __future__ import annotations

import io
import time
from pathlib import Path

import pandas as pd
import requests

URL = "https://www.football-data.co.uk"

# liga (código de país, como en equipos.csv) → división en /mmz4281/
PRINCIPALES = {
    "ENG": "E0", "ESP": "SP1", "GER": "D1", "ITA": "I1", "FRA": "F1", "NED": "N1",
    "POR": "P1", "BEL": "B1", "TUR": "T1", "GRE": "G1", "SCO": "SC0",
}
# liga → archivo en /new/ (solo las que tienen clubes en UCL/UEL/UECL)
EXTRA = {
    "AUT": "AUT", "SUI": "SWZ", "DEN": "DNK", "RUS": "RUS", "POL": "POL",
    "ROU": "ROU", "NOR": "NOR", "SWE": "SWE", "FIN": "FIN", "IRL": "IRL",
}

COLUMNAS = [
    "fecha", "hora", "competicion", "temporada", "local", "visita", "gl90", "gv90",
    "tiros_arco_l", "tiros_arco_v", "cuota_l", "cuota_e", "cuota_v",
    "cuota_over25", "cuota_under25", "casa_cuota",
]

# (casa, columnas 1X2, columnas O/U 2.5) en orden de preferencia
_CIERRES = [
    ("pinnacle", ("PSCH", "PSCD", "PSCA"), ("PC>2.5", "PC<2.5")),
    ("promedio", ("AvgCH", "AvgCD", "AvgCA"), ("AvgC>2.5", "AvgC<2.5")),
]


def codigo_temporada(temp: str) -> str:
    """'2024-25' → '2425'."""
    return temp[2:4] + temp[5:7]


def _leer_csv(texto: bytes) -> pd.DataFrame:
    for cod in ("utf-8-sig", "latin-1"):
        try:
            return pd.read_csv(io.BytesIO(texto), encoding=cod, on_bad_lines="skip")
        except UnicodeDecodeError:
            continue
    raise ValueError("CSV ilegible")


def _fechas(s: pd.Series) -> pd.Series:
    """dd/mm/aa o dd/mm/aaaa → Timestamp (dayfirst)."""
    largo = s.str.len() == 10
    return pd.to_datetime(s.where(largo), format="%d/%m/%Y").fillna(
        pd.to_datetime(s.where(~largo), format="%d/%m/%y"))


def _cierres(df: pd.DataFrame) -> pd.DataFrame:
    """Elige por fila Pinnacle si está completo; si no, el promedio de cierre."""
    out = pd.DataFrame(index=df.index, columns=["cuota_l", "cuota_e", "cuota_v",
                                                "cuota_over25", "cuota_under25", "casa_cuota"])
    for casa, c1x2, cou in reversed(_CIERRES):   # el preferido sobrescribe al final
        if not set(c1x2) <= set(df.columns):
            continue
        ok = df[list(c1x2)].notna().all(axis=1)
        out.loc[ok, ["cuota_l", "cuota_e", "cuota_v"]] = df.loc[ok, list(c1x2)].to_numpy()
        out.loc[ok, "casa_cuota"] = casa
        if set(cou) <= set(df.columns):
            out.loc[ok, ["cuota_over25", "cuota_under25"]] = df.loc[ok, list(cou)].to_numpy()
        else:
            out.loc[ok, ["cuota_over25", "cuota_under25"]] = pd.NA
    return out


def parsear_principal(texto: bytes, liga: str, temporada: str) -> pd.DataFrame:
    """CSV de /mmz4281/ → DataFrame con COLUMNAS."""
    df = _leer_csv(texto).dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
    out = pd.DataFrame({
        "fecha": _fechas(df["Date"].astype(str).str.strip()),
        "hora": df["Time"] if "Time" in df else pd.NA,
        "competicion": liga, "temporada": temporada,
        "local": df["HomeTeam"].str.strip(), "visita": df["AwayTeam"].str.strip(),
        "gl90": df["FTHG"], "gv90": df["FTAG"],
        "tiros_arco_l": df.get("HST"), "tiros_arco_v": df.get("AST"),
    })
    return _tipos(pd.concat([out, _cierres(df)], axis=1))


def temporada_extra(season: str) -> str:
    """'2012/2013' → '2012-13'; '2012' → '2012'."""
    season = str(season).strip()
    if "/" in season:
        a, b = season.split("/")
        return f"{a}-{b[-2:]}"
    return season


def parsear_extra(texto: bytes, liga: str, desde: int = 2011) -> pd.DataFrame:
    """CSV de /new/ (todas las temporadas) → DataFrame con COLUMNAS, temporadas ≥ desde."""
    df = _leer_csv(texto).dropna(subset=["Home", "Away", "HG", "AG"])
    df = df[df["Season"].astype(str).str[:4].astype(int) >= desde]
    out = pd.DataFrame({
        "fecha": _fechas(df["Date"].astype(str).str.strip()),
        "hora": df.get("Time"), "competicion": liga,
        "temporada": df["Season"].map(temporada_extra),
        "local": df["Home"].str.strip(), "visita": df["Away"].str.strip(),
        "gl90": df["HG"], "gv90": df["AG"], "tiros_arco_l": pd.NA, "tiros_arco_v": pd.NA,
    })
    return _tipos(pd.concat([out, _cierres(df)], axis=1))


def _tipos(df: pd.DataFrame) -> pd.DataFrame:
    for c in ["gl90", "gv90", "tiros_arco_l", "tiros_arco_v"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("Int64")
    for c in ["cuota_l", "cuota_e", "cuota_v", "cuota_over25", "cuota_under25"]:
        df[c] = pd.to_numeric(df[c], errors="coerce").astype("Float64")
    return df[COLUMNAS].reset_index(drop=True)


def descargar(ruta_url: str, dir_cache: Path, refrescar_horas: float | None = None,
              pausa: float = 1.0) -> bytes | None:
    """Baja URL/ruta_url a dir_cache/ruta_url. Usa la caché salvo que sea más vieja que
    `refrescar_horas` (temporada en curso). None si no existe (404)."""
    ruta = dir_cache / ruta_url
    if ruta.exists() and (refrescar_horas is None
                          or time.time() - ruta.stat().st_mtime < refrescar_horas * 3600):
        return ruta.read_bytes()
    r = requests.get(f"{URL}/{ruta_url}", timeout=60)
    time.sleep(pausa)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(r.content)
    return r.content


def cargar(dir_cache: Path, temporadas: list[str], ligas: list[str] | None = None,
           refrescar_horas: float = 6.0) -> pd.DataFrame:
    """Todas las ligas y temporadas pedidas. La última temporada se refresca cada
    `refrescar_horas`; las demás salen de la caché."""
    ligas = ligas or [*PRINCIPALES, *EXTRA]
    actual = max(temporadas)
    partes = []
    for liga in ligas:
        if liga in PRINCIPALES:
            for temp in temporadas:
                b = descargar(f"mmz4281/{codigo_temporada(temp)}/{PRINCIPALES[liga]}.csv", dir_cache,
                              refrescar_horas if temp == actual else None)
                if b is not None:
                    partes.append(parsear_principal(b, liga, temp))
        elif liga in EXTRA:
            b = descargar(f"new/{EXTRA[liga]}.csv", dir_cache, refrescar_horas)
            if b is not None:
                partes.append(parsear_extra(b, liga, desde=int(min(temporadas)[:4])))
        else:
            raise ValueError(f"Liga sin fuente en Football-Data.co.uk: {liga}")
    df = pd.concat(partes, ignore_index=True)
    return df.sort_values(["fecha", "competicion"], kind="stable").reset_index(drop=True)


if __name__ == "__main__":
    import argparse

    from simchamp.ingesta.openfootball import temporadas as lista_temporadas

    ap = argparse.ArgumentParser(description="Descarga y parsea Football-Data.co.uk")
    ap.add_argument("--cache", type=Path, default=Path("../data/raw/football_data_couk"))
    ap.add_argument("--salida", type=Path, default=Path("../data/interim/football_data_couk.parquet"))
    ap.add_argument("--hasta", type=int, default=2026, help="año de inicio de la última temporada")
    a = ap.parse_args()
    df = cargar(a.cache, lista_temporadas(2011, a.hasta))
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(a.salida, index=False)
    print(f"{len(df)} partidos → {a.salida}")
    print(df.groupby("competicion").agg(n=("fecha", "size"), desde=("temporada", "min"),
                                        hasta=("temporada", "max"),
                                        con_cuota=("cuota_l", lambda s: s.notna().mean())).to_string())
