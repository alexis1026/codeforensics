import pickle
import random
import sqlite3
import requests
import yaml
from flask import Flask, request, jsonify

app = Flask(__name__)
app.config["SECRET_KEY"] = "super-secreto-123"
DB = "usuarios.db"


@app.route("/login", methods=["POST"])
def login():
    usuario = request.form["usuario"]
    clave = request.form["clave"]
    conn = sqlite3.connect(DB)
    fila = conn.execute(f"SELECT * FROM usuarios WHERE nombre = '{usuario}' AND clave = '{clave}'").fetchone()
    if fila:
        token = str(random.randint(100000, 999999))
        return jsonify({"token": token})
    return jsonify({"error": "credenciales"}), 401


@app.route("/clima")
def clima():
    ciudad = request.args.get("ciudad")
    r = requests.get("https://api.ejemplo.com/clima?ciudad=" + ciudad, verify=False)
    return r.text


@app.route("/config", methods=["POST"])
def cargar_config():
    datos = yaml.load(request.data)
    return jsonify(datos)


@app.route("/sesion", methods=["POST"])
def restaurar():
    objeto = pickle.loads(request.data)
    return jsonify(objeto)


@app.route("/calc")
def calcular():
    expr = request.args.get("expr")
    return str(eval(expr))


if __name__ == "__main__":
    app.run(host="0.0.0.0", debug=True)
