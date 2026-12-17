"""xG sintético: goles esperados a partir de los conteos de una API en vivo — MODELO §6.6.

Explicación completa (para quien no sabe ML) en docs/explicaciones/xg_sintetico.md. Resumen:

PROBLEMA. El modelo en vivo (motor/enVivo.js, MODELO §6.3) actualiza la fuerza de cada equipo
con su xG acumulado. No hay xG en vivo legal y gratis; lo que sí da una API en vivo
(API-Football) son CONTEOS: tiros a puerta, tiros dentro del área, penales. El xG sintético es
una fórmula que convierte esos conteos en "goles esperados", aprendida con StatsBomb Open Data.

QUÉ ES UNA REGRESIÓN DE POISSON (un GLM). Para cada equipo y tramo de 15' tenemos un conteo
y = goles marcados, y unos números que lo explican (covariables x). Suponemos

    y ~ Poisson(μ),   μ = f(x; b)

es decir, los goles del tramo son una variable de Poisson cuya media μ depende de los conteos
de tiros. b es un vector de coeficientes desconocidos (lo único que se ESTIMA). Lo FIJO es la
lista de covariables y los datos de entrenamiento. Se estima b por máxima verosimilitud:

    ℓ(b) = Σ_k [ y_k·log μ_k − μ_k − log(y_k!) ]   →   b̂ = argmax ℓ(b)

(la misma idea que el Dixon-Coles de MODELO §3, con otras covariables). "GLM" (modelo lineal
generalizado) quiere decir que una función de μ, el ENLACE, es lineal en b:

    enlace identidad (el que se usa):  μ = b_min·minutos + b_puerta·tiros_puerta
                                           + b_area·tiros_area + b_penal·penales
    enlace log (comparación):          log μ = log(minutos) + c_0 + c_1·tiros_puerta + …

Lectura del enlace identidad: cada tiro a puerta vale b_puerta goles; si además fue dentro del
área suma b_area; si fue penal suma b_penal; b_min·minutos recoge los goles que no salen de
esos tiros (autogoles). Se elige la identidad porque es ADITIVA: el xG de 0 a t es la misma
fórmula aplicada a los conteos ACUMULADOS, que es justo lo que devuelve la API en cada consulta
(con el enlace log habría que guardar la historia tramo por tramo). Restricción: b ≥ 0, para
que μ > 0.

CÓMO SE VALIDA (fuera de muestra). Se ajusta con Mundial 2018 + Euro 2020 y se mide en Mundial
2022 + Euro 2024, que el ajuste nunca vio:
    · devianza de Poisson media por equipo-tramo (menor = mejor) frente a un modelo nulo
      (μ = tasa media × minutos) y frente al xG de StatsBomb (la referencia "de verdad");
    · por equipo y partido: correlación con los goles y con el xG de StatsBomb, y calibración
      (Σ goles / Σ xG ≈ 1).
Para producción se reajusta con los 4 torneos (mismo procedimiento ya validado).

QUÉ SIGUE. El xG sintético acumulado X_t entra en la actualización Gamma-Poisson del modelo en
vivo: λ_post = (β_0·λ_0 + X_t)/(β_0 + H(t)) (MODELO §6.3; motor/enVivo.js).

Datos: data/interim/statsbomb_tramos.parquet (simchamp.ingesta.statsbomb), solo tiempo
regular (sin la prórroga). Salida pública: public/data/xg_sintetico.json (solo coeficientes
propios + atribución "StatsBomb Open Data"; los JSON de StatsBomb no se redistribuyen).

Uso:
    python -m simchamp.modelos.xg_sintetico [--figura] [--no-exportar]
"""

from __future__ import annotations

import argparse
import json
import warnings
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

RAIZ = Path(__file__).resolve().parents[3]
TRAMOS = RAIZ / "data" / "interim" / "statsbomb_tramos.parquet"
SALIDA = RAIZ / "public" / "data" / "xg_sintetico.json"
FIGURA = RAIZ / "docs" / "figuras" / "envivo_xg_sintetico.png"
VERSION = "1.0.0"

COVARIABLES = ["minutos", "tiros_puerta", "tiros_area", "penales"]
ENTRENAMIENTO = ("mundial_2018", "euro_2020")
PRUEBA = ("mundial_2022", "euro_2024")
NOMBRES = {"mundial_2018": "Mundial 2018", "euro_2020": "Euro 2020",
           "mundial_2022": "Mundial 2022", "euro_2024": "Euro 2024"}


