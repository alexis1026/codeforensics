#!/usr/bin/env python3
"""Elimina archivos temporales antiguos de una carpeta."""

import argparse
import logging
import time
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

EXTENSIONES = {".tmp", ".log", ".bak"}
SEGUNDOS_POR_DIA = 86400


def es_antiguo(ruta: Path, dias: int) -> bool:
    """Indica si un archivo es más antiguo que los días dados.

    Args:
        ruta: Ruta del archivo.
        dias: Antigüedad mínima en días.

    Returns:
        True si el archivo supera la antigüedad indicada.
    """
    edad = time.time() - ruta.stat().st_mtime
    return edad > dias * SEGUNDOS_POR_DIA


def limpiar(carpeta: Path, dias: int, simular: bool = True) -> int:
    """Elimina los archivos temporales antiguos.

    Args:
        carpeta: Carpeta a limpiar.
        dias: Antigüedad mínima en días.
        simular: Si es True, solo muestra lo que se eliminaría.

    Returns:
        La cantidad de archivos procesados.
    """
    contador = 0
    for ruta in carpeta.rglob("*"):
        if ruta.is_file() and ruta.suffix in EXTENSIONES and es_antiguo(ruta, dias):
            logger.info("%s %s", "Simulando" if simular else "Eliminando", ruta)
            if not simular:
                ruta.unlink()
            contador += 1
    return contador


def main() -> None:
    """Punto de entrada del programa."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("carpeta", type=Path)
    parser.add_argument("--dias", type=int, default=30)
    parser.add_argument("--ejecutar", action="store_true")
    args = parser.parse_args()
    total = limpiar(args.carpeta, args.dias, simular=not args.ejecutar)
    logger.info("Archivos procesados: %d", total)


if __name__ == "__main__":
    main()
