"""
Caso de Uso RetailMax - Generador de datos de prueba
Semana 2 - Python for Big Data

Crea la carpeta datos/entrada con los reportes diarios mezclados,
tal como llegan en el caso RetailMax:
    - ventas_yyyy-mm-dd.csv
    - clientes_yyyy-mm-dd.csv
    - productos_yyyy-mm-dd.json
Además agrega dos archivos que NO siguen el formato, para probar que
el organizador los detecta y no los mueve.
"""
import csv
import json
import os
import random
import shutil
from datetime import date, timedelta

# Rutas: todo se crea junto a este script
CARPETA_BASE = os.path.dirname(os.path.abspath(__file__))
CARPETA_ENTRADA = os.path.join(CARPETA_BASE, "datos", "entrada")

# Datos de ejemplo
TIENDAS = ["Cajamarca Centro", "Baños del Inca", "Online"]
CIUDADES = ["Cajamarca", "Jaén", "Chota", "Celendín", "Lima"]
NOMBRES = ["Ana", "Luis", "María", "Pedro", "Rosa", "Carlos", "Lucía", "Jorge"]
PRODUCTOS = [
    {"id_producto": 101, "nombre": "Polo básico", "categoria": "Polos", "precio": 35.0},
    {"id_producto": 102, "nombre": "Jean clásico", "categoria": "Pantalones", "precio": 89.9},
    {"id_producto": 103, "nombre": "Casaca térmica", "categoria": "Casacas", "precio": 159.0},
    {"id_producto": 104, "nombre": "Chompa de alpaca", "categoria": "Chompas", "precio": 120.0},
    {"id_producto": 105, "nombre": "Zapatillas urbanas", "categoria": "Calzado", "precio": 199.9},
]

FECHA_INICIO = date(2026, 12, 1)
DIAS = 3


def preparar_carpeta():
    """Borra la carpeta de entrada anterior (si existe) y la vuelve a crear."""
    if os.path.exists(CARPETA_ENTRADA):
        shutil.rmtree(CARPETA_ENTRADA)
    os.makedirs(CARPETA_ENTRADA)


def generar_ventas(fecha):
    nombre = f"ventas_{fecha.isoformat()}.csv"
    ruta = os.path.join(CARPETA_ENTRADA, nombre)
    with open(ruta, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(["id_venta", "fecha", "tienda", "id_producto", "cantidad", "precio_unitario"])
        for i in range(1, 11):
            producto = random.choice(PRODUCTOS)
            escritor.writerow([
                f"{fecha:%Y%m%d}-{i:03d}",
                fecha.isoformat(),
                random.choice(TIENDAS),
                producto["id_producto"],
                random.randint(1, 4),
                producto["precio"],
            ])
    return nombre


def generar_clientes(fecha):
    nombre = f"clientes_{fecha.isoformat()}.csv"
    ruta = os.path.join(CARPETA_ENTRADA, nombre)
    with open(ruta, "w", newline="", encoding="utf-8") as archivo:
        escritor = csv.writer(archivo)
        escritor.writerow(["id_cliente", "nombre", "ciudad", "fecha_registro"])
        for i in range(1, 6):
            escritor.writerow([
                f"C{fecha:%m%d}{i:02d}",
                random.choice(NOMBRES),
                random.choice(CIUDADES),
                fecha.isoformat(),
            ])
    return nombre


def generar_productos(fecha):
    nombre = f"productos_{fecha.isoformat()}.json"
    ruta = os.path.join(CARPETA_ENTRADA, nombre)
    catalogo = []
    for producto in PRODUCTOS:
        item = dict(producto)
        item["stock"] = random.randint(0, 50)
        item["fecha_reporte"] = fecha.isoformat()
        catalogo.append(item)
    with open(ruta, "w", encoding="utf-8") as archivo:
        json.dump(catalogo, archivo, ensure_ascii=False, indent=2)
    return nombre


def generar_archivos_invalidos():
    """Archivos que no cumplen el formato fuente_yyyy-mm-dd: deben quedarse donde están."""
    invalidos = {
        "notas_reunion.txt": "Archivo que no pertenece a ninguna fuente.\n",
        "ventas_sinfecha.csv": "id_venta,fecha\n",
    }
    for nombre, contenido in invalidos.items():
        with open(os.path.join(CARPETA_ENTRADA, nombre), "w", encoding="utf-8") as archivo:
            archivo.write(contenido)
    return list(invalidos)


def main():
    random.seed(2026)  # misma semilla = mismos datos en cada ejecución
    preparar_carpeta()

    creados = []
    for dia in range(DIAS):
        fecha = FECHA_INICIO + timedelta(days=dia)
        creados.append(generar_ventas(fecha))
        creados.append(generar_clientes(fecha))
        creados.append(generar_productos(fecha))
    creados.extend(generar_archivos_invalidos())

    print(f"Se crearon {len(creados)} archivos en: {CARPETA_ENTRADA}")
    for nombre in sorted(creados):
        print(f"  - {nombre}")


if __name__ == "__main__":
    main()
