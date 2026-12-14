# Semana 2: Actividades

Aplicaciones y beneficios del Big Data · Ecosistema · Arquitectura de un sistema Big Data.

| Actividad | Entregable | Archivos |
|---|---|---|
| 1. Arma tu ecosistema | Mapa conceptual + exposición de 5 min | `actividad1_mapa_ecosistema.png` / `.pdf` |
| 2. Diseña una arquitectura | Diagrama de arquitectura + justificación | `actividad2_arquitectura_delivery.png` / `.pdf` |
| 3. Análisis con datos reales | Notebook de Google Colab | `actividad3_analisis_sentimientos.ipynb` |

---

## Actividad 1: Arma tu ecosistema

**Caso de uso:** escucha social para una marca de lácteos de Cajamarca. La empresa quiere saber, casi en tiempo real, qué dicen sus clientes en redes sociales para reaccionar ante quejas, medir sus campañas y detectar crisis a tiempo.

![Mapa conceptual del ecosistema](actividad1_mapa_ecosistema.png)

### Por qué elegimos cada componente

| Capa | Elegimos | Alternativa que descartamos | Por qué |
|---|---|---|---|
| Fuentes | APIs de X, Facebook, Instagram, TikTok y Google Maps | Encuestas manuales | Las redes son donde el cliente opina sin filtro, y en volumen. |
| Ingesta | Apache Kafka | Apache Flume | Flume está pensado para logs. Kafka guarda los eventos, permite varios consumidores y aguanta los picos virales. |
| Almacenamiento | Data Lake (HDFS/S3 + Delta Lake) y MongoDB | Solo un Data Warehouse | Los posts son semi-estructurados (JSON, emojis, imágenes). Un lago los guarda tal cual y a bajo costo, organizado en Bronce, Plata y Oro. |
| Procesamiento | Apache Spark (PySpark) | Hadoop MapReduce | MapReduce escribe a disco entre etapas y no hace streaming. Spark procesa en memoria y sirve para tiempo real y batch con el mismo código. |
| Análisis | Spark MLlib + NLP (VADER / BERT en español), Spark SQL | Revisión manual de comentarios | Es imposible leer miles de posts a mano. El modelo los clasifica en segundos (ver Actividad 3). |
| Visualización | Power BI / Superset | Reportes en Excel | Tableros interactivos que se actualizan solos, con alertas. |
| Orquestación | Airflow + YARN / Kubernetes | Tareas programadas a mano (cron) | Airflow muestra dependencias, reintentos y el historial de cada proceso. |
| Gobierno | Anonimización (Ley 29733), filtro de bots, control de acceso | — | Son datos personales: hay que protegerlos, y los bots arruinan la veracidad. |

### Guion para la exposición (5 minutos, 3 integrantes)

| Tiempo | Integrante | Qué cuenta |
|---|---|---|
| 0:00 – 1:30 | Integrante 1 | El problema de la marca y por qué es un caso de Big Data (las 5 V del recuadro inferior). Las fuentes de datos. |
| 1:30 – 3:15 | Integrante 2 | Recorre el flujo: Kafka recibe → el Data Lake guarda en Bronce/Plata/Oro → Spark procesa. Por qué Kafka y no Flume, y por qué Spark y no MapReduce. |
| 3:15 – 5:00 | Integrante 3 | Análisis de sentimiento y tablero en Power BI. Como evidencia, muestra los resultados de la Actividad 3 (VADER acierta el 72 % sin las reseñas neutras). Cierra con gobierno y privacidad. |

---

## Actividad 2: Diseña una arquitectura

**Escenario:** una startup de delivery quiere optimizar las rutas de sus repartidores en tiempo real.

![Arquitectura de la startup de delivery](actividad2_arquitectura_delivery.png)

### ¿Batch o streaming? Lo decidimos por cada flujo de datos

| Flujo | ¿Cuánto puede esperar? | Capa |
|---|---|---|
| Ubicación GPS de cada repartidor | Segundos | Streaming |
| Asignar un pedido nuevo al repartidor más cercano | Segundos | Streaming |
| ETA que ve el cliente en la app | Segundos | Streaming |
| Alertas de pedidos atrasados | Segundos | Streaming |
| Reportes de tiempos de entrega por zona | Un día | Batch |
| Planificar cuántos repartidores poner por zona y hora | Un día | Batch |
| Reentrenar el modelo de ETA y demanda | Días | Batch |

**Conclusión: usamos los dos, con el streaming como núcleo (patrón Kappa).**

- La decisión que da valor al negocio (qué repartidor va y por qué ruta) tiene que tomarse en segundos, así que el núcleo es streaming: Kafka → Spark Structured Streaming → Redis → motor de rutas.
- La capa batch no recalcula lo mismo que el streaming. Hace otros trabajos: reportes para gerencia y el entrenamiento del modelo de ETA, que luego se publica en la capa de tiempo real (flecha morada).
- Por eso **no es Lambda**. En Lambda la misma lógica se programa dos veces, una en batch y otra en streaming, y hay que mantener ambas iguales. Aquí Kafka es la única fuente de verdad y cada capa hace un trabajo distinto.

### Revisión contra la rúbrica

- **Claridad:** el flujo va de izquierda a derecha y cada capa tiene su color. El tiempo real y el batch están separados en dos carriles.
- **Coherencia tecnológica:** todo el procesamiento usa Spark, tanto en streaming como en batch y MLlib, así que el equipo aprende una sola herramienta. Redis se usa donde hace falta leer en milisegundos, y el Data Lake donde importa el costo y la historia.
- **Justificación:** la tabla de arriba decide batch o streaming flujo por flujo, según cuánto puede esperar cada decisión.

---

## Actividad 3: Simulación de análisis con datos reales

Notebook: [`actividad3_analisis_sentimientos.ipynb`](actividad3_analisis_sentimientos.ipynb). Ya está ejecutado: puedes ver los resultados y los gráficos sin correrlo.

- **Datos:** 2 000 reseñas reales de [Yelp](https://huggingface.co/datasets/Yelp/yelp_review_full) con su calificación de 1 a 5 estrellas. Se descargan solas desde el notebook.
- **Pasos:** limpieza básica → sentimiento con **VADER** → comparación con **TextBlob** → validación contra las estrellas → 3 gráficos con **Matplotlib**.
- **Resultado principal:** el sentimiento del texto sube con las estrellas (de -0.13 con 1 ★ a +0.88 con 5 ★). VADER acierta el 58 % con 3 clases y el 72 % sin las reseñas de 3 ★, y le gana a TextBlob (52 % y 62 %).

**Cómo abrirlo en Google Colab:**
1. Entra a [colab.research.google.com](https://colab.research.google.com).
2. Ve a *Archivo → Subir notebook* y elige `actividad3_analisis_sentimientos.ipynb`.
3. Ejecuta todo con *Entorno de ejecución → Ejecutar todas*. Tarda alrededor de un minuto.
