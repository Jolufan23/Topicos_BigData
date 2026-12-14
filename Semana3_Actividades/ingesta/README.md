# Actividad: canal de ingesta y formato de almacenamiento

**Enunciado (diapositiva 19):** dado un dataset propuesto, decidir el canal de ingesta y el formato de almacenamiento.

## 1. Cómo decidir

Antes de elegir una herramienta hay que responder cuatro preguntas sobre los datos:

| Pregunta | Si la respuesta es… | Entonces… |
|---|---|---|
| ¿Cada cuánto llegan y qué tan rápido hay que usarlos? | Una vez al día o por hora, y el análisis puede esperar | **Batch** (lotes) |
| | De forma continua, y hay que reaccionar en segundos | **Streaming** (Kafka, Kinesis) |
| ¿De dónde salen? | Archivos que exporta otro sistema | Transferencia de archivos (SFTP) y carga masiva (*bulk-load*) |
| | Una base de datos transaccional | Carga masiva por JDBC o captura de cambios (CDC) |
| | Un servicio que ofrece API | Llamadas a la API REST, paginadas y programadas |
| | Una web sin API | *Scraping*, respetando los términos de uso del sitio |
| | Apps, sensores o servidores que generan eventos | Un bróker de eventos (Kafka) |
| ¿Qué estructura tienen? | Tablas, CSV | Estructurados |
| | JSON, XML, logs, eventos | Semiestructurados |
| | Texto libre, imágenes, audio, PDF | No estructurados |
| ¿Cómo se van a consultar? | Reportes que leen muchas filas y pocas columnas | Formato **columnar**: Parquet u ORC |
| | Registro por registro, o escritura continua | Formato **por filas**: Avro o JSON |
| | Se usan como archivo completo (una foto, un PDF) | El archivo original más una tabla de metadatos |

Regla general, siguiendo la arquitectura Medallón de la semana 2:

- **Bronce:** los datos se guardan tal como llegan, para poder reprocesarlos.
- **Plata:** los datos limpios se guardan en Parquet u ORC, particionados por fecha.
- **Oro:** se guardan las tablas ya agregadas para los reportes.

## 2. Los formatos

| Formato | Organización | ¿Guarda el esquema? | Compresión | ¿Hadoop/Spark lo divide entre varias tareas? | Ideal para |
|---|---|---|---|---|---|
| CSV | Filas, texto | No: todo se lee como texto | Externa (gzip) | Sí, pero si va con gzip no | Intercambio simple entre sistemas |
| JSON / JSON Lines | Filas, texto | Flexible, va en cada registro | Externa | JSON Lines sí; JSON con gzip no | APIs, eventos, documentos (MongoDB) |
| Avro | Filas, binario | Sí, y permite cambiarlo con el tiempo | Interna, por bloques | Sí | Mensajes de Kafka, zona de aterrizaje |
| Parquet | Columnas, binario | Sí | Interna, por columna | Sí | Análisis con Spark, Hive, Databricks |
| ORC | Columnas, binario | Sí | Interna, por columna | Sí | Tablas de Hive (incluso transaccionales) |

## 3. Prueba: el mismo millón de ventas en cuatro formatos

Para no decidir "a ojo", [`comparar_formatos.py`](comparar_formatos.py) guarda 1 000 000 de ventas simuladas de RetailMax en cuatro formatos. Después mide el tamaño de cada archivo, cuánto tarda en escribirse, cuánto en leerse completo y cuánto en leer solo las 2 columnas que usa un reporte de ventas por categoría.

Resultados en la laptop (pandas 3.1 con pyarrow; en las lecturas, el mejor de 3 intentos):

| Formato | Tamaño | Escribir | Leer todo | Leer 2 columnas |
|---|---|---|---|---|
| CSV | 83,3 MB | 4,44 s | 0,16 s | 0,20 s |
| CSV + gzip | 7,7 MB | 5,29 s | 0,36 s | 0,23 s |
| JSON Lines | 207,5 MB | 4,56 s | 7,57 s | 7,44 s |
| **Parquet (Snappy)** | **7,7 MB** | **0,91 s** | **0,10 s** | **0,05 s** |

Lo que muestran:

- **JSON ocupa 27 veces más que Parquet** (207,5 MB contra 7,7 MB), porque repite el nombre de cada columna en cada registro. Además tardó 75 veces más en leerse. Sirve para recibir datos de APIs y eventos, pero conviene convertirlo antes de analizar.
- **Parquet fue el mejor en todo:** pesa 11 veces menos que el CSV, se escribe casi 5 veces más rápido y lee las 2 columnas del reporte en 0,05 s, porque solo lee esas columnas del disco. El CSV tiene que recorrer cada línea completa aunque se le pidan 2 columnas, así que no gana nada (0,20 s contra 0,16 s por leer todo).
- **El CSV con gzip ocupa lo mismo que Parquet aquí, pero tiene dos problemas.** Un archivo gzip no se puede dividir, así que Hadoop o Spark lo procesan con una sola tarea, sin paralelismo. Y el CSV no guarda los tipos: comprobamos que la columna `fecha` vuelve como texto desde el CSV y como fecha desde Parquet.
- Los datos simulados son muy repetitivos (8 productos, 4 tiendas) y se comprimen más que los reales. Con datos reales, todos los archivos comprimidos serían más grandes.

