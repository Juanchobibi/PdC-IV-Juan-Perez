"""Aplicación de consola para registrar artículos de un presupuesto."""

from decimal import Decimal

from almacenamiento import ErrorAlmacenamiento
from gestor import ArticuloNoEncontrado, GestorPresupuesto, subtotal


def mostrar_articulos(articulos):
    if not articulos:
        print("\nNo se encontraron artículos.")
        return

    print("\n" + "-" * 91)
    print(f"{'ID':<5} {'NOMBRE':<22} {'CATEGORÍA':<18} {'CANT.':>6} {'P. UNIT.':>13} {'SUBTOTAL':>13}")
    print("-" * 91)
    for articulo in articulos:
        # El nombre y la categoría se muestran completos debajo si son extensos.
        nombre = articulo["nombre"]
        categoria = articulo["categoria"]
        nombre_corto = nombre[:19] + "..." if len(nombre) > 22 else nombre
        categoria_corta = categoria[:15] + "..." if len(categoria) > 18 else categoria
        precio_texto = f"${Decimal(articulo['precio_unitario']):,.2f}"
        subtotal_texto = f"${subtotal(articulo):,.2f}"
        print(f"{articulo['id']:<5} {nombre_corto:<22} {categoria_corta:<18} "
              f"{articulo['cantidad']:>6} {precio_texto:>13} {subtotal_texto:>13}")
        print(f"      Nombre completo: {nombre}")
        print(f"      Categoría: {categoria}")
        print(f"      Descripción: {articulo['descripcion']}")
    print("-" * 91)
    total = sum((subtotal(a) for a in articulos), Decimal("0.00"))
    print(f"Artículos: {len(articulos)} | Total estimado: ${total:,.2f}")


def pedir_id(mensaje):
    valor = input(mensaje).strip()
    if not valor.isascii() or not valor.isdecimal() or int(valor) <= 0:
        raise ValueError("El ID debe ser un número entero positivo.")
    return int(valor)


def registrar(gestor):
    print("\n--- Registrar artículo ---")
    articulo = gestor.registrar(
        input("Nombre: "),
        input("Categoría: "),
        input("Cantidad: "),
        input("Precio unitario (ej. 12.50): "),
        input("Descripción: "),
    )
    print(f"Artículo registrado correctamente con ID {articulo['id']}.")


def buscar(gestor):
    print("\n1. Buscar por nombre\n2. Buscar por categoría")
    opcion = input("Selecciona una opción: ").strip()
    if opcion not in ("1", "2"):
        print("Opción no válida.")
        return
    campo = "nombre" if opcion == "1" else "categoria"
    texto = input("Texto a buscar: ")
    mostrar_articulos(gestor.buscar(texto, campo))


def editar(gestor):
    print("\n--- Editar artículo ---")
    mostrar_articulos(gestor.listar())
    identificador = pedir_id("ID del artículo que deseas editar: ")
    actual = gestor.obtener(identificador)
    print("Deja un campo en blanco para mantener su valor actual.")
    nombre = input(f"Nombre [{actual['nombre']}]: ").strip() or actual["nombre"]
    categoria = input(f"Categoría [{actual['categoria']}]: ").strip() or actual["categoria"]
    cantidad = input(f"Cantidad [{actual['cantidad']}]: ").strip() or str(actual["cantidad"])
    precio = input(f"Precio unitario [{actual['precio_unitario']}]: ").strip() or actual["precio_unitario"]
    descripcion = input(f"Descripción [{actual['descripcion']}]: ").strip() or actual["descripcion"]
    gestor.editar(identificador, nombre, categoria, cantidad, precio, descripcion)
    print("Artículo actualizado correctamente.")


def eliminar(gestor):
    print("\n--- Eliminar artículo ---")
    mostrar_articulos(gestor.listar())
    criterio = input("Ingresa el ID o el nombre exacto del artículo: ").strip()
    if criterio.isascii() and criterio.isdecimal():
        identificador = int(criterio)
    else:
        encontrados = gestor.por_nombre_exacto(criterio)
        if not encontrados:
            print("No existe un artículo con ese nombre.")
            return
        if len(encontrados) > 1:
            print("Hay varios artículos con ese nombre. Selecciona su ID:")
            mostrar_articulos(encontrados)
            identificador = pedir_id("ID a eliminar: ")
            if identificador not in {a["id"] for a in encontrados}:
                print("Ese ID no corresponde a los artículos encontrados.")
                return
        else:
            identificador = encontrados[0]["id"]
    articulo = gestor.obtener(identificador)
    confirmacion = input(f"¿Eliminar '{articulo['nombre']}'? (s/n): ").strip().lower()
    if confirmacion == "s":
        gestor.eliminar(identificador)
        print("Artículo eliminado correctamente.")
    else:
        print("Eliminación cancelada.")


def menu():
    gestor = GestorPresupuesto()
    opciones = {"1": registrar, "2": buscar, "3": editar, "4": eliminar}
    while True:
        print("\n========== REGISTRO DE PRESUPUESTO ==========")
        print("1. Registrar artículo\n2. Buscar artículos\n3. Editar artículo")
        print("4. Eliminar artículo\n5. Listar todos\n6. Salir")
        print("=============================================")
        try:
            opcion = input("Selecciona una opción: ").strip()
            if opcion == "6":
                print("Programa finalizado correctamente.")
                return
            if opcion == "5":
                mostrar_articulos(gestor.listar())
            elif opcion in opciones:
                opciones[opcion](gestor)
            else:
                print("Opción no válida. Intenta nuevamente.")
        except (ValueError, ArticuloNoEncontrado) as error:
            print(f"Aviso: {error}")
        except ErrorAlmacenamiento as error:
            # Ante JSON dañado no continuamos escribiendo para evitar pérdida de datos.
            print(f"Error de almacenamiento: {error}")
            print("Se cerrará el programa para proteger tus datos.")
            return
        except (KeyboardInterrupt, EOFError):
            print("\nPrograma finalizado.")
            return


if __name__ == "__main__":
    menu()
