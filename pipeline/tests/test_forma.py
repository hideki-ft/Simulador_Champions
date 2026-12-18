import pandas as pd

from simchamp.exportar.forma import forma


def _p(filas):
    return pd.DataFrame(filas, columns=["fecha", "local_id", "visita_id", "estado", "gl90", "gv90"]).assign(
        fecha=lambda d: pd.to_datetime(d["fecha"]))


def test_forma_orden_letras_y_corte():
    p = _p([("2026-01-01", "a", "b", "jugado", 2, 0),   # a V, b D
            ("2026-01-08", "b", "a", "jugado", 1, 1),   # E, E
            ("2026-01-15", "a", "c", "jugado", 0, 3),   # a D
            ("2026-01-22", "a", "b", "pendiente", None, None),
            ("2026-02-01", "a", "b", "jugado", 5, 0)])  # fecha = corte: no entra (sin fuga)
    f = forma(p, ["a", "b", "z"], "2026-02-01")
    assert f == {"a": "VED", "b": "DE", "z": ""}


def test_forma_solo_ultimos_n():
    p = _p([(f"2026-01-{d:02d}", "a", "b", "jugado", d % 3, 1) for d in range(1, 10)])
    assert forma(p, ["a"], "2026-02-01", n=5)["a"] == "VDEVD"
