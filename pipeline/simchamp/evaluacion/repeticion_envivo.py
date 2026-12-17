"""Repeticiones de partidos de StatsBomb para validar el modelo en vivo — MODELO §6.7 · PLAN Fase 6.

Para cada partido y cada t ∈ {0, 15, 30, 45 (descanso), 60, 75, 90 (reloj en 90:00, falta el
descuento)} se arma el estado que habría visto el modo en vivo y se predice el resultado a 90':

    estado(t) = marcador, rojas y conteos acumulados al reloj t (statsbomb_minutos.parquet)
    X_t       = xG sintético con coeficientes ajustados SOLO con los torneos de entrenamiento
    λ_0       = prior pre-partido. Por defecto el más simple: goles medios por equipo a 90' del
                entrenamiento (1.309), igual para los dos y sin localía. Gancho: --prior
                tabla:<csv|parquet> (match_id, lambda_l, lambda_v) o params:<params_mundial.json>
                (λ de Dixon-Coles internacional, MODELO §3.1, exigiendo fecha_corte < partido)
    pred(t)   = modelos.en_vivo.predecir_lote (réplica exacta de motor/enVivo.js, paridad 4e-16)

Métricas por t: RPS (principal), log-loss, Brier, IC95 bootstrap por partido (MODELO §8).

Calibración (SOLO entrenamiento = Mundial 2018 + Euro 2020; reglas fijadas antes de ver la prueba):
rejilla conjunta y se elige la combinación de menor RPS medio en t = 15…90:
  - β_0 ∈ {2.5, 2.75, …, 4} (rango de MODELO §6.1; 1.5 y 2.0 se calculan solo como diagnóstico);
  - s ∈ {0, 0.5, 1, 1.5}: escala de la tabla de marcador, m_s(Δg) = m_MODELO(Δg)^s (s = 1 deja la
    tabla de §6.4, s = 0 la apaga);
  - â_2: la fórmula de MODELO o mínimos cuadrados no negativos sobre los descuentos reales.
  Las rojas quedan en ×0.68 / ×1.30 (MODELO): hay 9 rojas en entrenamiento, no alcanzan para calibrar.
  Descartado: estimar los multiplicadores con un GLM de goles minuto a minuto con efectos fijos por
  equipo-partido. Δg contiene los goles propios pasados y el efecto fijo condiciona en el total de
  goles del equipo, así que "no volver a marcar después de ponerse arriba" se atribuye al marcador
  (dio m(+1) = 0.28 y m(−1) = 4.1: un artefacto, no un efecto). Sin efectos fijos queda confundido
  con la fuerza (el prior aquí es constante). Ver docs/decisiones.md.
Prueba (Mundial 2022 + Euro 2024): una sola corrida con lo elegido, más ablaciones informativas.

Uso:
    python -m simchamp.evaluacion.repeticion_envivo [--prior constante] [--figuras] [--exportar] [--registrar]
"""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from simchamp.evaluacion import metricas
from simchamp.modelos import en_vivo, xg_sintetico

RAIZ = Path(__file__).resolve().parents[3]
INTERIM = RAIZ / "data" / "interim"
FIGURAS = RAIZ / "docs" / "figuras"
EXPERIMENTOS = RAIZ / "docs" / "experimentos.md"
SALIDA_PARAMS = RAIZ / "public" / "data" / "envivo.json"

ENTRENAMIENTO = xg_sintetico.ENTRENAMIENTO
PRUEBA = xg_sintetico.PRUEBA
TIEMPOS = (0, 15, 30, 45, 60, 75, 90)
TIEMPOS_CALIBRACION = (15, 30, 45, 60, 75, 90)
REJILLA_BETA0 = (2.5, 2.75, 3.0, 3.25, 3.5, 3.75, 4.0)   # MODELO §6.1: β_0 ∈ [2.5, 4]
BETA0_DIAGNOSTICO = (1.5, 2.0)                           # fuera de rango: solo para el reporte
REJILLA_S = (0.0, 0.5, 1.0, 1.5)                           # escala de la tabla de marcador
FINAL = "publicado (tras la regla de activación)"
ANFITRIONES = {"mundial_2018": {"rus"}, "mundial_2022": {"qat"}, "euro_2024": {"ger"}}  # Euro 2020: multisede
COLORES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#8e6bd8", "#9c9c9c"]


# ----------------------------------------------------------------------------- datos y estados

def cargar(dir_interim: Path = INTERIM) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    return (pd.read_parquet(dir_interim / "statsbomb_partidos.parquet"),
            pd.read_parquet(dir_interim / "statsbomb_minutos.parquet"),
            pd.read_parquet(dir_interim / "statsbomb_tramos.parquet"))


