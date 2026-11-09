"""Operaciones CRUD mediante sesiones y objetos del ORM SQLAlchemy."""

from sqlalchemy import select

from database import obtener_sesion
from models import Libro


def agregar_libro(titulo: str, autor: str, genero: str, estado: str) -> int:
    with obtener_sesion() as sesion:
        with sesion.begin():
            libro = Libro(titulo=titulo, autor=autor, genero=genero, estado=estado)
            sesion.add(libro)
            sesion.flush()  # Obtiene el ID asignado sin esperar al cierre de la sesión.
            identificador = libro.id
    return identificador


def listar_libros() -> list[Libro]:
    with obtener_sesion() as sesion:
        consulta = select(Libro).order_by(Libro.id)
        return list(sesion.scalars(consulta).all())


def obtener_libro(id_libro: int) -> Libro | None:
    with obtener_sesion() as sesion:
        return sesion.get(Libro, id_libro)


def actualizar_libro(
    id_libro: int, titulo: str, autor: str, genero: str, estado: str
) -> bool:
    with obtener_sesion() as sesion:
        with sesion.begin():
            libro = sesion.get(Libro, id_libro)
            if libro is None:
                return False
            libro.titulo = titulo
            libro.autor = autor
            libro.genero = genero
            libro.estado = estado
    return True


def eliminar_libro(id_libro: int) -> bool:
    with obtener_sesion() as sesion:
        with sesion.begin():
            libro = sesion.get(Libro, id_libro)
            if libro is None:
                return False
            sesion.delete(libro)
    return True


def buscar_libros(campo: str, texto: str) -> list[Libro]:
    campos = {
        "titulo": Libro.titulo,
        "autor": Libro.autor,
        "genero": Libro.genero,
    }
    if campo not in campos:
        raise ValueError("El campo de búsqueda no es válido.")

    with obtener_sesion() as sesion:
        consulta = (
            select(Libro)
            .where(campos[campo].ilike(f"%{texto}%"))
            .order_by(Libro.id)
        )
        return list(sesion.scalars(consulta).all())
