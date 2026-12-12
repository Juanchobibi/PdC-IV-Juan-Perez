"""Interfaz Flask/Jinja2; NO importa redis ni operaciones de KeyDB.

Todos los libros se obtienen o modifican llamando a la API mediante requests.
"""

import hmac
import os
import secrets

from dotenv import load_dotenv
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for

from web import api_client
from web.api_client import APIError

load_dotenv()
app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.getenv("FLASK_SECRET_KEY") or "cambiar-este-secreto-en-produccion",
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)
CAMPOS_BUSQUEDA = {"titulo": "Título", "autor": "Autor", "genero": "Género"}

def csrf_token():
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token

app.jinja_env.globals["csrf_token"] = csrf_token

@app.before_request
def verificar_csrf():
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        recibido = request.form.get("_csrf_token", "")
        esperado = session.get("_csrf_token", "")
        if not esperado or not hmac.compare_digest(recibido, esperado):
            abort(400, description="Formulario caducado o inválido. Recarga la página.")

def datos_formulario():
    return {
        "titulo": request.form.get("titulo", ""),
        "autor": request.form.get("autor", ""),
        "genero": request.form.get("genero", ""),
        "estado": request.form.get("estado", ""),
    }

def mostrar_notificacion(contenido):
    estado = contenido.get("notification")
    if estado == "en_cola":
        flash("Correo de confirmación puesto en cola para su envío.", "info")
    elif estado == "fallo_cola":
        flash("El cambio se guardó, pero no pudo encolarse el correo.", "warning")
    elif estado == "sin_configurar":
        flash("El cambio se guardó, pero falta configurar NOTIFICATION_EMAIL.", "warning")

@app.get("/")
def inicio():
    campo = request.args.get("campo", "titulo")
    consulta = request.args.get("q", "").strip()
    if campo not in CAMPOS_BUSQUEDA:
        campo = "titulo"
    todos = api_client.listar_libros()
    libros = api_client.listar_libros(campo, consulta) if consulta else todos
    total = len(todos)
    leidos = sum(x.get("estado") == "leído" for x in todos)
    return render_template(
        "index.html", libros=libros, total=total, leidos=leidos,
        pendientes=total - leidos, consulta=consulta, campo=campo,
        campos_busqueda=CAMPOS_BUSQUEDA,
    )

@app.route("/agregar", methods=["GET", "POST"])
def agregar():
    datos = {"titulo": "", "autor": "", "genero": "", "estado": "no leído"}
    if request.method == "POST":
        datos = datos_formulario()
        try:
            resultado = api_client.agregar_libro(datos)
        except APIError as exc:
            if exc.status in (400, 409):
                flash(str(exc), "error")
                return render_template("formulario.html", modo="agregar", datos=datos), exc.status
            raise
        flash(f"Libro agregado correctamente. ID: {resultado['book']['id']}.", "success")
        mostrar_notificacion(resultado)
        return redirect(url_for("inicio"))
    return render_template("formulario.html", modo="agregar", datos=datos)

@app.route("/libros/<int:id_libro>/editar", methods=["GET", "POST"])
def editar(id_libro):
    try:
        libro = api_client.obtener_libro(id_libro)
    except APIError as exc:
        if exc.status == 404:
            flash("El libro solicitado no existe.", "warning")
            return redirect(url_for("inicio"))
        raise
    if request.method == "POST":
        datos = datos_formulario()
        try:
            api_client.actualizar_libro(id_libro, datos)
        except APIError as exc:
            if exc.status in (400, 409):
                flash(str(exc), "error")
                return render_template("formulario.html", modo="editar", datos=datos, id_libro=id_libro), exc.status
            if exc.status == 404:
                flash("El libro ya no existe.", "warning")
                return redirect(url_for("inicio"))
            raise
        flash(f"Libro #{id_libro} actualizado correctamente.", "success")
        return redirect(url_for("inicio"))
    return render_template("formulario.html", modo="editar", datos=libro, id_libro=id_libro)

@app.route("/libros/<int:id_libro>/eliminar", methods=["GET", "POST"])
def eliminar(id_libro):
    try:
        libro = api_client.obtener_libro(id_libro)
    except APIError as exc:
        if exc.status == 404:
            flash("El libro solicitado no existe.", "warning")
            return redirect(url_for("inicio"))
        raise
    if request.method == "GET":
        return render_template("confirmar_eliminacion.html", libro=libro)
    try:
        resultado = api_client.eliminar_libro(id_libro)
    except APIError as exc:
        if exc.status == 404:
            flash("El libro ya no existe.", "warning")
            return redirect(url_for("inicio"))
        raise
    flash(f"Libro #{id_libro} eliminado correctamente.", "success")
    mostrar_notificacion(resultado)
    return redirect(url_for("inicio"))

@app.errorhandler(APIError)
def error_api(exc):
    app.logger.warning("La API devolvió un error: %s", exc)
    return render_template(
        "error.html", titulo="Problema al consultar la API",
        mensaje=str(exc),
    ), exc.status if exc.status >= 500 else 503

@app.errorhandler(400)
def error_formulario(exc):
    return render_template("error.html", titulo="Solicitud inválida", mensaje=exc.description), 400

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