## 4. Datasets propuestos y decisión

| Dataset | Tipo | Llegada | Canal de ingesta | Formato al llegar (Bronce) | Formato para analizar (Plata/Oro) |
|---|---|---|---|---|---|
| Ventas diarias de las cajas (POS) de RetailMax | Estructurado (CSV) | Un archivo por tienda cada noche | **Batch:** SFTP y `hdfs dfs -put` programado | CSV original | Parquet particionado por fecha |
| Clientes en la base de datos de la tienda online (PostgreSQL) | Estructurado | Cambios continuos, pero se analizan al día siguiente | **Batch:** carga masiva por JDBC con Spark. CDC (Debezium → Kafka) solo si se necesitara al minuto | Parquet (copia completa del día) | Delta Lake o tabla ORC transaccional de Hive, porque los clientes se actualizan |
| Pedidos y GPS de los repartidores (app de delivery) | Semiestructurado (JSON) | Miles de eventos por minuto | **Streaming:** Kafka (o Kinesis en AWS) | Avro en Kafka, con su esquema | Parquet/Delta particionado por fecha y hora |
| Reseñas de clientes en Google Maps o Yelp | Semiestructurado + texto libre | Pocas por hora | **API REST**, consultada cada hora | JSON tal como responde la API (o documentos en MongoDB) | Parquet, con columnas de sentimiento (actividad 3 de la semana 2) |
| Precios de la competencia en sus tiendas web | Semiestructurado (HTML) | Cambian una vez al día | ***Scraping*** diario, si los términos del sitio lo permiten | HTML crudo, comprimido | Parquet con producto, precio y fecha |
| Logs de los servidores web | Semiestructurado (líneas de texto) | Continuo | **Streaming:** Filebeat o Flume → Kafka → HDFS | Texto comprimido | Parquet con los campos ya separados |
| Fotos de productos o imágenes médicas | No estructurado (binario) | Lotes, cuando se suben | **Batch:** carga a almacenamiento de objetos (S3, MinIO) o HDFS | El archivo original (JPEG, DICOM) | Tabla de metadatos en Parquet (id, ruta, fecha, etiquetas). Las imágenes no se convierten |

> En HDFS, millones de archivos pequeños (como las fotos) saturan la memoria del NameNode, que guarda los metadatos de cada archivo. Por eso las imágenes van mejor en almacenamiento de objetos, o agrupadas en archivos grandes.

## 5. Caso desarrollado: ventas históricas de RetailMax

**El dataset** son las ventas de las cajas de las tiendas y de la tienda online, las mismas que limpiamos con pandas (ver [`caso_retailmax_pandas.ipynb`](../caso_retailmax_pandas.ipynb)). Se usan para un **análisis de desempeño mensual**.

**Canal: batch, una vez por noche.**

- Cada tienda exporta su CSV del día y lo deja por SFTP en un servidor. Un proceso programado (cron, o Airflow más adelante) lo sube a HDFS con `hdfs dfs -put` en `/bronce/ventas_pos/fecha=AAAA-MM-DD/`.
- La tienda online exporta sus pedidos del día de la misma forma, a `/bronce/ventas_online/`.
- **¿Por qué no streaming?** El reporte es mensual y nadie necesita las ventas al segundo. Kafka sumaría costo y complejidad sin ningún beneficio. Si más adelante se quisiera un tablero en vivo, las ventas online se podrían enviar además por Kafka (arquitectura Lambda: capa batch más capa rápida).

**Formato:**

| Capa | Qué se guarda | Formato | Por qué |
|---|---|---|---|
| Bronce | Los CSV tal como llegan | CSV | Si la limpieza tiene un error, se puede volver a procesar desde el original |
| Plata | Ventas limpias y unificadas (lo que hace el notebook de pandas, en Spark cuando el volumen crezca) | Parquet con Snappy, particionado por `anio` y `mes` | Guarda los tipos (la fecha sigue siendo fecha), comprime y deja leer solo las columnas necesarias. Con las particiones, un reporte de junio lee solo la carpeta de junio |
| Oro | Ventas por mes, canal y categoría | Parquet, o tablas de Hive en ORC | Los tableros consultan tablas pequeñas y ya calculadas |

En Hive, la tabla de la capa Plata se crea igual que en las secciones 15 a 17 de la guía de instalación:

```sql
CREATE EXTERNAL TABLE plata.ventas (
  id_venta STRING, fecha_venta DATE, canal STRING, tienda STRING,
  producto STRING, categoria STRING, cantidad INT,
  precio_unitario DECIMAL(10,2), importe DECIMAL(12,2)
)
PARTITIONED BY (anio INT, mes INT)
STORED AS PARQUET
LOCATION '/plata/ventas';
```