@dataclass
class AjusteXg:
    """Resultado de un ajuste: coeficientes b̂, errores estándar y diagnóstico."""

    enlace: str
    covariables: list[str]
    coef: dict[str, float]
    ee: dict[str, float]
    n_obs: int
    goles: int
    log_verosimilitud: float
    torneos: list[str] = field(default_factory=list)

    def predecir(self, df: pd.DataFrame) -> np.ndarray:
        """μ (goles esperados) de cada fila de df (conteos de un tramo o acumulados)."""
        return predecir(self.coef, df, self.enlace)


def predecir(coef: dict[str, float], df: pd.DataFrame, enlace: str = "identidad") -> np.ndarray:
    """Enlace identidad: μ = Σ_j b_j·x_j.  Enlace log: μ = minutos·exp(c_0 + Σ_j c_j·x_j)."""
    if enlace == "identidad":
        return sum(coef[c] * df[c].to_numpy(dtype=float) for c in coef)
    eta = coef["const"] + sum(coef[c] * df[c].to_numpy(dtype=float) for c in coef if c != "const")
    return df["minutos"].to_numpy(dtype=float) * np.exp(eta)


def regular(tramos: pd.DataFrame, torneos=None) -> pd.DataFrame:
    """Tramos del tiempo regular (sin prórroga), opcionalmente de algunos torneos."""
    d = tramos[tramos["tramo"] != "prorroga"]
    return d[d["torneo"].isin(torneos)] if torneos is not None else d


def ajustar(df: pd.DataFrame, enlace: str = "identidad", covariables=tuple(COVARIABLES)) -> AjusteXg:
    """Máxima verosimilitud del GLM de Poisson por equipo y tramo (ver docstring del módulo).

    Identidad: μ = X·b sin intercepto (el término b_min·minutos hace de intercepto por minuto),
    arrancando de mínimos cuadrados no negativos para que μ > 0 desde la primera iteración.
    Log: log μ = log(minutos) + c_0 + Σ c_j·x_j (minutos entra como "exposición" fija).
    """
    y = df["goles"].to_numpy(dtype=float)
    covariables = list(covariables)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # DomainWarning: el enlace identidad no acota μ > 0
        if enlace == "identidad":
            from scipy.optimize import nnls
            X = df[covariables].to_numpy(dtype=float)
            inicio, _ = nnls(X, y)
            inicio = np.maximum(inicio, 1e-4)
            fam = sm.families.Poisson(link=sm.families.links.Identity())
            res = sm.GLM(y, X, family=fam).fit(start_params=inicio, maxiter=200, tol=1e-12)
            nombres = covariables
        elif enlace == "log":
            otras = [c for c in covariables if c != "minutos"]
            X = sm.add_constant(df[otras].to_numpy(dtype=float), has_constant="add")
            res = sm.GLM(y, X, family=sm.families.Poisson(),
                         offset=np.log(df["minutos"].to_numpy(dtype=float))).fit(maxiter=200, tol=1e-12)
            nombres = ["const"] + otras
        else:
            raise ValueError(f"enlace desconocido: {enlace}")
    coef = dict(zip(nombres, map(float, res.params)))
    if enlace == "identidad" and min(coef.values()) < 0:
        raise ValueError(f"coeficiente negativo con enlace identidad: {coef}")
    return AjusteXg(enlace=enlace, covariables=nombres, coef=coef, ee=dict(zip(nombres, map(float, res.bse))),
                    n_obs=len(y), goles=int(y.sum()), log_verosimilitud=float(res.llf),
                    torneos=sorted(df["torneo"].unique()))


def devianza(y, mu) -> np.ndarray:
    """Devianza de Poisson por observación: 2·[y·log(y/μ) − (y − μ)] (0·log 0 = 0). Menor = mejor."""
    y, mu = np.asarray(y, dtype=float), np.maximum(np.asarray(mu, dtype=float), 1e-12)
    termino = np.where(y > 0, y * np.log(np.where(y > 0, y, 1.0) / mu), 0.0)
    return 2.0 * (termino - (y - mu))


def por_partido(df: pd.DataFrame, mu: np.ndarray) -> pd.DataFrame:
    """Suma por equipo y partido (90'): goles, xG sintético y xG de StatsBomb."""
    d = df.assign(xg_sint=mu)
    return d.groupby(["torneo", "match_id", "lado"], as_index=False)[["goles", "xg_sint", "xg_sb"]].sum()


