"""Aplicación web de biblioteca personal: Flask + KeyDB mediante redis-py.

Reutiliza exactamente las claves y documentos JSON de la versión de consola.
"""

import hmac
import os
import secrets
import unicodedata
from contextlib import contextmanager

from dotenv import load_dotenv
from flask import (
    Flask, abort, flash, redirect, render_template,
    request, session, url_for,
)
from redis.exceptions import RedisError

import crud
from database import conectar

load_dotenv()

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32),
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

CAMPOS_BUSQUEDA = {"titulo": "Título", "autor": "Autor", "genero": "Género"}


@contextmanager
def cliente_keydb():
    """Abrir y cerrar la conexión de KeyDB para cada operación web."""
    cliente = conectar()
    try:
        yield cliente
    finally:
        cliente.close()


def _comparar_texto(texto):
    """Comparar sin distinguir mayúsculas ni tildes."""
    texto = " ".join(texto.casefold().split())
    return "".join(
        letra for letra in unicodedata.normalize("NFD", texto)
        if unicodedata.category(letra) != "Mn"
    )


def _esta_duplicado(cliente, datos, excluir_id=None):
    """Evitar otro libro con el mismo título y autor (sin bloquear otros autores)."""
    titulo = _comparar_texto(datos["titulo"])
    autor = _comparar_texto(datos["autor"])
    return any(
        libro["id"] != excluir_id
        and _comparar_texto(libro["titulo"]) == titulo
        and _comparar_texto(libro["autor"]) == autor
        for libro in crud.listar_libros(cliente)
    )


def _datos_formulario():
    return {
        "titulo": request.form.get("titulo", ""),
        "autor": request.form.get("autor", ""),
        "genero": request.form.get("genero", ""),
        "estado": request.form.get("estado", ""),
    }


def csrf_token():
    """Token sencillo para proteger los formularios POST en esta práctica local."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def proteger_formularios():
    if request.method == "POST":
        recibido = request.form.get("_csrf_token", "")
        esperado = session.get("_csrf_token", "")
        if not esperado or not hmac.compare_digest(recibido, esperado):
            abort(400, description="Formulario caducado o inválido. Recarga la página.")


@app.get("/")
def inicio():
    campo = request.args.get("campo", "titulo")
    consulta = request.args.get("q", "").strip()
    if campo not in CAMPOS_BUSQUEDA:
        campo = "titulo"

    with cliente_keydb() as cliente:
        todos = crud.listar_libros(cliente)
        libros = crud.buscar_libros(cliente, campo, consulta) if consulta else todos

    total = len(todos)
    leidos = sum(libro["estado"] == "leído" for libro in todos)
    return render_template(
        "index.html", libros=libros, total=total, leidos=leidos,
        pendientes=total - leidos, consulta=consulta, campo=campo,
        campos_busqueda=CAMPOS_BUSQUEDA,
    )


@app.route("/agregar", methods=["GET", "POST"])
def agregar():
    datos = {"titulo": "", "autor": "", "genero": "", "estado": "no leído"}
    if request.method == "POST":
        datos = _datos_formulario()
        try:
            validos = crud.validar_datos(datos)
            with cliente_keydb() as cliente:
                if _esta_duplicado(cliente, validos):
                    raise ValueError("Ya existe un libro con ese título y autor.")
                id_libro = crud.agregar_libro(cliente, validos)
            flash(f"Libro agregado correctamente. ID: {id_libro}.", "success")
            return redirect(url_for("inicio"))
        except ValueError as error:
            flash(str(error), "error")
            return render_template("formulario.html", modo="agregar", datos=datos), 400
    return render_template("formulario.html", modo="agregar", datos=datos)


@app.route("/libros/<int:id_libro>/editar", methods=["GET", "POST"])
def editar(id_libro):
    with cliente_keydb() as cliente:
        libro = crud.obtener_libro(cliente, id_libro)
    if libro is None:
        flash("El libro solicitado no existe.", "warning")
        return redirect(url_for("inicio"))

    if request.method == "POST":
        datos = _datos_formulario()
        try:
            validos = crud.validar_datos(datos)
            with cliente_keydb() as cliente:
                if _esta_duplicado(cliente, validos, excluir_id=id_libro):
                    raise ValueError("Ya existe otro libro con ese título y autor.")
                actualizado = crud.actualizar_libro(cliente, id_libro, validos)
            if not actualizado:
                flash("El libro ya no existe.", "warning")
            else:
                flash(f"Libro #{id_libro} actualizado correctamente.", "success")
            return redirect(url_for("inicio"))
        except ValueError as error:
            flash(str(error), "error")
            return render_template(
                "formulario.html", modo="editar", datos=datos, id_libro=id_libro
            ), 400

    return render_template("formulario.html", modo="editar", datos=libro, id_libro=id_libro)


@app.route("/libros/<int:id_libro>/eliminar", methods=["GET", "POST"])
def eliminar(id_libro):
    """Muestra una confirmación Jinja2; solo el POST elimina el libro."""
    with cliente_keydb() as cliente:
        libro = crud.obtener_libro(cliente, id_libro)
    if libro is None:
        flash("El libro solicitado no existe.", "warning")
        return redirect(url_for("inicio"))

    if request.method == "GET":
        return render_template("confirmar_eliminacion.html", libro=libro)

    with cliente_keydb() as cliente:
        eliminado = crud.eliminar_libro(cliente, id_libro)
    if eliminado:
        flash(f"Libro #{id_libro} eliminado correctamente.", "success")
    else:
        flash("El libro ya no existe.", "warning")
    return redirect(url_for("inicio"))


@app.errorhandler(RedisError)
def error_keydb(error):
    app.logger.warning("Conexión o consulta a KeyDB fallida: %s", error)
    return render_template(
        "error.html", titulo="No se pudo conectar con KeyDB",
        mensaje="Verifica que Docker Desktop esté abierto, KeyDB esté en ejecución y los datos de .env sean correctos.",
    ), 503


@app.errorhandler(400)
def error_peticion(error):
    return render_template(
        "error.html", titulo="Solicitud inválida", mensaje=error.description,
    ), 400


if __name__ == "__main__":
    # Flask y KeyDB solo se exponen al equipo local en este proyecto educativo.
    app.run(host="127.0.0.1", port=5000, debug=False)
