# MapReduce

Scripts usados con Hadoop Streaming en Amazon EMR para procesar los CSV electorales distribuidos en HDFS.

## Scripts

- `mapper_actas.py`: cuenta actas por estado.
- `mapper_votos_nacional_contabilizadas_direct.py`: suma votos nacionales por agrupacion politica.
- `mapper_votos_ubigeo_contabilizadas_direct.py`: suma votos por `idUbigeo` y agrupacion politica.
- `mapper_votos_region_contabilizadas_direct.py`: suma votos por region y agrupacion politica.
- `reducer_sum.py`: suma los valores emitidos por los mappers para cada clave.

## Entradas principales

```text
/elecciones/full_id10/actas_id10_full.csv
/elecciones/full_id10/votos_detalle_id10_full.csv
```

## Salidas finales en S3

```text
s3://onpe-elecciones-2026-yllampi/elecciones/resultados/actas_por_estado_actualizado_v1/
s3://onpe-elecciones-2026-yllampi/elecciones/resultados/votos_nacional_contabilizadas_actualizado_v1/
s3://onpe-elecciones-2026-yllampi/elecciones/resultados/votos_ubigeo_contabilizadas_actualizado_v1/
s3://onpe-elecciones-2026-yllampi/elecciones/resultados/votos_region_contabilizadas_actualizado_v2/
```

Cada salida contiene archivos `_SUCCESS` y `part-*`, generados por Hadoop al finalizar correctamente los jobs.
