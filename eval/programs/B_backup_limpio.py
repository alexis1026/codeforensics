"""Respaldo de una carpeta con verificación de integridad."""

import hashlib
import shutil
import subprocess
import time
from pathlib import Path

CARPETA_RESPALDOS = Path("/tmp/respaldos")
SEGUNDOS_POR_DIA = 86_400
TAMANO_BLOQUE = 65_536
TIEMPO_MAXIMO_TAR = 300


def calcular_checksum(ruta):
    """Devuelve el SHA-256 de un archivo leyéndolo por bloques."""
    sha = hashlib.sha256()
    with open(ruta, "rb") as archivo:
        for bloque in iter(lambda: archivo.read(TAMANO_BLOQUE), b""):
            sha.update(bloque)
    return sha.hexdigest()


def comprimir(carpeta, destino):
    """Crea un .tar.gz de la carpeta sin usar la shell."""
    subprocess.run(["tar", "-czf", str(destino), str(carpeta)], check=True, timeout=TIEMPO_MAXIMO_TAR)
    destino.chmod(0o640)


def es_antiguo(ruta, dias):
    """Indica si el archivo supera los días de antigüedad dados."""
    edad = time.time() - ruta.stat().st_mtime
    return edad > dias * SEGUNDOS_POR_DIA


def limpiar_antiguos(carpeta, dias):
    """Elimina los respaldos antiguos y devuelve los nombres eliminados."""
    eliminados = []
    for ruta in carpeta.iterdir():
        if es_antiguo(ruta, dias):
            ruta.unlink()
            eliminados.append(ruta.name)
    return eliminados


def copiar_seguro(nombre, origen, destino):
    """Copia un archivo solo si está dentro de la carpeta de origen."""
    ruta = (origen / nombre).resolve()
    if origen.resolve() not in ruta.parents:
        raise ValueError("Ruta fuera de la carpeta permitida")
    shutil.copy(ruta, destino)


def verificar(archivos):
    """Cuenta los archivos cuyo checksum no se puede calcular."""
    errores = 0
    for archivo in archivos:
        try:
            calcular_checksum(archivo)
        except OSError:
            errores += 1
    return errores
