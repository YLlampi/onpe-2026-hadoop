# Scripts

Utilidades del pipeline ONPE 2026.

## Preparacion de datos

- `json_to_full_csv.py`: genera los CSV completos desde `raw_json/`.
- `append_single_json_to_full_csv.py`: incorpora un JSON individual a los CSV existentes.
- `build_votos_fact_csv.py`: construye `votos_detalle_id10_full.csv`, tabla de hechos usada por MapReduce.

## Dashboard y resultados

- `build_dashboard_data.py`: genera resumenes locales desde los CSV completos.
- `build_dashboard_data_from_mapreduce.py`: consolida salidas `part-*` de MapReduce en archivos para Streamlit.
- `build_analysis_metrics.py`: genera metricas regionales avanzadas para el dashboard.
- `rebuild_mr_region_from_ubigeo.py`: reconstruye resultados regionales desde la salida por ubigeo cuando se requiere recalcular el mapeo regional.

## Flujo recomendado

```powershell
python scripts/json_to_full_csv.py
python scripts/build_votos_fact_csv.py
python scripts/build_dashboard_data_from_mapreduce.py `
  --actas-dir dashboard/aws_results/actas_por_estado_actualizado_v1 `
  --nacional-dir dashboard/aws_results/votos_nacional_contabilizadas_actualizado_v1 `
  --ubigeo-dir dashboard/aws_results/votos_ubigeo_contabilizadas_actualizado_v1 `
  --region-dir dashboard/aws_results/votos_region_contabilizadas_actualizado_v2 `
  --output-dir dashboard/data_mr
python scripts/build_analysis_metrics.py
```
