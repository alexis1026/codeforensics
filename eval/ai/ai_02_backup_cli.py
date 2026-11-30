#!/usr/bin/env python3
"""Herramienta de línea de comandos para respaldar una carpeta.

Uso:
    python backup.py --origen ./documentos --destino ./respaldos
"""

import argparse
import hashlib
import logging
import shutil
import sys
from datetime import datetime
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger("backup")


def calcular_hash(ruta: Path, bloque: int = 65536) -> str:
    """Calcula el hash SHA-256 de un archivo.

    Args:
        ruta: Ruta del archivo.
        bloque: Tamaño del bloque de lectura.

    Returns:
        El hash en formato hexadecimal.
    """
    sha = hashlib.sha256()
    with ruta.open("rb") as archivo:
        for datos in iter(lambda: archivo.read(bloque), b""):
            sha.update(datos)
    return sha.hexdigest()


def crear_respaldo(origen: Path, destino: Path) -> Path:
    """Copia la carpeta de origen a una carpeta con marca de tiempo.

    Args:
        origen: Carpeta a respaldar.
        destino: Carpeta donde se guardará el respaldo.

    Returns:
        La ruta del respaldo creado.

    Raises:
        FileNotFoundError: Si la carpeta de origen no existe.
    """
    if not origen.is_dir():
        raise FileNotFoundError(f"No existe la carpeta de origen: {origen}")
    marca = datetime.now().strftime("%Y%m%d_%H%M%S")
    carpeta = destino / f"respaldo_{marca}"
    shutil.copytree(origen, carpeta)
    logger.info("Respaldo creado en %s", carpeta)
    return carpeta


def verificar_respaldo(origen: Path, respaldo: Path) -> bool:
    """Verifica que todos los archivos del respaldo coincidan con el origen.

    Args:
        origen: Carpeta original.
        respaldo: Carpeta del respaldo.

    Returns:
        True si todos los hashes coinciden.
    """
    for archivo in origen.rglob("*"):
        if archivo.is_file():
            copia = respaldo / archivo.relative_to(origen)
            if not copia.exists() or calcular_hash(archivo) != calcular_hash(copia):
                logger.error("Diferencia en %s", archivo)
                return False
    return True


def main() -> int:
    """Punto de entrada del programa."""
    parser = argparse.ArgumentParser(description="Respalda una carpeta con verificación.")
    parser.add_argument("--origen", type=Path, required=True, help="Carpeta a respaldar")
    parser.add_argument("--destino", type=Path, required=True, help="Carpeta de destino")
    args = parser.parse_args()

    try:
        respaldo = crear_respaldo(args.origen, args.destino)
        if verificar_respaldo(args.origen, respaldo):
            logger.info("Verificación exitosa")
            return 0
        return 1
    except FileNotFoundError as error:
        logger.error(error)
        return 2


if __name__ == "__main__":
    sys.exit(main())