def validar(tramos: pd.DataFrame, entrenamiento=ENTRENAMIENTO, prueba=PRUEBA) -> dict:
    """Ajusta con `entrenamiento` y mide en `prueba` (ver docstring). Devuelve métricas y ajustes."""
    tr, te = regular(tramos, entrenamiento), regular(tramos, prueba)
    ajustes = {"identidad": ajustar(tr, "identidad"), "log": ajustar(tr, "log")}
    tasa = tr["goles"].sum() / tr["minutos"].sum()
    # El xG de StatsBomb no cuenta autogoles (no son tiros): para compararlo en igualdad se le suma
    # la tasa por minuto de goles "sin tiro" del GLM (b_minutos).
    tasa_og = ajustes["identidad"].coef["minutos"]
    candidatos = {
        "nulo (tasa × minutos)": tasa * te["minutos"].to_numpy(dtype=float),
        "GLM identidad": ajustes["identidad"].predecir(te),
        "GLM log": ajustes["log"].predecir(te),
        "xG StatsBomb (referencia)": te["xg_sb"].to_numpy(dtype=float) + tasa_og * te["minutos"].to_numpy(dtype=float),
    }
    filas = []
    y = te["goles"].to_numpy(dtype=float)
    for nombre, mu in candidatos.items():
        pp = por_partido(te, mu)
        filas.append(dict(
            modelo=nombre, devianza_tramo=float(devianza(y, mu).mean()),
            corr_goles=float(np.corrcoef(pp["xg_sint"], pp["goles"])[0, 1]),
            corr_xg_sb=float(np.corrcoef(pp["xg_sint"], pp["xg_sb"])[0, 1]),
            ecm_goles=float(((pp["xg_sint"] - pp["goles"]) ** 2).mean()),
            mae_xg_sb=float((pp["xg_sint"] - pp["xg_sb"]).abs().mean()),
            goles_sobre_xg=float(pp["goles"].sum() / pp["xg_sint"].sum())))
    return dict(tabla=pd.DataFrame(filas), ajustes=ajustes, n_tramos_prueba=len(te),
                n_partidos_prueba=int(te["match_id"].nunique()), goles_prueba=int(y.sum()),
                n_partidos_entrenamiento=int(tr["match_id"].nunique()))


def a_json(produccion: AjusteXg, val: dict, hoy: str | None = None) -> dict:
    """Artefacto público: solo coeficientes propios, versión, fecha, validación y atribución."""
    t = val["tabla"].set_index("modelo")
    ident = val["ajustes"]["identidad"]
    return {
        "esquema": 1, "version": VERSION, "fecha": hoy or date.today().isoformat(),
        "modelo": "glm_poisson_identidad",
        "formula": "xg = minutos·b_minutos + tiros_puerta·b_tiros_puerta + tiros_area·b_tiros_area + penales·b_penales",
        "uso": ("conteos ACUMULADOS del equipo en el partido (tiempo regular) y minutos jugados; "
                "los tiros incluyen los penales (TODO(verificar) que API-Football también los cuente)"),
        "covariables": produccion.covariables,
        "coeficientes": {k: round(v, 6) for k, v in produccion.coef.items()},
        "errores_estandar": {k: round(v, 6) for k, v in produccion.ee.items()},
        "entrenamiento": {"torneos": [NOMBRES[x] for x in produccion.torneos], "n_tramos": produccion.n_obs,
                          "goles": produccion.goles},
        "validacion": {
            "entrenamiento": [NOMBRES[x] for x in ident.torneos],
            "prueba": [NOMBRES[x] for x in PRUEBA],
            "coeficientes_entrenamiento": {k: round(v, 6) for k, v in ident.coef.items()},
            "n_tramos_prueba": val["n_tramos_prueba"], "goles_prueba": val["goles_prueba"],
            "devianza_media_tramo": {k: round(float(t.loc[k, "devianza_tramo"]), 4) for k in t.index},
            "corr_goles_partido": round(float(t.loc["GLM identidad", "corr_goles"]), 3),
            "corr_xg_statsbomb_partido": round(float(t.loc["GLM identidad", "corr_xg_sb"]), 3),
            "goles_sobre_xg": round(float(t.loc["GLM identidad", "goles_sobre_xg"]), 3),
        },
        "atribucion": "StatsBomb Open Data",
        "fuente": "https://github.com/statsbomb/open-data",
        "nota": "Coeficientes propios derivados; los datos de StatsBomb no se redistribuyen.",
    }


