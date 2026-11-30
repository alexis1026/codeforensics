# Calculadora simple en Python

def sumar(a, b):
    # Suma dos números
    return a + b


def restar(a, b):
    # Resta dos números
    return a - b


def multiplicar(a, b):
    # Multiplica dos números
    return a * b


def dividir(a, b):
    # Divide dos números
    if b == 0:
        return "Error: no se puede dividir entre cero"
    return a / b


def main():
    while True:
        print("Seleccione una operación:")
        print("1. Sumar")
        print("2. Restar")
        print("3. Multiplicar")
        print("4. Dividir")
        print("5. Salir")

        # Pedir la opción al usuario
        opcion = input("Ingrese su opción (1-5): ")

        if opcion == "5":
            print("¡Hasta luego!")
            break

        if opcion in ["1", "2", "3", "4"]:
            # Pedir los números al usuario
            num1 = float(input("Ingrese el primer número: "))
            num2 = float(input("Ingrese el segundo número: "))

            if opcion == "1":
                print("Resultado:", sumar(num1, num2))
            elif opcion == "2":
                print("Resultado:", restar(num1, num2))
            elif opcion == "3":
                print("Resultado:", multiplicar(num1, num2))
            elif opcion == "4":
                print("Resultado:", dividir(num1, num2))
        else:
            print("Opción inválida. Intente de nuevo.")


if __name__ == "__main__":
    main()
