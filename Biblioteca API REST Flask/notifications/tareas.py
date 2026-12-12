"""Tareas que ejecuta el trabajador Celery, fuera del proceso Flask web."""

import os
import smtplib

from flask import Flask
from flask_mail import Mail, Message
from dotenv import load_dotenv

from notifications.celery_app import celery_app

load_dotenv()

correo_app = Flask("biblioteca_correo")
correo_app.config.update(
    MAIL_SERVER=os.getenv("MAIL_SERVER", "mailpit"),
    MAIL_PORT=int(os.getenv("MAIL_PORT", "1025")),
    MAIL_USE_TLS=os.getenv("MAIL_USE_TLS", "false").lower() in ("true", "1", "yes"),
    MAIL_USE_SSL=os.getenv("MAIL_USE_SSL", "false").lower() in ("true", "1", "yes"),
    MAIL_USERNAME=os.getenv("MAIL_USERNAME", "") or None,
    MAIL_PASSWORD=os.getenv("MAIL_PASSWORD", "") or None,
    MAIL_DEFAULT_SENDER=os.getenv("MAIL_DEFAULT_SENDER", "biblioteca@example.test"),
    MAIL_SUPPRESS_SEND=False,
)
mail = Mail(correo_app)


@celery_app.task(
    name="tareas.enviar_confirmacion",
    autoretry_for=(smtplib.SMTPException, OSError),
    retry_backoff=True,
    retry_jitter=True,
    retry_kwargs={"max_retries": 3},
)
def enviar_confirmacion(accion, titulo, autor, destinatario):
    """Envía un mensaje real por SMTP desde el worker, nunca desde Flask."""
    if accion not in ("agregado", "eliminado"):
        raise ValueError("Tipo de notificación no permitido.")
    if not destinatario or "@" not in destinatario or "\n" in destinatario or "\r" in destinatario:
        raise ValueError("Destinatario no válido.")
    if not isinstance(titulo, str) or not titulo.strip():
        raise ValueError("El libro debe tener título.")

    # Textos sencillos y específicos según la operación realizada.
    if accion == "agregado":
        asunto = f"Libro agregado: {titulo}"
        cuerpo = (
            "Hola,\n\n"
            f"Agregaste \"{titulo}\" de {autor} a tu biblioteca.\n"
            "Ya puedes encontrarlo en tu lista de libros.\n\n"
            "Biblioteca Personal\n"
        )
    else:
        asunto = f"Libro eliminado: {titulo}"
        cuerpo = (
            "Hola,\n\n"
            f"Eliminaste \"{titulo}\" de {autor} de tu biblioteca.\n"
            "El libro ya no aparece en tu lista.\n\n"
            "Biblioteca Personal\n"
        )
    # Flask-Mail necesita el contexto activo incluso para crear Message.
    with correo_app.app_context():
        mensaje = Message(
            subject=asunto,
            recipients=[destinatario],
            body=cuerpo,
        )
        mail.send(mensaje)
    return "correo enviado"
