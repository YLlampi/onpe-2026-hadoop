# Datos de entrada

Esta carpeta documenta los datos usados por el pipeline.

Los CSV completos se generan localmente en:

```text
data/full_id10/
```

Esa carpeta no se versiona en GitHub porque contiene archivos grandes. Los archivos esperados son:

- `actas_id10_full.csv`
- `detalles_id10_full.csv`
- `candidatos_id10_full.csv`
- `linea_tiempo_id10_full.csv`
- `votos_detalle_id10_full.csv`

Estos CSV se suben a S3 y luego se copian a HDFS para ser procesados con Hadoop MapReduce.

Para regenerarlos desde los JSON originales:

```powershell
python scripts/json_to_full_csv.py
python scripts/build_votos_fact_csv.py
```
