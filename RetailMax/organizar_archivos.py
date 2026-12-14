"""
Caso de Uso RetailMax - Organizador de archivos por fuente
Semana 2 - Python for Big Data (Interactuando con el OS)

Problema: cada día se generan reportes de ventas, clientes y productos que
quedan mezclados en una misma carpeta:
    - ventas_yyyy-mm-dd.csv
    - clientes_yyyy-mm-dd.csv
    - productos_yyyy-mm-dd.json

Solución: este script recorre la carpeta, detecta la fuente de cada archivo
por su prefijo, valida la fecha del nombre y lo mueve a una subcarpeta por
fuente (ventas/, clientes/, productos/). Los archivos que no siguen el formato
se dejan donde están y se reportan.

Uso:
    python organizar_archivos.py                 (usa datos/entrada)
    python organizar_archivos.py RUTA_CARPETA    (usa otra carpeta)
"""
import os
import sys
from datetime import datetime

# Prefijo del archivo -> subcarpeta de destino
FUENTES = {
    "ventas": "ventas",
    "clientes": "clientes",
    "productos": "productos",
}
EXTENSIONES_VALIDAS = (".csv", ".json")
FORMATO_FECHA = "%Y-%m-%d"

CARPETA_BASE = os.path.dirname(os.path.abspath(__file__))
CARPETA_POR_DEFECTO = os.path.join(CARPETA_BASE, "datos", "entrada")


def obtener_fuente(nombre_archivo):
    """Devuelve la fuente del archivo (ventas, clientes, productos) o None."""
    prefijo = nombre_archivo.split("_")[0].lower()
    return FUENTES.get(prefijo)


def obtener_fecha(nombre_archivo):
    """Extrae la fecha yyyy-mm-dd del nombre del archivo, o None si no es válida."""
    nombre_sin_extension, _ = os.path.splitext(nombre_archivo)
    partes = nombre_sin_extension.split("_")
    if len(partes) != 2:
        return None
    try:
        return datetime.strptime(partes[1], FORMATO_FECHA).date()
    except ValueError:
        return None


def organizar(carpeta):
    """Mueve cada archivo válido a la subcarpeta de su fuente. Devuelve un resumen."""
    resumen = {"movidos": 0, "omitidos": 0, "por_fuente": {fuente: 0 for fuente in FUENTES.values()}}

    for nombre in sorted(os.listdir(carpeta)):
        ruta_origen = os.path.join(carpeta, nombre)

        # Las subcarpetas (ventas/, clientes/, ...) no se procesan
        if os.path.isdir(ruta_origen):
            continue

        fuente = obtener_fuente(nombre)
        fecha = obtener_fecha(nombre)
        extension = os.path.splitext(nombre)[1].lower()

        if fuente is None or fecha is None or extension not in EXTENSIONES_VALIDAS:
            print(f"[OMITIDO] {nombre}: no sigue el formato fuente_yyyy-mm-dd.csv/.json")
            resumen["omitidos"] += 1
            continue

        carpeta_destino = os.path.join(carpeta, fuente)
        os.makedirs(carpeta_destino, exist_ok=True)
        ruta_destino = os.path.join(carpeta_destino, nombre)

        if os.path.exists(ruta_destino):
            print(f"[OMITIDO] {nombre}: ya existe en {fuente}/")
            resumen["omitidos"] += 1
            continue

        try:
            os.rename(ruta_origen, ruta_destino)
        except OSError as error:
            print(f"[ERROR]   {nombre}: {error}")
            resumen["omitidos"] += 1
            continue

        print(f"[MOVIDO]  {nombre} -> {fuente}/  (fecha: {fecha:%d/%m/%Y})")
        resumen["movidos"] += 1
        resumen["por_fuente"][fuente] += 1

    return resumen


def main():
    carpeta = sys.argv[1] if len(sys.argv) > 1 else CARPETA_POR_DEFECTO

    if not os.path.exists(carpeta):
        print(f"La carpeta '{carpeta}' no existe.")
        print("Genera primero los datos de prueba con: python generar_datos.py")
        sys.exit(1)

    print(f"Organizando archivos en: {os.path.abspath(carpeta)}\n")
    resumen = organizar(carpeta)

    print("\nResumen")
    print(f"  Archivos movidos : {resumen['movidos']}")
    for fuente, cantidad in resumen["por_fuente"].items():
        print(f"    - {fuente:<10}: {cantidad}")
    print(f"  Archivos omitidos: {resumen['omitidos']}")


if __name__ == "__main__":
    main()