def estados(partidos: pd.DataFrame, minutos: pd.DataFrame, tiempos=TIEMPOS) -> pd.DataFrame:
    """Una fila por (partido, t) con el estado acumulado al reloj t y el resultado a 90'.

    t = 0: todo en cero · 0 < t < 45: fila (1, t−1) · t = 45: descanso (última fila del 1T)
    45 < t ≤ 90: fila (2, t−1), periodo '2T' (en t = 90 aún falta el descuento).
    """
    cols = [c for c in minutos.columns if c.endswith(("_l", "_v"))]
    m = minutos.set_index(["match_id", "periodo", "minuto"]).sort_index()
    ult1 = minutos[minutos["periodo"] == 1].groupby("match_id")["minuto"].max()
    filas = []
    for _, p in partidos.iterrows():
        mid = p["match_id"]
        for t in tiempos:
            if t == 0:
                vals, periodo = {c: 0.0 for c in cols}, "1T"
            elif t < 45:
                vals, periodo = m.loc[(mid, 1, t - 1), cols].to_dict(), "1T"
            elif t == 45:
                vals, periodo = m.loc[(mid, 1, int(ult1[mid])), cols].to_dict(), "DES"
            else:
                vals, periodo = m.loc[(mid, 2, t - 1), cols].to_dict(), "2T"
            filas.append(dict(match_id=mid, torneo=p["torneo"], t=t, minuto=float(t), periodo=periodo,
                              resultado=int(metricas.resultado(p["gl90"], p["gv90"])), **vals))
    return pd.DataFrame(filas)


def xg_de_estados(est: pd.DataFrame, coef: dict[str, float]) -> tuple[np.ndarray, np.ndarray]:
    """X_t sintético de cada lado con los conteos acumulados (minutos = minutos del reloj)."""
    def lado(s):
        d = pd.DataFrame({"minutos": est["minuto"], "tiros_puerta": est[f"tiros_puerta_{s}"],
                          "tiros_area": est[f"tiros_area_{s}"], "penales": est[f"penales_{s}"]})
        return xg_sintetico.predecir(coef, d)
    return lado("l"), lado("v")


# ----------------------------------------------------------------------------- prior λ_0 (y gancho)

def prior_constante(partidos: pd.DataFrame, torneos=ENTRENAMIENTO) -> float:
    """Goles medios por equipo a 90' en los torneos de entrenamiento (sin localía)."""
    d = partidos[partidos["torneo"].isin(torneos)]
    return float(((d["gl90"] + d["gv90"]) / 2).mean())


