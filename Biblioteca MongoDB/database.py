"""Conexión centralizada a MongoDB (local o Atlas)."""

import os

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()


def conectar():
    """Comprueba la conexión y devuelve (cliente, colección de libros)."""
    uri = os.getenv("MONGO_URI", "mongodb://127.0.0.1:27017/")
    nombre_bd = os.getenv("MONGO_DB", "biblioteca_personal")

    cliente = MongoClient(uri, serverSelectionTimeoutMS=5000)
    try:
        # MongoClient puede conectarse de manera diferida; ping detecta fallas al iniciar.
        cliente.admin.command("ping")
    except Exception:
        cliente.close()
        raise

    return cliente, cliente[nombre_bd]["libros"]
