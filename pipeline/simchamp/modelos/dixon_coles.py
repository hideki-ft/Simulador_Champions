"""Dixon-Coles extendido — MODELO §3 (Etapa 1: pronóstico pre-partido).

Idea simple: cada equipo tiene un ataque a y una debilidad defensiva d; los goles de cada lado
son Poisson con una media λ que sale de sumar fuerzas en escala log. Sobre esa base (Maher, la
línea base A) se agregan, uno a uno, los componentes de la ablación de MODELO §3.4:

    log λ_L = c + h·(1 − n) + a_i + d_j + (δ_L(i) − δ_L(j)) + γ·ΔE          (MODELO §3.1)
    log λ_V = c             + a_j + d_i + (δ_L(j) − δ_L(i)) − γ·ΔE
    ΔE = (Elo_i − Elo_j) / 100                     (i = local, j = visita; sin HFA, ya está en h)

    P(x, y) = τ_ρ(x, y) · Pois(x; λ_L) · Pois(y; λ_V)                       (MODELO §3.2)
    τ(0,0) = 1 − λ_L·λ_V·ρ   τ(0,1) = 1 + λ_L·ρ   τ(1,0) = 1 + λ_V·ρ   τ(1,1) = 1 − ρ   resto 1

    ℓ(θ) = Σ_k φ_k [log τ_k + x_k·log λ_L,k − λ_L,k + y_k·log λ_V,k − λ_V,k]      (MODELO §3.3)
           − κ_a Σ a_i² − κ_d Σ d_i² − κ_δ Σ δ_L²
    φ_k = exp(−ξ·t_k),   ξ = ln 2 / vida_media,   t_k = días entre el partido k y el origen

Qué se ESTIMA (θ̂ = argmax ℓ):
    c   escalar  nivel base de goles (log de los goles de un equipo promedio jugando de visita)
    h   escalar  localía; con `neutral` activo vale 0 en sede neutral (n = 1)
    a   vector   ataque, uno por equipo (a_i > 0 → marca más que el promedio)
    d   vector   debilidad defensiva, uno por equipo (d_j > 0 → recibe más que el promedio)
    δ   vector   fuerza de cada liga doméstica. En un partido de liga se cancela (δ_L − δ_L = 0):
                 solo la identifican los partidos UEFA entre ligas, que hacen de puente
    γ   escalar  peso de la diferencia de Elo (suma al local y resta al visitante)
    ρ   escalar  corrección de los marcadores bajos 0-0, 1-0, 0-1, 1-1
Qué se FIJA (hiperparámetros, elegidos SOLO con el split de tuning): vida_media, κ_a, κ_d, κ_δ,
qué componentes están activos, la ventana (5 temporadas) y el mínimo de partidos por equipo.

Cada componente se activa con un parámetro de `ConfigDC`. Con todo apagado el objetivo es
exactamente el de `maher.py` (mismo ε numérico, misma ventana y mismo mínimo de partidos), y el
ajuste lo reproduce (test). ε = 1e-6 solo elige el representante de norma mínima de las
direcciones libres (a + k con c − k, etc.); el ridge de verdad son los κ.

Ridge = prior: −κ Σ a² equivale a suponer a_i ~ Normal(0, σ²) con κ = 1/(2σ²). Con ridge, un
equipo con pocos partidos queda cerca de 0 (promedio, o lo que diga su Elo si γ > 0).

Gradiente analítico. Sea, para cada partido, g_L = ∂(−ℓ_k)/∂η_L y g_V = ∂(−ℓ_k)/∂η_V
(η = log λ):
    g_L = φ (λ_L − x − ∂log τ/∂η_L)        g_V = φ (λ_V − y − ∂log τ/∂η_V)
    ∂log τ/∂η_L: (0,0) −λ_Lλ_Vρ/τ · (0,1) λ_Lρ/τ ;   ∂log τ/∂η_V: (0,0) −λ_Lλ_Vρ/τ · (1,0) λ_Vρ/τ
    ∂log τ/∂ρ:   (0,0) −λ_Lλ_V/τ · (0,1) λ_L/τ · (1,0) λ_V/τ · (1,1) −1/τ
Entonces (f = −ℓ):
    ∂f/∂c = Σ g_L + Σ g_V            ∂f/∂h = Σ g_L·(1 − n)          ∂f/∂γ = Σ (g_L − g_V)·ΔE
    ∂f/∂ρ = −Σ φ ∂log τ/∂ρ
    ∂f/∂a_i = Σ_{i local} g_L + Σ_{i visita} g_V + 2(κ_a + ε) a_i
    ∂f/∂d_j = Σ_{j visita} g_L + Σ_{j local} g_V + 2(κ_d + ε) d_j
    ∂f/∂δ_L = Σ_{local de L} (g_L − g_V) − Σ_{visita de L} (g_L − g_V) + 2(κ_δ + ε) δ_L

Covarianza (MODELO §3.3, aproximación de Laplace): Σ̂ = (−∇²ℓ(θ̂))⁻¹. El Hessiano sale de
diferencias centrales del gradiente analítico. Si un bloque no tiene ridge (κ = 0) su nivel no
está identificado (a + k, c − k da la misma verosimilitud) y se fija con la restricción Σ = 0:
Σ̂ = Z (Zᵀ H Z)⁻¹ Zᵀ, con Z una base de las direcciones que cumplen las restricciones.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.linalg import null_space
from scipy.optimize import minimize

from simchamp.modelos import matriz as MZ
from simchamp.modelos.maher import filtrar_min_partidos

EPS = 1e-6
ELO_DESCONOCIDO = 1400.0   # equipo sin Elo al origen: rating de recién llegado de liga chica (MODELO §2)
ESCALARES = ("c", "h", "gamma", "rho")
_OPCIONES = dict(maxiter=20000, maxfun=40000, ftol=1e-13, gtol=1e-7)


@dataclass(frozen=True)
class ConfigDC:
    """Qué componentes están activos (MODELO §3.4). Todo apagado = Maher."""

    vida_media: float | None = None   # días; None = sin decaimiento (φ_k = 1)
    kappa_a: float = 0.0              # ridge del ataque
    kappa_d: float = 0.0              # ridge de la defensa
    kappa_l: float = 0.0              # ridge de la fuerza de liga δ
    rho: bool = False                 # corrección τ de Dixon-Coles
    neutral: bool = False             # h = 0 en sede neutral
    liga: bool = False                # fuerza de liga δ
    elo: bool = False                 # γ·ΔE
    eps: float = EPS

    @property
    def xi(self) -> float:
        return 0.0 if not self.vida_media else math.log(2.0) / float(self.vida_media)


@dataclass
class Datos:
    """Partidos de entrenamiento en forma de arreglos (índices enteros y pesos)."""

    il: np.ndarray            # índice del local
    iv: np.ndarray            # índice de la visita
    x: np.ndarray             # goles del local a 90'
    y: np.ndarray             # goles de la visita a 90'
    w: np.ndarray             # pesos φ_k
    n: np.ndarray             # 1.0 si sede neutral
    de: np.ndarray            # ΔE = (Elo_i − Elo_j)/100 con el Elo previo a cada partido
    li: np.ndarray            # índice de la liga del local (M = sin liga)
    lj: np.ndarray            # índice de la liga de la visita
    equipos: list[str]
    ligas: list[str]
    k00: np.ndarray = field(default=None)  # índices de partidos 0-0, 0-1, 1-0, 1-1
    k01: np.ndarray = field(default=None)
    k10: np.ndarray = field(default=None)
    k11: np.ndarray = field(default=None)

    def __post_init__(self):
        x, y = self.x, self.y
        self.k00 = np.flatnonzero((x == 0) & (y == 0))
        self.k01 = np.flatnonzero((x == 0) & (y == 1))
        self.k10 = np.flatnonzero((x == 1) & (y == 0))
        self.k11 = np.flatnonzero((x == 1) & (y == 1))

    @property
    def n_eq(self) -> int:
        return len(self.equipos)

    @property
    def n_lig(self) -> int:
        return len(self.ligas)


@dataclass
class ParamsDC:
    """θ̂ ajustado. a, d alineados con `equipos`; delta con `ligas`."""

    c: float
    h: float
    gamma: float
    rho: float
    equipos: list[str]
    a: np.ndarray
    d: np.ndarray
    ligas: list[str]
    delta: np.ndarray
    config: ConfigDC
    origen: pd.Timestamp | None = None
    liga_de: dict[str, str] = field(default_factory=dict)
    n_partidos: int = 0
    convergio: bool = True
    _theta: np.ndarray | None = field(default=None, repr=False)
    _datos: Datos | None = field(default=None, repr=False)

    def indice(self) -> dict[str, int]:
        return {e: k for k, e in enumerate(self.equipos)}

    def delta_de(self) -> dict[str, float]:
        return dict(zip(self.ligas, map(float, self.delta)))


# ---------------------------------------------------------------- disposición de θ

def _bloques(n: int, m: int) -> dict[str, slice]:
    """θ = [c, h, γ, ρ, a (n), d (n), δ (m)]."""
    return dict(c=slice(0, 1), h=slice(1, 2), gamma=slice(2, 3), rho=slice(3, 4),
                a=slice(4, 4 + n), d=slice(4 + n, 4 + 2 * n), l=slice(4 + 2 * n, 4 + 2 * n + m))


def _libres(cfg: ConfigDC, n: int, m: int) -> np.ndarray:
    """Máscara de los parámetros que se estiman (los apagados quedan fijos en 0)."""
    return np.concatenate([[True, True, cfg.elo, cfg.rho], np.ones(2 * n, bool),
                           np.full(m, cfg.liga, bool)])


def nombres_theta(datos: Datos) -> list[str]:
    return (list(ESCALARES) + [f"a:{e}" for e in datos.equipos] + [f"d:{e}" for e in datos.equipos]
            + [f"l:{l}" for l in datos.ligas])


# ---------------------------------------------------------------- verosimilitud

def _eta(theta: np.ndarray, D: Datos, cfg: ConfigDC) -> tuple[np.ndarray, np.ndarray]:
    """η_L = log λ_L y η_V = log λ_V de cada partido (MODELO §3.1)."""
    N = D.n_eq
    c, h, gam = theta[0], theta[1], theta[2]
    a, d = theta[4:4 + N], theta[4 + N:4 + 2 * N]
    eta_l = c + a[D.il] + d[D.iv]
    eta_v = c + a[D.iv] + d[D.il]
    eta_l = eta_l + (h * (1.0 - D.n) if cfg.neutral else h)
    if cfg.liga:
        dl = np.append(theta[4 + 2 * N:], 0.0)       # índice M = sin liga (δ = 0)
        lig = dl[D.li] - dl[D.lj]
        eta_l, eta_v = eta_l + lig, eta_v - lig
    if cfg.elo:
        eta_l, eta_v = eta_l + gam * D.de, eta_v - gam * D.de
    return eta_l, eta_v


def neg_loglik(theta: np.ndarray, D: Datos, cfg: ConfigDC) -> tuple[float, np.ndarray]:
    """f(θ) = −ℓ(θ) (sin la constante Σ φ log x!y!) y su gradiente analítico completo."""
    N, M = D.n_eq, D.n_lig
    eta_l, eta_v = _eta(theta, D, cfg)
    lam_l, lam_v = np.exp(eta_l), np.exp(eta_v)
    w = D.w
    f = float(np.dot(w, lam_l - D.x * eta_l) + np.dot(w, lam_v - D.y * eta_v))
    g_l = w * (lam_l - D.x)
    g_v = w * (lam_v - D.y)
    g = np.zeros_like(theta)
    if cfg.rho:
        rho = theta[3]
        k00, k01, k10, k11 = D.k00, D.k01, D.k10, D.k11
        ll00 = lam_l[k00] * lam_v[k00]
        t00 = 1.0 - ll00 * rho
        t01 = 1.0 + lam_l[k01] * rho
        t10 = 1.0 + lam_v[k10] * rho
        t11 = 1.0 - rho
        if (t00 <= 0).any() or (t01 <= 0).any() or (t10 <= 0).any() or t11 <= 0:
            return 1e10, np.zeros_like(theta)   # fuera de la región τ > 0: el line search retrocede
        f -= float(np.dot(w[k00], np.log(t00)) + np.dot(w[k01], np.log(t01))
                   + np.dot(w[k10], np.log(t10)) + w[k11].sum() * math.log(t11))
        # ∂(−φ log τ)/∂η
        d00 = w[k00] * ll00 * rho / t00
        g_l[k00] += d00          # cada índice aparece una vez: la suma directa es exacta
        g_v[k00] += d00
        g_l[k01] -= w[k01] * lam_l[k01] * rho / t01
        g_v[k10] -= w[k10] * lam_v[k10] * rho / t10
        g[3] = float(np.dot(w[k00], ll00 / t00) - np.dot(w[k01], lam_l[k01] / t01)
                     - np.dot(w[k10], lam_v[k10] / t10) + w[k11].sum() / t11)
    a, d = theta[4:4 + N], theta[4 + N:4 + 2 * N]
    ka, kd = cfg.kappa_a + cfg.eps, cfg.kappa_d + cfg.eps
    f += ka * float(a @ a) + kd * float(d @ d)
    g[0] = g_l.sum() + g_v.sum()
    g[1] = float(np.dot(g_l, 1.0 - D.n)) if cfg.neutral else g_l.sum()
    if cfg.elo:
        g[2] = float(np.dot(g_l - g_v, D.de))
    g[4:4 + N] = np.bincount(D.il, g_l, N) + np.bincount(D.iv, g_v, N) + 2 * ka * a
    g[4 + N:4 + 2 * N] = np.bincount(D.iv, g_l, N) + np.bincount(D.il, g_v, N) + 2 * kd * d
    if cfg.liga and M:
        dl = theta[4 + 2 * N:]
        kl = cfg.kappa_l + cfg.eps
        f += kl * float(dl @ dl)
        dif = g_l - g_v
        g[4 + 2 * N:] = (np.bincount(D.li, dif, M + 1) - np.bincount(D.lj, dif, M + 1))[:M] + 2 * kl * dl
    return f, g


# ---------------------------------------------------------------- preparación y ajuste

def preparar(train: pd.DataFrame, origen, cfg: ConfigDC, liga_equipo: dict[str, str] | None = None,
             elo_l: np.ndarray | None = None, elo_v: np.ndarray | None = None) -> Datos:
    """Arreglos del ajuste. elo_l/elo_v: Elo PREVIO a cada partido (solo si cfg.elo)."""
    liga_equipo = liga_equipo or {}
    equipos = sorted(set(train["local_id"]) | set(train["visita_id"]))
    idx = {e: k for k, e in enumerate(equipos)}
    ligas = sorted({liga_equipo[e] for e in equipos if e in liga_equipo}) if cfg.liga else []
    il_ = {l: k for k, l in enumerate(ligas)}
    M = len(ligas)
    loc, vis = train["local_id"].to_numpy(), train["visita_id"].to_numpy()
    li = np.array([il_.get(liga_equipo.get(e), M) for e in loc], dtype=np.int64) if cfg.liga \
        else np.zeros(len(train), np.int64)
    lj = np.array([il_.get(liga_equipo.get(e), M) for e in vis], dtype=np.int64) if cfg.liga \
        else np.zeros(len(train), np.int64)
    if cfg.xi > 0:
        t = (pd.Timestamp(origen) - pd.to_datetime(train["fecha"])).dt.days.to_numpy(dtype=float)
        w = np.exp(-cfg.xi * t)
    else:
        w = np.ones(len(train))
    if cfg.elo:
        if elo_l is None or elo_v is None:
            raise ValueError("cfg.elo exige el Elo previo de cada partido de entrenamiento")
        de = (np.asarray(elo_l, float) - np.asarray(elo_v, float)) / 100.0
    else:
        de = np.zeros(len(train))
    return Datos(il=train["local_id"].map(idx).to_numpy(np.int64),
                 iv=train["visita_id"].map(idx).to_numpy(np.int64),
                 x=train["gl90"].to_numpy(dtype=float), y=train["gv90"].to_numpy(dtype=float),
                 w=w, n=train["neutral"].to_numpy(dtype=float) if "neutral" in train else np.zeros(len(train)),
                 de=de, li=li, lj=lj, equipos=equipos, ligas=ligas)


def _cotas_rho(theta: np.ndarray, D: Datos, cfg: ConfigDC) -> tuple[float, float]:
    """Intervalo de ρ con τ > 0 en las 4 celdas para TODOS los partidos de entrenamiento."""
    eta_l, eta_v = _eta(theta, D, cfg)
    lo, hi = MZ.cotas_rho(np.exp(eta_l), np.exp(eta_v))
    return float(lo.max()), float(hi.min())


def _theta_inicial(D: Datos, cfg: ConfigDC, inicial: ParamsDC | None) -> np.ndarray:
    """Ceros y c = log(goles medios por equipo) (MODELO §3.3); o el ajuste anterior (arranque en caliente)."""
    N, M = D.n_eq, D.n_lig
    b = _bloques(N, M)
    th = np.zeros(4 + 2 * N + M)
    th[0] = math.log(max((np.average(D.x, weights=D.w) + np.average(D.y, weights=D.w)) / 2, 0.1))
    if inicial is not None:
        th[0], th[1] = inicial.c, inicial.h
        th[2] = inicial.gamma if cfg.elo else 0.0
        th[3] = inicial.rho if cfg.rho else 0.0
        prev = inicial.indice()
        for k, e in enumerate(D.equipos):
            if e in prev:
                th[b["a"].start + k] = inicial.a[prev[e]]
                th[b["d"].start + k] = inicial.d[prev[e]]
        if cfg.liga:
            pl = inicial.delta_de()
            for k, l in enumerate(D.ligas):
                th[b["l"].start + k] = pl.get(l, 0.0)
    return th


def optimizar(D: Datos, cfg: ConfigDC, theta0: np.ndarray) -> tuple[np.ndarray, bool]:
    """L-BFGS-B sobre los parámetros libres, con cotas de ρ que mantienen τ > 0 (MODELO §3.2)."""
    libre = _libres(cfg, D.n_eq, D.n_lig)
    th = theta0.copy()
    th[~libre] = 0.0

    def obj(z):
        t = th.copy()
        t[libre] = z
        f, g = neg_loglik(t, D, cfg)
        return f, g[libre]

    exito = False
    for _ in range(4):  # las cotas de ρ dependen de λ: se recalculan si el óptimo cambia mucho las λ
        cotas = [(None, None)] * int(libre.sum())
        if cfg.rho:
            lo, hi = _cotas_rho(th, D, cfg)
            pos = int(libre[:3].sum())  # posición de ρ dentro del vector libre
            cotas[pos] = (0.99 * lo, 0.99 * hi)
            th[3] = min(max(th[3], 0.99 * lo), 0.99 * hi)
        res = minimize(obj, th[libre], jac=True, method="L-BFGS-B", bounds=cotas, options=_OPCIONES)
        th[libre] = res.x
        exito = bool(res.success)
        if not cfg.rho:
            break
        lo, hi = _cotas_rho(th, D, cfg)
        if lo < th[3] < hi:
            break
    return th, exito


def ajustar(train: pd.DataFrame, origen, cfg: ConfigDC = ConfigDC(),
            liga_equipo: dict[str, str] | None = None, elo_l=None, elo_v=None,
            inicial: ParamsDC | None = None) -> ParamsDC:
    """MLE penalizado de θ con datos de `train` (todos con fecha < origen: lo garantiza quien llama)."""
    D = preparar(train, origen, cfg, liga_equipo, elo_l, elo_v)
    th, ok = optimizar(D, cfg, _theta_inicial(D, cfg, inicial))
    N, M = D.n_eq, D.n_lig
    b = _bloques(N, M)
    a, d, dl = th[b["a"]].copy(), th[b["d"]].copy(), th[b["l"]].copy()
    # Centrado: (a + k, c − k) no cambia ninguna λ. En el óptimo con ε o ridge ya vale Σa = 0
    # (salvo error numérico); se fija exacto como en maher.py. δ entra solo en diferencias.
    c = th[0] + a.mean() + d.mean()
    a -= a.mean()
    d -= d.mean()
    if M:
        dl -= dl.mean()
    th_c = th.copy()
    th_c[0], th_c[b["a"]], th_c[b["d"]], th_c[b["l"]] = c, a, d, dl
    liga_equipo = liga_equipo or {}
    return ParamsDC(c=float(c), h=float(th[1]), gamma=float(th[2]), rho=float(th[3]), equipos=D.equipos,
                    a=a, d=d, ligas=D.ligas, delta=dl, config=cfg, origen=pd.Timestamp(origen),
                    liga_de={e: liga_equipo[e] for e in D.equipos if e in liga_equipo},
                    n_partidos=len(D.x), convergio=ok, _theta=th_c, _datos=D)


# ---------------------------------------------------------------- predicción

def lambdas(p: ParamsDC, local, visita, neutral=None, elo: dict[str, float] | None = None,
            liga_equipo: dict[str, str] | None = None) -> tuple[np.ndarray, np.ndarray]:
    """λ_L, λ_V (MODELO §3.1) para pares (local, visita).

    Equipo sin datos en el ajuste → a = d = 0 y el δ de su liga si se conoce (liga_equipo).
    elo: Elo CONGELADO en el origen (ctx.elo(origen)); equipo sin Elo → ELO_DESCONOCIDO.
    """
    cfg = p.config
    local, visita = list(local), list(visita)
    idx = p.indice()
    a = np.append(p.a, 0.0)
    d = np.append(p.d, 0.0)
    il = np.array([idx.get(e, -1) for e in local], dtype=np.int64)
    iv = np.array([idx.get(e, -1) for e in visita], dtype=np.int64)
    eta_l = p.c + a[il] + d[iv]
    eta_v = p.c + a[iv] + d[il]
    if cfg.neutral and neutral is not None:
        eta_l = eta_l + p.h * (1.0 - np.asarray(neutral, dtype=float))
    else:
        eta_l = eta_l + p.h
    if cfg.liga:
        ligas = {**(liga_equipo or {}), **p.liga_de}
        dd = p.delta_de()
        dli = np.array([dd.get(ligas.get(e), 0.0) for e in local])
        dlj = np.array([dd.get(ligas.get(e), 0.0) for e in visita])
        eta_l, eta_v = eta_l + dli - dlj, eta_v + dlj - dli
    if cfg.elo:
        elo = elo or {}
        de = (np.array([elo.get(e, ELO_DESCONOCIDO) for e in local])
              - np.array([elo.get(e, ELO_DESCONOCIDO) for e in visita])) / 100.0
        eta_l, eta_v = eta_l + p.gamma * de, eta_v - p.gamma * de
    return np.exp(eta_l), np.exp(eta_v)


def rho_valido(p: ParamsDC, lam_l, lam_v) -> np.ndarray:
    """ρ̂ recortado por partido al intervalo con τ > 0 (solo importa con λ extremas, ~1/|ρ̂| ≈ 10)."""
    lo, hi = MZ.cotas_rho(lam_l, lam_v)
    return np.clip(np.full(np.shape(lam_l), p.rho if p.config.rho else 0.0), 0.999 * lo, 0.999 * hi)


def predecir(p: ParamsDC, obj: pd.DataFrame, elo: dict[str, float] | None = None,
             liga_equipo: dict[str, str] | None = None) -> pd.DataFrame:
    """p_l, p_e, p_v, lambda_l, lambda_v para los partidos objetivo (sin goles)."""
    neutral = obj["neutral"].to_numpy(dtype=float) if "neutral" in obj else None
    lam_l, lam_v = lambdas(p, obj["local_id"], obj["visita_id"], neutral, elo, liga_equipo)
    prob = MZ.prob_1x2(MZ.matriz(lam_l, lam_v, rho_valido(p, lam_l, lam_v)))
    return pd.DataFrame(dict(p_l=prob[:, 0], p_e=prob[:, 1], p_v=prob[:, 2], lambda_l=lam_l,
                             lambda_v=lam_v, rho=np.full(len(obj), p.rho)), index=obj.index)


# ---------------------------------------------------------------- covarianza de Laplace

def hessiano(p: ParamsDC, paso: float = 1e-5) -> tuple[np.ndarray, list[str]]:
    """∇²f(θ̂) (f = −ℓ) sobre los parámetros libres: diferencias centrales del gradiente analítico."""
    D, cfg, th = p._datos, p.config, p._theta
    libre = np.flatnonzero(_libres(cfg, D.n_eq, D.n_lig))
    nombres = nombres_theta(D)
    H = np.empty((len(libre), len(libre)))
    for col, k in enumerate(libre):
        e = np.zeros_like(th)
        e[k] = paso
        gp = neg_loglik(th + e, D, cfg)[1][libre]
        gm = neg_loglik(th - e, D, cfg)[1][libre]
        H[:, col] = (gp - gm) / (2 * paso)
    return 0.5 * (H + H.T), [nombres[k] for k in libre]


def covarianza(p: ParamsDC, paso: float = 1e-5) -> tuple[np.ndarray, list[str]]:
    """Σ̂ = (−∇²ℓ(θ̂))⁻¹ (Laplace). Bloques sin ridge se identifican con Σ = 0 (ver docstring)."""
    H, nombres = hessiano(p, paso)
    cfg = p.config
    filas = []
    for pref, kappa, activo in (("a:", cfg.kappa_a, True), ("d:", cfg.kappa_d, True),
                                ("l:", cfg.kappa_l, cfg.liga)):
        if activo and kappa == 0:
            fila = np.array([1.0 if n.startswith(pref) else 0.0 for n in nombres])
            if fila.any():
                filas.append(fila)
    if not filas:
        return np.linalg.inv(H), nombres
    Z = null_space(np.vstack(filas))
    return Z @ np.linalg.inv(Z.T @ H @ Z) @ Z.T, nombres


# ---------------------------------------------------------------- adaptador walk-forward

def _bool(v) -> bool:
    if isinstance(v, str):
        return v.strip().lower() in ("1", "true", "si", "sí", "on")
    return bool(v)


def _vida(v) -> float | None:
    if v is None or (isinstance(v, str) and v.strip().lower() in ("", "ninguna", "none", "0")):
        return None
    v = float(v)
    return None if v <= 0 else v


class DixonColes:
    """Adaptador para el walk-forward (simchamp.evaluacion.walk_forward).

    Parámetros (todos opcionales; con los valores por defecto es Maher):
        ventana_dias=1825, min_partidos=5        como la línea base A
        vida_media=<días>|ninguna               decaimiento φ (MODELO §3.3)
        kappa=<κ> (atajo: κ_a = κ_d = κ), kappa_a, kappa_d, kappa_l   ridge
        rho, neutral, liga, elo = true|false     componentes
        elo_hist=elo_diario                      archivo de data/interim con el historial de Elo
    """

    nombre = "dixon_coles"

    def __init__(self, ventana_dias: int = 1825, min_partidos: int = 5, vida_media=None,
                 kappa: float | None = None, kappa_a: float = 0.0, kappa_d: float = 0.0,
                 kappa_l: float = 0.0, rho=False, neutral=False, liga=False, elo=False,
                 elo_hist: str = "elo_diario", eps: float = EPS):
        if kappa is not None:
            kappa_a = kappa_d = float(kappa)
        self.ventana_dias = int(ventana_dias)
        self.min_partidos = int(min_partidos)
        self.cfg = ConfigDC(vida_media=_vida(vida_media), kappa_a=float(kappa_a), kappa_d=float(kappa_d),
                            kappa_l=float(kappa_l), rho=_bool(rho), neutral=_bool(neutral),
                            liga=_bool(liga), elo=_bool(elo), eps=float(eps))
        self.elo_hist = str(elo_hist)
        self._ctx_elo = None
        self._previo: ParamsDC | None = None
        self.ultimo: ParamsDC | None = None

    def config(self) -> dict:
        c = self.cfg.__dict__.copy()
        return dict(ventana_dias=self.ventana_dias, min_partidos=self.min_partidos,
                    elo_hist=self.elo_hist, **c)

    def _contexto_elo(self, ctx):
        """Contexto con el historial de Elo pedido (el del walk-forward si es el por defecto)."""
        if self.elo_hist == "elo_diario" and ctx is not None and ctx.elo_hist is not None:
            return ctx
        if self._ctx_elo is None:
            from simchamp.evaluacion.walk_forward import Contexto, cargar_elo_hist
            self._ctx_elo = Contexto(elo_hist=cargar_elo_hist(self.elo_hist),
                                     liga_equipo=getattr(ctx, "liga_equipo", {}) or {})
        return self._ctx_elo

    def ventana(self, train: pd.DataFrame, origen) -> pd.DataFrame:
        t = pd.Timestamp(origen)
        v = train[(train["fecha"] < t) & (train["fecha"] >= t - pd.Timedelta(days=self.ventana_dias))]
        return filtrar_min_partidos(v, self.min_partidos)

    def ajustar_params(self, train: pd.DataFrame, origen, ctx=None) -> tuple[ParamsDC, dict]:
        """Ajuste en el origen. Devuelve (θ̂, Elo congelado en el origen)."""
        v = self.ventana(train, origen)
        liga_equipo = getattr(ctx, "liga_equipo", {}) or {}
        elo_l = elo_v = None
        elo0: dict = {}
        if self.cfg.elo:
            ce = self._contexto_elo(ctx)
            elo_l, elo_v = ce.elo_previo(v)
            elo0 = ce.elo(origen)
        p = ajustar(v, origen, self.cfg, liga_equipo, elo_l, elo_v, self._previo)
        self._previo = self.ultimo = p
        return p, elo0

    def ajustar(self, train: pd.DataFrame, origen, ctx=None):
        p, elo0 = self.ajustar_params(train, origen, ctx)
        liga_equipo = getattr(ctx, "liga_equipo", {}) or {}

        def predictor(obj: pd.DataFrame) -> pd.DataFrame:
            return predecir(p, obj, elo0, liga_equipo)

        return predictor


def config_desde(params: dict) -> ConfigDC:
    """ConfigDC a partir de los mismos parámetros que acepta DixonColes (para exportar)."""
    return DixonColes(**params).cfg


__all__ = ["ConfigDC", "Datos", "ParamsDC", "DixonColes", "ajustar", "covarianza", "hessiano",
           "lambdas", "neg_loglik", "predecir", "preparar", "config_desde"]
