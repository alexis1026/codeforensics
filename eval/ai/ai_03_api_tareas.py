"""API REST simple para gestionar tareas usando Flask."""

from typing import Dict, Tuple

from flask import Flask, jsonify, request

app = Flask(__name__)

# Almacenamiento en memoria
tareas: Dict[int, dict] = {}
siguiente_id = 1


@app.route("/tareas", methods=["GET"])
def listar_tareas():
    """Devuelve todas las tareas.

    Returns:
        Respuesta JSON con la lista de tareas.
    """
    return jsonify(list(tareas.values()))


@app.route("/tareas", methods=["POST"])
def crear_tarea() -> Tuple:
    """Crea una nueva tarea.

    Returns:
        La tarea creada y el código de estado 201.
    """
    global siguiente_id
    datos = request.get_json()
    if not datos or "titulo" not in datos:
        return jsonify({"error": "El título es obligatorio"}), 400
    tarea = {"id": siguiente_id, "titulo": datos["titulo"], "completada": False}
    tareas[siguiente_id] = tarea
    siguiente_id += 1
    return jsonify(tarea), 201


@app.route("/tareas/<int:tarea_id>", methods=["PUT"])
def actualizar_tarea(tarea_id: int) -> Tuple:
    """Actualiza una tarea existente.

    Args:
        tarea_id: Identificador de la tarea.

    Returns:
        La tarea actualizada o un error 404.
    """
    if tarea_id not in tareas:
        return jsonify({"error": "Tarea no encontrada"}), 404
    datos = request.get_json() or {}
    tareas[tarea_id].update({k: v for k, v in datos.items() if k in ("titulo", "completada")})
    return jsonify(tareas[tarea_id]), 200


@app.route("/tareas/<int:tarea_id>", methods=["DELETE"])
def eliminar_tarea(tarea_id: int) -> Tuple:
    """Elimina una tarea.

    Args:
        tarea_id: Identificador de la tarea.

    Returns:
        Respuesta vacía con código 204 o un error 404.
    """
    if tarea_id not in tareas:
        return jsonify({"error": "Tarea no encontrada"}), 404
    del tareas[tarea_id]
    return "", 204


if __name__ == "__main__":
    # Ejecutar el servidor de desarrollo
    app.run(debug=True)
