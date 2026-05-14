# ONPE 2026 Hadoop MapReduce

Proyecto de Big Data para procesar actas electorales de la ONPE 2026 usando Python, AWS S3, Amazon EMR, HDFS, YARN, Hadoop Streaming y MapReduce. El resultado del procesamiento se visualiza en un dashboard interactivo construido con Streamlit y Plotly.

## Objetivo

Procesar actas electorales de `idEleccion=10` con Hadoop y MapReduce en AWS para obtener:

- conteo de actas por estado;
- votos por agrupacion politica a nivel nacional;
- votos por agrupacion politica a nivel de ubigeo;
- votos por agrupacion politica a nivel regional;
- metricas analiticas para estudiar participacion, voto especial, competitividad y fragmentacion.

## Flujo del proyecto

1. Los JSON originales de actas se normalizan a CSV completos.
2. Los CSV se suben a Amazon S3.
3. Amazon EMR copia los CSV desde S3 hacia HDFS.
4. Hadoop Streaming ejecuta mappers y reducers escritos en Python.
5. MapReduce genera salidas `part-*` en S3.
6. Las salidas se consolidan en archivos livianos para el dashboard.
7. Streamlit presenta los resultados y metricas analiticas.

## Estructura del repositorio

```text
.
├── dashboard/          # Aplicacion Streamlit y datos agregados livianos
├── data/               # Documentacion de datos de entrada
├── mapreduce/          # Mappers y reducer usados en Amazon EMR
├── scripts/            # Scripts de conversion, preparacion y metricas
├── steps/              # Steps usados en Amazon EMR
├── .gitignore
└── README.md
```

## Datos

Por tamano, el repositorio no incluye:

- `raw_json/`: JSON originales de actas;
- `data/full_id10/`: CSV completos generados desde los JSON;
- `BIG_DATA_Informe/`: informe LaTeX y capturas;
- `dashboard/aws_results/`: descargas directas de salidas `part-*` desde S3.

El dashboard si incluye archivos agregados livianos en `dashboard/data`, `dashboard/data_mr` y `dashboard/data_metrics` para poder revisar los resultados sin descargar los datos completos.

## Resultados principales

Con los datos procesados para `idEleccion=10`:

- actas procesadas: `92 766`;
- actas contabilizadas: `90 694`;
- actas para envio al JEE: `2 072`;
- votos contabilizados por MapReduce: `19 729 926`;
- agrupaciones contabilizadas: `41`;
- ubigeos con votos contabilizados: `2 088`;
- regiones con votos contabilizados: `30`.

## Ejecutar dashboard

Instalar dependencias:

```powershell
python -m pip install -r dashboard/requirements.txt
```

Ejecutar:

```powershell
python -m streamlit run dashboard/app.py
```

Abrir:

```text
http://localhost:8501
```

## Reproducir procesamiento local

Con los JSON originales ubicados en `raw_json/`:

```powershell
python scripts/json_to_full_csv.py
python scripts/build_votos_fact_csv.py
```

Esto genera los CSV completos en `data/full_id10/`.

## Procesamiento MapReduce en AWS EMR

Los scripts de `mapreduce/` se suben a S3 y se ejecutan en Amazon EMR con Hadoop Streaming:

- `mapper_actas.py`
- `mapper_votos_nacional_contabilizadas_direct.py`
- `mapper_votos_ubigeo_contabilizadas_direct.py`
- `mapper_votos_region_contabilizadas_direct.py`
- `reducer_sum.py`

Las salidas validas generadas en S3 fueron:

- `actas_por_estado_actualizado_v1/`
- `votos_nacional_contabilizadas_actualizado_v1/`
- `votos_ubigeo_contabilizadas_actualizado_v1/`
- `votos_region_contabilizadas_actualizado_v2/`

Los comandos completos de los steps usados en Amazon EMR estan documentados en:

```text
steps/emr_steps.md
```

## Construir datos del dashboard desde MapReduce

Despues de descargar las salidas `part-*` desde S3 en `dashboard/aws_results/`:

```powershell
python scripts/build_dashboard_data_from_mapreduce.py `
  --actas-dir dashboard/aws_results/actas_por_estado_actualizado_v1 `
  --nacional-dir dashboard/aws_results/votos_nacional_contabilizadas_actualizado_v1 `
  --ubigeo-dir dashboard/aws_results/votos_ubigeo_contabilizadas_actualizado_v1 `
  --region-dir dashboard/aws_results/votos_region_contabilizadas_actualizado_v2 `
  --output-dir dashboard/data_mr
```

Generar metricas:

```powershell
python scripts/build_analysis_metrics.py
```

## Tecnologias

- Python
- Pandas
- Streamlit
- Plotly
- AWS S3
- Amazon EMR
- Hadoop HDFS
- Hadoop YARN
- Hadoop Streaming
- MapReduce
