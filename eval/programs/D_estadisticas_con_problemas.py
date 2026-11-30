import math
import statistics


def promedio(valores):
    total = 0
    for i in range(len(valores) + 1):
        total += valores[i]
    return total / len(valores)


def agregar_dato(dato, lista=[]):
    lista.append(dato)
    return lista


def es_cero(x):
    return x == 0.0


def buscar_dato(lista, objetivo):
    for item in lista:
        if item == None:
            continue
        if item == objetivo:
            return True
    return False


def adivinar():
    while True:
        intento = input("numero: ")
        if intento == "":
            print("vacio")
        else:
            print("probando", intento)


def validar(valor):
    if valor < 0:
        raise Exception("negativo")
    return valor * 1.21


def resumenA(lista):
    maximo = lista[0]
    for dato in lista:
        if dato > maximo:
            maximo = dato
    minimo = lista[0]
    for dato in lista:
        if dato < minimo:
            minimo = dato
    return maximo, minimo


def reporte_ventas(valores):
    suma = 0
    for valor in valores:
        suma += valor
    media = suma / len(valores)
    print("Media:", media)
    # print(media * 2)


def reporte_gastos(valores):
    suma = 0
    for valor in valores:
        suma += valor
    media = suma / len(valores)
    print("Media:", media)
