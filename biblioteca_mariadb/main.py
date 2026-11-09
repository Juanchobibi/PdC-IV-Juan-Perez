"""Biblioteca personal: menú de consola adaptado desde la versión SQLite."""

import crud
from database import cerrar_conexion, inicializar_base_de_datos
from sqlalchemy.exc import IntegrityError, InterfaceError, OperationalError, SQLAlchemyError


def solicitar_texto(etiqueta: str, maximo: int, actual: str | None = None) -> str:
    """Solicita un dato no vacío o conserva el actual si se deja en blanco."""
    while True:
        mensaje = f"{etiqueta} [{actual}]: " if actual is not None else f"{etiqueta}: "
        texto = input(mensaje).strip()
        if not texto and actual is not None:
            return actual
        if not texto:
            print("Este campo no puede quedar vacío.")
        elif len(texto) > maximo:
            print(f"El campo admite como máximo {maximo} caracteres.")
        else:
            return texto


def solicitar_estado(actual: str | None = None) -> str:
    """Normaliza el estado a 'leído' o 'no leído'."""
    while True:
        mensaje = (
            f"Estado de lectura (leído/no leído) [{actual}]: "
            if actual is not None
            else "Estado de lectura (leído/no leído): "
        )
        texto = input(mensaje).strip().lower()
        if not texto and actual is not None:
            return actual
        if texto in ("leído", "leido"):
            return "leído"
        if texto in ("no leído", "no leido"):
            return "no leído"
        print("Ingrese 'leído' o 'no leído'.")


def solicitar_id() -> int | None:
    try:
        identificador = int(input("Ingrese el ID del libro: "))
    except ValueError:
        print("El ID debe ser un número entero.")
        return None
    if identificador <= 0:
        print("El ID debe ser un número positivo.")
        return None
    return identificador


def imprimir_libro(libro) -> None:
    print(f"""
ID: {libro.id}
Título: {libro.titulo}
Autor: {libro.autor}
Género: {libro.genero}
Estado: {libro.estado}
------------------------------""")


def agregar_libro() -> None:
    print("\n--- Agregar libro ---")
    titulo = solicitar_texto("Título", 200)
    autor = solicitar_texto("Autor", 150)
    genero = solicitar_texto("Género", 100)
    estado = solicitar_estado()
    identificador = crud.agregar_libro(titulo, autor, genero, estado)
    print(f"Libro agregado correctamente. ID: {identificador}")


def listar_libros() -> bool:
    print("\n--- Listado de libros ---")
    libros = crud.listar_libros()
    if not libros:
        print("No hay libros registrados.")
        return False
    for libro in libros:
        imprimir_libro(libro)
    return True


def actualizar_libro() -> None:
    print("\n--- Actualizar libro ---")
    if not listar_libros():
        return
    id_libro = solicitar_id()
    if id_libro is None:
        return
    libro = crud.obtener_libro(id_libro)
    if libro is None:
        print("No se encontró un libro con ese ID.")
        return

    print("\nDeje el campo vacío si no desea modificarlo.")
    titulo = solicitar_texto("Nuevo título", 200, libro.titulo)
    autor = solicitar_texto("Nuevo autor", 150, libro.autor)
    genero = solicitar_texto("Nuevo género", 100, libro.genero)
    estado = solicitar_estado(libro.estado)

    if crud.actualizar_libro(id_libro, titulo, autor, genero, estado):
        print("Libro actualizado correctamente.")
    else:
        print("El libro ya no existe.")


def eliminar_libro() -> None:
    print("\n--- Eliminar libro ---")
    if not listar_libros():
        return
    id_libro = solicitar_id()
    if id_libro is None:
        return
    libro = crud.obtener_libro(id_libro)
    if libro is None:
        print("No se encontró un libro con ese ID.")
        return

    confirmacion = input(f"¿Eliminar '{libro.titulo}'? (s/n): ").strip().lower()
    if confirmacion != "s":
        print("Eliminación cancelada.")
        return
    if crud.eliminar_libro(id_libro):
        print("Libro eliminado correctamente.")
    else:
        print("El libro ya no existe.")


def buscar_libros() -> None:
    print("\n--- Buscar libros ---")
    print("1. Buscar por título")
    print("2. Buscar por autor")
    print("3. Buscar por género")
    opcion = input("Seleccione una opción: ").strip()
    campos = {"1": "titulo", "2": "autor", "3": "genero"}
    if opcion not in campos:
        print("Opción no válida.")
        return
    texto = input("Ingrese el texto que desea buscar: ").strip()
    if not texto:
        print("Debe ingresar un texto para buscar.")
        return
    libros = crud.buscar_libros(campos[opcion], texto)
    if not libros:
        print("No se encontraron libros.")
    else:
        print("\nResultados encontrados:")
        for libro in libros:
            imprimir_libro(libro)


def menu() -> None:
    opciones = {
        "1": agregar_libro,
        "2": actualizar_libro,
        "3": eliminar_libro,
        "4": listar_libros,
        "5": buscar_libros,
    }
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
        if opcion == "6":
            print("Programa finalizado.")
            return
        accion = opciones.get(opcion)
        if accion is None:
            print("Opción no válida. Intente nuevamente.")
            continue
        try:
            accion()
        except IntegrityError:
            print("Error de integridad: no se pudieron guardar los datos.")
        except (OperationalError, InterfaceError):
            print("Error de conexión con MariaDB. Revise el servicio y las credenciales.")
        except SQLAlchemyError:
            print("Ocurrió un error al consultar o modificar la base de datos.")


if __name__ == "__main__":
    try:
        inicializar_base_de_datos()
        menu()
    except (OperationalError, InterfaceError):
        print("No se pudo conectar con MariaDB. Revise que esté iniciado y compruebe .env.")
    except (ValueError, ModuleNotFoundError) as error:
        print(f"Error de configuración: {error}")
    except SQLAlchemyError:
        print("No se pudo inicializar la base de datos de MariaDB.")
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma finalizado.")
    finally:
        cerrar_conexion()
