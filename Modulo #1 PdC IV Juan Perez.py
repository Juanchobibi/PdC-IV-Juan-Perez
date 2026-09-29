import sqlite3

DB_PATH = "gremio_aventureros.db"


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS heroes (
            id_heroe          INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre            TEXT NOT NULL,
            clase             TEXT NOT NULL,
            nivel_experiencia INTEGER NOT NULL CHECK (nivel_experiencia >= 1)
        );

        CREATE TABLE IF NOT EXISTS misiones (
            id_mision    INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre       TEXT NOT NULL,
            dificultad   INTEGER NOT NULL CHECK (dificultad BETWEEN 1 AND 5),
            localizacion TEXT NOT NULL,
            recompensa   INTEGER NOT NULL CHECK (recompensa >= 0)
        );

        CREATE TABLE IF NOT EXISTS monstruos (
            id_monstruo   INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre        TEXT NOT NULL,
            tipo          TEXT NOT NULL,
            nivel_amenaza INTEGER NOT NULL CHECK (nivel_amenaza BETWEEN 1 AND 5)
        );

        CREATE TABLE IF NOT EXISTS misiones_heroes (
            id_mision INTEGER NOT NULL,
            id_heroe  INTEGER NOT NULL,
            PRIMARY KEY (id_mision, id_heroe),
            FOREIGN KEY (id_mision) REFERENCES misiones(id_mision) ON DELETE CASCADE,
            FOREIGN KEY (id_heroe) REFERENCES heroes(id_heroe) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS misiones_monstruos (
            id_mision   INTEGER NOT NULL,
            id_monstruo INTEGER NOT NULL,
            PRIMARY KEY (id_mision, id_monstruo),
            FOREIGN KEY (id_mision) REFERENCES misiones(id_mision) ON DELETE CASCADE,
            FOREIGN KEY (id_monstruo) REFERENCES monstruos(id_monstruo) ON DELETE CASCADE
        );
        """
    )
    conn.commit()
    conn.close()


# -------------------------
# HEROES
# -------------------------

def crear_heroe_db(nombre, clase, nivel_experiencia):
    conn = get_conn()
    cur = conn.execute(
        """INSERT INTO heroes (nombre, clase, nivel_experiencia)
           VALUES (?, ?, ?)""",
        (nombre, clase, nivel_experiencia),
    )
    conn.commit()
    nuevo_id = cur.lastrowid
    conn.close()
    return nuevo_id


def listar_heroes_db():
    conn = get_conn()
    filas = conn.execute(
        "SELECT * FROM heroes ORDER BY nombre"
    ).fetchall()
    conn.close()
    return filas


def actualizar_heroe_db(id_heroe, nombre, clase, nivel_experiencia):
    conn = get_conn()
    cur = conn.execute(
        """UPDATE heroes
           SET nombre = ?, clase = ?, nivel_experiencia = ?
           WHERE id_heroe = ?""",
        (nombre, clase, nivel_experiencia, id_heroe),
    )
    conn.commit()
    filas_afectadas = cur.rowcount
    conn.close()
    return filas_afectadas


def eliminar_heroe_db(id_heroe):
    conn = get_conn()
    cur = conn.execute(
        "DELETE FROM heroes WHERE id_heroe = ?",
        (id_heroe,),
    )
    conn.commit()
    ok = cur.rowcount > 0
    conn.close()
    return (True, "Heroe eliminado.") if ok else (False, "No existe un heroe con ese id.")


# -------------------------
# MONSTRUOS
# -------------------------

def crear_monstruo_db(nombre, tipo, nivel_amenaza):
    conn = get_conn()
    cur = conn.execute(
        """INSERT INTO monstruos (nombre, tipo, nivel_amenaza)
           VALUES (?, ?, ?)""",
        (nombre, tipo, nivel_amenaza),
    )
    conn.commit()
    nuevo_id = cur.lastrowid
    conn.close()
    return nuevo_id


def listar_monstruos_db():
    conn = get_conn()
    filas = conn.execute(
        "SELECT * FROM monstruos ORDER BY nombre"
    ).fetchall()
    conn.close()
    return filas


def actualizar_monstruo_db(id_monstruo, nombre, tipo, nivel_amenaza):
    conn = get_conn()
    cur = conn.execute(
        """UPDATE monstruos
           SET nombre = ?, tipo = ?, nivel_amenaza = ?
           WHERE id_monstruo = ?""",
        (nombre, tipo, nivel_amenaza, id_monstruo),
    )
    conn.commit()
    filas_afectadas = cur.rowcount
    conn.close()
    return filas_afectadas


def eliminar_monstruo_db(id_monstruo):
    conn = get_conn()
    cur = conn.execute(
        "DELETE FROM monstruos WHERE id_monstruo = ?",
        (id_monstruo,),
    )
    conn.commit()
    ok = cur.rowcount > 0
    conn.close()
    return (True, "Monstruo eliminado.") if ok else (False, "No existe un monstruo con ese id.")


# -------------------------
# MISIONES
# -------------------------

def crear_mision_db(nombre, dificultad, localizacion, recompensa):
    conn = get_conn()
    cur = conn.execute(
        """INSERT INTO misiones (nombre, dificultad, localizacion, recompensa)
           VALUES (?, ?, ?, ?)""",
        (nombre, dificultad, localizacion, recompensa),
    )
    conn.commit()
    nuevo_id = cur.lastrowid
    conn.close()
    return nuevo_id


def listar_misiones_db():
    conn = get_conn()
    filas = conn.execute(
        """
        SELECT  m.id_mision,
                m.nombre,
                m.dificultad,
                m.localizacion,
                m.recompensa,
                (
                    SELECT GROUP_CONCAT(h.nombre, ', ')
                    FROM misiones_heroes mh
                    JOIN heroes h ON h.id_heroe = mh.id_heroe
                    WHERE mh.id_mision = m.id_mision
                ) AS heroes,
                (
                    SELECT GROUP_CONCAT(mon.nombre, ', ')
                    FROM misiones_monstruos mm
                    JOIN monstruos mon ON mon.id_monstruo = mm.id_monstruo
                    WHERE mm.id_mision = m.id_mision
                ) AS monstruos
        FROM misiones m
        ORDER BY m.nombre
        """
    ).fetchall()
    conn.close()
    return filas


def actualizar_mision_db(id_mision, nombre, dificultad, localizacion, recompensa):
    conn = get_conn()
    cur = conn.execute(
        """UPDATE misiones
           SET nombre = ?, dificultad = ?, localizacion = ?, recompensa = ?
           WHERE id_mision = ?""",
        (nombre, dificultad, localizacion, recompensa, id_mision),
    )
    conn.commit()
    filas_afectadas = cur.rowcount
    conn.close()
    return filas_afectadas


def eliminar_mision_db(id_mision):
    conn = get_conn()
    cur = conn.execute(
        "DELETE FROM misiones WHERE id_mision = ?",
        (id_mision,),
    )
    conn.commit()
    ok = cur.rowcount > 0
    conn.close()
    return (True, "Mision eliminada.") if ok else (False, "No existe una mision con ese id.")


# -------------------------
# RELACION MISION - HEROE
# -------------------------

def asignar_heroe_mision_db(id_mision, id_heroe):
    conn = get_conn()
    try:
        conn.execute(
            """INSERT INTO misiones_heroes (id_mision, id_heroe)
               VALUES (?, ?)""",
            (id_mision, id_heroe),
        )
        conn.commit()
        return (True, "Heroe asignado a la mision.")
    except sqlite3.IntegrityError:
        return (False, "No se pudo asignar. Revise los ids o si la relacion ya existe.")
    finally:
        conn.close()


def listar_misiones_heroes_db():
    conn = get_conn()
    filas = conn.execute(
        """
        SELECT  m.id_mision,
                m.nombre AS mision,
                h.id_heroe,
                h.nombre AS heroe
        FROM misiones_heroes mh
        JOIN misiones m ON m.id_mision = mh.id_mision
        JOIN heroes h ON h.id_heroe = mh.id_heroe
        ORDER BY m.nombre, h.nombre
        """
    ).fetchall()
    conn.close()
    return filas


def quitar_heroe_mision_db(id_mision, id_heroe):
    conn = get_conn()
    cur = conn.execute(
        """DELETE FROM misiones_heroes
           WHERE id_mision = ? AND id_heroe = ?""",
        (id_mision, id_heroe),
    )
    conn.commit()
    ok = cur.rowcount > 0
    conn.close()
    return (True, "Participacion eliminada.") if ok else (False, "Esa participacion no existe.")


# -------------------------
# RELACION MISION - MONSTRUO
# -------------------------

def asignar_monstruo_mision_db(id_mision, id_monstruo):
    conn = get_conn()
    try:
        conn.execute(
            """INSERT INTO misiones_monstruos (id_mision, id_monstruo)
               VALUES (?, ?)""",
            (id_mision, id_monstruo),
        )
        conn.commit()
        return (True, "Monstruo asignado a la mision.")
    except sqlite3.IntegrityError:
        return (False, "No se pudo asignar. Revise los ids o si la relacion ya existe.")
    finally:
        conn.close()


def listar_misiones_monstruos_db():
    conn = get_conn()
    filas = conn.execute(
        """
        SELECT  m.id_mision,
                m.nombre AS mision,
                mon.id_monstruo,
                mon.nombre AS monstruo
        FROM misiones_monstruos mm
        JOIN misiones m ON m.id_mision = mm.id_mision
        JOIN monstruos mon ON mon.id_monstruo = mm.id_monstruo
        ORDER BY m.nombre, mon.nombre
        """
    ).fetchall()
    conn.close()
    return filas


def quitar_monstruo_mision_db(id_mision, id_monstruo):
    conn = get_conn()
    cur = conn.execute(
        """DELETE FROM misiones_monstruos
           WHERE id_mision = ? AND id_monstruo = ?""",
        (id_mision, id_monstruo),
    )
    conn.commit()
    ok = cur.rowcount > 0
    conn.close()
    return (True, "Enfrentamiento eliminado.") if ok else (False, "Ese enfrentamiento no existe.")


# -------------------------
# AYUDA PARA PEDIR NUMEROS
# -------------------------

def pedir_entero(mensaje):
    while True:
        texto = input(mensaje).strip()
        try:
            return int(texto)
        except ValueError:
            print("  ! Debe escribir un numero entero. Intente de nuevo.")


# -------------------------
# MENUS
# -------------------------

def menu_heroes():
    while True:
        print("\n--- HEROES ---")
        print(" 1) Crear   2) Listar   3) Actualizar   4) Eliminar   0) Volver")
        op = input("Opcion: ").strip()

        if op == "1":
            nombre = input("Nombre: ").strip()
            clase = input("Clase: ").strip()
            nivel = pedir_entero("Nivel de experiencia: ")
            nuevo_id = crear_heroe_db(nombre, clase, nivel)
            print(f"  -> Heroe creado con id {nuevo_id}.")

        elif op == "2":
            for h in listar_heroes_db():
                print(
                    f"  [{h['id_heroe']}] {h['nombre']} | "
                    f"clase: {h['clase']} | nivel: {h['nivel_experiencia']}"
                )

        elif op == "3":
            hid = pedir_entero("Id del heroe a actualizar: ")
            nombre = input("Nuevo nombre: ").strip()
            clase = input("Nueva clase: ").strip()
            nivel = pedir_entero("Nuevo nivel de experiencia: ")
            if actualizar_heroe_db(hid, nombre, clase, nivel):
                print("  -> Actualizado.")
            else:
                print("  ! No existe un heroe con ese id.")

        elif op == "4":
            hid = pedir_entero("Id del heroe a eliminar: ")
            ok, msg = eliminar_heroe_db(hid)
            print(f"  -> {msg}" if ok else f"  ! {msg}")

        elif op == "0":
            return

        else:
            print("  ! Opcion no valida.")


def menu_monstruos():
    while True:
        print("\n--- MONSTRUOS ---")
        print(" 1) Crear   2) Listar   3) Actualizar   4) Eliminar   0) Volver")
        op = input("Opcion: ").strip()

        if op == "1":
            nombre = input("Nombre: ").strip()
            tipo = input("Tipo: ").strip()
            amenaza = pedir_entero("Nivel de amenaza (1-5): ")
            nuevo_id = crear_monstruo_db(nombre, tipo, amenaza)
            print(f"  -> Monstruo creado con id {nuevo_id}.")

        elif op == "2":
            for mon in listar_monstruos_db():
                print(
                    f"  [{mon['id_monstruo']}] {mon['nombre']} | "
                    f"tipo: {mon['tipo']} | amenaza: {mon['nivel_amenaza']}"
                )

        elif op == "3":
            mid = pedir_entero("Id del monstruo a actualizar: ")
            nombre = input("Nuevo nombre: ").strip()
            tipo = input("Nuevo tipo: ").strip()
            amenaza = pedir_entero("Nuevo nivel de amenaza (1-5): ")
            if actualizar_monstruo_db(mid, nombre, tipo, amenaza):
                print("  -> Actualizado.")
            else:
                print("  ! No existe un monstruo con ese id.")

        elif op == "4":
            mid = pedir_entero("Id del monstruo a eliminar: ")
            ok, msg = eliminar_monstruo_db(mid)
            print(f"  -> {msg}" if ok else f"  ! {msg}")

        elif op == "0":
            return

        else:
            print("  ! Opcion no valida.")


def menu_misiones():
    while True:
        print("\n--- MISIONES ---")
        print(" 1) Crear   2) Listar   3) Actualizar   4) Eliminar   0) Volver")
        op = input("Opcion: ").strip()

        if op == "1":
            nombre = input("Nombre o descripcion: ").strip()
            dificultad = pedir_entero("Nivel de dificultad (1-5): ")
            localizacion = input("Localizacion: ").strip()
            recompensa = pedir_entero("Recompensa en monedas de oro: ")
            nuevo_id = crear_mision_db(nombre, dificultad, localizacion, recompensa)
            print(f"  -> Mision creada con id {nuevo_id}.")

        elif op == "2":
            for m in listar_misiones_db():
                print(
                    f"  [{m['id_mision']}] {m['nombre']} | "
                    f"dificultad: {m['dificultad']} | "
                    f"localizacion: {m['localizacion']} | "
                    f"recompensa: {m['recompensa']} oro | "
                    f"heroes: {m['heroes'] or 's/d'} | "
                    f"monstruos: {m['monstruos'] or 's/d'}"
                )

        elif op == "3":
            mid = pedir_entero("Id de la mision a actualizar: ")
            nombre = input("Nuevo nombre o descripcion: ").strip()
            dificultad = pedir_entero("Nueva dificultad (1-5): ")
            localizacion = input("Nueva localizacion: ").strip()
            recompensa = pedir_entero("Nueva recompensa: ")
            if actualizar_mision_db(mid, nombre, dificultad, localizacion, recompensa):
                print("  -> Actualizada.")
            else:
                print("  ! No existe una mision con ese id.")

        elif op == "4":
            mid = pedir_entero("Id de la mision a eliminar: ")
            ok, msg = eliminar_mision_db(mid)
            print(f"  -> {msg}" if ok else f"  ! {msg}")

        elif op == "0":
            return

        else:
            print("  ! Opcion no valida.")


def menu_participaciones():
    while True:
        print("\n--- MISIONES - HEROES ---")
        print(" 1) Asignar heroe   2) Listar   3) Quitar heroe   0) Volver")
        op = input("Opcion: ").strip()

        if op == "1":
            print("  Misiones:")
            for m in listar_misiones_db():
                print(f"    [{m['id_mision']}] {m['nombre']}")

            print("  Heroes:")
            for h in listar_heroes_db():
                print(f"    [{h['id_heroe']}] {h['nombre']}")

            mid = pedir_entero("  Id de la mision: ")
            hid = pedir_entero("  Id del heroe: ")

            ok, msg = asignar_heroe_mision_db(mid, hid)
            print(f"  -> {msg}" if ok else f"  ! {msg}")

        elif op == "2":
            filas = listar_misiones_heroes_db()
            if not filas:
                print("  (No hay participaciones registradas.)")
            for fila in filas:
                print(
                    f"  Mision [{fila['id_mision']}] {fila['mision']} | "
                    f"Heroe [{fila['id_heroe']}] {fila['heroe']}"
                )

        elif op == "3":
            mid = pedir_entero("Id de la mision: ")
            hid = pedir_entero("Id del heroe: ")
            ok, msg = quitar_heroe_mision_db(mid, hid)
            print(f"  -> {msg}" if ok else f"  ! {msg}")

        elif op == "0":
            return

        else:
            print("  ! Opcion no valida.")


def menu_enfrentamientos():
    while True:
        print("\n--- MISIONES - MONSTRUOS ---")
        print(" 1) Asignar monstruo   2) Listar   3) Quitar monstruo   0) Volver")
        op = input("Opcion: ").strip()

        if op == "1":
            print("  Misiones:")
            for m in listar_misiones_db():
                print(f"    [{m['id_mision']}] {m['nombre']}")

            print("  Monstruos:")
            for mon in listar_monstruos_db():
                print(f"    [{mon['id_monstruo']}] {mon['nombre']}")

            mid = pedir_entero("  Id de la mision: ")
            monid = pedir_entero("  Id del monstruo: ")

            ok, msg = asignar_monstruo_mision_db(mid, monid)
            print(f"  -> {msg}" if ok else f"  ! {msg}")

        elif op == "2":
            filas = listar_misiones_monstruos_db()
            if not filas:
                print("  (No hay enfrentamientos registrados.)")
            for fila in filas:
                print(
                    f"  Mision [{fila['id_mision']}] {fila['mision']} | "
                    f"Monstruo [{fila['id_monstruo']}] {fila['monstruo']}"
                )

        elif op == "3":
            mid = pedir_entero("Id de la mision: ")
            monid = pedir_entero("Id del monstruo: ")
            ok, msg = quitar_monstruo_mision_db(mid, monid)
            print(f"  -> {msg}" if ok else f"  ! {msg}")

        elif op == "0":
            return

        else:
            print("  ! Opcion no valida.")


def menu_principal():
    init_db()

    while True:
        print("\n===================================")
        print("   GREMIO DE AVENTUREROS - MENU")
        print("===================================")
        print(" 1) Heroes")
        print(" 2) Misiones")
        print(" 3) Monstruos")
        print(" 4) Participacion de heroes")
        print(" 5) Monstruos por mision")
        print(" 0) Salir")

        op = input("Opcion: ").strip()

        if op == "1":
            menu_heroes()

        elif op == "2":
            menu_misiones()

        elif op == "3":
            menu_monstruos()

        elif op == "4":
            menu_participaciones()

        elif op == "5":
            menu_enfrentamientos()

        elif op == "0":
            print("Hasta luego.")
            break

        else:
            print("  ! Opcion no valida.")


if __name__ == "__main__":
    menu_principal()
