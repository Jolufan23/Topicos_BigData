#!/usr/bin/env python3
"""Mide throughput (MB/s), latencia (ms) e IOPS en el clúster Hadoop.

Semana 3 · Actividad: métricas de rendimiento.

Ejecutar en Ubuntu como el usuario hadoop, con HDFS y YARN arrancados:

    python3 medir_metricas.py

Tarda unos 5 minutos y solo usa la librería estándar de Python.
Al terminar borra los datos de prueba (en HDFS y en el disco) y deja
los resultados en ~/resultados_metricas.
"""
import glob
import json
import mmap
import os
import random
import re
import statistics
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

os.environ.setdefault("JAVA_HOME", "/usr/lib/jvm/java-21-openjdk-amd64")
HADOOP_HOME = os.environ.get("HADOOP_HOME", "/opt/hadoop")
HADOOP = f"{HADOOP_HOME}/bin/hadoop"
HDFS = f"{HADOOP_HOME}/bin/hdfs"
USUARIO = os.environ.get("USER", "hadoop")
NAMENODE_WEB = "http://localhost:9870"
DATANODE_WEB = "http://localhost:9864"

ARCHIVOS, TAMANO = 2, "256MB"  # TestDFSIO: 2 archivos de 256 MB
REPETICIONES = 200             # peticiones por prueba de latencia
DURACION = 8                   # segundos por prueba de IOPS
BLOQUE, MIB = 4096, 1 << 20

RESULTADOS = Path.home() / "resultados_metricas"
RESULTADOS.mkdir(exist_ok=True)


def ejecutar(*cmd, env=None):
    r = subprocess.run(cmd, capture_output=True, text=True, errors="replace", env=env)
    if r.returncode != 0:
        print("\n".join(r.stderr.splitlines()[-15:]))
        raise SystemExit(f"Falló: {' '.join(cmd[:4])}")
    return r.stdout


def percentiles(ms):
    q = statistics.quantiles(ms, n=100)
    return {"media": statistics.mean(ms), "p50": q[49], "p95": q[94], "p99": q[98]}


def disco_de(ruta):
    """Nombre del disco (p. ej. sdd) donde está una carpeta."""
    fuente = ejecutar("df", "--output=source", ruta).split()[-1]
    return os.path.basename(fuente)


# ---------------------------------------------------------------------------
# 1. Throughput de HDFS con TestDFSIO, mirando el disco con iostat
# ---------------------------------------------------------------------------
class Iostat:
    """Corre `iostat -dxm <disco> 1` mientras dura el bloque `with`."""

    def __init__(self, disco):
        self.disco = disco

    def __enter__(self):
        # stdbuf -oL: que iostat escriba cada muestra al momento y no la guarde en búfer
        self.proc = subprocess.Popen(["stdbuf", "-oL", "iostat", "-dxm", self.disco, "1"],
                                     stdout=subprocess.PIPE, text=True)
        return self

    def __exit__(self, *_):
        self.proc.terminate()
        salida = self.proc.communicate()[0]
        muestras, cabecera = [], None
        for linea in salida.splitlines():
            campos = linea.split()
            if campos and campos[0] == "Device":
                cabecera = campos
            elif cabecera and campos and campos[0] == self.disco:
                muestras.append(dict(zip(cabecera, (c.replace(",", ".") for c in campos))))
        self.muestras = muestras[1:]  # la primera muestra es el promedio desde el arranque

    def pico(self, columna):
        return max((float(m[columna]) for m in self.muestras), default=0.0)

    def media_activa(self, columna, ops):
        """Promedio de `columna` solo en los segundos en que hubo operaciones."""
        valores = [float(m[columna]) for m in self.muestras if float(m[ops]) > 0]
        return statistics.mean(valores) if valores else 0.0


def testdfsio(*argumentos):
    """Ejecuta TestDFSIO (viene en el jar de pruebas de MapReduce).

    En Hadoop 3.5.0, `hadoop jar <jar-de-pruebas> TestDFSIO` falla con
    NoSuchMethodException (el lanzador MapredTestDriver no encuentra el main de
    otra prueba). Por eso se llama directo a la clase, con el jar en el classpath.
    """
    jar = glob.glob(f"{HADOOP_HOME}/share/hadoop/mapreduce/"
                    "hadoop-mapreduce-client-jobclient-*-tests.jar")[0]
    env = {**os.environ, "HADOOP_CLASSPATH": jar}
    ejecutar(HADOOP, "org.apache.hadoop.fs.TestDFSIO", *argumentos, env=env)


