import random


def jugar():
    # Generar un número aleatorio entre 1 y 100
    numero_secreto = random.randint(1, 100)
    intentos = 0
    max_intentos = 7

    print("¡Bienvenido al juego de adivinar el número!")
    print("Estoy pensando en un número entre 1 y 100.")

    while intentos < max_intentos:
        # Pedir un número al jugador
        try:
            intento = int(input("Ingresa tu número: "))
        except ValueError:
            print("Por favor ingresa un número válido.")
            continue

        intentos += 1

        if intento < numero_secreto:
            print("Muy bajo. Intenta de nuevo.")
        elif intento > numero_secreto:
            print("Muy alto. Intenta de nuevo.")
        else:
            print(f"¡Felicidades! Adivinaste en {intentos} intentos.")
            return

    print(f"Se acabaron los intentos. El número era {numero_secreto}.")


if __name__ == "__main__":
    jugar()
