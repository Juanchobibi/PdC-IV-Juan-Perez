import sqlite3

BASE_DATOS = "biblioteca.db"

def conectar():
    return sqlite3.connect(BASE_DATOS)


def crear_tabla():
    conexion = conectar()
    cursor = conexion.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS libros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            autor TEXT NOT NULL,
            genero TEXT NOT NULL,
            estado TEXT NOT NULL
        )
    """)

    conexion.commit()
    conexion.close()


def agregar_libro():
    print("\n--- Agregar libro ---")

    titulo = input("Título: ")
    autor = input("Autor: ")
    genero = input("Género: ")
    estado = input("Estado de lectura (leído/no leído): ")

    conexion = conectar()
    cursor = conexion.cursor()

    cursor.execute("""
        INSERT INTO libros (titulo, autor, genero, estado)
        VALUES (?, ?, ?, ?)
    """, (titulo, autor, genero, estado))

    conexion.commit()
    conexion.close()

    print("Libro agregado correctamente.")


def listar_libros():
    print("\n--- Listado de libros ---")

    conexion = conectar()
    cursor = conexion.cursor()

    cursor.execute("SELECT * FROM libros")
    libros = cursor.fetchall()

    conexion.close()

    if len(libros) == 0:
        print("No hay libros registrados.")
    else:
        for libro in libros:
            print(f"""
ID: {libro[0]}
Título: {libro[1]}
Autor: {libro[2]}
Género: {libro[3]}
Estado: {libro[4]}
------------------------------
""")


def actualizar_libro():
    print("\n--- Actualizar libro ---")

    listar_libros()

    try:
        id_libro = int(input("Ingrese el ID del libro que desea actualizar: "))
    except ValueError:
        print("El ID debe ser un número.")
        return

    conexion = conectar()
    cursor = conexion.cursor()

    cursor.execute("SELECT * FROM libros WHERE id = ?", (id_libro,))
    libro = cursor.fetchone()

    if libro is None:
        print("No se encontró un libro con ese ID.")
        conexion.close()
        return

    print("\nDeje el campo vacío si no desea modificarlo.")

    titulo = input(f"Nuevo título [{libro[1]}]: ")
    autor = input(f"Nuevo autor [{libro[2]}]: ")
    genero = input(f"Nuevo género [{libro[3]}]: ")
    estado = input(f"Nuevo estado [{libro[4]}]: ")

    if titulo == "":
        titulo = libro[1]

    if autor == "":
        autor = libro[2]

    if genero == "":
        genero = libro[3]

    if estado == "":
        estado = libro[4]

    cursor.execute("""
        UPDATE libros
        SET titulo = ?, autor = ?, genero = ?, estado = ?
        WHERE id = ?
    """, (titulo, autor, genero, estado, id_libro))

    conexion.commit()
    conexion.close()

    print("Libro actualizado correctamente.")


def eliminar_libro():
    print("\n--- Eliminar libro ---")

    listar_libros()

    try:
        id_libro = int(input("Ingrese el ID del libro que desea eliminar: "))
    except ValueError:
        print("El ID debe ser un número.")
        return

    conexion = conectar()
    cursor = conexion.cursor()

    cursor.execute("SELECT * FROM libros WHERE id = ?", (id_libro,))
    libro = cursor.fetchone()

    if libro is None:
        print("No se encontró un libro con ese ID.")
        conexion.close()
        return

    cursor.execute("DELETE FROM libros WHERE id = ?", (id_libro,))

    conexion.commit()
    conexion.close()

    print("Libro eliminado correctamente.")


def buscar_libros():
    print("\n--- Buscar libros ---")
    print("1. Buscar por título")
    print("2. Buscar por autor")
    print("3. Buscar por género")

    opcion = input("Seleccione una opción: ")

    if opcion == "1":
        campo = "titulo"
    elif opcion == "2":
        campo = "autor"
    elif opcion == "3":
        campo = "genero"
    else:
        print("Opción no válida.")
        return

    texto = input("Ingrese el texto que desea buscar: ")

    conexion = conectar()
    cursor = conexion.cursor()

    consulta = f"SELECT * FROM libros WHERE {campo} LIKE ?"
    cursor.execute(consulta, (f"%{texto}%",))

    libros = cursor.fetchall()
    conexion.close()

    if len(libros) == 0:
        print("No se encontraron libros.")
    else:
        print("\nResultados encontrados:")

        for libro in libros:
            print(f"""
ID: {libro[0]}
Título: {libro[1]}
Autor: {libro[2]}
Género: {libro[3]}
Estado: {libro[4]}
------------------------------
""")


def menu():
    while True:
        print("""
========== BIBLIOTECA PERSONAL ==========
1. Agregar nuevo libro
2. Actualizar información de un libro
3. Eliminar libro
4. Ver listado de libros
5. Buscar libros
6. Salir
==========================================
""")

        opcion = input("Seleccione una opción: ")

        if opcion == "1":
            agregar_libro()
        elif opcion == "2":
            actualizar_libro()
        elif opcion == "3":
            eliminar_libro()
        elif opcion == "4":
            listar_libros()
        elif opcion == "5":
            buscar_libros()
        elif opcion == "6":
            print("Programa finalizado.")
            break
        else:
            print("Opción no válida. Intente nuevamente.")


# Inicio del programa
crear_tabla()
menu()
