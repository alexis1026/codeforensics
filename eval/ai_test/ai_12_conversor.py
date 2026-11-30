# Conversor de unidades

def km_a_millas(km):
    # Convierte kilómetros a millas
    return km * 0.621371


def millas_a_km(millas):
    # Convierte millas a kilómetros
    return millas / 0.621371


def celsius_a_fahrenheit(c):
    # Convierte Celsius a Fahrenheit
    return (c * 9 / 5) + 32


def fahrenheit_a_celsius(f):
    # Convierte Fahrenheit a Celsius
    return (f - 32) * 5 / 9


def main():
    print("Conversor de unidades")
    print("1. Kilómetros a millas")
    print("2. Millas a kilómetros")
    print("3. Celsius a Fahrenheit")
    print("4. Fahrenheit a Celsius")

    # Pedir la opción al usuario
    opcion = input("Elige una opción: ")
    valor = float(input("Ingresa el valor: "))

    if opcion == "1":
        print(f"{valor} km = {km_a_millas(valor):.2f} millas")
    elif opcion == "2":
        print(f"{valor} millas = {millas_a_km(valor):.2f} km")
    elif opcion == "3":
        print(f"{valor}°C = {celsius_a_fahrenheit(valor):.2f}°F")
    elif opcion == "4":
        print(f"{valor}°F = {fahrenheit_a_celsius(valor):.2f}°C")
    else:
        print("Opción no válida")


if __name__ == "__main__":
    main()
