"""Servicio web mínimo con prácticas seguras."""

import hashlib
import os
import secrets
import sqlite3
from contextlib import closing

import requests
import yaml
from flask import Flask, jsonify, request

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ["APP_SECRET_KEY"]
DB_PATH = os.environ.get("APP_DB", "usuarios.db")
SAL = os.environ["APP_SALT"].encode()
TIMEOUT_SEGUNDOS = 5
ITERACIONES_HASH = 100_000


def hash_clave(clave):
    """Deriva un hash PBKDF2 de la clave con una sal de la aplicación."""
    return hashlib.pbkdf2_hmac("sha256", clave.encode(), SAL, ITERACIONES_HASH).hex()


@app.route("/login", methods=["POST"])
def login():
    """Valida credenciales con consulta parametrizada y emite un token aleatorio."""
    usuario = request.form["usuario"]
    clave = request.form["clave"]
    with closing(sqlite3.connect(DB_PATH)) as conexion:
        fila = conexion.execute(
            "SELECT 1 FROM usuarios WHERE nombre = ? AND clave_hash = ?",
            (usuario, hash_clave(clave)),
        ).fetchone()
    if fila:
        return jsonify({"token": secrets.token_hex(16)})
    return jsonify({"error": "credenciales"}), 401


@app.route("/clima")
def clima():
    """Consulta el clima con tiempo de espera y verificación TLS."""
    ciudad = request.args.get("ciudad", "")
    respuesta = requests.get(
        "https://api.ejemplo.com/clima", params={"ciudad": ciudad}, timeout=TIMEOUT_SEGUNDOS
    )
    return respuesta.text


@app.route("/config", methods=["POST"])
def cargar_config():
    """Carga configuración YAML de forma segura."""
    return jsonify(yaml.safe_load(request.data))


if __name__ == "__main__":
    app.run(host="127.0.0.1", debug=False)
