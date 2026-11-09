"""Configuración de conexión con MariaDB usando SQLAlchemy 2.x."""

import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.engine import URL, Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    """Clase base de los modelos de SQLAlchemy."""


_motor: Engine | None = None
_fabrica_sesiones: sessionmaker[Session] | None = None


def inicializar_base_de_datos() -> None:
    """Conecta con MariaDB y crea las tablas que no existan."""
    global _motor, _fabrica_sesiones

    load_dotenv()
    variables = ("DB_HOST", "DB_PORT", "DB_USER", "DB_PASSWORD", "DB_NAME")
    faltantes = [nombre for nombre in variables if not os.getenv(nombre)]
    if faltantes:
        raise ValueError(
            "Faltan variables de configuración en .env: " + ", ".join(faltantes)
        )

    try:
        puerto = int(os.environ["DB_PORT"])
    except ValueError as exc:
        raise ValueError("DB_PORT debe ser un número entero.") from exc
    if not 1 <= puerto <= 65535:
        raise ValueError("DB_PORT debe estar entre 1 y 65535.")

    # URL.create maneja correctamente contraseñas que contienen @, : u otros símbolos.
    url = URL.create(
        drivername="mysql+pymysql",
        username=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        host=os.environ["DB_HOST"],
        port=puerto,
        database=os.environ["DB_NAME"],
        query={"charset": "utf8mb4"},
    )
    motor = create_engine(url, pool_pre_ping=True)

    # Importa los modelos antes de crear las tablas para registrar sus metadatos.
    import models  # noqa: F401

    try:
        Base.metadata.create_all(bind=motor)
    except Exception:
        motor.dispose()
        raise

    _motor = motor
    _fabrica_sesiones = sessionmaker(bind=motor, expire_on_commit=False)


def obtener_sesion() -> Session:
    """Entrega una sesión que la función llamante debe cerrar."""
    if _fabrica_sesiones is None:
        raise RuntimeError("La base de datos todavía no ha sido inicializada.")
    return _fabrica_sesiones()


def cerrar_conexion() -> None:
    """Libera las conexiones al terminar la aplicación."""
    global _motor, _fabrica_sesiones
    _fabrica_sesiones = None
    if _motor is not None:
        _motor.dispose()
        _motor = None
