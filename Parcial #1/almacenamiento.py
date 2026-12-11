"""Lectura y escritura segura de los artículos en un archivo JSON."""

import json
import os
import re
import tempfile
from pathlib import Path


class ErrorAlmacenamiento(Exception):
    """Error de acceso o formato del archivo de datos."""


class AlmacenamientoJSON:
    def __init__(self, ruta=None):
        self.ruta = Path(ruta) if ruta else Path(__file__).resolve().parent / "datos" / "articulos.json"

    def cargar(self):
        if not self.ruta.exists():
            return []
        try:
            with self.ruta.open("r", encoding="utf-8") as archivo:
                articulos = json.load(archivo)
        except (OSError, UnicodeError, json.JSONDecodeError) as error:
            raise ErrorAlmacenamiento(
                f"No se pudo leer '{self.ruta}'. Revisa el archivo antes de continuar. "
                f"Detalle: {error}"
            ) from error

        # Comprobamos que el archivo tenga la estructura que necesita el programa.
        if not isinstance(articulos, list):
            raise ErrorAlmacenamiento("El JSON debe contener una lista de artículos.")
        ids = set()
        obligatorios = {"id", "nombre", "categoria", "cantidad", "precio_unitario", "descripcion"}
        for articulo in articulos:
            if not isinstance(articulo, dict) or not obligatorios.issubset(articulo):
                raise ErrorAlmacenamiento("El archivo contiene artículos incompletos o incorrectos.")
            ident = articulo["id"]
            if type(ident) is not int or ident < 1 or ident in ids:
                raise ErrorAlmacenamiento("El archivo contiene identificadores inválidos o repetidos.")
            ids.add(ident)
            if any(not isinstance(articulo[k], str) or not articulo[k].strip()
                   for k in ("nombre", "categoria", "descripcion")):
                raise ErrorAlmacenamiento("El archivo contiene campos de texto vacíos o incorrectos.")
            if type(articulo["cantidad"]) is not int or articulo["cantidad"] <= 0:
                raise ErrorAlmacenamiento("El archivo contiene cantidades inválidas.")
            precio = articulo["precio_unitario"]
            if not isinstance(precio, str) or not re.fullmatch(r"[0-9]+\.[0-9]{2}", precio):
                raise ErrorAlmacenamiento("El archivo contiene precios inválidos.")
        return articulos

    def guardar(self, articulos):
        temporal = None
        try:
            self.ruta.parent.mkdir(parents=True, exist_ok=True)
            # Escribimos primero a un archivo temporal para no dañar los datos
            # si el programa se interrumpe durante la escritura.
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=self.ruta.parent,
                prefix=".articulos_", suffix=".tmp", delete=False
            ) as archivo:
                temporal = Path(archivo.name)
                json.dump(articulos, archivo, ensure_ascii=False, indent=2)
                archivo.write("\n")
                archivo.flush()
                os.fsync(archivo.fileno())
            os.replace(temporal, self.ruta)
        except (OSError, TypeError, ValueError) as error:
            raise ErrorAlmacenamiento(f"No se pudieron guardar los artículos: {error}") from error
        finally:
            if temporal is not None and temporal.exists():
                try:
                    temporal.unlink()
                except OSError:
                    pass
