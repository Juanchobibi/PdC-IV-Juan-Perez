"""Único acceso a libros desde Flask web: peticiones HTTP con requests."""

import os

import requests
from dotenv import load_dotenv

load_dotenv()
API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

class APIError(Exception):
    def __init__(self, mensaje, status=503):
        super().__init__(mensaje)
        self.status = status

def solicitar(metodo, ruta, *, parametros=None, datos=None):
    """Comprueba timeout, errores HTTP y JSON inesperado de la API."""
    try:
        respuesta = requests.request(
            metodo, f"{API_BASE_URL}{ruta}",
            params=parametros, json=datos, timeout=(3, 8),
        )
    except requests.exceptions.Timeout as exc:
        raise APIError("La API tardó demasiado en responder.", 503) from exc
    except requests.exceptions.RequestException as exc:
        raise APIError("No se pudo conectar con la API de libros.", 503) from exc

    try:
        contenido = respuesta.json()
    except (ValueError, requests.exceptions.JSONDecodeError) as exc:
        raise APIError("La API devolvió una respuesta que no es JSON válido.", 502) from exc
    if not isinstance(contenido, dict):
        raise APIError("La API devolvió datos con un formato inesperado.", 502)
    if not respuesta.ok:
        raise APIError(str(contenido.get("error") or "La API rechazó la solicitud."), respuesta.status_code)
    return contenido

def listar_libros(campo=None, q=None):
    parametros = {"campo": campo, "q": q} if q else None
    contenido = solicitar("GET", "/books", parametros=parametros)
    libros = contenido.get("books")
    if not isinstance(libros, list):
        raise APIError("La respuesta de la API no contiene una lista de libros.", 502)
    return libros

def obtener_libro(id_libro):
    return solicitar("GET", f"/books/{id_libro}")["book"]

def agregar_libro(datos):
    return solicitar("POST", "/books", datos=datos)

def actualizar_libro(id_libro, datos):
    return solicitar("PUT", f"/books/{id_libro}", datos=datos)

def eliminar_libro(id_libro):
    return solicitar("DELETE", f"/books/{id_libro}")
