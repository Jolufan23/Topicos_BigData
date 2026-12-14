# Caso de Uso: RetailMax

Ejercicio de la **Semana 2 – Python for Big Data** (tema: *Interactuando con el OS*).

## Problema

RetailMax es una cadena de tiendas de ropa. Cada día se generan reportes de ventas, clientes y productos que se guardan en una misma carpeta, con la fecha en el nombre:

- `ventas_yyyy-mm-dd.csv`
- `clientes_yyyy-mm-dd.csv`
- `productos_yyyy-mm-dd.json`

Los archivos quedan mezclados y desorganizados, y eso hace difícil identificar la información de cada fuente y retrasa su procesamiento.

## Solución

Un script en Python recorre la carpeta, detecta la fuente de cada archivo por su prefijo y lo mueve a una subcarpeta por fuente (`ventas/`, `clientes/`, `productos/`). Así la información queda lista para la siguiente etapa del ETL.

| Archivo | Qué hace |
|---|---|
| `generar_datos.py` | Crea `datos/entrada/` con 9 reportes de prueba (3 días × 3 fuentes) y 2 archivos inválidos |
| `organizar_archivos.py` | Organiza los archivos por fuente, valida la fecha del nombre y muestra un resumen |

### Conceptos de la semana que se aplican

- **Módulo `os`**: `os.listdir`, `os.path.join`, `os.path.exists`, `os.path.isdir`, `os.path.splitext`, `os.makedirs`, `os.rename`.
- **Fechas**: `datetime.strptime` valida que la fecha del nombre sea real (por ejemplo, `2026-13-45` se rechaza).
- **Excepciones**: `try / except ValueError` al leer la fecha y `except OSError` al mover el archivo.
- **Diccionarios, listas, funciones y f-strings**.

Validaciones:

- Si un archivo no tiene el formato `fuente_yyyy-mm-dd.csv/.json`, **no se mueve** y se reporta como omitido.
- Si el archivo ya existe en la carpeta destino, **no se sobrescribe**.
- Si la carpeta de entrada no existe, el script avisa y termina.

## Cómo ejecutarlo

Solo usa la librería estándar de Python, así que no hace falta instalar paquetes.

1. Entrar a la carpeta del ejercicio:

    ```powershell
    cd RetailMax
    ```

2. Crear el entorno virtual (solo la primera vez):

    ```powershell
    python -m venv venv
    ```

3. Activar el entorno virtual:

    | Terminal | Comando |
    |---|---|
    | PowerShell | `.\venv\Scripts\Activate.ps1` |
    | CMD | `venv\Scripts\activate` |
    | Git Bash | `source venv/Scripts/activate` |

    > Si PowerShell dice que *la ejecución de scripts está deshabilitada*, usa CMD o Git Bash, o ejecuta directamente `.\venv\Scripts\python.exe` en lugar de `python` en los pasos siguientes.

4. Generar los datos de prueba:

    ```powershell
    python generar_datos.py
    ```

5. Organizar los archivos:

    ```powershell
    python organizar_archivos.py
    ```

## Resultado

```text
[MOVIDO]  clientes_2026-12-01.csv -> clientes/  (fecha: 01/12/2026)
...
[OMITIDO] notas_reunion.txt: no sigue el formato fuente_yyyy-mm-dd.csv/.json
...
[OMITIDO] ventas_sinfecha.csv: no sigue el formato fuente_yyyy-mm-dd.csv/.json

Resumen
  Archivos movidos : 9
    - ventas    : 3
    - clientes  : 3
    - productos : 3
  Archivos omitidos: 2
```

Estructura final:

```text
datos/entrada/
├── clientes/    clientes_2026-12-01.csv ... clientes_2026-12-03.csv
├── productos/   productos_2026-12-01.json ... productos_2026-12-03.json
├── ventas/      ventas_2026-12-01.csv ... ventas_2026-12-03.csv
├── notas_reunion.txt      (omitido: no es de ninguna fuente)
└── ventas_sinfecha.csv    (omitido: no tiene fecha válida)
```

La carpeta `datos/` no se sube al repositorio (está en `.gitignore`), porque se vuelve a crear con `generar_datos.py`.
