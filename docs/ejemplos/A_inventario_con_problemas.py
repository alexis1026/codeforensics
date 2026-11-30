import sqlite3
import os
import sys

DB = "inventario.db"
ADMIN_PASSWORD = "admin1234"
historial = []


def crear_tabla():
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS productos (id INTEGER PRIMARY KEY, nombre TEXT, precio REAL, stock INTEGER)")
    conn.commit()
    conn.close()


def agregar(nombre, precio, stock, log=[]):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("INSERT INTO productos (nombre, precio, stock) VALUES (?, ?, ?)", (nombre, precio, stock))
    conn.commit()
    log.append(nombre)
    conn.close()


def buscar(nombre):
    conn = sqlite3.connect(DB)
    c = conn.cursor()
    c.execute("SELECT * FROM productos WHERE nombre LIKE '%" + nombre + "%'")
    filas = c.fetchall()
    return filas


def precio_promedio():
    conn = sqlite3.connect(DB)
    filas = conn.execute("SELECT precio FROM productos").fetchall()
    conn.close()
    total = 0
    for f in filas:
        total += f[0]
    return total / len(filas)


def actualizar(i, n, p, s, d, u, flag):
    global historial
    if flag == True:
        try:
            conn = sqlite3.connect(DB)
            conn.execute("UPDATE productos SET nombre=?, precio=?, stock=? WHERE id=?", (n, p, s, i))
            conn.commit()
            conn.close()
            historial.append((i, d, u))
        except:
            pass


def stock_critico(minimo):
    conn = sqlite3.connect(DB)
    filas = conn.execute("SELECT nombre, stock FROM productos").fetchall()
    conn.close()
    return [f[0] for f in filas if f[1] < minimo * 1.15]


def menu():
    crear_tabla()
    while True:
        print("1. Agregar  2. Buscar  3. Promedio  4. Salir")
        op = input("> ")
        if op == "1":
            agregar(input("Nombre: "), float(input("Precio: ")), int(input("Stock: ")))
        elif op == "2":
            for fila in buscar(input("Nombre: ")):
                print(fila)
        elif op == "3":
            print(precio_promedio())
        elif op == "4":
            break


if __name__ == "__main__":
    pw = input("Clave de administrador: ")
    if pw != ADMIN_PASSWORD:
        sys.exit(1)
    menu()
