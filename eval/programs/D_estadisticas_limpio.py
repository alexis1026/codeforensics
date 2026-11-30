"""Utilidades estadísticas básicas."""

import math

IVA = 1.21


def promedio(valores):
    """Promedio aritmético; lanza ValueError si la lista está vacía."""
    if not valores:
        raise ValueError("La lista no puede estar vacía")
    return sum(valores) / len(valores)


def agregar_dato(dato, lista=None):
    """Agrega un dato a la lista (crea una nueva si no se entrega)."""
    lista = [] if lista is None else lista
    lista.append(dato)
    return lista


def es_cero(numero):
    """Compara contra cero con tolerancia."""
    return math.isclose(numero, 0.0, abs_tol=1e-9)


def contiene(lista, objetivo):
    """Indica si el objetivo está en la lista, ignorando valores nulos."""
    for elemento in lista:
        if elemento is None:
            continue
        if elemento == objetivo:
            return True
    return False


def precio_con_iva(precio):
    """Aplica el IVA a un precio no negativo."""
    if precio < 0:
        raise ValueError("El precio no puede ser negativo")
    return precio * IVA


def maximo_y_minimo(valores):
    """Devuelve el máximo y el mínimo de una lista no vacía."""
    if not valores:
        raise ValueError("La lista no puede estar vacía")
    return max(valores), min(valores)


def reporte(nombre, valores):
    """Imprime la media de un conjunto de valores."""
    print(nombre, "media:", promedio(valores))
