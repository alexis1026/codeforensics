"""Gestor de inventario con SQLite (versión revisada)."""

import os
import sqlite3
from contextlib import closing

DB_PATH = os.environ.get("INVENTARIO_DB", "inventario.db")
MARGEN_STOCK_CRITICO = 1.15


def conectar(ruta=DB_PATH):
    """Abre una conexión a la base de datos."""
    return sqlite3.connect(ruta)


def crear_tabla(conexion):
    """Crea la tabla de productos si no existe."""
    conexion.execute(
        "CREATE TABLE IF NOT EXISTS productos "
        "(id INTEGER PRIMARY KEY, nombre TEXT, precio REAL, stock INTEGER)"
    )
    conexion.commit()


def agregar(conexion, nombre, precio, stock):
    """Inserta un producto usando parámetros."""
    conexion.execute(
        "INSERT INTO productos (nombre, precio, stock) VALUES (?, ?, ?)",
        (nombre, precio, stock),
    )
    conexion.commit()


def buscar(conexion, nombre):
    """Devuelve los productos cuyo nombre contiene el texto dado."""
    consulta = "SELECT * FROM productos WHERE nombre LIKE ?"
    return conexion.execute(consulta, (f"%{nombre}%",)).fetchall()


def precio_promedio(conexion):
    """Calcula el precio promedio; devuelve 0 si no hay productos."""
    precios = [fila[0] for fila in conexion.execute("SELECT precio FROM productos")]
    if not precios:
        return 0.0
    return sum(precios) / len(precios)


def stock_critico(conexion, minimo):
    """Lista los productos cuyo stock es menor al mínimo con margen."""
    umbral = minimo * MARGEN_STOCK_CRITICO
    filas = conexion.execute("SELECT nombre, stock FROM productos").fetchall()
    return [nombre for nombre, stock in filas if stock < umbral]


def main():
    """Ejecuta una consulta de ejemplo."""
    with closing(conectar()) as conexion:
        crear_tabla(conexion)
        agregar(conexion, "Cuaderno", 4.5, 10)
        print(buscar(conexion, "Cuad"))
        print(precio_promedio(conexion))
        print(stock_critico(conexion, 5))


if __name__ == "__main__":
    main()
