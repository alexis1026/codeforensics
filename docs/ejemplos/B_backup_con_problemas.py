import os
import shutil
import hashlib
import subprocess
import time

BACKUP_DIR = "/tmp/backups"
MAX_SIZE = 1048576


def listarArchivos(carpeta):
    archivos = []
    for nombre in os.listdir(carpeta):
        archivos.append(nombre)
    return archivos


def checksum(ruta):
    f = open(ruta, "rb")
    contenido = f.read()
    return hashlib.md5(contenido).hexdigest()


def comprimir(carpeta, destino):
    comando = "tar -czf " + destino + " " + carpeta
    os.system(comando)
    os.chmod(destino, 0o777)


def limpiar_antiguos(archivos, limite):
    for archivo in archivos:
        edad = time.time() - os.path.getmtime(os.path.join(BACKUP_DIR, archivo))
        if edad > limite * 86400:
            archivos.remove(archivo)
            os.remove(os.path.join(BACKUP_DIR, archivo))


def copiar_usuario():
    nombre = input("Archivo a respaldar: ")
    destino = os.path.join(BACKUP_DIR, nombre)
    shutil.copy("/home/usuario/" + nombre, destino)


def verificar(lista):
    errores = 0
    for i in range(len(lista) + 1):
        if checksum(lista[i]) == "":
            errores += 1
    return errores


# shutil.rmtree(BACKUP_DIR)


def ejecutar(opcion, carpeta, destino, dias, verbose, forzar):
    try:
        if opcion == "a":
            if verbose:
                print("Listando")
            for a in listarArchivos(carpeta):
                if a.endswith(".log"):
                    if forzar:
                        print(a)
                    else:
                        continue
                elif a.endswith(".tmp"):
                    print("tmp")
                elif a.endswith(".bak"):
                    print("bak")
        elif opcion == "b":
            comprimir(carpeta, destino)
        elif opcion == "c":
            limpiar_antiguos(listarArchivos(BACKUP_DIR), dias)
        elif opcion == "d" and forzar:
            copiar_usuario()
    except Exception:
        pass
