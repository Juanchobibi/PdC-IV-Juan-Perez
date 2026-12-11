"""Configuración de la conexión de Python a KeyDB."""

import os

import redis
from dotenv import load_dotenv


def conectar():
    """Devuelve un cliente conectado; ping() verifica que KeyDB responda."""
    load_dotenv()
    host = os.getenv("KEYDB_HOST", "127.0.0.1")
    puerto_texto = os.getenv("KEYDB_PORT", "6379")
    contrasena = os.getenv("KEYDB_PASSWORD", "").strip() or None

    try:
        puerto = int(puerto_texto)
        if not 1 <= puerto <= 65535:
            raise ValueError
    except ValueError:
        raise ValueError("KEYDB_PORT debe ser un número entre 1 y 65535.") from None

    cliente = redis.Redis(
        host=host,
        port=puerto,
        password=contrasena,
        decode_responses=True,
        socket_connect_timeout=3,
        socket_timeout=3,
    )
    try:
        cliente.ping()
    except redis.exceptions.RedisError:
        cliente.close()
        raise
    return cliente
