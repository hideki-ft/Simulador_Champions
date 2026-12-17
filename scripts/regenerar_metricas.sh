#!/usr/bin/env bash
# Regenera public/data/backtest/trps.json y public/data/metricas.json (página de Metodología)
# a partir de las predicciones del holdout guardadas por walk_forward (data/interim/preds) y del
# backtest de torneo. No reajusta nada ni vuelve a tocar el holdout: solo agrega resultados.
set -euo pipefail
raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$raiz"

for t in 2024-25 2025-26; do
  node scripts/backtest_trps.mjs --comp UCL --params "public/data/backtest/params_ucl_$t.json" \
    --calendario "motor/tests/fixtures/calendario_ucl_$t.json" --n 10000 --semilla 2026 \
    --agregar public/data/backtest/trps.json
done

cd pipeline
python -m simchamp.exportar.metricas --split holdout \
  --ucl "Motor v1=motor_v1" "Motor v1 calibrado=motor_v1__media_xg=0.4" \
        "Maher (línea base)=maher__min_partidos=5__ventana_dias=1825" \
        "Dixon-Coles final=dixon_coles__neutral=True" \
  --referencia "Maher (línea base)" \
  --ligas "Dixon-Coles final=dixon_coles__neutral=True" "Mercado (cuotas de cierre)=mercado" \
          "Dixon-Coles + mercado=dixon_coles__neutral=True+mkt__w=1.00" \
  --mercado "Mercado (cuotas de cierre)" \
  --trps ../public/data/backtest/trps.json \
  --figura "docs/figuras/fase3_calibracion_ucl_holdout.png=Calibración en UCL (holdout 2021-22 a 2025-26): probabilidad pronosticada contra frecuencia observada"
