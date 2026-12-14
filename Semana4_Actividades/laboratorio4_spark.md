# Laboratorio 4: Apache Spark con Hive sobre Hadoop (WSL)

Guion para tomar las evidencias del laboratorio 4, siguiendo la guía [jllanosb/install-apache-spark](https://github.com/jllanosb/install-apache-spark).

Spark 4.3.0 ya está instalado en `/opt/spark`, configurado y probado. Todos los comandos son para la ventana de Ubuntu. El enunciado pide cambiar `jllb` (las iniciales del profesor) por las tuyas: la base de PySpark es `pyspark_hive_jcg`.

---

## Evidencia 1. Acceso SSH con el usuario hadoop

```bash
sudo su - hadoop
ssh localhost
```

`ssh localhost` entra sin pedir contraseña, porque usa la llave que se configuró al instalar Hadoop. Captura el mensaje de bienvenida de Ubuntu.

## Evidencia 2. Servicios de Hadoop y `jps`

```bash
start-dfs.sh
start-yarn.sh
jps
```

Deben aparecer `NameNode`, `DataNode`, `SecondaryNameNode`, `ResourceManager` y `NodeManager`. Si ya estaban encendidos, los scripts lo avisan y no pasa nada.

## Evidencia 3. Hive Metastore y HiveServer2

```bash
nohup hive --service metastore > /opt/hive/logs/metastore.out 2>&1 &
sleep 10
nohup hive --service hiveserver2 > /opt/hive/logs/hiveserver2.out 2>&1 &
sleep 30
jps
ss -ltn | grep -E ':9083|:10000'
```

En `jps` aparecen dos procesos `RunJar` (Metastore y HiveServer2). `ss` muestra los puertos 9083 (Metastore) y 10000 (HiveServer2) escuchando.

## Evidencia 4. Spark instalado y su versión

```bash
spark-submit --version
```

Debe decir `version 4.3.0` y `Using Scala version 2.13.18`.

Prueba de Spark sobre YARN (sección 6 de la guía). Tarda unos 40 segundos:

```bash
spark-submit --master yarn --deploy-mode client \
  --class org.apache.spark.examples.SparkPi \
  $SPARK_HOME/examples/jars/spark-examples_2.13-4.3.0.jar 1000
```

Busca la línea `Pi is roughly 3.14...`.

## Evidencia 5. Scala sobre Spark

```bash
spark-shell
```

Ya no hace falta `--master yarn`: quedó como opción por defecto. Dentro de `scala>`:

```scala
val datos = Seq(1, 2, 3, 4, 5)
val df = datos.toDF("numeros")
df.show()
```

## Evidencia 6. Base de datos en Hive creada con Scala

Sigue en `scala>`:

```scala
spark.sql("SHOW DATABASES").show()
spark.sql("CREATE DATABASE IF NOT EXISTS analytics")
spark.sql("SHOW DATABASES").show()
```

Ejercicio de la guía con la tabla particionada `logs_parquet`:

```scala
import org.apache.spark.sql.functions._
import spark.implicits._

val logs = Seq(
  ("2026-01-30", "INFO", "Login success"),
  ("2026-01-30", "ERROR", "Payment failed"),
  ("2026-01-31", "INFO", "Page visited"),
  ("2026-01-31", "WARN", "Timeout warning")
).toDF("date", "level", "message")

spark.sql("USE analytics")
logs.write.mode("overwrite").partitionBy("date").format("parquet").saveAsTable("logs_parquet")
spark.sql("SELECT * FROM logs_parquet WHERE date='2026-01-30'").show()
```

Con la consulta saldrá un aviso `WARN Shim_v4_1: Caught Hive MetaException ... Falling back`, con un stack trace largo. Es normal (ver "Diferencias con la guía"), y la tabla aparece igual al final. Para que el stack trace no tape la captura, ejecuta antes `sc.setLogLevel("ERROR")`, como sugiere el propio Spark al arrancar. Para salir: `:q`.

Si quieres comprobar la misma tabla desde Beeline, en Hive `date` es palabra reservada y va entre comillas invertidas:

```sql
SELECT * FROM analytics.logs_parquet WHERE `date`='2026-01-30';
```

## Evidencia 7. PySpark y la sesión

```bash
pyspark
```

**No uses** los `--conf ... metastore.jars=maven` de la sección 9 de la guía. Esa opción baja Hive desde Maven (más de 5 minutos), y ya quedó configurado para usar el Hive que tienes instalado. Dentro de `>>>`:

```python
from pyspark.sql import SparkSession

spark = SparkSession.builder \
    .appName("Ejemplo Hive Metastore") \
    .enableHiveSupport() \
    .getOrCreate()
```

## Evidencia 8. Base de datos, tabla e inserción con PySpark

```python
spark.sql("CREATE DATABASE IF NOT EXISTS pyspark_hive_jcg")
spark.sql("SHOW DATABASES").show()

spark.sql("""
CREATE TABLE IF NOT EXISTS pyspark_hive_jcg.empleados (
    id INT,
    nombre STRING,
    salario DOUBLE
)
STORED AS PARQUET
""")

spark.sql("""
INSERT INTO pyspark_hive_jcg.empleados VALUES
(1, 'Jaime Llanos Bardales', 3000.0),
(2, 'Luis', 4000.5),
(3, 'María', 3500.75),
(4, 'Diana', 2500.0),
(5, 'Susy', 500.0),
(6, 'Judith', 1500.0)
""")

df = spark.sql("SELECT * FROM pyspark_hive_jcg.empleados")
df.show()
```

> En el README de la guía faltan las comas entre las filas del `INSERT` (desde la fila 3). Usa la versión de arriba, que es la del enunciado del laboratorio.
>
> Python 3.14 trae una consola nueva que, si escribes los bloques línea por línea, agrega su propia sangría y el código queda en escalera. Copia cada bloque entero y pégalo de una vez: así conserva la sangría.

## Evidencia 9. DBeaver conectado a Hive

1. Instala DBeaver Community en Windows (dbeaver.io). Todavía no lo tienes.
2. *Nueva conexión → Apache Hive*.
3. Host `localhost`, puerto `10000`, base de datos `default`, usuario `hadoop`, contraseña vacía. Ya comprobé que Windows llega a HiveServer2 en `localhost:10000`.
4. DBeaver ofrecerá descargar el driver de Hive: acéptalo.
5. Abre `pyspark_hive_jcg` → `empleados` y captura los datos.

## Evidencia 10. Insertar datos en `bigdata.carrera` con PySpark

La tabla se crea en el **laboratorio 3** (evidencias 10 y 11), que todavía no está hecho. Primero créala en Beeline:

```bash
beeline -u jdbc:hive2://localhost:10000 -n hadoop
```

```sql
CREATE DATABASE IF NOT EXISTS bigdata LOCATION '/user/hive/warehouse/bigdata';
USE bigdata;

CREATE TABLE IF NOT EXISTS bigdata.empleados (
  id_empleado INT, nombre STRING, departamento STRING,
  salario DECIMAL(10,2), fecha_ingreso DATE
)
PARTITIONED BY (anio INT, mes INT)
STORED AS ORC
TBLPROPERTIES ('orc.compress'='SNAPPY', 'transactional'='false');

CREATE TABLE IF NOT EXISTS bigdata.carrera (
  id_carrera INT, nombre_carrera STRING, facultad STRING,
  duracion_anios INT, creditos_totales INT,
  fecha_creacion DATE, activa BOOLEAN
)
PARTITIONED BY (anio INT, mes INT)
STORED AS PARQUET
TBLPROPERTIES ('parquet.compression'='SNAPPY', 'parquet.block.size'='134217728');
```

Sal con `!q`. Después, en `pyspark` (los datos son de ejemplo):

```python
spark.sql("""
INSERT INTO bigdata.carrera PARTITION (anio=2026, mes=12) VALUES
(1, 'Ingeniería de Sistemas', 'Ingeniería', 5, 220, DATE '1985-03-15', true),
(2, 'Ingeniería Civil', 'Ingeniería', 5, 225, DATE '1970-04-01', true),
(3, 'Economía', 'Ciencias Económicas', 5, 210, DATE '1965-05-20', true)
""")

spark.sql("SELECT * FROM bigdata.carrera WHERE anio = 2026 AND mes = 12").show(truncate=False)
spark.sql("SHOW PARTITIONS bigdata.carrera").show()
```

Probé esta misma secuencia (Hive crea la tabla, PySpark inserta, Hive lee) en una base de datos de prueba que después borré.

---

## Diferencias con la guía, y por qué

| Cambio | Dónde | Por qué |
|---|---|---|
| Cliente del Metastore de Hive 4 con los jars locales: `spark.sql.hive.metastore.version 4.1.0`, `spark.sql.hive.metastore.jars path` y `spark.sql.hive.metastore.jars.path file:///opt/hive/lib/*.jar` | `spark-defaults.conf` | El cliente que trae Spark (Hive 2.3.10) llama a `get_table`, que Hive 4 eliminó. Sin este cambio, crear tablas falla con `Invalid method name: 'get_table'`. La guía lo resuelve en la sección 9 bajando Hive de Maven; así se usa el Hive 4.2.1 que ya está instalado. Spark 4.3 admite clientes hasta la versión 4.1 |
| `spark.sql.hive.metastorePartitionPruningFallbackOnException true` | `spark-defaults.conf` | El Metastore de Hive 4 no entiende el filtro `date = ...`, porque `date` es palabra reservada. Con esta opción, Spark trae todas las particiones y filtra él mismo. Solo pasa con columnas que se llamen como una palabra reservada |
| Memoria: 512 MB para el driver, el ApplicationMaster y el ejecutor, con 1 ejecutor de 2 núcleos | `spark-defaults.conf` | WSL tiene 4,8 GB y Hadoop, Hive y PostgreSQL ya ocupan unos 3,5 GB. Con los valores por defecto, Spark pediría unos 5 GB a YARN |
| `spark.yarn.jars local:///opt/spark/jars/*` | `spark-defaults.conf` | Es la alternativa que da la propia guía. Evita subir los 280 jars de Spark a HDFS en cada ejecución, y en un solo nodo los jars locales sirven |
| `export JAVA_HOME=...` al final de `yarn-env.sh` | Hadoop | Es el paso 5 de la guía. La copia original quedó en `yarn-env.sh.antes-de-spark` |

Si ves `?` en vez de tildes en Beeline, revisa la configuración regional de la terminal. Los datos están bien: Spark los muestra con tilde.

## Si reinicias la PC

Como `hadoop`, en este orden:

```bash
start-dfs.sh
start-yarn.sh
nohup hive --service metastore > /opt/hive/logs/metastore.out 2>&1 &
sleep 10
nohup hive --service hiveserver2 > /opt/hive/logs/hiveserver2.out 2>&1 &
```

Spark no tiene servicios propios: `spark-shell`, `pyspark` y `spark-submit` piden recursos a YARN cada vez que se abren.
