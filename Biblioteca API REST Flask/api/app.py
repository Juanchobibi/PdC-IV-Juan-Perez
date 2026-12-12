"""API REST independiente: única capa que manipula los libros en KeyDB."""

import os
import unicodedata
from contextlib import contextmanager

from celery.exceptions import CeleryError
from dotenv import load_dotenv
from flask import Flask, jsonify, request, url_for
from kombu.exceptions import OperationalError as BrokerError
from redis.exceptions import RedisError
from werkzeug.exceptions import HTTPException

from api import crud
from api.database import conectar
from notifications.tareas import enviar_confirmacion

load_dotenv()
app = Flask(__name__)
CAMPOS_BUSQUEDA = ("titulo", "autor", "genero")

@contextmanager
def keydb():
    cliente = conectar()
    try:
        yield cliente
    finally:
        cliente.close()

def _comparar(texto):
    texto = " ".join(texto.casefold().split())
    return "".join(
        letra for letra in unicodedata.normalize("NFD", texto)
        if unicodedata.category(letra) != "Mn"
    )

def _duplicado(cliente, datos, excluir_id=None):
    titulo, autor = _comparar(datos["titulo"]), _comparar(datos["autor"])
    return any(
        libro["id"] != excluir_id and
        _comparar(libro["titulo"]) == titulo and
        _comparar(libro["autor"]) == autor
        for libro in crud.listar_libros(cliente)
    )

def _json_recibido():
    if not request.is_json:
        return None, (jsonify(error="Se requiere Content-Type: application/json."), 400)
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return None, (jsonify(error="El cuerpo debe ser un objeto JSON válido."), 400)
    return datos, None

def _notificar(accion, libro):
    """Encola después de guardar: un fallo de correo no deshace un CRUD exitoso."""
    destinatario = os.getenv("NOTIFICATION_EMAIL", "").strip()
    if not destinatario or "@" not in destinatario:
        return "sin_configurar"
    try:
        enviar_confirmacion.apply_async(
            kwargs={
                "accion": accion,
                "titulo": libro["titulo"],
                "autor": libro["autor"],
                "destinatario": destinatario,
            },
            retry=False,
        )
    except (BrokerError, CeleryError, RedisError, OSError) as exc:
        app.logger.warning("No se pudo encolar el correo: %s", exc)
        return "fallo_cola"
    return "en_cola"

@app.get("/health")
def salud():
    # Comprobar dependencia real, no solo que Gunicorn está vivo.
    with keydb():
        pass
    return jsonify(status="ok", servicio="api-biblioteca")

@app.get("/books")
def listar():
    campo = request.args.get("campo", "titulo")
    q = request.args.get("q", "").strip()
    if q and campo not in CAMPOS_BUSQUEDA:
        return jsonify(error="El filtro debe ser título, autor o género."), 400
    with keydb() as cliente:
        libros = crud.buscar_libros(cliente, campo, q) if q else crud.listar_libros(cliente)
    return jsonify(books=libros, total=len(libros)), 200

@app.get("/books/<int:id_libro>")
def detalle(id_libro):
    with keydb() as cliente:
        libro = crud.obtener_libro(cliente, id_libro)
    if libro is None:
        return jsonify(error="Libro no encontrado."), 404
    return jsonify(book=libro), 200

@app.post("/books")
def crear():
    datos, error = _json_recibido()
    if error:
        return error
    try:
        validos = crud.validar_datos(datos)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    with keydb() as cliente:
        if _duplicado(cliente, validos):
            return jsonify(error="Ya existe un libro con ese título y autor."), 409
        nuevo_id = crud.agregar_libro(cliente, validos)
    libro = {"id": nuevo_id, **validos}
    notificacion = _notificar("agregado", libro)
    respuesta = jsonify(book=libro, message="Libro agregado correctamente.", notification=notificacion)
    respuesta.status_code = 201
    respuesta.headers["Location"] = url_for("detalle", id_libro=nuevo_id)
    return respuesta

@app.put("/books/<int:id_libro>")
def modificar(id_libro):
    datos, error = _json_recibido()
    if error:
        return error
    try:
        validos = crud.validar_datos(datos)
    except ValueError as exc:
        return jsonify(error=str(exc)), 400
    with keydb() as cliente:
        existente = crud.obtener_libro(cliente, id_libro)
        if existente is None:
            return jsonify(error="Libro no encontrado."), 404
        if _duplicado(cliente, validos, excluir_id=id_libro):
            return jsonify(error="Ya existe otro libro con ese título y autor."), 409
        crud.actualizar_libro(cliente, id_libro, validos)
    return jsonify(book={"id": id_libro, **validos}, message="Libro actualizado correctamente."), 200

@app.delete("/books/<int:id_libro>")
def borrar(id_libro):
    with keydb() as cliente:
        libro = crud.obtener_libro(cliente, id_libro)
        if libro is None:
            return jsonify(error="Libro no encontrado."), 404
        crud.eliminar_libro(cliente, id_libro)
    notificacion = _notificar("eliminado", libro)
    return jsonify(book=libro, message="Libro eliminado correctamente.", notification=notificacion), 200

@app.errorhandler(RedisError)
def error_redis(exc):
    app.logger.error("KeyDB no disponible: %s", exc)
    return jsonify(error="La base de datos KeyDB no está disponible."), 503

@app.errorhandler(ValueError)
def error_datos(exc):
    return jsonify(error=str(exc)), 400

@app.errorhandler(HTTPException)
def error_http(exc):
    return jsonify(error=exc.description), exc.code or 500

@app.errorhandler(Exception)
def error_inesperado(exc):
    app.logger.exception("Error inesperado en la API: %s", exc)
    return jsonify(error="Error interno del servidor API."), 500

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000, debug=False)
