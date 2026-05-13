# Dashboard ONPE 2026

Dashboard interactivo construido con Streamlit y Plotly para explorar resultados generados por el pipeline Hadoop MapReduce.

## Fuentes de datos

La aplicacion puede trabajar con dos fuentes:

- `MapReduce AWS`: resultados consolidados desde los archivos `part-*` generados en Amazon EMR.
- `Local CSV resumido`: resumen local generado desde los CSV completos.

Para la presentacion del laboratorio se recomienda usar `MapReduce AWS`, porque corresponde al procesamiento distribuido ejecutado en AWS.

## Archivos incluidos

El repositorio incluye archivos agregados livianos:

```text
dashboard/data/
dashboard/data_mr/
dashboard/data_metrics/
```

No se incluye `dashboard/aws_results/`, porque contiene descargas directas de las carpetas `part-*` de S3. Si se desea reconstruir `dashboard/data_mr`, se pueden descargar nuevamente esas salidas desde S3 y ejecutar el script correspondiente.

## Instalar dependencias

Desde la raiz del proyecto:

```powershell
python -m pip install -r dashboard/requirements.txt
```

## Ejecutar

```powershell
python -m streamlit run dashboard/app.py
```

La aplicacion abre en:

```text
http://localhost:8501
```

## Reconstruir datos desde salidas MapReduce

Descargar desde S3 las carpetas finales en `dashboard/aws_results/`:

```text
dashboard/aws_results/
  actas_por_estado_actualizado_v1/
  votos_nacional_contabilizadas_actualizado_v1/
  votos_ubigeo_contabilizadas_actualizado_v1/
  votos_region_contabilizadas_actualizado_v2/
```

Luego ejecutar:

```powershell
python scripts/build_dashboard_data_from_mapreduce.py `
  --actas-dir dashboard/aws_results/actas_por_estado_actualizado_v1 `
  --nacional-dir dashboard/aws_results/votos_nacional_contabilizadas_actualizado_v1 `
  --ubigeo-dir dashboard/aws_results/votos_ubigeo_contabilizadas_actualizado_v1 `
  --region-dir dashboard/aws_results/votos_region_contabilizadas_actualizado_v2 `
  --output-dir dashboard/data_mr
```

## Generar metricas analiticas

```powershell
python scripts/build_analysis_metrics.py
```

Esto crea indicadores regionales de:

- calidad de contabilizacion;
- participacion;
- voto blanco, nulo e impugnado;
- competitividad;
- fragmentacion;
- desviaciones respecto al promedio nacional.
