"""Operaciones CRUD mediante PyMongo. No se utiliza SQL ni un ORM."""

import re

from bson import ObjectId
from bson.errors import InvalidId

CAMPOS = ("titulo", "autor", "genero", "estado")
ESTADOS = ("leído", "no leído")


def validar_datos(datos, parcial=False):
    """Valida documentos nuevos o cambios antes de enviarlos a MongoDB."""
    if not isinstance(datos, dict):
        raise ValueError("Los datos del libro deben estar organizados como un documento.")

    if not parcial and set(datos) != set(CAMPOS):
        raise ValueError("Se requieren título, autor, género y estado de lectura.")
    if parcial and not datos:
        raise ValueError("No se indicó ningún cambio.")
    if any(campo not in CAMPOS for campo in datos):
        raise ValueError("El documento contiene campos no permitidos.")

    resultado = {}
    for campo, valor in datos.items():
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"El campo '{campo}' debe contener texto.")
        valor = valor.strip()
        if campo == "estado":
            valor = valor.lower()
            
            equivalencias = {
                "leido": "leído",
                "no leido": "no leído"
                }

            valor = equivalencias.get(valor, valor)
            
            if valor not in ESTADOS:
                raise ValueError("El estado debe ser 'leído' o 'no leído'.")
        resultado[campo] = valor
    return resultado


def convertir_id(id_texto):
    """Convierte el identificador escrito por el usuario a ObjectId."""
    try:
        return ObjectId(id_texto.strip())
    except (InvalidId, TypeError, AttributeError):
        raise ValueError("El ID no es válido. Debe ser un ObjectId de 24 caracteres hexadecimales.") from None


def agregar_libro(coleccion, datos):
    libro = validar_datos(datos)
    resultado = coleccion.insert_one(libro)
    return resultado.inserted_id


def listar_libros(coleccion):
    return list(coleccion.find().sort("titulo", 1))


def obtener_libro(coleccion, id_texto):
    return coleccion.find_one({"_id": convertir_id(id_texto)})


def actualizar_libro(coleccion, id_texto, cambios):
    cambios = validar_datos(cambios, parcial=True)
    resultado = coleccion.update_one(
        {"_id": convertir_id(id_texto)},
        {"$set": cambios},
    )
    return resultado.matched_count > 0


def eliminar_libro(coleccion, id_texto):
    resultado = coleccion.delete_one({"_id": convertir_id(id_texto)})
    return resultado.deleted_count > 0


def buscar_libros(coleccion, campo, texto):
    if campo not in ("titulo", "autor", "genero"):
        raise ValueError("La búsqueda debe ser por título, autor o género.")
    if not isinstance(texto, str) or not texto.strip():
        raise ValueError("Debe ingresar un texto para buscar.")
    # re.escape evita interpretar el texto del usuario como una expresión regular.
    filtro = {campo: {"$regex": re.escape(texto.strip()), "$options": "i"}}
    return list(coleccion.find(filtro).sort("titulo", 1))
