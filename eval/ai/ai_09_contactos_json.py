"""Gestor de contactos con persistencia en un archivo JSON."""

import json
import os


class GestorContactos:
    """Clase que gestiona una agenda de contactos."""

    def __init__(self, archivo="contactos.json"):
        """Inicializa el gestor y carga los contactos existentes."""
        self.archivo = archivo
        self.contactos = self.cargar()

    def cargar(self):
        """Carga los contactos desde el archivo JSON."""
        if not os.path.exists(self.archivo):
            return []
        with open(self.archivo, "r", encoding="utf-8") as f:
            return json.load(f)

    def guardar(self):
        """Guarda los contactos en el archivo JSON."""
        with open(self.archivo, "w", encoding="utf-8") as f:
            json.dump(self.contactos, f, indent=4, ensure_ascii=False)

    def agregar(self, nombre, telefono, email):
        """Agrega un nuevo contacto a la agenda."""
        contacto = {"nombre": nombre, "telefono": telefono, "email": email}
        self.contactos.append(contacto)
        self.guardar()

    def buscar(self, nombre):
        """Busca contactos por nombre."""
        return [c for c in self.contactos if nombre.lower() in c["nombre"].lower()]

    def eliminar(self, nombre):
        """Elimina un contacto por su nombre exacto."""
        antes = len(self.contactos)
        self.contactos = [c for c in self.contactos if c["nombre"] != nombre]
        self.guardar()
        return len(self.contactos) < antes


if __name__ == "__main__":
    gestor = GestorContactos()
    gestor.agregar("Ana Pérez", "999888777", "ana@example.com")
    print(gestor.buscar("ana"))
