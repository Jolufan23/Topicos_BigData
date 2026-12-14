# Actividad: métricas de rendimiento

**Enunciado (diapositiva 15):** métrica práctica a discutir: throughput (MB/s), latencia (ms) e IOPS. Explicar cómo medirlas en un clúster.

## 1. Las tres métricas

| Métrica | Qué mide | Unidad | Pregunta que responde | Pesa más en |
|---|---|---|---|---|
| **Throughput** (rendimiento) | Cuántos datos se procesan o se mueven por unidad de tiempo | MB/s (o registros/s) | ¿Cuánto tarda en pasar todo el volumen? | Procesos batch y ETL, como MapReduce, Spark o una carga masiva |
| **Latencia** | Cuánto tarda **una** operación, desde que se pide hasta que termina | ms | ¿Cuánto espera un usuario, o un evento? | Streaming, consultas interactivas, APIs |
| **IOPS** | Cuántas operaciones de lectura o escritura hace el disco por segundo | operaciones/s | ¿Cuántos accesos pequeños aguanta el disco? | Bases de datos y NoSQL (MongoDB, HBase) |

Las tres están relacionadas:

- **Throughput = IOPS × tamaño de cada operación.** 10 000 IOPS de 4 KiB son apenas 40 MB/s. Por eso HDFS usa bloques grandes (128 MB): pocas operaciones grandes dan mucho throughput.
- **IOPS ≈ operaciones en paralelo ÷ latencia** (Ley de Little). Si cada lectura tarda 0,1 ms y se hace una a la vez, salen como máximo unas 10 000 IOPS. Para tener más IOPS hay que lanzar operaciones en paralelo.
- **Mucho throughput no significa poca latencia.** Un job de MapReduce mueve cientos de MB/s, pero tarda decenas de segundos solo en arrancar. Por eso se habla del dilema *batch vs. streaming* (diapositiva 7).

La latencia se reporta con **percentiles**, no solo con el promedio. p50 es la mediana: la mitad de las operaciones tarda menos que eso. p99 es el valor que solo supera el 1 % más lento, que es lo que sufren los usuarios en los peores momentos.

## 2. Cómo se miden en un clúster

Hay dos formas, y en la práctica se usan ambas:

- **Pruebas sintéticas (benchmarks):** se genera una carga controlada y se mide. Sirven para conocer la capacidad del clúster antes de usarlo, o para comparar configuraciones.
- **Monitoreo continuo:** se observa el clúster con la carga real, todo el tiempo, para detectar cuellos de botella y degradaciones.

| Nivel | Herramienta | Qué mide | Ejemplo |
|---|---|---|---|
| HDFS | **TestDFSIO** (viene con Hadoop) | Throughput de escritura y lectura en MB/s, con un job de MapReduce | `TestDFSIO -write -nrFiles 2 -size 256MB` |
| HDFS | **NNBench** (viene con Hadoop) | Latencia y operaciones por segundo del NameNode (crear, abrir, borrar archivos) | `nnbench -operation create_write` |
| HDFS | Peticiones a **WebHDFS** cronometradas | Latencia de una operación, sin el arranque de la JVM | `curl -w "%{time_total}" "http://localhost:9870/webhdfs/v1/ruta?op=GETFILESTATUS"` |
| Disco de cada nodo | **fio** | IOPS, latencia y throughput, controlando tamaño de bloque y paralelismo | `fio --rw=randread --bs=4k --iodepth=8 ...` |
| Disco de cada nodo | **iostat -x** (paquete sysstat) | Mientras corre la carga: IOPS (`r/s`, `w/s`), MB/s, latencia (`r_await`, `w_await`) y uso (`%util`) | `iostat -dxm 1` |
| Red entre nodos | **iperf3** y `ping` | Throughput y latencia de la red | `iperf3 -c nodo2` |
| Jobs | Interfaz de YARN (8088), Spark UI, contadores del job | Duración de cada job y etapa, MB leídos y escritos, *shuffle* | En el navegador |
| Todo el clúster | Endpoints **JMX** de cada servicio, **Prometheus + Grafana**, Ambari o Cloudera Manager | Contadores y promedios publicados todo el tiempo | `curl http://localhost:9864/jmx` |

Buenas prácticas para que los números sirvan:

