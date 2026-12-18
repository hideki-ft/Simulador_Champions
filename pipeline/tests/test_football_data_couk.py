"""Tests de ingesta/football_data_couk.py con encabezados y filas reales (recortados)."""

import pandas as pd

from simchamp.ingesta.football_data_couk import (
    codigo_temporada, parsear_extra, parsear_principal, temporada_extra,
)

# 2011-12 E0: fecha dd/mm/aa, sin columnas de cierre.
E0_1112 = b"""Div,Date,HomeTeam,AwayTeam,FTHG,FTAG,FTR,HS,AS,HST,AST,B365H,B365D,B365A
E0,13/08/11,Blackburn,Wolves,1,2,A,16,13,8,4,2.2,3.2,3.5
,,,,,,,,,,,,,
"""

# 2019-20 con Pinnacle de cierre y O/U de cierre (columnas reales de T1 1920).
T1_1920 = """Div,Date,Time,HomeTeam,AwayTeam,FTHG,FTAG,HST,AST,PSCH,PSCD,PSCA,PC>2.5,PC<2.5,AvgCH,AvgCD,AvgCA,AvgC>2.5,AvgC<2.5
T1,16/08/2019,18:30,Denizlispor,Galatasaray,2,0,5,4,4.6,3.8,1.82,1.9,1.95,4.4,3.7,1.8,1.85,1.95
T1,17/08/2019,19:00,Göztepe,Konyaspor,1,1,3,3,,,,,,2.1,3.3,3.4,2.0,1.8
""".encode("utf-8-sig")

# 2026-27 E0: sin Pinnacle, solo promedio de cierre (BOM incluido, como el archivo real).
E0_2627 = """Div,Date,Time,HomeTeam,AwayTeam,FTHG,FTAG,HST,AST,AvgCH,AvgCD,AvgCA,AvgC>2.5,AvgC<2.5
E0,21/08/2026,20:00,Arsenal,Coventry,3,0,6,1,1.22,6.6,13.5,1.55,2.45
""".encode("utf-8-sig")

AUT = """Country,League,Season,Date,Time,Home,Away,HG,AG,Res,PSCH,PSCD,PSCA,MaxCH,MaxCD,MaxCA,AvgCH,AvgCD,AvgCA,,,
Austria,Bundesliga,2010/2011,18/07/2010,15:00,X,Y,1,0,H,,,,,,,,,,,,
Austria,Bundesliga,2012/2013,21/07/2012,15:00,Sturm Graz,Salzburg,0,2,A,3.26,3.34,2.4,3.26,3.4,2.5,2.96,3.2,2.33,,,
Austria,Bundesliga,2026/2027,13/12/2026,16:00,LASK,Austria Vienna,4,1,H,,,,1.4,5,7.5,1.37,4.86,6.55,,,
""".encode("utf-8-sig")


def test_codigos_de_temporada():
    assert codigo_temporada("2024-25") == "2425"
    assert temporada_extra("2012/2013") == "2012-13"
    assert temporada_extra("2019") == "2019"


def test_formato_antiguo_sin_cierres():
    df = parsear_principal(E0_1112, "ENG", "2011-12")
    assert len(df) == 1                                    # la fila vacía se descarta
    f = df.iloc[0]
    assert f["fecha"] == pd.Timestamp("2011-08-13")
    assert (f["gl90"], f["gv90"], f["tiros_arco_l"], f["tiros_arco_v"]) == (1, 2, 8, 4)
    assert pd.isna(f["cuota_l"]) and pd.isna(f["casa_cuota"])


def test_pinnacle_preferido_y_promedio_de_respaldo():
    df = parsear_principal(T1_1920, "TUR", "2019-20")
    p, q = df.iloc[0], df.iloc[1]
    assert p["casa_cuota"] == "pinnacle"
    assert (p["cuota_l"], p["cuota_e"], p["cuota_v"], p["cuota_over25"]) == (4.6, 3.8, 1.82, 1.9)
    assert q["casa_cuota"] == "promedio" and q["cuota_l"] == 2.1 and q["cuota_under25"] == 1.8
    assert q["local"] == "Göztepe"


def test_2026_27_sin_pinnacle():
    f = parsear_principal(E0_2627, "ENG", "2026-27").iloc[0]
    assert f["casa_cuota"] == "promedio" and f["cuota_l"] == 1.22 and f["cuota_over25"] == 1.55
    assert f["fecha"] == pd.Timestamp("2026-08-21")


def test_liga_extra_filtra_temporadas_y_sin_ou():
    df = parsear_extra(AUT, "AUT", desde=2011)
    assert list(df["temporada"]) == ["2012-13", "2026-27"]
    a, b = df.iloc[0], df.iloc[1]
    assert a["casa_cuota"] == "pinnacle" and a["cuota_v"] == 2.4 and pd.isna(a["cuota_over25"])
    assert b["casa_cuota"] == "promedio" and b["cuota_l"] == 1.37
    assert pd.isna(a["tiros_arco_l"])
