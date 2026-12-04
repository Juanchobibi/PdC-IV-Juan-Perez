"""Biblioteca personal en KeyDB: el usuario identifica libros por ID numérico."""

from redis.exceptions import RedisError

import crud
from database import conectar


def imprimir_libro(libro):
    print(f"\nID: {libro['id']}")
    print(f"Título: {libro['titulo']}")
    print(f"Autor: {libro['autor']}")
    print(f"Género: {libro['genero']}")
    print(f"Estado: {libro['estado']}")
    print("------------------------------")


def agregar_libro(cliente):
    print("\n--- Agregar libro ---")
    datos = {
        "titulo": input("Título: "),
        "autor": input("Autor: "),
        "genero": input("Género: "),
        "estado": input("Estado de lectura (leído/no leído): "),
    }
    try:
        id_libro = crud.agregar_libro(cliente, datos)
        print(f"Libro agregado correctamente. ID: {id_libro}")
    except ValueError as error:
        print(f"Datos inválidos: {error}")


def listar_libros(cliente):
    print("\n--- Listado de libros ---")
    libros = crud.listar_libros(cliente)
    if not libros:
        print("No hay libros registrados.")
    else:
        for libro in libros:
            imprimir_libro(libro)
    return libros


def _pedir_id(cliente, accion):
    libros = listar_libros(cliente)
    if not libros:
        return None
    texto = input(f"Ingrese el ID numérico del libro que desea {accion}: ").strip()
    if not texto.isdigit() or int(texto) not in {libro['id'] for libro in libros}:
        print("ID inválido o inexistente. Seleccione uno de los libros del listado.")
        return None
    return int(texto)


def actualizar_libro(cliente):
    print("\n--- Actualizar libro ---")
    id_libro = _pedir_id(cliente, "actualizar")
    if id_libro is None:
        return
    try:
        libro = crud.obtener_libro(cliente, id_libro)
        if libro is None:
            print("No se encontró el libro.")
            return
        print("\nDeje un campo vacío para conservar su valor actual.")
        nuevos = {
            "titulo": input(f"Nuevo título [{libro['titulo']}]: "),
            "autor": input(f"Nuevo autor [{libro['autor']}]: "),
            "genero": input(f"Nuevo género [{libro['genero']}]: "),
            "estado": input(f"Nuevo estado [{libro['estado']}]: "),
        }
        cambios = {campo: valor for campo, valor in nuevos.items() if valor.strip()}
        if not cambios:
            print("No se realizaron cambios.")
        elif crud.actualizar_libro(cliente, id_libro, cambios):
            print("Libro actualizado correctamente.")
        else:
            print("No se encontró el libro.")
    except ValueError as error:
        print(f"Error: {error}")


def eliminar_libro(cliente):
    print("\n--- Eliminar libro ---")
    id_libro = _pedir_id(cliente, "eliminar")
    if id_libro is None:
        return
    confirmacion = input("¿Seguro que desea eliminarlo? (s/n): ").strip().lower()
    if confirmacion != "s":
        print("Eliminación cancelada.")
        return
    if crud.eliminar_libro(cliente, id_libro):
        print("Libro eliminado correctamente.")
    else:
        print("No se encontró el libro.")


def buscar_libros(cliente):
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
        libros = crud.buscar_libros(cliente, campos[opcion], texto)
        if not libros:
            print("No se encontraron libros.")
        else:
            print("\nResultados encontrados:")
            for libro in libros:
                imprimir_libro(libro)
    except ValueError as error:
        print(f"Error: {error}")


def menu(cliente):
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
                agregar_libro(cliente)
            elif opcion == "2":
                actualizar_libro(cliente)
            elif opcion == "3":
                eliminar_libro(cliente)
            elif opcion == "4":
                listar_libros(cliente)
            elif opcion == "5":
                buscar_libros(cliente)
            elif opcion == "6":
                print("Programa finalizado.")
                break
            else:
                print("Opción no válida. Intente nuevamente.")
        except RedisError:
            print("Error de KeyDB. Verifique que el contenedor esté funcionando.")


def main():
    cliente = None
    try:
        cliente = conectar()
        print("Conexión a KeyDB establecida correctamente.")
        menu(cliente)
    except RedisError:
        print("No se pudo conectar a KeyDB. Revise Docker, KEYDB_HOST y KEYDB_PORT.")
    except ValueError as error:
        print(f"Error de configuración: {error}")
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma finalizado.")
    finally:
        if cliente is not None:
            cliente.close()


if __name__ == "__main__":
    main()
