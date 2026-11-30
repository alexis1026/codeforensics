class ListaCompras:
    """Clase para gestionar una lista de compras."""

    def __init__(self):
        """Inicializa la lista vacía."""
        self.items = []

    def agregar(self, nombre, cantidad=1):
        """Agrega un producto a la lista."""
        for item in self.items:
            if item["nombre"] == nombre:
                item["cantidad"] += cantidad
                return
        self.items.append({"nombre": nombre, "cantidad": cantidad})

    def quitar(self, nombre):
        """Quita un producto de la lista."""
        self.items = [item for item in self.items if item["nombre"] != nombre]

    def mostrar(self):
        """Muestra todos los productos de la lista."""
        if not self.items:
            print("La lista está vacía")
            return
        for item in self.items:
            print(f"- {item['nombre']} x{item['cantidad']}")


if __name__ == "__main__":
    lista = ListaCompras()
    lista.agregar("Leche", 2)
    lista.agregar("Pan")
    lista.agregar("Leche")
    lista.mostrar()
