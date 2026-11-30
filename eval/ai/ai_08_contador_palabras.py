import re
import sys
from collections import Counter


def leer_archivo(ruta):
    """Lee el contenido de un archivo de texto."""
    with open(ruta, "r", encoding="utf-8") as archivo:
        return archivo.read()


def contar_palabras(texto):
    """Cuenta la frecuencia de cada palabra en el texto."""
    palabras = re.findall(r"\b\w+\b", texto.lower())
    return Counter(palabras)


def mostrar_top(contador, n=10):
    """Muestra las n palabras más frecuentes."""
    print(f"Las {n} palabras más frecuentes:")
    for palabra, cantidad in contador.most_common(n):
        print(f"{palabra}: {cantidad}")


def main():
    # Verificar que se pasó un archivo como argumento
    if len(sys.argv) < 2:
        print("Uso: python contador.py <archivo>")
        sys.exit(1)

    ruta = sys.argv[1]
    try:
        texto = leer_archivo(ruta)
    except FileNotFoundError:
        print(f"Error: no se encontró el archivo {ruta}")
        sys.exit(1)

    contador = contar_palabras(texto)
    mostrar_top(contador)


if __name__ == "__main__":
    main()