def tabla_markdown(t: pd.DataFrame) -> str:
    lineas = ["| modelo | devianza media por equipo-tramo | corr. con goles (partido) | "
              "corr. con xG StatsBomb (partido) | ECM goles | MAE vs xG StatsBomb | Σ goles / Σ xG |",
              "|---|---|---|---|---|---|---|"]
    for _, f in t.iterrows():
        lineas.append(f"| {f['modelo']} | {f['devianza_tramo']:.4f} | {f['corr_goles']:.3f} | {f['corr_xg_sb']:.3f} | "
                      f"{f['ecm_goles']:.3f} | {f['mae_xg_sb']:.3f} | {f['goles_sobre_xg']:.3f} |")
    return "\n".join(lineas)


def figura(tramos: pd.DataFrame, ajuste: AjusteXg, ruta: Path = FIGURA) -> None:
    """Prueba (2022 + Euro 2024): xG sintético vs xG de StatsBomb por equipo-partido, y calibración."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    te = regular(tramos, PRUEBA)
    pp = por_partido(te, ajuste.predecir(te))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.6))
    a1.scatter(pp["xg_sb"], pp["xg_sint"], s=22, color="#257de0", alpha=0.65, edgecolors="white", linewidths=0.6)
    lim = float(max(pp["xg_sb"].max(), pp["xg_sint"].max())) * 1.05
    a1.plot([0, lim], [0, lim], color="#9c9c9c", lw=1, ls="--", zorder=0)
    r = np.corrcoef(pp["xg_sint"], pp["xg_sb"])[0, 1]
    a1.set_title(f"xG sintético vs xG de StatsBomb (r = {r:.2f})", fontsize=11, color="#333333")
    a1.set_xlabel("xG de StatsBomb (equipo, 90')", fontsize=9, color="#555555")
    a1.set_ylabel("xG sintético (equipo, 90')", fontsize=9, color="#555555")
    pp = pp.sort_values("xg_sint")
    grupos = np.array_split(np.arange(len(pp)), 8)
    xs = [pp["xg_sint"].iloc[g].mean() for g in grupos]
    ys = [pp["goles"].iloc[g].mean() for g in grupos]
    es = [pp["goles"].iloc[g].std(ddof=1) / np.sqrt(len(g)) for g in grupos]
    a2.errorbar(xs, ys, yerr=[1.96 * e for e in es], fmt="-o", color="#257de0", ms=6, mec="white", mew=1.5,
                lw=2, capsize=3, label="xG sintético")
    lim2 = max(max(xs), max(ys)) * 1.15
    a2.plot([0, lim2], [0, lim2], color="#9c9c9c", lw=1, ls="--", zorder=0)
    a2.set_title("Calibración: goles medios por octil de xG sintético", fontsize=11, color="#333333")
    a2.set_xlabel("xG sintético medio del octil", fontsize=9, color="#555555")
    a2.set_ylabel("goles medios (IC95)", fontsize=9, color="#555555")
    for eje in (a1, a2):
        eje.grid(color="#e6e6e6", lw=0.8)
        eje.set_axisbelow(True)
        for lado in ("top", "right"):
            eje.spines[lado].set_visible(False)
        eje.tick_params(colors="#555555", labelsize=9)
    fig.suptitle("xG sintético (GLM de Poisson, entrenado en Mundial 2018 + Euro 2020) · prueba: Mundial 2022 + "
                 "Euro 2024 · datos: StatsBomb Open Data", fontsize=10, color="#222222")
    fig.tight_layout()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta, dpi=150, facecolor="white")
    plt.close(fig)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tramos", type=Path, default=TRAMOS)
    ap.add_argument("--salida", type=Path, default=SALIDA)
    ap.add_argument("--figura", action="store_true", help=f"escribe {FIGURA.relative_to(RAIZ)}")
    ap.add_argument("--no-exportar", action="store_true")
    a = ap.parse_args(argv)
    tramos = pd.read_parquet(a.tramos)
    val = validar(tramos)
    for nombre, aj in val["ajustes"].items():
        print(f"ajuste {nombre} (entrenamiento {aj.torneos}, n={aj.n_obs}, goles={aj.goles}):")
        for c in aj.coef:
            print(f"   {c:>14} = {aj.coef[c]:.5f}  (ee {aj.ee[c]:.5f})")
    print(tabla_markdown(val["tabla"]))
    prod = ajustar(regular(tramos), "identidad")
    print("producción (4 torneos):", {k: round(v, 5) for k, v in prod.coef.items()})
    if not a.no_exportar:
        a.salida.parent.mkdir(parents=True, exist_ok=True)
        a.salida.write_text(json.dumps(a_json(prod, val), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"→ {a.salida}")
    if a.figura:
        figura(tramos, val["ajustes"]["identidad"])
        print(f"→ {FIGURA}")


if __name__ == "__main__":
    main()
