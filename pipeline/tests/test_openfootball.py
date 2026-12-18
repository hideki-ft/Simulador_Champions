"""Tests del parser de openfootball con líneas reales de los archivos (MODELO §9)."""

from datetime import date

import pytest

from simchamp.ingesta.openfootball import _fase, _marcador, parsear_texto


# --- marcadores (líneas reales; MODELO §9) ---------------------------------------------

def test_marcador_90_con_descanso():
    # 2024-25 cl.txt: Real Madrid CF (ESP) v VfB Stuttgart (GER)  3-1 (0-0)
    m = _marcador("3-1 (0-0)")
    assert (m["gl90"], m["gv90"], m["gl120"], m["pen_l"], m["estado"]) == (3, 1, None, None, "jugado")


def test_marcador_sin_parentesis():
    m = _marcador("0-0")
    assert (m["gl90"], m["gv90"]) == (0, 0)


def test_marcador_prorroga():
    # 2011-12 cl.txt: Chelsea FC (ENG) v SSC Napoli (ITA)  4-1 a.e.t. (3-1, 1-0)
    m = _marcador("4-1 a.e.t. (3-1, 1-0)")
    assert (m["gl90"], m["gv90"], m["gl120"], m["gv120"]) == (3, 1, 4, 1)
    assert m["pen_l"] is None


def test_marcador_formato_modelo():
    # Ejemplo de MODELO §9: 3-2 a.e.t. (3-0, 1-0) = 120' 3-2, 90' 3-0
    m = _marcador("3-2 a.e.t. (3-0, 1-0)")
    assert (m["gl90"], m["gv90"], m["gl120"], m["gv120"]) == (3, 0, 3, 2)


def test_marcador_penales():
    # 2024-25 cl.txt: Liverpool FC (ENG) v Paris Saint-Germain FC (FRA)  1-4 pen. 0-1 a.e.t. (0-1, 0-1)
    m = _marcador("1-4 pen. 0-1 a.e.t. (0-1, 0-1)")
    assert (m["gl90"], m["gv90"], m["gl120"], m["gv120"], m["pen_l"], m["pen_v"]) == (0, 1, 0, 1, 1, 4)


def test_marcador_penales_un_solo_parentesis():
    # 2015-16 cl.txt: Atlético Madrid (ESP) v PSV Eindhoven (NED)  8-7 pen. 0-0 a.e.t. (0-0)
    m = _marcador("8-7 pen. 0-0 a.e.t. (0-0)")
    assert (m["gl90"], m["gv90"], m["gl120"], m["gv120"], m["pen_l"], m["pen_v"]) == (0, 0, 0, 0, 8, 7)


def test_marcador_prorroga_un_solo_parentesis_es_90():
    # 2022-23 conf.txt: ACF Fiorentina (ITA) v Viktoria Plzeň (CZE)  2-0 a.e.t. (0-0)
    m = _marcador("2-0 a.e.t. (0-0)")
    assert (m["gl90"], m["gv90"], m["gl120"], m["gv120"]) == (0, 0, 2, 0)


def test_marcador_adjudicado_y_cancelado():
    m = _marcador("3-0    [awarded]")
    assert (m["gl90"], m["gv90"], m["estado"]) == (3, 0, "adjudicado")
    m = _marcador("[cancelled]")
    assert (m["gl90"], m["estado"]) == (None, "cancelado")


def test_marcador_invalido():
    with pytest.raises(ValueError):
        _marcador("3:1")


# --- fases --------------------------------------------------------------------------------

@pytest.mark.parametrize("enc, previa, esperado", [
    ("Group A", False, ("liga", None)),
    ("Gruppe H", False, ("liga", None)),
    ("League phase", False, ("liga", None)),
    ("League, Matchday 3", False, ("liga", 3)),
    ("Group, Matchday 6", False, ("liga", 6)),
    ("Playoffs, Matchday 2", False, ("playoff", 2)),
    ("Finals, Round of 16", False, ("octavos", None)),
    ("Sechzehntelfinale", False, ("dieciseisavos", None)),
    ("Final", False, ("final", None)),
    ("Play-offs", True, ("previa_playoff", None)),
    ("2. Round", True, ("previa_2", None)),
])
def test_fases(enc, previa, esperado):
    assert _fase(enc, previa) == esperado


def test_fase_desconocida():
    with pytest.raises(ValueError):
        _fase("Round of 64", False)


# --- archivo completo ------------------------------------------------------------------

# Fragmento real de 2011-12 cl.txt (grupos con calendario reiniciado) + eliminatoria armada
# con líneas reales de 2011-12 (Chelsea–Napoli, ida 3-1 en Nápoles y vuelta 4-1 a.e.t.).
TEXTO = """\
= UEFA Champions League 2011/12

# Date       Tue Sep 13 2011 - Sat May 19 2012 (249d)

▪ Group A
  Wed Sep 14 2011
    20:45  Manchester City (ENG)   v SSC Napoli (ITA)         1-1 (0-0)
  Wed Dec 7
    20:45  Manchester City (ENG)   v Bayern München (GER)     2-0 (1-0)

▪ Group B
  Wed Sep 14
    20:45  Lille OSC (FRA)         v CSKA Moskva (RUS)        2-2 (1-0)

▪ Round of 16
  Tue Feb 21
    20:45  SSC Napoli (ITA)        v Chelsea FC (ENG)         3-1 (2-1)
  Wed Mar 14
    20:45  Chelsea FC (ENG)        v SSC Napoli (ITA)         4-1 a.e.t. (3-1, 1-0)

▪ Final
  Sat May 19
    20:45  Bayern München (GER)    v Chelsea FC (ENG)         3-4 pen. 1-1 a.e.t. (1-1, 0-0)
"""


def test_archivo_completo():
    ps = parsear_texto(TEXTO, "UCL", "2011-12")
    assert len(ps) == 6
    # el calendario se reinicia en el grupo B y el año no avanza por error
    assert ps[2]["fecha"] == date(2011, 9, 14) and ps[2]["fase"] == "liga"
    assert ps[3]["fecha"] == date(2012, 2, 21)
    ida, vuelta, final = ps[3], ps[4], ps[5]
    assert (ida["pierna"], vuelta["pierna"], final["pierna"]) == (1, 2, 0)
    assert (vuelta["gl90"], vuelta["gv90"], vuelta["gl120"]) == (3, 1, 4)
    assert final["neutral"] and not vuelta["neutral"]
    assert (final["pen_l"], final["pen_v"]) == (3, 4)
    assert ps[0]["local"] == "Manchester City" and ps[0]["pais_local"] == "ENG"
    assert ps[1]["hora"] == "20:45"


def test_fecha_con_dia_de_semana_incorrecto():
    malo = TEXTO.replace("Tue Feb 21", "Mon Feb 21")
    with pytest.raises(ValueError):
        parsear_texto(malo, "UCL", "2011-12")


def test_linea_no_reconocida():
    with pytest.raises(ValueError):
        parsear_texto(TEXTO + "    basura sin formato\n", "UCL", "2011-12")
