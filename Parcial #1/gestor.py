"""Reglas y operaciones del registro de presupuesto."""

from decimal import Decimal
import re
import unicodedata

from almacenamiento import AlmacenamientoJSON


class ArticuloNoEncontrado(ValueError):
    """El identificador buscado no pertenece a ningún artículo."""


def validar_texto(valor, campo, maximo):
    if not isinstance(valor, str) or not valor.strip():
        raise ValueError(f"El campo '{campo}' no puede estar vacío.")
    texto = valor.strip()
    if len(texto) > maximo:
        raise ValueError(f"El campo '{campo}' no puede superar {maximo} caracteres.")
    return texto


def validar_cantidad(valor):
    valor = str(valor).strip()
    if not re.fullmatch(r"[0-9]+", valor) or int(valor) == 0:
        raise ValueError("La cantidad debe ser un número entero mayor que cero.")
    return int(valor)


def validar_precio(valor):
    # Acepta 12.50 y 12,50; evita flotantes para los cálculos monetarios.
    if not isinstance(valor, str):
        raise ValueError("El precio debe introducirse como texto, por ejemplo 12.50.")
    texto = valor.strip()
    if not re.fullmatch(r"[0-9]+(?:[.,][0-9]{1,2})?", texto):
        raise ValueError("El precio debe ser un número positivo o cero, con máximo 2 decimales.")
    return f"{Decimal(texto.replace(',', '.')):.2f}"


def sin_tildes(texto):
    normal = unicodedata.normalize("NFD", texto.casefold())
    return "".join(c for c in normal if unicodedata.category(c) != "Mn")


def validar_articulo(nombre, categoria, cantidad, precio_unitario, descripcion):
    return {
        "nombre": validar_texto(nombre, "nombre", 100),
        "categoria": validar_texto(categoria, "categoría", 60),
        "cantidad": validar_cantidad(cantidad),
        "precio_unitario": validar_precio(precio_unitario),
        "descripcion": validar_texto(descripcion, "descripción", 300),
    }


def subtotal(articulo):
    return Decimal(articulo["precio_unitario"]) * articulo["cantidad"]


class GestorPresupuesto:
    def __init__(self, almacenamiento=None):
        self.almacenamiento = almacenamiento or AlmacenamientoJSON()

    def listar(self):
        return sorted(self.almacenamiento.cargar(), key=lambda a: a["id"])

    def buscar(self, texto, campo):
        if campo not in ("nombre", "categoria"):
            raise ValueError("La búsqueda debe ser por nombre o categoría.")
        consulta = sin_tildes(validar_texto(texto, "búsqueda", 100))
        return [a for a in self.listar() if consulta in sin_tildes(a[campo])]

    def obtener(self, identificador):
        for a in self.listar():
            if a["id"] == identificador:
                return a
        raise ArticuloNoEncontrado(f"No existe un artículo con ID {identificador}.")

    def registrar(self, nombre, categoria, cantidad, precio_unitario, descripcion):
        datos = validar_articulo(nombre, categoria, cantidad, precio_unitario, descripcion)
        articulos = self.almacenamiento.cargar()
        datos["id"] = max((a["id"] for a in articulos), default=0) + 1
        articulos.append(datos)
        self.almacenamiento.guardar(articulos)
        return datos

    def editar(self, identificador, nombre, categoria, cantidad, precio_unitario, descripcion):
        datos = validar_articulo(nombre, categoria, cantidad, precio_unitario, descripcion)
        articulos = self.almacenamiento.cargar()
        for articulo in articulos:
            if articulo["id"] == identificador:
                articulo.update(datos)
                self.almacenamiento.guardar(articulos)
                return articulo
        raise ArticuloNoEncontrado(f"No existe un artículo con ID {identificador}.")

    def eliminar(self, identificador):
        articulos = self.almacenamiento.cargar()
        for indice, articulo in enumerate(articulos):
            if articulo["id"] == identificador:
                eliminado = articulos.pop(indice)
                self.almacenamiento.guardar(articulos)
                return eliminado
        raise ArticuloNoEncontrado(f"No existe un artículo con ID {identificador}.")

    def por_nombre_exacto(self, nombre):
        consulta = sin_tildes(validar_texto(nombre, "nombre", 100))
        return [a for a in self.listar() if sin_tildes(a["nombre"]) == consulta]
