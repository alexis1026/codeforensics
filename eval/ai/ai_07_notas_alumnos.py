# Programa para gestionar las notas de los alumnos

alumnos = {}


def agregar_alumno(nombre, notas):
    # Agregar un alumno al diccionario
    alumnos[nombre] = notas


def calcular_promedio(notas):
    # Calcular el promedio de las notas
    if len(notas) == 0:
        return 0
    return sum(notas) / len(notas)


def obtener_estado(promedio):
    # Determinar si el alumno aprobó o reprobó
    if promedio >= 10.5:
        return "Aprobado"
    else:
        return "Desaprobado"


def mostrar_reporte():
    # Mostrar el reporte de todos los alumnos
    print("Reporte de notas")
    print("-" * 30)
    for nombre, notas in alumnos.items():
        promedio = calcular_promedio(notas)
        estado = obtener_estado(promedio)
        print(f"{nombre}: {promedio:.2f} - {estado}")


# Agregar alumnos de ejemplo
agregar_alumno("Ana", [15, 14, 17])
agregar_alumno("Luis", [8, 9, 10])
agregar_alumno("María", [18, 19, 20])

# Mostrar el reporte
mostrar_reporte()
