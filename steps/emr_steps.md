# Steps de Amazon EMR

Este archivo contiene los steps usados para ejecutar el laboratorio en Amazon EMR con Hadoop Streaming y MapReduce.

Configuracion comun para todos los steps:

```text
Step type: Custom JAR
Jar location: command-runner.jar
Action on failure: Continue
```

Bucket usado:

```text
s3://onpe-elecciones-2026-yllampi/
```

Ruta de entrada en S3:

```text
s3://onpe-elecciones-2026-yllampi/elecciones/full_id10/
```

Ruta de entrada en HDFS:

```text
/elecciones/full_id10/
```

## 01 crear carpeta hdfs

Argument:

```bash
hdfs dfs -mkdir -p /elecciones/full_id10
```

Este step crea la carpeta de trabajo dentro de HDFS.

## 02 copiar csv a hdfs

Argument:

```bash
hdfs dfs -cp s3://onpe-elecciones-2026-yllampi/elecciones/full_id10/*.csv /elecciones/full_id10/
```

Este step copia los CSV desde Amazon S3 hacia HDFS. En este punto Hadoop divide los archivos en bloques y los almacena en los nodos Core del cluster.

## 03 diagnostico hdfs

Argument:

```bash
hdfs dfs -ls /elecciones/full_id10/
```

Este step verifica que los archivos CSV ya existan dentro de HDFS.

## 03b diagnostico simple

Argument:

```bash
hdfs dfs -du -h /elecciones/full_id10/
```

Este step muestra el tamano de los archivos cargados en HDFS.

## 04 actas por estado

Argument:

```bash
hadoop jar /usr/lib/hadoop-mapreduce/hadoop-streaming.jar -files s3://onpe-elecciones-2026-yllampi/elecciones/mapreduce/mapper_actas.py,s3://onpe-elecciones-2026-yllampi/elecciones/mapreduce/reducer_sum.py -mapper mapper_actas.py -reducer reducer_sum.py -input /elecciones/full_id10/actas_id10_full.csv -output s3://onpe-elecciones-2026-yllampi/elecciones/resultados/actas_por_estado_actualizado_v1
```

Salida valida:

```text
s3://onpe-elecciones-2026-yllampi/elecciones/resultados/actas_por_estado_actualizado_v1/
```

Resultado esperado:

```text
Contabilizada        90694
Para envio al JEE     2072
```

## 05 votos nacional contabilizadas

Argument:

```bash
hadoop jar /usr/lib/hadoop-mapreduce/hadoop-streaming.jar -files s3://onpe-elecciones-2026-yllampi/elecciones/mapreduce/mapper_votos_nacional_contabilizadas_direct.py,s3://onpe-elecciones-2026-yllampi/elecciones/mapreduce/reducer_sum.py -mapper mapper_votos_nacional_contabilizadas_direct.py -reducer reducer_sum.py -input /elecciones/full_id10/votos_detalle_id10_full.csv -output s3://onpe-elecciones-2026-yllampi/elecciones/resultados/votos_nacional_contabilizadas_actualizado_v1
```

Salida valida:

```text
s3://onpe-elecciones-2026-yllampi/elecciones/resultados/votos_nacional_contabilizadas_actualizado_v1/
```

Este step suma votos por agrupacion politica a nivel nacional usando solo actas contabilizadas.

## 06 votos ubigeo contabilizadas

Argument:

```bash
hadoop jar /usr/lib/hadoop-mapreduce/hadoop-streaming.jar -files s3://onpe-elecciones-2026-yllampi/elecciones/mapreduce/mapper_votos_ubigeo_contabilizadas_direct.py,s3://onpe-elecciones-2026-yllampi/elecciones/mapreduce/reducer_sum.py -mapper mapper_votos_ubigeo_contabilizadas_direct.py -reducer reducer_sum.py -input /elecciones/full_id10/votos_detalle_id10_full.csv -output s3://onpe-elecciones-2026-yllampi/elecciones/resultados/votos_ubigeo_contabilizadas_actualizado_v1
```

Salida valida:

```text
s3://onpe-elecciones-2026-yllampi/elecciones/resultados/votos_ubigeo_contabilizadas_actualizado_v1/
```

Este step suma votos por `idUbigeo` y agrupacion politica usando solo actas contabilizadas.

## 07 votos region contabilizadas

Argument:

```bash
hadoop jar /usr/lib/hadoop-mapreduce/hadoop-streaming.jar -files s3://onpe-elecciones-2026-yllampi/elecciones/mapreduce/mapper_votos_region_contabilizadas_direct.py,s3://onpe-elecciones-2026-yllampi/elecciones/mapreduce/reducer_sum.py -mapper mapper_votos_region_contabilizadas_direct.py -reducer reducer_sum.py -input /elecciones/full_id10/votos_detalle_id10_full.csv -output s3://onpe-elecciones-2026-yllampi/elecciones/resultados/votos_region_contabilizadas_actualizado_v2
```

Salida valida:

```text
s3://onpe-elecciones-2026-yllampi/elecciones/resultados/votos_region_contabilizadas_actualizado_v2/
```

Este step suma votos por region y agrupacion politica. El mapper usa el mapeo regional correcto para el ubigeo electoral de ONPE.

## Steps usados para actualizar los CSV en HDFS

Estos steps se usaron cuando se agrego el archivo faltante `077042.json` y se regeneraron los CSV.

## 08 limpiar csv antiguos hdfs

Argument:

```bash
hdfs dfs -rm -f /elecciones/full_id10/*.csv
```

Elimina los CSV anteriores de HDFS para evitar mezclar versiones.

## 09 copiar csv actualizados a hdfs

Argument:

```bash
hdfs dfs -cp s3://onpe-elecciones-2026-yllampi/elecciones/full_id10/*.csv /elecciones/full_id10/
```

Copia nuevamente los CSV actualizados desde S3 hacia HDFS.

## Notas importantes

- No reutilizar una carpeta de salida si ya existe en S3. Hadoop falla cuando el directorio de salida ya existe.
- Los scripts deben estar previamente subidos a `s3://onpe-elecciones-2026-yllampi/elecciones/mapreduce/`.
- Los CSV deben estar previamente subidos a `s3://onpe-elecciones-2026-yllampi/elecciones/full_id10/`.
- Primero se copian datos a HDFS; despues se ejecutan los jobs MapReduce.
- Si el step no muestra YARN Application ID, probablemente fallo antes de que el job MapReduce arrancara.
- Si el step genera `_SUCCESS`, el job termino correctamente.
- Los archivos `part-*` son la salida real de MapReduce.
