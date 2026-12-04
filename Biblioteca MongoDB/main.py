"""Biblioteca personal con MongoDB."""

from pymongo.errors import PyMongoError

import crud
from database import conectar


def imprimir_libro(libro, numero=None):
    """Muestra los datos sin exigir al usuario escribir el ObjectId."""
    faltantes = [
        campo for campo in crud.CAMPOS
        if not isinstance(libro.get(campo), str) or not libro.get(campo, "").strip()
    ]
    print(f"\nLibro {numero}" if numero is not None else "\n--- Libro ---")
    print(f"Título: {libro.get('titulo', '(sin título)')}")
    print(f"Autor: {libro.get('autor', '(sin autor)')}")
    print(f"Género: {libro.get('genero', '(sin género)')}")
    print(f"Estado: {libro.get('estado', '(sin estado)')}")
    if faltantes:
        print("Aviso: documento incompleto o mal estructurado: " + ", ".join(faltantes))
    print("------------------------------")


def agregar_libro(coleccion):
    print("\n--- Agregar libro ---")
    datos = {
        "titulo": input("Título: "),
        "autor": input("Autor: "),
        "genero": input("Género: "),
        "estado": input("Estado de lectura (leído/no leído): "),
    }
    try:
        crud.agregar_libro(coleccion, datos)
        print("Libro agregado correctamente.")
    except ValueError as error:
        print(f"Datos inválidos: {error}")


def listar_libros(coleccion):
    """Enumera los libros e incluye la lista para poder seleccionar por número."""
    print("\n--- Listado de libros ---")
    libros = crud.listar_libros(coleccion)
    if not libros:
        print("No hay libros registrados.")
    else:
        for numero, libro in enumerate(libros, start=1):
            imprimir_libro(libro, numero)
    return libros


def seleccionar_libro(coleccion, accion):
    """Pide un número visible y devuelve el documento real con su ObjectId."""
    libros = listar_libros(coleccion)
    if not libros:
        return None
    texto = input(f"Ingrese el número del libro que desea {accion}: ").strip()
    if not texto.isdigit() or not 1 <= int(texto) <= len(libros):
        print("Número inválido. Seleccione uno de los libros mostrados.")
        return None
    return libros[int(texto) - 1]


def actualizar_libro(coleccion):
    print("\n--- Actualizar libro ---")
    libro = seleccionar_libro(coleccion, "actualizar")
    if libro is None:
        return

    print("\nDeje el campo vacío si no desea modificarlo.")
    nuevos = {
        "titulo": input(f"Nuevo título [{libro.get('titulo', 'sin título')}]: "),
        "autor": input(f"Nuevo autor [{libro.get('autor', 'sin autor')}]: "),
        "genero": input(f"Nuevo género [{libro.get('genero', 'sin género')}]: "),
        "estado": input(f"Nuevo estado [{libro.get('estado', 'sin estado')}]: "),
    }
    cambios = {campo: valor for campo, valor in nuevos.items() if valor.strip()}
    if not cambios:
        print("No se realizaron cambios.")
        return

    try:
        if crud.actualizar_libro(coleccion, str(libro["_id"]), cambios):
            print("Libro actualizado correctamente.")
        else:
            print("No se encontró el libro. Quizás fue eliminado por otro usuario.")
    except ValueError as error:
        print(f"Error: {error}")


def eliminar_libro(coleccion):
    print("\n--- Eliminar libro ---")
    libro = seleccionar_libro(coleccion, "eliminar")
    if libro is None:
        return

    print(f"\nLibro seleccionado: {libro.get('titulo', '(sin título)')}")
    confirmacion = input("¿Seguro que desea eliminarlo? (s/n): ").strip().lower()
    if confirmacion != "s":
        print("Eliminación cancelada.")
        return
    try:
        if crud.eliminar_libro(coleccion, str(libro["_id"])):
            print("Libro eliminado correctamente.")
        else:
            print("No se encontró el libro. Quizás fue eliminado por otro usuario.")
    except ValueError as error:
        print(f"Error: {error}")


def buscar_libros(coleccion):
    print("\n--- Buscar libros ---")
    print("1. Buscar por título")
    print("2. Buscar por autor")
    print("3. Buscar por género")
    opcion = input("Seleccione una opción: ").strip()
    campos = {"1": "titulo", "2": "autor", "3": "genero"}
    if opcion not in campos:
        print("Opción no válida.")
        return

    texto = input("Ingrese el texto que desea buscar: ")
    try:
        libros = crud.buscar_libros(coleccion, campos[opcion], texto)
        if not libros:
            print("No se encontraron libros.")
            return
        print("\nResultados encontrados:")
        for libro in libros:
            imprimir_libro(libro)
    except ValueError as error:
        print(f"Error: {error}")


def menu(coleccion):
    while True:
        print("""
========== BIBLIOTECA PERSONAL ==========
1. Agregar nuevo libro
2. Actualizar información de un libro
3. Eliminar libro
4. Ver listado de libros
5. Buscar libros
6. Salir
==========================================""")
        opcion = input("Seleccione una opción: ").strip()
        try:
            if opcion == "1":
                agregar_libro(coleccion)
            elif opcion == "2":
                actualizar_libro(coleccion)
            elif opcion == "3":
                eliminar_libro(coleccion)
            elif opcion == "4":
                listar_libros(coleccion)
            elif opcion == "5":
                buscar_libros(coleccion)
            elif opcion == "6":
                print("Programa finalizado.")
                break
            else:
                print("Opción no válida. Intente nuevamente.")
        except PyMongoError:
            print("Error de MongoDB durante la operación. Compruebe el servidor y la conexión.")


def main():
    cliente = None
    try:
        cliente, coleccion = conectar()
        print("Conexión a MongoDB establecida correctamente.")
        menu(coleccion)
    except PyMongoError:
        print("No se pudo conectar con MongoDB. Revise MONGO_URI, el servidor y sus permisos.")
    except (EOFError, KeyboardInterrupt):
        print("\nPrograma finalizado.")
    finally:
        if cliente is not None:
            cliente.close()


if __name__ == "__main__":
    main()