1. **Calentar** primero y no contar esas primeras operaciones.
2. **Repetir** y reportar percentiles, no una sola medición.
3. **Aislar la prueba.** Si otra cosa usa el mismo disco o CPU, el resultado no vale. Nos pasó: la primera corrida coincidió con otra prueba y la repetimos.
4. **Vaciar la caché** antes de medir lecturas. Si no, se mide la RAM y no el disco.
5. **Anotar la configuración:** número de nodos, replicación, tamaño de bloque, tipo de disco. Sin eso, los números no se pueden comparar.
6. **Medir por nodo y en total.** En un clúster, el throughput total es la suma de lo que aporta cada nodo, hasta que la red se vuelve el límite.

## 3. Lo medimos en nuestro clúster

[`medir_metricas.py`](medir_metricas.py) hace las tres mediciones en el clúster Hadoop que instalamos en WSL. Se ejecuta en Ubuntu como el usuario `hadoop`, con HDFS y YARN arrancados:

```bash
python3 medir_metricas.py
```

Tarda unos 5 minutos y solo usa la librería estándar de Python. Al final borra los datos de prueba y deja los resultados en `~/resultados_metricas/`.

### Configuración

| | |
|---|---|
| Clúster | Hadoop 3.5.0 en **un solo nodo**: NameNode, DataNode, ResourceManager y NodeManager en la misma máquina |
| Máquina | WSL2 con Ubuntu 26.04, 16 núcleos virtuales, 4,8 GB de RAM |
| Disco | Disco virtual de WSL (un archivo VHDX) sobre el SSD de la laptop |
| HDFS | Replicación 1, bloques de 128 MB |
| También en marcha | Metastore y HiveServer2 de Hive, y PostgreSQL |

### Resultados (14/12/2026)

**Throughput**

| Prueba | Resultado |
|---|---|
| HDFS, escritura (TestDFSIO, 2 archivos de 256 MB) | **49,4 MB/s** por tarea. El job completo tardó 33,1 s |
| HDFS, lectura de los mismos archivos, sin caché | **188,7 MB/s** por tarea. El job completo tardó 29,3 s |
| Disco, con `iostat` mientras HDFS escribía | Pico de 134 MB/s y 161 IOPS, con 2,4 ms por escritura |
| Disco, con `iostat` mientras HDFS leía | Pico de 369 MB/s y 3 093 IOPS, con 0,54 ms por lectura |
| Disco, secuencial en bloques de 1 MiB | Lectura **1 115 MB/s**, escritura **798 MB/s** |

**Latencia** (200 peticiones por prueba, tras 10 de calentamiento)

| Prueba | p50 | p95 | p99 |
|---|---|---|---|
| Consultar los metadatos de un archivo en HDFS (WebHDFS, solo el NameNode) | 5,4 ms | 7,1 ms | 13,4 ms |
| Leer un archivo de 4 KiB de HDFS (WebHDFS: NameNode y luego DataNode) | 11,6 ms | 16,5 ms | 21,8 ms |
| Leer el mismo archivo con `hdfs dfs -cat` | 2 270 ms en promedio | | |
| Un `INSERT` de una fila en Hive (medido al instalar Hive) | 56 a 61 s | | |

**IOPS del disco** (bloques de 4 KiB en posiciones al azar, sin la caché de Linux, 8 s por prueba)

| Prueba | IOPS | Latencia p50 | Latencia p99 | Equivale a |
|---|---|---|---|---|
| Lectura, 1 operación a la vez | **3 674** | 0,25 ms | 0,48 ms | 14 MB/s |
| Lectura, 8 operaciones en paralelo | **16 200** | 0,42 ms | 1,33 ms | 63 MB/s |
| Escritura sincrónica (espera confirmación, como el *commit* de una base de datos) | **1 133** | 0,85 ms | 1,31 ms | 4 MB/s |

Por monitoreo continuo, el DataNode publica en `http://localhost:9864/jmx` sus contadores acumulados. Desde que arrancó llevaba 1 458 MB escritos, 1 466 MB leídos y 134 bloques escritos (incluye las pruebas de Hive). Herramientas como Prometheus leen esos mismos datos cada pocos segundos para graficarlos.

### Qué nos dicen los números

