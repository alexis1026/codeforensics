"""Funciones estadísticas básicas."""

import math
from typing import List, Optional, Tuple


def calcular_media(datos: List[float]) -> float:
    """Calcula la media aritmética de una lista de números.

    Args:
        datos: Lista de valores numéricos.

    Returns:
        La media aritmética.

    Raises:
        ValueError: Si la lista está vacía.
    """
    if not datos:
        raise ValueError("La lista no puede estar vacía")
    return sum(datos) / len(datos)


def calcular_mediana(datos: List[float]) -> float:
    """Calcula la mediana de una lista de números.

    Args:
        datos: Lista de valores numéricos.

    Returns:
        La mediana.

    Raises:
        ValueError: Si la lista está vacía.
    """
    if not datos:
        raise ValueError("La lista no puede estar vacía")
    ordenados = sorted(datos)
    n = len(ordenados)
    medio = n // 2
    if n % 2 == 0:
        return (ordenados[medio - 1] + ordenados[medio]) / 2
    return ordenados[medio]


def calcular_desviacion(datos: List[float]) -> float:
    """Calcula la desviación estándar poblacional.

    Args:
        datos: Lista de valores numéricos.

    Returns:
        La desviación estándar.
    """
    media = calcular_media(datos)
    varianza = sum((x - media) ** 2 for x in datos) / len(datos)
    return math.sqrt(varianza)


def calcular_rango(datos: List[float]) -> Tuple[float, float]:
    """Devuelve el mínimo y el máximo de los datos.

    Args:
        datos: Lista de valores numéricos.

    Returns:
        Una tupla (mínimo, máximo).

    Raises:
        ValueError: Si la lista está vacía.
    """
    if not datos:
        raise ValueError("La lista no puede estar vacía")
    return min(datos), max(datos)


def main() -> None:
    """Ejemplo de uso de las funciones estadísticas."""
    datos = [4.0, 8.0, 15.0, 16.0, 23.0, 42.0]
    print(f"Media: {calcular_media(datos):.2f}")
    print(f"Mediana: {calcular_mediana(datos):.2f}")
    print(f"Desviación: {calcular_desviacion(datos):.2f}")
    print(f"Rango: {calcular_rango(datos)}")


if __name__ == "__main__":
    main()
