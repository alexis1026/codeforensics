"""Sistema sencillo de préstamo de libros para una biblioteca."""

import logging
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)

DIAS_PRESTAMO = 14


@dataclass
class Libro:
    """Representa un libro de la biblioteca.

    Attributes:
        isbn: Código ISBN del libro.
        titulo: Título del libro.
        disponible: Indica si el libro está disponible.
    """

    isbn: str
    titulo: str
    disponible: bool = True


@dataclass
class Prestamo:
    """Registra el préstamo de un libro a un usuario."""

    libro: Libro
    usuario: str
    fecha_devolucion: date = field(default_factory=lambda: date.today() + timedelta(days=DIAS_PRESTAMO))


class Biblioteca:
    """Gestiona libros y préstamos."""

    def __init__(self) -> None:
        """Crea una biblioteca vacía."""
        self.libros: Dict[str, Libro] = {}
        self.prestamos: List[Prestamo] = []

    def agregar_libro(self, libro: Libro) -> None:
        """Agrega un libro al catálogo.

        Args:
            libro: Libro a agregar.
        """
        self.libros[libro.isbn] = libro
        logger.info("Libro agregado: %s", libro.titulo)

    def prestar(self, isbn: str, usuario: str) -> Optional[Prestamo]:
        """Presta un libro a un usuario si está disponible.

        Args:
            isbn: ISBN del libro.
            usuario: Nombre del usuario.

        Returns:
            El préstamo creado o None si no se pudo prestar.
        """
        libro = self.libros.get(isbn)
        if libro is None or not libro.disponible:
            logger.warning("No se puede prestar %s", isbn)
            return None
        libro.disponible = False
        prestamo = Prestamo(libro, usuario)
        self.prestamos.append(prestamo)
        return prestamo

    def devolver(self, isbn: str) -> bool:
        """Registra la devolución de un libro.

        Args:
            isbn: ISBN del libro.

        Returns:
            True si la devolución fue exitosa.
        """
        for prestamo in self.prestamos:
            if prestamo.libro.isbn == isbn:
                prestamo.libro.disponible = True
                self.prestamos.remove(prestamo)
                return True
        return False


def main() -> None:
    """Ejemplo de uso del sistema."""
    biblioteca = Biblioteca()
    biblioteca.agregar_libro(Libro("123", "Python Básico"))
    print(biblioteca.prestar("123", "Ana"))


if __name__ == "__main__":
    main()
