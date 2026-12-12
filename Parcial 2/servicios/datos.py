"""Lectura y validación de la serie nacional SH.IMM.MEAS.

Este módulo es independiente de Flask para facilitar las pruebas unitarias.
"""

import json
from pathlib import Path


class DatosNoDisponibles(Exception):
    """Los datos no existen o no cumplen el formato requerido."""


def cargar_datos(ruta: Path) -> dict:
    """Lee el JSON y devuelve metadatos y observaciones ordenadas por año."""
    try:
        with Path(ruta).open("r", encoding="utf-8") as archivo:
            contenido = json.load(archivo)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise DatosNoDisponibles("No fue posible leer el archivo de datos.") from exc

    if not isinstance(contenido, dict) or not isinstance(contenido.get("registros"), list):
        raise DatosNoDisponibles("El archivo no contiene una lista válida de registros.")

    if contenido.get("indicador") != "SH.IMM.MEAS" or contenido.get("pais_codigo") != "PA":
        raise DatosNoDisponibles("El archivo no corresponde a SH.IMM.MEAS para Panamá.")

    anos = set()
    for item in contenido["registros"]:
        if not isinstance(item, dict):
            raise DatosNoDisponibles("Hay un registro con estructura incorrecta.")
        anio = item.get("anio")
        porcentaje = item.get("porcentaje")
        if (type(anio) is not int or anio < 1900 or anio > 2100
                or type(porcentaje) not in (int, float)
                or not 0 <= porcentaje <= 100 or anio in anos):
            raise DatosNoDisponibles("Hay años duplicados o porcentajes inválidos.")
        anos.add(anio)

    contenido["registros"] = sorted(contenido["registros"], key=lambda r: r["anio"])
    return contenido


def filtrar_por_periodo(registros: list[dict], desde: int | None, hasta: int | None) -> list[dict]:
    """Filtra por límites inclusivos. Si no hay límites, conserva todo."""
    return [r for r in registros if (desde is None or r["anio"] >= desde)
            and (hasta is None or r["anio"] <= hasta)]


def obtener_por_anio(registros: list[dict], anio: int) -> dict | None:
    """Localiza una observación anual; retorna None si no existe."""
    return next((r for r in registros if r["anio"] == anio), None)
