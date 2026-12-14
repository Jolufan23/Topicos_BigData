# Semana 4: Actividades

Pandas II (filtrado, ordenamiento, `concat`, `merge` y trabajo con campos) y el laboratorio 4 (Spark con Hive y Jenkins).

| Actividad | Entregable | Archivo |
|---|---|---|
| Trabajo: Agrupaciones y Ordenamiento | Notebook de Google Colab | `actividad_coordenadas_agrupaciones.ipynb` |
| Caso de uso: RetailMax, ventas por tipo de cliente y categoría | Notebook de Google Colab | `caso_retailmax_merge.ipynb` |
| Laboratorio 4: Spark con Hive | Guion de evidencias y diferencias con la guía | [`laboratorio4_spark.md`](laboratorio4_spark.md) |
| Laboratorio 4: Jenkins | Instalación en Windows y tarea conectada a este repositorio | [`laboratorio4_jenkins.md`](laboratorio4_jenkins.md) |

Los dos notebooks se guardaron ya ejecutados, así que los resultados se ven directamente en GitHub. Para correrlos en Google Colab: *Archivo → Subir notebook* y luego *Entorno de ejecución → Ejecutar todas*. No hay que instalar nada.

---

## Trabajo: Agrupaciones y Ordenamiento

**Enunciado:** con el dataset [coordenadas.tsv](https://raw.githubusercontent.com/AngelTintaya/datasets/main/coordenadas.tsv), obtener el mínimo y el máximo `CODIGO` y el total de departamentos (`DPTO`) de cada `FUENTE`. Se nombran `MIN_CODIGO`, `MAX_CODIGO` y `COUNT_DPTO`, y se ordenan por los dos primeros de forma ascendente y por `COUNT_DPTO` de forma descendente. Los faltantes de `DPTO` se reemplazan por `"-"`.

**Solución:**

```python
df_base["DPTO"] = df_base["DPTO"].fillna("-")

gb_fuente = df_base.groupby("FUENTE").agg({"CODIGO": ["min", "max"], "DPTO": "count"})
gb_fuente.columns = ["MIN_CODIGO", "MAX_CODIGO", "COUNT_DPTO"]
gb_fuente = gb_fuente.reset_index()

resultado = gb_fuente.sort_values(
    by=["MIN_CODIGO", "MAX_CODIGO", "COUNT_DPTO"],
    ascending=[True, True, False],
).reset_index(drop=True)
```

**Resultado** (igual al de la diapositiva):

| | FUENTE | MIN_CODIGO | MAX_CODIGO | COUNT_DPTO |
|---|---|---|---|---|
| 0 | WBS | 9699985 | 9703230 | 1512 |
| 1 | API | 9699985 | 9703237 | 13405 |

**Por qué importa el `fillna`.** Los 1479 faltantes de `DPTO` son todos de WBS. `count` no cuenta los nulos, así que sin el reemplazo WBS saldría con 33 departamentos en lugar de 1512.

El notebook además:

- Comprueba con `pd.testing.assert_frame_equal` que el resultado coincide con el de la diapositiva.
- Resuelve lo mismo en una sola instrucción, con agregaciones con nombre.
- Distingue `count` (registros: 13405 y 1512) de `nunique` (departamentos distintos: 14 en API y 3 en WBS, uno de ellos el propio `"-"`).

---

## Caso de uso: RetailMax, ventas por tipo de cliente y categoría

**Problema:** el área de inteligencia comercial quiere saber cómo varían las ventas según el tipo de cliente y la categoría de producto. La información está en tres fuentes: ventas, clientes y productos.

**Datos simulados.** El caso no trae archivos, así que el notebook genera unos de ejemplo con una semilla fija: 500 ventas en dos archivos mensuales (noviembre y diciembre de 2026), 80 clientes y 8 productos.

**Cómo se unificó:**

| Paso | En pandas |
|---|---|
| Apilar las ventas de cada mes | `pd.concat` y `reset_index(drop=True)` |
| Fecha de texto a fecha | `apply(lambda x: datetime.strptime(x, "%d/%m/%Y"))` |
| Tipo de cliente `N`/`F`/`V` a nombre | `map({"N": "Nuevo", "F": "Frecuente", "V": "VIP"})` |
| Rango de edad | `apply` con una función propia |
| Ventas + clientes (misma llave, `id_cliente`) | `pd.merge(..., on="id_cliente", how="left", indicator=True)` |
| Ventas sin cliente registrado | Se conservan y se marcan con `fillna("Sin registrar")` |
| + productos (llaves con nombre distinto) | `pd.merge(..., left_on="id_producto", right_on="cod_producto", validate="many_to_one")` |
| Segmentación cruzada | `pivot_table` y `crosstab` con porcentajes por fila |
| Guardado | CSV, JSON Lines y una base SQLite (`to_sql`) |

**`inner` o `left`:** 12 ventas son de clientes que no están en la tabla de clientes. Con `how="inner"` habrían desaparecido del análisis sin aviso (488 filas en lugar de 500). Con `how="left"` e `indicator=True` se conservan y se ve cuántas son.

**Resultados** (de esta simulación):

| Tipo de cliente | Clientes | Ventas | Importe (S/) | Ticket promedio | Categoría principal |
|---|---|---|---|---|---|
| Frecuente | 34 | 250 | 41,000.1 | 164.00 | Pantalones (29%) |
| VIP | 12 | 149 | 32,914.2 | 220.90 | Casacas (29%) |
| Nuevo | 30 | 89 | 11,545.1 | 129.72 | Pantalones (21%) |
| Sin registrar | 8 | 12 | 1,038.5 | 86.54 | Vestidos (38%) |

Los VIP son el 15% de los clientes, pero generan el 38% del importe. Su gasto se concentra en casacas y calzado, mientras que los clientes nuevos reparten más su gasto y, en proporción, compran más polos y ropa deportiva, los productos más baratos.

La columna "Clientes" cuenta los clientes que compraron: 4 de los 34 clientes nuevos registrados no hicieron ninguna compra.

Los archivos se generan en la carpeta `datos_retailmax_merge/`, que no se sube al repositorio (está en `.gitignore`).

---

## Laboratorio 4: Spark con Hive

Spark 4.3.0 quedó instalado en WSL sobre YARN y conectado al Metastore de Hive 4.2.1. [`laboratorio4_spark.md`](laboratorio4_spark.md) tiene los comandos de cada evidencia y explica dos cambios a la guía:

- El cliente del Metastore usa los jars de Hive 4 ya instalados, porque el cliente que trae Spark no funciona con Hive 4.
- La memoria de Spark se ajustó a los 4,8 GB de WSL.

## Laboratorio 4: Jenkins

Jenkins 2.580.3 corre en Windows como servicio, con Java 21 (Temurin), en `http://localhost:8080`. La tarea `Topicos_BigData` descarga este repositorio y construye cada vez que llega un commit a `main`. [`laboratorio4_jenkins.md`](laboratorio4_jenkins.md) tiene los pasos y dos diferencias con la guía:

- El repositorio es privado, así que Jenkins lo lee con un token de GitHub de solo lectura.
- Además del *GitHub hook trigger* de la guía, la tarea revisa GitHub cada 2 minutos (`H/2 * * * *`). GitHub no puede avisarle a un Jenkins que corre en `localhost`.
