# Semana 3: Actividades

Pandas I: Series, DataFrame y agrupaciones.

| Actividad | Entregable | Archivo |
|---|---|---|
| Métricas: throughput, latencia e IOPS | Explicación, cómo medirlas y mediciones reales en nuestro clúster | [`metricas/`](metricas/README.md) |
| Canal de ingesta y formato de almacenamiento | Criterios, comparación medida de formatos y decisión para 7 datasets | [`ingesta/`](ingesta/README.md) |
| Trabajo: Agrupaciones en Pandas | Notebook de Google Colab | `actividad_pokemon_agrupaciones.ipynb` |
| Caso de uso: RetailMax con pandas | Notebook de Google Colab | `caso_retailmax_pandas.ipynb` |

Las dos actividades de discusión tienen su propia carpeta, con su README y el script que hizo las mediciones.

Los dos notebooks se guardaron ya ejecutados, así que los resultados se ven directamente en GitHub. Para correrlos en Google Colab: *Archivo → Subir notebook* y luego *Entorno de ejecución → Ejecutar todas*. No hay que instalar nada, porque Colab ya trae pandas.

---

## Trabajo: Agrupaciones en Pandas

**Enunciado:** obtener el máximo y el mínimo ataque físico (`Attack`) de cada tipo de Pokémon (`Type 1`) con el dataset [pokemon.csv](https://raw.githubusercontent.com/AngelTintaya/datasets/main/pokemon.csv).

**Solución:** una agrupación por agregación, más los dos "bonos" de la clase (renombrar columnas y resetear el índice):

```python
gb_pokemon = df_pokemon.groupby("Type 1")[["Attack"]].agg(["min", "max"])
gb_pokemon.columns = ["min_attack", "max_attack"]
gb_pokemon = gb_pokemon.reset_index()
```

**Resultado** (primeras 5 de 18 filas, iguales a las de la diapositiva):

| | Type 1 | min_attack | max_attack |
|---|---|---|---|
| 0 | Bug | 10 | 185 |
| 1 | Dark | 50 | 150 |
| 2 | Dragon | 50 | 180 |
| 3 | Electric | 30 | 123 |
| 4 | Fairy | 20 | 131 |

El notebook además:

- Revisa antes de agrupar que `Type 1` y `Attack` no tengan valores faltantes.
- Comprueba con `pd.testing.assert_frame_equal` que el resultado coincide con el de la diapositiva.
- Resuelve lo mismo en una sola instrucción, con agregaciones con nombre: `agg(min_attack=("Attack", "min"), ...)`.
- Como extra, usa `idxmax` para ver qué Pokémon tiene el ataque máximo de cada tipo. Muchos son megaevoluciones, que el dataset guarda como filas aparte.

> En clase se usó `reset_index(inplace=True)`. Aquí se asigna el resultado, porque pandas 3.1 marcó `inplace` como obsoleto. Ambas formas dan lo mismo.

---

## Caso de uso: RetailMax con pandas

**Problema:** RetailMax guarda sus ventas históricas en archivos de dos sistemas distintos. Quiere usarlas para un análisis mensual, pero tienen tipos de datos incorrectos, valores faltantes y columnas irrelevantes.

**Datos simulados.** El caso de la clase no trae archivos, así que el notebook genera dos CSV de ejemplo, de enero a junio de 2026, con los problemas que describe el enunciado. Usa una semilla fija, por lo que siempre salen los mismos datos.

| Sistema | Archivo | Filas | Problemas que trae |
|---|---|---|---|
| Cajas (POS) de las tiendas físicas | `ventas_tiendas_pos.csv` | 420 | Precio como texto (`S/ 89.90`), fecha `dd/mm/aaaa`, cantidades y fechas vacías, columnas `cod_interno_pos` y `terminal` |
| Tienda online | `ventas_online.csv` | 180 | Separador `;`, precio con coma decimal (`159,90`), cantidad `N/D`, fecha `aaaa-mm-dd`, columnas `session_id` y `navegador` |

**Cómo se resolvió:**

| Problema | Solución en pandas |
|---|---|
| Columnas irrelevantes | `drop(columns=[...])` |
| Nombres distintos en cada sistema | `rename(columns={...})` y luego `pd.concat` |
| Precio como texto | `str.replace` para quitar `S/` o cambiar la coma, y luego `astype(float)` |
| Fechas como texto | `pd.to_datetime` con el formato de cada sistema |
| Cantidad como texto (`N/D`) | `pd.to_numeric(errors="coerce")`: lo que no es número pasa a `NaN` |
| Venta sin fecha | Se elimina con `dropna`, porque no se puede asignar a ningún mes |
| Venta sin cantidad | Se completa con la mediana de su categoría (`fillna`) y se marca en la columna `cantidad_imputada` |

**Resultado:** de 600 ventas cargadas se eliminaron 14 sin fecha (2,3 %) y se estimaron 34 cantidades. Quedaron 586 ventas sin faltantes y con los tipos correctos. Con ellas, el notebook arma tres tablas: ventas por mes, importe por mes y canal, e importe por categoría.

Los CSV se generan en la carpeta `datos_retailmax/`, que no se sube al repositorio (está en `.gitignore`).
