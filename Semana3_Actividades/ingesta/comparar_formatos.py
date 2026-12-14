"""Compara formatos de almacenamiento con 1 millón de ventas simuladas.

Semana 3 · Actividad: canal de ingesta y formato de almacenamiento.

Mide, para CSV, CSV comprimido, JSON Lines y Parquet:
- cuánto ocupa el archivo,
- cuánto tarda en escribirse,
- cuánto tarda en leerse completo,
- cuánto tarda en leer solo 2 columnas (la consulta típica de un reporte).

Requiere pandas y pyarrow. Google Colab ya los trae; en tu PC:
    pip install pandas pyarrow
    python comparar_formatos.py
"""
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd

FILAS = 1_000_000
REPETICIONES = 3                     # se toma el mejor de 3 intentos
COLUMNAS_REPORTE = ["categoria", "importe"]

# --- Datos simulados: ventas de RetailMax de enero a junio de 2026 -----------
rng = np.random.default_rng(2026)
productos = np.array(["Polo básico", "Camisa formal", "Jean clásico", "Casaca jean",
                      "Chompa de alpaca", "Vestido casual", "Zapatillas urbanas",
                      "Short deportivo"])
categorias = np.array(["Polos", "Camisas", "Pantalones", "Casacas", "Chompas",
                       "Vestidos", "Calzado", "Deportivo"])
precios = np.array([39.90, 89.90, 119.90, 159.90, 129.90, 99.90, 189.90, 49.90])
i = rng.integers(0, len(productos), FILAS)

df = pd.DataFrame({
    "id_venta": np.arange(1, FILAS + 1),
    "fecha": pd.Timestamp("2026-01-01") + pd.to_timedelta(rng.integers(0, 181, FILAS), unit="D"),
    "canal": rng.choice(["Tienda física", "Online"], FILAS, p=[0.7, 0.3]),
    "tienda": rng.choice(["Cajamarca Centro", "Cajamarca Plaza", "Trujillo Mall", "Online"], FILAS),
    "producto": productos[i],
    "categoria": categorias[i],
    "cantidad": rng.choice([1, 1, 1, 2, 2, 3], FILAS),
    "precio_unitario": precios[i],
})
df["importe"] = df["cantidad"] * df["precio_unitario"]

# --- Formatos: (archivo, cómo escribir, cómo leer) ---------------------------
FORMATOS = {
    "CSV": (
        "ventas.csv",
        lambda ruta: df.to_csv(ruta, index=False),
        lambda ruta, cols=None: pd.read_csv(ruta, usecols=cols),
    ),
    "CSV + gzip": (
        "ventas.csv.gz",
        lambda ruta: df.to_csv(ruta, index=False),
        lambda ruta, cols=None: pd.read_csv(ruta, usecols=cols),
    ),
    "JSON Lines": (
        "ventas.jsonl",
        lambda ruta: df.to_json(ruta, orient="records", lines=True, date_format="iso"),
        # JSON no permite leer solo algunas columnas: se lee todo y luego se eligen
        lambda ruta, cols=None: pd.read_json(ruta, lines=True)[cols] if cols
        else pd.read_json(ruta, lines=True),
    ),
    "Parquet (Snappy)": (
        "ventas.parquet",
        lambda ruta: df.to_parquet(ruta, index=False),
        lambda ruta, cols=None: pd.read_parquet(ruta, columns=cols),
    ),
}


def mejor_tiempo(funcion):
    tiempos = []
    for _ in range(REPETICIONES):
        t0 = time.perf_counter()
        funcion()
        tiempos.append(time.perf_counter() - t0)
    return min(tiempos)


resultados = []
with tempfile.TemporaryDirectory() as carpeta:
    for nombre, (archivo, escribir, leer) in FORMATOS.items():
        ruta = Path(carpeta) / archivo
        t0 = time.perf_counter()
        escribir(ruta)
        t_escribir = time.perf_counter() - t0
        resultados.append({
            "formato": nombre,
            "tamano_mb": ruta.stat().st_size / 1e6,
            "escribir_s": t_escribir,
            "leer_todo_s": mejor_tiempo(lambda: leer(ruta)),
            "leer_2_columnas_s": mejor_tiempo(lambda: leer(ruta, COLUMNAS_REPORTE)),
        })
        print(f"listo: {nombre}")

tabla = pd.DataFrame(resultados).set_index("formato")
print(f"\n{FILAS:,} filas × {df.shape[1]} columnas "
      f"(en memoria: {df.memory_usage(deep=True).sum() / 1e6:.0f} MB)\n")
print(tabla.round(2).to_string())