1. **El throughput depende del tamaño de cada operación.** El mismo disco lee 1 115 MB/s en bloques de 1 MiB, pero solo 63 MB/s en bloques de 4 KiB al azar, aun con 8 en paralelo. Por eso HDFS trabaja con bloques de 128 MB y lecturas secuenciales, y no le van bien los archivos pequeños.
2. **La Ley de Little se cumple.** Con una operación a la vez, 0,27 ms por lectura dan 1 ÷ 0,00027 ≈ 3 700 IOPS, justo lo medido. Con 8 en paralelo las IOPS suben 4,4 veces y no 8, porque la latencia también sube (de 0,25 a 0,42 ms): el disco empieza a hacer cola.
3. **HDFS añade capas sobre el disco.** El disco escribe 798 MB/s, pero cada tarea de TestDFSIO escribió a 49 MB/s. Los datos pasan por el cliente de HDFS, viajan al DataNode por un socket (aunque esté en la misma máquina) y se les calcula una suma de verificación. Además, las tareas comparten 4,8 GB de RAM con Hive.
4. **Un job batch tiene mucho throughput y mucha latencia.** Las tareas movían 49 MB/s, pero el job de 512 MB tardó 33 s de punta a punta (unos 15 MB/s), porque una parte se va en arrancar contenedores y JVMs en YARN. Un `INSERT` de una sola fila en Hive tardó casi un minuto por la misma razón. Para consultas interactivas se usan motores con procesos ya levantados (Spark, Tez con LLAP, Trino), y para tiempo real, streaming.
5. **Hay que medir lo correcto.** Leer 4 KiB por WebHDFS tomó 12 ms, pero con `hdfs dfs -cat` tomó 2,3 s: el 99 % es arrancar Java. Una prueba hecha con el comando mediría Java, no HDFS.
6. **El promedio esconde a los lentos.** El p99 de los metadatos (13,4 ms) es 2,5 veces el p50. Si un servicio promete responder en 10 ms, el 1 % de las peticiones no cumple.
7. **Las escrituras sincrónicas son las más caras:** 1 133 IOPS, contra 3 674 de lectura. Es lo que hace una base de datos en cada *commit*, y por eso las IOPS importan tanto en MongoDB o HBase.

### Límites de esta medición

- **Es un solo nodo con replicación 1.** En un clúster real con replicación 3, cada bloque se escribe en 3 DataNodes en cadena: la red y el nodo más lento limitan la escritura. A cambio, el throughput total crece con cada nodo y cada disco que se agrega (escalado horizontal).
- **El disco es virtual.** Windows puede tener su propia caché por debajo de WSL, así que los números del disco pueden salir mejores que los de un disco físico dedicado.
- **El clúster no estaba vacío:** Hive y PostgreSQL seguían corriendo. Es lo normal en producción, pero hay que anotarlo.

### Cómo mejorar cada métrica (diapositiva 14)

| Métrica | Qué ayuda |
|---|---|
| Throughput | Más nodos y discos; compresión (hay menos datos que mover); formatos columnares y particiones (se leen menos datos); lecturas grandes y secuenciales |
| Latencia | No lanzar un job por cada consulta (Spark, LLAP, Trino); caché en memoria; streaming para eventos; particiones e índices para tocar menos datos |
| IOPS | Discos SSD/NVMe en lugar de discos mecánicos; más operaciones en paralelo; agrupar escrituras pequeñas; evitar muchos archivos pequeños en HDFS |

### Un hallazgo: TestDFSIO en Hadoop 3.5.0

La forma habitual de lanzar TestDFSIO falla en Hadoop 3.5.0:

```bash
hadoop jar $HADOOP_HOME/share/hadoop/mapreduce/hadoop-mapreduce-client-jobclient-3.5.0-tests.jar TestDFSIO ...
# java.lang.NoSuchMethodException: org.apache.hadoop.mapred.TestTextInputFormat.main(...)
```

El lanzador de pruebas (`MapredTestDriver`) intenta registrar una prueba que ya no tiene método `main` y se cae antes de empezar. La solución es llamar directo a la clase, con el jar en el classpath:

```bash
export HADOOP_CLASSPATH=$HADOOP_HOME/share/hadoop/mapreduce/hadoop-mapreduce-client-jobclient-3.5.0-tests.jar
hadoop org.apache.hadoop.fs.TestDFSIO -write -nrFiles 2 -size 256MB
hadoop org.apache.hadoop.fs.TestDFSIO -read  -nrFiles 2 -size 256MB
hadoop org.apache.hadoop.fs.TestDFSIO -clean
```
