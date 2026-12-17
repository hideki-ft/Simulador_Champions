#!/usr/bin/env bash
# Regenera public/data/backtest/trps.json y public/data/metricas.json (página de Metodología)
# a partir de las predicciones del holdout guardadas por walk_forward (data/interim/preds) y del
# backtest de torneo. No reajusta nada ni vuelve a tocar el holdout: solo agrega resultados.
set -euo pipefail
raiz="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$raiz"

# Orden de la vuelta en cuartos y semis: en 2024-25 salió del sorteo; en 2025-26, de la clasificación.
for t in 2024-25:sorteo 2025-26:clasificacion; do
  node scripts/backtest_trps.mjs --comp UCL --params "public/data/backtest/params_ucl_${t%%:*}.json" \
    --calendario "motor/tests/fixtures/calendario_ucl_${t%%:*}.json" --n 10000 --semilla 2026 \
    --orden-vuelta "${t##*:}" --agregar public/data/backtest/trps.json
done
for y in 2018 2022 2026; do
  node scripts/backtest_trps.mjs --comp Mundial --params "public/data/backtest/params_mundial_$y.json" \
    --calendario "public/data/backtest/calendario_mundial_$y.json" --n 10000 --semilla 2026 \
    --agregar public/data/backtest/trps.json
done

sel=()
if [[ -f public/data/backtest/metricas_selecciones.json ]]; then
  sel=(--selecciones ../public/data/backtest/metricas_selecciones.json)
fi

cd pipeline
python -m simchamp.exportar.metricas --split holdout \
  --ucl "Motor v1=motor_v1" "Motor v1 calibrado=motor_v1__media_xg=0.4" \
        "Maher (línea base)=maher__min_partidos=5__ventana_dias=1825" \
        "Dixon-Coles final=dixon_coles__neutral=True" \
  --referencia "Maher (línea base)" \
  --ligas "Dixon-Coles final=dixon_coles__neutral=True" "Mercado (cuotas de cierre)=mercado" \
          "Dixon-Coles + mercado=dixon_coles__neutral=True+mkt__w=1.00" \
  --mercado "Mercado (cuotas de cierre)" \
  --trps ../public/data/backtest/trps.json "${sel[@]}" \
  --figura "docs/figuras/fase3_calibracion_ucl_holdout.png=Calibración en UCL (holdout 2021-22 a 2025-26): probabilidad pronosticada contra frecuencia observada"