def throughput_hdfs(modo, disco):
    archivo_res = RESULTADOS / f"testdfsio_{modo}.txt"
    archivo_res.unlink(missing_ok=True)
    with Iostat(disco) as io:
        testdfsio(f"-{modo}", "-nrFiles", str(ARCHIVOS), "-size", TAMANO,
                  "-resFile", str(archivo_res))
    texto = archivo_res.read_text()
    valores = dict(re.findall(r"([A-Za-z][A-Za-z /]+?):\s*([\d.,]+)\s*$", texto, re.M))
    letra = "w" if modo == "write" else "r"
    return {
        "throughput_mb_s": float(valores["Throughput mb/sec"].replace(",", "")),
        "tiempo_total_s": float(valores["Test exec time sec"].replace(",", "")),
        "mb_procesados": float(valores["Total MBytes processed"].replace(",", "")),
        "disco_pico_mb_s": io.pico(f"{letra}MB/s"),
        "disco_pico_iops": io.pico(f"{letra}/s"),
        "disco_latencia_ms": io.media_activa(f"{letra}_await", f"{letra}/s"),
    }


def borrar_cache():
    """Vacía la caché de Linux para que la lectura venga del disco y no de la RAM."""
    r = subprocess.run(["sudo", "-n", "sh", "-c", "sync; echo 3 > /proc/sys/vm/drop_caches"],
                       capture_output=True)
    if r.returncode != 0:
        print("   (sin sudo: la lectura puede salir de la caché de Linux)")


# ---------------------------------------------------------------------------
# 2. Latencia de HDFS
# ---------------------------------------------------------------------------
def latencias_http(url):
    for _ in range(10):  # calentamiento: no se cuenta
        urllib.request.urlopen(url).read()
    ms = []
    for _ in range(REPETICIONES):
        t0 = time.perf_counter()
        urllib.request.urlopen(url).read()
        ms.append((time.perf_counter() - t0) * 1000)
    return percentiles(ms)


def latencia_hdfs():
    carpeta, archivo = "/benchmarks/latencia", "/benchmarks/latencia/archivo_4k"
    local = RESULTADOS / "archivo_4k"
    local.write_bytes(os.urandom(4096))
    ejecutar(HDFS, "dfs", "-mkdir", "-p", carpeta)
    ejecutar(HDFS, "dfs", "-put", "-f", str(local), archivo)

    base = f"{NAMENODE_WEB}/webhdfs/v1{archivo}?user.name={USUARIO}"
    res = {
        "metadatos": latencias_http(f"{base}&op=GETFILESTATUS"),  # solo el NameNode
        "leer_4k": latencias_http(f"{base}&op=OPEN"),             # NameNode + DataNode
    }
    # El mismo archivo leído con el comando de siempre (incluye arrancar la JVM)
    segundos = []
    for _ in range(5):
        t0 = time.perf_counter()
        ejecutar(HDFS, "dfs", "-cat", archivo)
        segundos.append(time.perf_counter() - t0)
    res["hdfs_dfs_cat_ms"] = statistics.mean(segundos) * 1000

    ejecutar(HDFS, "dfs", "-rm", "-r", "-skipTrash", carpeta)
    ejecutar(HDFS, "dfs", "-rmdir", "--ignore-fail-on-non-empty", "/benchmarks")
    local.unlink()
    return res


def metricas_jmx():
    """Contadores que el DataNode y el NameNode publican siempre en /jmx."""
    def beans(url):
        return json.load(urllib.request.urlopen(url))["beans"]

    dn = beans(f"{DATANODE_WEB}/jmx?qry=Hadoop:service=DataNode,name=DataNodeActivity-*")[0]
    nn = beans(f"{NAMENODE_WEB}/jmx?qry=Hadoop:service=NameNode,name=RpcActivityForPort*")[0]
    return {
        "dn_mb_escritos": dn["BytesWritten"] / MIB,
        "dn_mb_leidos": dn["BytesRead"] / MIB,
        "dn_bloques_escritos": dn["BlocksWritten"],
        "nn_llamadas_rpc": nn["RpcProcessingTimeNumOps"],
    }


# ---------------------------------------------------------------------------
# 3. IOPS del disco (O_DIRECT: sin pasar por la caché de Linux)
# ---------------------------------------------------------------------------
def buffer_alineado(tam):
    return mmap.mmap(-1, tam)  # alineado a página, requisito de O_DIRECT


def operaciones_aleatorias(ruta, hilos, escribir=False):
    n_bloques = os.path.getsize(ruta) // BLOQUE
    flags = (os.O_WRONLY | os.O_DSYNC) if escribir else os.O_RDONLY
    latencias = [[] for _ in range(hilos)]
    fin = time.perf_counter() + DURACION

    def trabajo(i):
        fd = os.open(ruta, flags | os.O_DIRECT)
        buf, azar = buffer_alineado(BLOQUE), random.Random(i)
        if escribir:
            buf.write(os.urandom(BLOQUE))
        while (t0 := time.perf_counter()) < fin:
            pos = azar.randrange(n_bloques) * BLOQUE
            os.pwrite(fd, buf, pos) if escribir else os.preadv(fd, [buf], pos)
            latencias[i].append((time.perf_counter() - t0) * 1000)
        os.close(fd)

    inicio = time.perf_counter()
    trabajadores = [threading.Thread(target=trabajo, args=(i,)) for i in range(hilos)]
    for t in trabajadores:
        t.start()
    for t in trabajadores:
        t.join()
    ms = [x for lista in latencias for x in lista]
    return {"iops": len(ms) / (time.perf_counter() - inicio), **percentiles(ms)}


