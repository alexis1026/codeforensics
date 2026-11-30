"""Gestor de inventario simple en memoria.

Este módulo define una clase Inventario que permite agregar, eliminar y
buscar productos, así como calcular el valor total del inventario.
"""

import logging
from dataclasses import dataclass
from typing import Dict, List, Optional

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


@dataclass
class Producto:
    """Representa un producto del inventario.

    Attributes:
        codigo: Identificador único del producto.
        nombre: Nombre del producto.
        precio: Precio unitario.
        cantidad: Unidades disponibles.
    """

    codigo: str
    nombre: str
    precio: float
    cantidad: int


class Inventario:
    """Administra una colección de productos."""

    def __init__(self) -> None:
        """Inicializa un inventario vacío."""
        self._productos: Dict[str, Producto] = {}

    def agregar_producto(self, producto: Producto) -> None:
        """Agrega un producto al inventario.

        Args:
            producto: El producto a agregar.

        Raises:
            ValueError: Si el código ya existe.
        """
        if producto.codigo in self._productos:
            raise ValueError(f"El producto {producto.codigo} ya existe")
        self._productos[producto.codigo] = producto
        logger.info("Producto agregado: %s", producto.nombre)

    def eliminar_producto(self, codigo: str) -> bool:
        """Elimina un producto por su código.

        Args:
            codigo: Código del producto.

        Returns:
            True si se eliminó, False si no existía.
        """
        if codigo in self._productos:
            del self._productos[codigo]
            logger.info("Producto eliminado: %s", codigo)
            return True
        return False

    def buscar_producto(self, texto: str) -> List[Producto]:
        """Busca productos cuyo nombre contenga el texto dado.

        Args:
            texto: Texto a buscar.

        Returns:
            Lista de productos que coinciden.
        """
        return [p for p in self._productos.values() if texto.lower() in p.nombre.lower()]

    def obtener_valor_total(self) -> float:
        """Calcula el valor total del inventario.

        Returns:
            La suma de precio por cantidad de todos los productos.
        """
        return sum(p.precio * p.cantidad for p in self._productos.values())


def main() -> None:
    """Función principal con un ejemplo de uso."""
    inventario = Inventario()
    inventario.agregar_producto(Producto("A001", "Cuaderno", 4.5, 20))
    inventario.agregar_producto(Producto("A002", "Lápiz", 0.8, 100))
    print("Resultados:", inventario.buscar_producto("cuad"))
    print(f"Valor total: {inventario.obtener_valor_total():.2f}")


if __name__ == "__main__":
    main()
