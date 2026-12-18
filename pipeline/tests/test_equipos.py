"""Tests de IDs canónicos (normalizar/equipos.py) y del esquema unificado (normalizar/partidos.py)."""


import pandas as pd
import pytest

from simchamp.ingesta.openfootball import parsear_texto
from simchamp.normalizar import equipos, partidos


def test_clave_quita_ruido_acentos_y_numeros():
    assert equipos.clave("FC Bayern München") == equipos.clave("Bayern München") == "bayern munchen"
    assert equipos.clave("Bayer 04 Leverkusen") == "bayer leverkusen"
    assert equipos.clave("Club Atlético de Madrid") == equipos.clave("Atlético Madrid")
    assert equipos.slug("FK Bodø/Glimt") == "bodo-glimt"


def _ref_vacia():
    return pd.DataFrame(columns=equipos.COLS_EQUIPOS), pd.DataFrame(columns=equipos.COLS_ALIAS)


def test_proponer_fusiona_iguales_y_marca_contenidos():
    eq, al = _ref_vacia()
    nombres = pd.DataFrame({
        "nombre": ["Real Madrid CF", "Real Madrid", "Lazio Roma", "AS Roma", "Real Sociedad"],
        "pais": ["ESP", "ESP", "ITA", "ITA", "ESP"],
    })
    eq, al = equipos.proponer(nombres, "openfootball", eq, al)
    ids = dict(zip(al["nombre_fuente"], al["id"]))
    rev = dict(zip(al["nombre_fuente"], al["revisar"]))
    assert ids["Real Madrid CF"] == ids["Real Madrid"] and rev["Real Madrid"] == 0
    assert ids["Real Sociedad"] != ids["Real Madrid"]
    # "roma" está contenido en "lazio roma": se propone, pero queda para revisión manual
    assert rev["AS Roma"] == 1


def test_proponer_no_cruza_paises_y_respeta_liga():
    eq, al = _ref_vacia()
    nombres = pd.DataFrame({"nombre": ["AS Monaco FC", "AS Monaco", "Sporting CP"],
                            "pais": ["MCO", "FRA", "POR"]})
    eq, al = equipos.proponer(nombres, "openfootball", eq, al)
    assert al["id"].nunique() == 2                       # Monaco (MCO→FRA) se fusiona
    assert eq.set_index("id").loc["monaco", "liga"] == "FRA"


def test_referencia_versionada_es_consistente():
    eq, al = equipos.cargar_ref()
    assert eq["id"].is_unique
    assert al["id"].isin(eq["id"]).all()
    assert (al["revisar"] == 0).all(), "quedan alias por revisar en data/ref/alias_equipos.csv"
    assert not al.duplicated(["fuente", "nombre_fuente", "pais_fuente"]).any()
    # fusiones y separaciones revisadas a mano
    m = dict(zip(al["nombre_fuente"], al["id"]))
    assert m["Inter"] == m["FC Internazionale Milano"]
    assert m["AS Roma"] != m["SS Lazio"]
    assert m["Cercle Brugge"] != m["Club Brugge KV"]
    assert m["Sporting CP"] != m["Sporting Braga"]


TEXTO = """\
▪ Final
  Sat May 31 2025
    21:00  Paris Saint-Germain FC (FRA) v FC Internazionale Milano (ITA)  5-0 (2-0)
"""


def test_desde_openfootball_esquema_e_ids():
    of = pd.DataFrame(parsear_texto(TEXTO, "UCL", "2024-25"))
    of["fecha"] = pd.to_datetime(of["fecha"])
    _, al = equipos.cargar_ref()
    df = partidos.desde_openfootball(of, al)
    assert list(df.columns) == partidos.COLUMNAS
    fila = df.iloc[0]
    assert fila["id_partido"] == "20250531-paris-saint-germain-inter"
    assert (fila["gl90"], fila["gv90"], bool(fila["neutral"])) == (5, 0, True)
    assert pd.isna(fila["cuota_l"])


def test_desde_openfootball_falla_con_equipo_sin_id():
    of = pd.DataFrame(parsear_texto(TEXTO.replace("Paris Saint-Germain FC", "Equipo Inventado"), "UCL", "2024-25"))
    _, al = equipos.cargar_ref()
    with pytest.raises(ValueError, match="sin id"):
        partidos.desde_openfootball(of, al)


def test_proponer_por_temporadas_usa_coincidencia_temporal():
    eq = pd.DataFrame({"id": ["manchester-united", "manchester-city", "athletic", "atletico-madrid"],
                       "nombre": ["Manchester United", "Manchester City", "Athletic Club", "Atlético Madrid"],
                       "pais": ["ENG", "ENG", "ESP", "ESP"], "liga": ["ENG", "ENG", "ESP", "ESP"]})
    al = pd.DataFrame(columns=equipos.COLS_ALIAS)
    ciclos_uefa = {"manchester-united": {2016, 2017}, "manchester-city": {2016, 2017, 2018},
                   "athletic": {2024}, "atletico-madrid": {2016, 2024}}
    todos = set(range(2015, 2026))
    nombres = pd.DataFrame({
        "nombre": ["Man United", "Man City", "Ath Bilbao", "Ath Madrid", "Burnley"],
        "liga": ["ENG", "ENG", "ESP", "ESP", "ENG"],
        "ciclos": [todos, todos, todos, todos, {2016, 2017}],
    })
    eq2, al2 = equipos.proponer_por_temporadas(nombres, "fdcouk", eq, al, ciclos_uefa)
    m = dict(zip(al2["nombre_fuente"], al2["id"]))
    assert m["Man United"] == "manchester-united" and m["Man City"] == "manchester-city"
    assert m["Burnley"] == "burnley" and "burnley" in set(eq2["id"])
    assert (al2.loc[al2["nombre_fuente"] == "Man City", "revisar"] == 1).all()
    df, sin = equipos.mapear(pd.DataFrame({"local": ["Man City"], "visita": ["Burnley"], "competicion": ["ENG"]}),
                             "fdcouk", al2, col_pais="competicion")
    assert sin == [] and df.iloc[0]["local_id"] == "manchester-city"
