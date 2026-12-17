"""Pipeline del motor v2 del Simulador Champions (ver CLAUDE.md y docs/MODELO.md)."""

import os

__version__ = "2.0.0"

# Reproducibilidad bit a bit (auditoría 2026-12-17, hallazgo (c)1). OpenBLAS reparte las sumas de
# las multiplicaciones de matrices entre hilos, y el orden de las sumas cambia el redondeo en la
# última cifra. L-BFGS-B (gtol 1e-7) se detiene entonces en puntos que difieren hasta ~3e-5 en a, d
# entre una máquina de 2 núcleos y una de 4 (medido con params_ucl.json, corte 2026-12-17). Se fija
# en 2 hilos, que es con lo que se generaron los artefactos publicados. Va aquí porque OpenBLAS lee
# la variable al cargarse, y el paquete se importa antes que numpy en `python -m simchamp...`.
# setdefault: quien exporte otro valor lo conserva. Con 1 solo núcleo OpenBLAS usa 1 hilo igual.
for _var in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_var, "2")