def prior_desde_tabla(ruta: Path, partidos: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Gancho: λ por partido desde un CSV/parquet (match_id, lambda_l, lambda_v) congelados ANTES
    de cada partido (CLAUDE.md regla 2; p. ej. un walk-forward de Dixon-Coles internacional)."""
    t = pd.read_parquet(ruta) if str(ruta).endswith(".parquet") else pd.read_csv(ruta)
    t = t.set_index("match_id").reindex(partidos["match_id"])
    if t[["lambda_l", "lambda_v"]].isna().any().any():
        raise ValueError(f"faltan λ para {int(t['lambda_l'].isna().sum())} partidos en {ruta}")
    return t["lambda_l"].to_numpy(dtype=float), t["lambda_v"].to_numpy(dtype=float)


def prior_desde_params(params: dict, partidos: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Gancho: λ de Dixon-Coles internacional (esquema de params_mundial.json, MODELO §3.1):

        log λ_L = c + h·(1 − n) + a_i + d_j + (δ_i − δ_j) + γ·ΔE
        log λ_V = c             + a_j + d_i + (δ_j − δ_i) − γ·ΔE,   ΔE = (Elo_i − Elo_j)/100

    n = 1 (sede neutral) salvo para el anfitrión en su torneo. Exige fecha_corte < fecha de cada
    partido (sin fuga): unos params ajustados con datos posteriores no sirven para validar.
    """
    corte = pd.Timestamp(params["fecha_corte"])
    if (pd.to_datetime(partidos["fecha"]) <= corte).any():
        raise ValueError(f"fuga de información: params con fecha_corte {corte.date()} posterior a partidos evaluados")
    eq, ligas = params["equipos"], params.get("ligas", {})
    c, h, gamma = params["c"], params.get("h", 0.0), params.get("gamma", 0.0)
    lam_l, lam_v = [], []
    for _, p in partidos.iterrows():
        i, j = eq[p["codigo_local"]], eq[p["codigo_visita"]]
        neutral = p["codigo_local"] not in ANFITRIONES.get(p["torneo"], set())
        de = (i.get("elo", 0.0) - j.get("elo", 0.0)) / 100.0
        dl = ligas.get(i.get("liga"), 0.0) - ligas.get(j.get("liga"), 0.0)
        lam_l.append(np.exp(c + h * (0 if neutral else 1) + i["a"] + j["d"] + dl + gamma * de))
        lam_v.append(np.exp(c + j["a"] + i["d"] - dl - gamma * de))
    return np.array(lam_l), np.array(lam_v)


# ----------------------------------------------------------------------------- predicción y métricas

def predecir(est: pd.DataFrame, lam: pd.DataFrame, params: dict, xg: str = "sintetico",
             coef_xg: dict | None = None) -> pd.DataFrame:
    """Agrega p_l, p_e, p_v a los estados. xg ∈ {sintetico, statsbomb, ninguno}.

    Se corre un lote por cada t (todos sus estados necesitan casi los mismos pasos de la DP)."""
    lam = lam.set_index("match_id").reindex(est["match_id"])
    if xg == "sintetico":
        xl, xv = xg_de_estados(est, coef_xg)
    elif xg == "statsbomb":
        xl, xv = est["xg_sb_l"].to_numpy(dtype=float), est["xg_sb_v"].to_numpy(dtype=float)
    else:
        xl = xv = np.full(len(est), np.nan)
    salida = {k: np.empty(len(est)) for k in ("pL", "pE", "pV", "lamL", "lamV")}
    tiempos_est = est["t"].to_numpy()
    for t in np.unique(tiempos_est):
        i = np.flatnonzero(tiempos_est == t)
        r = en_vivo.predecir_lote(est["goles_l"].to_numpy()[i], est["goles_v"].to_numpy()[i],
                                  est["rojas_l"].to_numpy()[i], est["rojas_v"].to_numpy()[i], xl[i], xv[i],
                                  est["minuto"].to_numpy()[i], est["periodo"].to_numpy()[i],
                                  lam["lambda_l"].to_numpy()[i], lam["lambda_v"].to_numpy()[i], params)
        for k in salida:
            salida[k][i] = r[k]
    return est.assign(p_l=salida["pL"], p_e=salida["pE"], p_v=salida["pV"],
                      lambda_l=salida["lamL"], lambda_v=salida["lamV"])


def por_tramo(pred: pd.DataFrame) -> pd.DataFrame:
    """RPS (IC95 bootstrap por partido), log-loss y Brier para cada t."""
    filas = []
    for t, d in pred.groupby("t"):
        p, o = d[["p_l", "p_e", "p_v"]].to_numpy(), d["resultado"].to_numpy()
        r = metricas.rps(p, o)
        media, lo, hi = metricas.bootstrap_ic(r)
        filas.append(dict(t=int(t), n=len(d), rps=media, rps_lo=lo, rps_hi=hi,
                          log_loss=float(metricas.log_loss(p, o).mean()), brier=float(metricas.brier(p, o).mean())))
    return pd.DataFrame(filas)


def rps_por_partido(pred: pd.DataFrame, tiempos=TIEMPOS_CALIBRACION) -> pd.Series:
    """RPS medio de cada partido sobre los t dados (unidad de remuestreo del bootstrap pareado)."""
    d = pred[pred["t"].isin(tiempos)]
    r = metricas.rps(d[["p_l", "p_e", "p_v"]].to_numpy(), d["resultado"].to_numpy())
    return pd.Series(r, index=d.index).groupby(d["match_id"]).mean()


# ----------------------------------------------------------------------------- calibración

def escalar_marcador(s: float, base: dict | None = None) -> dict:
    """Tabla m(Δg)^s (s = 1 → MODELO §6.4; s = 0 → sin efecto marcador)."""
    base = base or en_vivo.PARAMS_DEFECTO["multMarcador"]
    return {k: float(v) ** s for k, v in base.items()}


def a2_minimos_cuadrados(partidos: pd.DataFrame, minutos: pd.DataFrame, torneos=ENTRENAMIENTO) -> dict:
    """â_2 = c0 + c1·[|Δg| ≤ 1] + c2·(goles + rojas) con el estado al reloj 90:00 y c ≥ 0 (NNLS)."""
    from scipy.optimize import nnls

    d = partidos[partidos["torneo"].isin(torneos)]
    f = minutos[(minutos["periodo"] == 2) & (minutos["minuto"] == 89)].set_index("match_id").loc[d["match_id"]]
    X = np.column_stack([np.ones(len(d)), (abs(f["goles_l"] - f["goles_v"]) <= 1).astype(float),
                         f["goles_l"] + f["goles_v"] + f["rojas_l"] + f["rojas_v"]])
    c, _ = nnls(X, d["descuento_2t"].to_numpy(dtype=float))
    return {"a2Base": round(float(c[0]), 3), "a2Cerrado": round(float(c[1]), 3), "a2PorEvento": round(float(c[2]), 3)}


def rejilla(est_tr: pd.DataFrame, lam: pd.DataFrame, coef_xg: dict, variantes_a2: dict) -> pd.DataFrame:
    """RPS medio (t = 15…90) en entrenamiento para cada β_0 × s × variante de â_2.

    Columna `elegible`: β_0 dentro del rango de MODELO §6.1 (los demás son solo diagnóstico)."""
    d = est_tr[est_tr["t"].isin(TIEMPOS_CALIBRACION)]
    filas = []
    for nombre_a2, a2 in variantes_a2.items():
        for s in REJILLA_S:
            for b0 in REJILLA_BETA0 + BETA0_DIAGNOSTICO:
                params = {**en_vivo.PARAMS_DEFECTO, **a2, "beta0": b0, "multMarcador": escalar_marcador(s)}
                pred = predecir(d, lam, params, "sintetico", coef_xg)
                r = metricas.rps(pred[["p_l", "p_e", "p_v"]].to_numpy(), pred["resultado"].to_numpy())
                filas.append(dict(a2=nombre_a2, s=s, beta0=b0, rps=float(r.mean()),
                                  elegible=b0 in REJILLA_BETA0))
    return pd.DataFrame(filas)


# ----------------------------------------------------------------------------- regla de activación

COMPONENTES = ("xG (Gamma-Poisson)", "marcador", "rojas")
APAGADO = {"usarXg": False, "rojaPropia": 1.0, "rojaRival": 1.0}


def con_componentes(calibrado: dict, activos) -> dict:
    """La configuración calibrada con SOLO los componentes de `activos`; el resto apagado.

    Base (ninguno activo) = "Poisson puro": λ_0 pre-partido fijo, perfil H(t) y descuentos, sin
    xG, sin tabla de marcador y sin rojas."""
    out = {**calibrado, **APAGADO, "multMarcador": escalar_marcador(0.0)}
    if "xG (Gamma-Poisson)" in activos:
        out["usarXg"] = calibrado.get("usarXg", True)
    if "marcador" in activos:
        out["multMarcador"] = calibrado["multMarcador"]
    if "rojas" in activos:
        out.update(rojaPropia=calibrado["rojaPropia"], rojaRival=calibrado["rojaRival"])
    return out


def regla_activacion(est_tr: pd.DataFrame, lam: pd.DataFrame, coef_xg: dict, calibrado: dict) -> tuple[pd.DataFrame, float]:
    """Regla 1 (CLAUDE.md) y pedido de Hideki, SOLO en entrenamiento: cada componente se agrega a la
    base con lo elegido en la rejilla y queda activo si el Δ pareado de RPS (t = 15…90, por partido)
    tiene el IC95 bootstrap entero < 0. Si no mejora con un IC que no se solapa, no se activa.
    (Los hiperparámetros salen de la misma rejilla: el IC es optimista; si ni así entra, no entra.)"""
    base = rps_por_partido(predecir(est_tr, lam, con_componentes(calibrado, ()), "sintetico", coef_xg))
    filas = []
    for c in COMPONENTES:
        r = rps_por_partido(predecir(est_tr, lam, con_componentes(calibrado, (c,)), "sintetico", coef_xg))
        d, lo, hi = metricas.bootstrap_diferencia(r.to_numpy(), base.loc[r.index].to_numpy())
        filas.append(dict(componente=c, rps=float(r.mean()), d=d, d_lo=lo, d_hi=hi, entra=bool(hi < 0)))
    return pd.DataFrame(filas), float(base.mean())


# ----------------------------------------------------------------------------- figuras

def _estilo(eje):
    eje.grid(color="#e6e6e6", lw=0.8)
    eje.set_axisbelow(True)
    for lado in ("top", "right"):
        eje.spines[lado].set_visible(False)
    eje.tick_params(colors="#555555", labelsize=9)


def figura_rps(tablas: dict[str, pd.DataFrame], ruta: Path, titulo: str) -> None:
    """RPS por t: la primera serie con banda IC95; el resto como líneas."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, eje = plt.subplots(figsize=(8.5, 4.8))
    for k, (nombre, t) in enumerate(tablas.items()):
        estilo = dict(lw=2.4, ms=6, mec="white", mew=1.5) if k == 0 else dict(lw=1.4, ms=4, alpha=0.9)
        if k == 0:
            eje.fill_between(t["t"], t["rps_lo"], t["rps_hi"], color=COLORES[0], alpha=0.15, lw=0)
        ls = "--" if "entrenamiento" in nombre else "-"
        eje.plot(t["t"], t["rps"], marker="o", ls=ls, color=COLORES[k % len(COLORES)], label=nombre, **estilo)
    eje.set_xticks(list(TIEMPOS))
    eje.set_xticklabels(["0", "15", "30", "45\n(descanso)", "60", "75", "90\n(sin descuento)"])
    eje.set_xlabel("minuto del pronóstico", fontsize=9, color="#555555")
    eje.set_ylabel("RPS medio (menor = mejor)", fontsize=9, color="#555555")
    eje.set_ylim(bottom=0)
    _estilo(eje)
    eje.legend(frameon=False, fontsize=8, loc="lower left")
    eje.set_title(titulo, fontsize=11, color="#222222")
    fig.tight_layout()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta, dpi=150, facecolor="white")
    plt.close(fig)


def figura_calibracion(preds: dict[str, pd.DataFrame], ruta: Path, titulo: str, n_bins: int = 5) -> None:
    """Calibración por quintiles en un t fijo: 3 paneles (local, empate, visita)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ejes = plt.subplots(1, 3, figsize=(12, 4.2), sharex=True, sharey=True)
    nombres = {"local": "Gana local", "empate": "Empate", "visita": "Gana visita"}
    for k, (nombre, d) in enumerate(preds.items()):
        cal = metricas.calibracion(d[["p_l", "p_e", "p_v"]].to_numpy(), d["resultado"].to_numpy(), n_bins=n_bins)
        for eje, (res, g) in zip(ejes, cal.groupby("resultado", sort=False)):
            err = 1.96 * np.sqrt(np.clip(g["frecuencia"] * (1 - g["frecuencia"]), 1e-9, None) / g["n"])
            eje.errorbar(g["p_media"], g["frecuencia"], yerr=err if k == 0 else None, fmt="-o",
                         color=COLORES[k], lw=2 if k == 0 else 1.2, ms=6 if k == 0 else 4, mec="white",
                         capsize=3, label=nombre, alpha=1 if k == 0 else 0.8)
            eje.set_title(nombres[res], fontsize=11, color="#333333")
    for eje in ejes:
        eje.plot([0, 1], [0, 1], color="#9c9c9c", lw=1, ls="--", zorder=0)
        eje.set_xlim(0, 1)
        eje.set_ylim(0, 1)
        _estilo(eje)
        eje.set_xlabel("probabilidad pronosticada (quintil)", fontsize=9, color="#555555")
    ejes[0].set_ylabel("frecuencia observada (IC95)", fontsize=9, color="#555555")
    ejes[0].legend(frameon=False, fontsize=8, loc="upper left")
    fig.suptitle(titulo, fontsize=11, color="#222222")
    fig.tight_layout()
    ruta.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(ruta, dpi=150, facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- reporte

def tabla_tramos_md(t_prueba: pd.DataFrame, t_entr: pd.DataFrame) -> str:
    e = t_entr.set_index("t")
    lineas = ["| t | n | RPS prueba [IC95] | log-loss | Brier | RPS entrenamiento |", "|---|---|---|---|---|---|"]
    for _, f in t_prueba.iterrows():
        lineas.append(f"| {int(f['t'])} | {int(f['n'])} | {f['rps']:.4f} [{f['rps_lo']:.4f}, {f['rps_hi']:.4f}] | "
                      f"{f['log_loss']:.4f} | {f['brier']:.4f} | {e.loc[f['t'], 'rps']:.4f} |")
    return "\n".join(lineas)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prior", default="constante", help="constante | tabla:<ruta> | params:<ruta>")
    ap.add_argument("--figuras", action="store_true")
    ap.add_argument("--exportar", action="store_true", help=f"escribe {SALIDA_PARAMS.relative_to(RAIZ)}")
    ap.add_argument("--registrar", action="store_true", help="agrega la sección a docs/experimentos.md")
    ap.add_argument("--solo-entrenamiento", action="store_true", help="calibra y se detiene sin mirar la prueba")
    a = ap.parse_args(argv)

    partidos, minutos, tramos = cargar()
    est = estados(partidos, minutos)
    entr, prueba = est["torneo"].isin(ENTRENAMIENTO), est["torneo"].isin(PRUEBA)

    # xG sintético SOLO con entrenamiento (sin fuga hacia la prueba)
    coef_xg = xg_sintetico.ajustar(xg_sintetico.regular(tramos, ENTRENAMIENTO)).coef
    # prior λ_0
    if a.prior == "constante":
        lam0 = prior_constante(partidos)
        lam = pd.DataFrame({"match_id": partidos["match_id"], "lambda_l": lam0, "lambda_v": lam0})
        desc_prior = f"constante λ0 = {lam0:.3f} (goles medios por equipo a 90' en entrenamiento, sin localía)"
    else:
        tipo, ruta = a.prior.split(":", 1)
        ll, lv = (prior_desde_tabla(Path(ruta), partidos) if tipo == "tabla"
                  else prior_desde_params(json.loads(Path(ruta).read_text(encoding="utf-8")), partidos))
        lam = pd.DataFrame({"match_id": partidos["match_id"], "lambda_l": ll, "lambda_v": lv})
        desc_prior = a.prior

    # Calibración en entrenamiento: rejilla β_0 × s × â_2 por RPS medio de t = 15…90
    variantes_a2 = {"MODELO": {}, "MCO entrenamiento": a2_minimos_cuadrados(partidos, minutos)}
    rej = rejilla(est[entr], lam, coef_xg, variantes_a2)
    mejor = rej[rej["elegible"]].sort_values("rps", kind="stable").iloc[0]
    final = {**en_vivo.PARAMS_DEFECTO, **variantes_a2[mejor["a2"]], "beta0": float(mejor["beta0"]),
             "multMarcador": escalar_marcador(float(mejor["s"]))}
    for nombre_a2 in variantes_a2:
        print(f"â2 = {nombre_a2} {variantes_a2[nombre_a2]}:")
        print(rej[rej["a2"] == nombre_a2].pivot(index="beta0", columns="s", values="rps").round(5).to_string())
    print(f"elegido: β0 = {mejor['beta0']}, s = {mejor['s']}, â2 = {mejor['a2']} (RPS entr. {mejor['rps']:.5f})")
    if a.solo_entrenamiento:
        print(por_tramo(predecir(est[entr], lam, final, "sintetico", coef_xg)).round(4).to_string(index=False))
        return None

    # 2) regla de activación (solo entrenamiento): lo que no mejora con IC < 0 queda apagado
    calibrado = dict(final)
    activacion, rps_base_tr = regla_activacion(est[entr], lam, coef_xg, calibrado)
    activos = tuple(activacion.loc[activacion["entra"], "componente"])
    final = con_componentes(calibrado, activos)
    print(f"regla de activación (entrenamiento; base Poisson puro RPS {rps_base_tr:.5f}):")
    print(activacion.round(5).to_string(index=False))
    print(f"activos: {', '.join(activos) or 'ninguno (se publica Poisson puro)'}")

    # 3) prueba: una corrida con lo publicado + variantes informativas (cada una cambia UNA cosa)
    variantes = {FINAL: (final, "sintetico")}
    for c in COMPONENTES:
        if c in activos:
            variantes[f"sin {c}"] = (con_componentes(calibrado, tuple(x for x in activos if x != c)), "sintetico")
        else:
            variantes[f"con {c}"] = (con_componentes(calibrado, (*activos, c)), "sintetico")
    variantes |= {
        "todo activado (rejilla, sin la regla)": (calibrado, "sintetico"),
        "MODELO sin calibrar (β0 = 3.25, s = 1)": (dict(en_vivo.PARAMS_DEFECTO), "sintetico"),
        "todo activado con xG de StatsBomb (referencia)": (calibrado, "statsbomb"),
    }
    preds_te = {k: predecir(est[prueba], lam, pr, xg, coef_xg) for k, (pr, xg) in variantes.items()}
    pred_tr = predecir(est[entr], lam, final, "sintetico", coef_xg)
    t_te, t_tr = por_tramo(preds_te[FINAL]), por_tramo(pred_tr)
    print(tabla_tramos_md(t_te, t_tr))
    rpm_final = rps_por_partido(preds_te[FINAL])
    ablacion = []
    for k, d in preds_te.items():
        rpm = rps_por_partido(d)
        dm_, lo, hi = metricas.bootstrap_diferencia(rpm.to_numpy(), rpm_final.loc[rpm.index].to_numpy())
        t = por_tramo(d)
        ablacion.append(dict(variante=k, rps_15_90=float(rpm.mean()), d=dm_, d_lo=lo, d_hi=hi,
                             rps_0=float(t.loc[t["t"] == 0, "rps"].iloc[0]),
                             rps_60=float(t.loc[t["t"] == 60, "rps"].iloc[0])))
    ablacion = pd.DataFrame(ablacion)
    print(ablacion.round(4).to_string(index=False))
    cal60 = metricas.calibracion(*(lambda d: (d[["p_l", "p_e", "p_v"]].to_numpy(), d["resultado"].to_numpy()))(
        preds_te[FINAL].query("t == 60")), n_bins=5)
    print("calibración t = 60 (prueba):")
    print(cal60.round(3).to_string(index=False))
    d60 = preds_te[FINAL].query("t == 60")
    medias60 = {n: (float(d60[c].mean()), float((d60["resultado"] == k).mean()))
                for k, (n, c) in enumerate((("local", "p_l"), ("empate", "p_e"), ("visita", "p_v")))}

    if a.figuras:
        figura_rps({"prueba · publicado": t_te, "entrenamiento · publicado": t_tr,
                    "prueba · todo activado (rejilla)": por_tramo(preds_te["todo activado (rejilla, sin la regla)"]),
                    "prueba · todo activado, xG de StatsBomb": por_tramo(
                        preds_te["todo activado con xG de StatsBomb (referencia)"])},
                   FIGURAS / "envivo_rps_tramos.png",
                   "RPS por minuto del pronóstico · repeticiones StatsBomb (prueba: Mundial 2022 + Euro 2024)")
        figura_calibracion({"prueba (Mundial 2022 + Euro 2024)": preds_te[FINAL].query("t == 60"),
                            "entrenamiento (Mundial 2018 + Euro 2020)": pred_tr.query("t == 60")},
                           FIGURAS / "envivo_calibracion_60.png",
                           "Calibración en el minuto 60 (quintiles) · datos: StatsBomb Open Data")
        print("→ docs/figuras/envivo_rps_tramos.png, docs/figuras/envivo_calibracion_60.png")

    resultado = dict(final=final, calibrado=calibrado, activacion=activacion, rps_base_tr=rps_base_tr,
                     activos=activos, rejilla=rej, mejor=mejor, t_te=t_te, t_tr=t_tr,
                     ablacion=ablacion, cal60=cal60, medias60=medias60, desc_prior=desc_prior, variantes_a2=variantes_a2,
                     n_te=int(prueba.sum() // len(TIEMPOS)), n_tr=int(entr.sum() // len(TIEMPOS)))
    if a.exportar:
        exportar(resultado)
    if a.registrar:
        registrar(resultado)
    return resultado


def exportar(r: dict, ruta: Path = SALIDA_PARAMS) -> None:
    """public/data/envivo.json: parámetros calibrados del modo en vivo (claves de enVivo.js)."""
    params = {k: r["final"][k] for k in en_vivo.PARAMS_DEFECTO}
    js = {"esquema": 1, "version": "1.0.0", "fecha": date.today().isoformat(), "modelo": "envivo_gamma_poisson_dp",
          "params": params,
          "calibracion": {"entrenamiento": ["Mundial 2018", "Euro 2020"], "prior": r["desc_prior"],
                          "criterio": "rejilla β0 × s (escala de la tabla de marcador) × â2 por RPS medio "
                                      "t = 15…90 en entrenamiento; rojas de MODELO §6.4",
                          "elegido": {"beta0": float(r["mejor"]["beta0"]), "s": float(r["mejor"]["s"]),
                                      "a2": str(r["mejor"]["a2"])},
                          "regla_activacion": "cada componente se agrega a Poisson puro en entrenamiento y queda "
                                              "activo solo si el Δ pareado de RPS (t = 15…90) tiene el IC95 entero < 0",
                          "componentes": {x["componente"]: {"delta_rps": round(float(x["d"]), 5),
                                                            "ic95": [round(float(x["d_lo"]), 5), round(float(x["d_hi"]), 5)],
                                                            "activo": bool(x["entra"])}
                                          for _, x in r["activacion"].iterrows()}},
          "validacion": {"prueba": ["Mundial 2022", "Euro 2024"], "partidos": r["n_te"],
                         "rps_por_minuto": {str(int(f["t"])): round(float(f["rps"]), 4) for _, f in r["t_te"].iterrows()}},
          "atribucion": "StatsBomb Open Data", "fuente": "https://github.com/statsbomb/open-data"}
    ruta.write_text(json.dumps(js, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"→ {ruta}")


def registrar(r: dict) -> None:
    """Agrega la sección 'Fase 6' al final de docs/experimentos.md (una sola vez)."""
    texto = EXPERIMENTOS.read_text(encoding="utf-8")
    if titulo_seccion(r) in texto:
        print("docs/experimentos.md ya tiene esta sección de la Fase 6; no se agrega de nuevo")
        return
    EXPERIMENTOS.write_text(texto.rstrip("\n") + "\n\n" + seccion_md(r) + "\n", encoding="utf-8")
    print(f"→ {EXPERIMENTOS}")


def titulo_seccion(r: dict) -> str:
    """Una sección por prior: la constante (Fase 6) y la de Dixon-Coles internacional (tabla o params)."""
    if r["desc_prior"].startswith("constante"):
        return "## Fase 6 — En vivo: repeticiones StatsBomb"
    return "## Fase 6 — En vivo con prior de Dixon-Coles internacional: repeticiones StatsBomb"


def seccion_md(r: dict) -> str:
    f, ab, rej, mejor = r["final"], r["ablacion"], r["rejilla"], r["mejor"]
    opcion_prior = "" if r["desc_prior"].startswith("constante") else f" --prior {r['desc_prior']}"
    tabla = rej[rej["a2"] == mejor["a2"]].pivot(index="beta0", columns="s", values="rps")
    otra = rej[(rej["a2"] != mejor["a2"]) & (rej["beta0"] == mejor["beta0"]) & (rej["s"] == mejor["s"])]
    lineas = [
        "---", "", f"{titulo_seccion(r)} ({date.today().isoformat()})", "",
        f"Generado con `python -m simchamp.evaluacion.repeticion_envivo{opcion_prior} --figuras --exportar --registrar`. "
        f"Entrenamiento: Mundial 2018 + Euro 2020 ({r['n_tr']} partidos); prueba: Mundial 2022 + Euro 2024 "
        f"({r['n_te']} partidos), corrida una sola vez con la configuración elegida en entrenamiento. Resultado "
        "a 90'. Datos: StatsBomb Open Data.", "",
        f"- Prior λ0: {r['desc_prior']}. xG sintético con coeficientes ajustados solo en entrenamiento.",
        "- t = 45 es el descanso; t = 90 es el reloj en 90:00 (falta el descuento).",
        "- Rojas: ×0.68 propia y ×1.30 rival (MODELO; 9 rojas en entrenamiento no alcanzan para calibrar).", "",
        "#### Calibración en entrenamiento", "",
        f"RPS medio (t = 15…90) por β0 (filas) y escala s de la tabla de marcador (columnas; s = 1 es MODELO "
        f"§6.4, s = 0 sin efecto), con â2 = {mejor['a2']} {r['variantes_a2'][mejor['a2']] or '(4.5 + 1.0·[|Δg| ≤ 1] + 0.5·eventos)'}. "
        "β0 = 1.5 y 2.0 están fuera del rango de MODELO: solo diagnóstico.", "",
        "| β0 | " + " | ".join(f"s = {c:g}" for c in tabla.columns) + " |", "|---" * (len(tabla.columns) + 1) + "|"]
    for b0, fila in tabla.iterrows():
        lineas.append(f"| {b0:g} | " + " | ".join(f"{x:.5f}" for x in fila) + " |")
    if len(otra):
        lineas += ["", f"Con la otra fórmula de â2 ({otra['a2'].iloc[0]}) y el mismo β0 y s: RPS "
                   f"{otra['rps'].iloc[0]:.5f} (elegida: {mejor['rps']:.5f})."]
    lineas += ["", f"Elegido en la rejilla: β0 = {mejor['beta0']:g}, s = {mejor['s']:g}, â2 = {mejor['a2']}.", "",
               "#### Regla de activación (entrenamiento)", "",
               "Cada componente se agrega SOLO a la base (Poisson puro: λ0 pre-partido fijo, perfil H(t) y "
               "descuentos, sin xG, sin tabla de marcador y sin rojas) con lo elegido en la rejilla. Queda activo "
               "si el Δ pareado de RPS (t = 15…90, por partido) tiene el IC95 bootstrap entero < 0 (regla 1 de "
               f"CLAUDE.md). Base: RPS {r['rps_base_tr']:.5f}.", "",
               "| componente | RPS entrenamiento | Δ vs base [IC95] | ¿activo? |", "|---|---|---|---|"]
    for _, x in r["activacion"].iterrows():
        lineas.append(f"| {x['componente']} | {x['rps']:.5f} | {x['d']:+.5f} [{x['d_lo']:+.5f}, {x['d_hi']:+.5f}] | "
                      f"{'sí' if x['entra'] else 'no'} |")
    lineas += ["", f"Publicado en `public/data/envivo.json`: {', '.join(r['activos']) or 'ninguno de los tres (Poisson puro)'}"
               f" · â2 = {mejor['a2']}" + (f" · β0 = {f['beta0']:g}" if f.get("usarXg", True) else "") + ".", "",
               "#### RPS por minuto (prueba, configuración publicada)", "", tabla_tramos_md(r["t_te"], r["t_tr"]), "",
               "#### Variantes (prueba; informativas, no se usaron para elegir)", "",
               "Δ = RPS de la variante − RPS de lo publicado, pareado por partido (Δ > 0: la variante es peor). "
               "Regla 1: si el IC incluye 0 no se declara diferencia.", "",
               "| variante | RPS t=0 | RPS t=60 | RPS medio t=15…90 | Δ vs final [IC95] |",
               "|---|---|---|---|---|"]
    for _, x in ab.iterrows():
        lineas.append(f"| {x['variante']} | {x['rps_0']:.4f} | {x['rps_60']:.4f} | {x['rps_15_90']:.4f} | "
                      f"{x['d']:+.4f} [{x['d_lo']:+.4f}, {x['d_hi']:+.4f}] |")
    lineas += ["", "#### Calibración en el minuto 60 (prueba, quintiles)", "",
               "| resultado | quintil | n | p media | frecuencia |", "|---|---|---|---|---|"]
    for _, c in r["cal60"].iterrows():
        lineas.append(f"| {c['resultado']} | {int(c['bin']) + 1} | {int(c['n'])} | {c['p_media']:.3f} | {c['frecuencia']:.3f} |")
    lineas += ["", "Promedio en t = 60, p media vs frecuencia observada: " + "; ".join(
        f"{n} {p:.3f} vs {f:.3f}" for n, (p, f) in r["medias60"].items()) + "."]
    lineas += ["", "Figuras: `docs/figuras/envivo_rps_tramos.png`, `docs/figuras/envivo_calibracion_60.png`, "
               "`docs/figuras/envivo_xg_sintetico.png`."]
    return "\n".join(lineas)


if __name__ == "__main__":
    main()
