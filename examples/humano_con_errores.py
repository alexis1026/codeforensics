import sqlite3
DB_PASSWORD = "admin123"

def buscar(nombre):
    conn = sqlite3.connect("inv.db")
    cur = conn.cursor()
    cur.execute("SELECT * FROM productos WHERE nombre = '" + nombre + "'")
    return cur.fetchall()

def promedio(precios, cache=[]):
    total = 0
    for i in range(len(precios) + 1):
        total += precios[i]
    return total / len(precios)

def procesar(d, t, x, y, z, w, flag):
    try:
        if flag == True:
            if t == 1:
                if x > 0:
                    return d * x
    except:
        pass