def iops_disco(ruta, tam=1 << 30):
    res = {}
    buf = buffer_alineado(MIB)
    buf.write(os.urandom(MIB))

    fd = os.open(ruta, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_DIRECT, 0o600)
    t0 = time.perf_counter()
    for i in range(tam // MIB):
        os.pwrite(fd, buf, i * MIB)
    os.fsync(fd)
    os.close(fd)
    res["escritura_secuencial_mb_s"] = tam / MIB / (time.perf_counter() - t0)

    fd = os.open(ruta, os.O_RDONLY | os.O_DIRECT)
    t0 = time.perf_counter()
    for i in range(tam // MIB):
        os.preadv(fd, [buf], i * MIB)
    os.close(fd)
    res["lectura_secuencial_mb_s"] = tam / MIB / (time.perf_counter() - t0)

    res["lectura_4k_1_hilo"] = operaciones_aleatorias(ruta, 1)
    res["lectura_4k_8_hilos"] = operaciones_aleatorias(ruta, 8)
    res["escritura_4k_sync"] = operaciones_aleatorias(ruta, 1, escribir=True)
    os.remove(ruta)
    return res


# ---------------------------------------------------------------------------
def main():
    datos = f"{HADOOP_HOME}/hadoopdata"
    disco = disco_de(datos if os.path.isdir(datos) else HADOOP_HOME)
    print(f"Disco de HDFS: {disco}\n")

    print(f"1. Throughput de HDFS: TestDFSIO, {ARCHIVOS} archivos de {TAMANO}")
    escritura = throughput_hdfs("write", disco)
    print(f"   escritura: {escritura}")
    borrar_cache()
    lectura = throughput_hdfs("read", disco)
    print(f"   lectura:   {lectura}")
    testdfsio("-clean")
    jmx = metricas_jmx()
    print(f"   JMX:       {jmx}\n")

    print(f"2. Latencia de HDFS ({REPETICIONES} peticiones por prueba)")
    latencia = latencia_hdfs()
    print(f"   {latencia}\n")

    print(f"3. IOPS del disco ({DURACION} s por prueba, bloques de 4 KiB)")
    iops = iops_disco(str(Path.home() / "prueba_iops.bin"))
    print(f"   {iops}\n")

    todo = {"disco": disco, "testdfsio_escritura": escritura, "testdfsio_lectura": lectura,
            "jmx": jmx, "latencia": latencia, "iops": iops}
    (RESULTADOS / "resultados.json").write_text(json.dumps(todo, indent=2))

    print("=" * 64)
    print(f"{'Métrica':<44}{'Valor':>20}")
    print("-" * 64)
    filas = [
        ("Throughput HDFS escritura (TestDFSIO)", f"{escritura['throughput_mb_s']:.1f} MB/s"),
        ("Throughput HDFS lectura (TestDFSIO)", f"{lectura['throughput_mb_s']:.1f} MB/s"),
        ("Duración del job de escritura", f"{escritura['tiempo_total_s']:.1f} s"),
        ("Latencia metadatos HDFS (p50 / p99)",
         f"{latencia['metadatos']['p50']:.2f} / {latencia['metadatos']['p99']:.2f} ms"),
        ("Latencia leer 4 KiB de HDFS (p50 / p99)",
         f"{latencia['leer_4k']['p50']:.2f} / {latencia['leer_4k']['p99']:.2f} ms"),
        ("Latencia de `hdfs dfs -cat` (con JVM)", f"{latencia['hdfs_dfs_cat_ms']:.0f} ms"),
        ("IOPS lectura aleatoria 4 KiB (1 hilo)", f"{iops['lectura_4k_1_hilo']['iops']:,.0f}"),
        ("IOPS lectura aleatoria 4 KiB (8 hilos)", f"{iops['lectura_4k_8_hilos']['iops']:,.0f}"),
        ("IOPS escritura 4 KiB sincrónica", f"{iops['escritura_4k_sync']['iops']:,.0f}"),
        ("Disco: lectura secuencial (1 MiB)", f"{iops['lectura_secuencial_mb_s']:.0f} MB/s"),
        ("Disco: escritura secuencial (1 MiB)", f"{iops['escritura_secuencial_mb_s']:.0f} MB/s"),
    ]
    for nombre, valor in filas:
        print(f"{nombre:<44}{valor:>20}")
    print(f"\nDetalle completo: {RESULTADOS / 'resultados.json'}")


if __name__ == "__main__":
    main()
