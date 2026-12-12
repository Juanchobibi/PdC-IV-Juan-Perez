"""Descarga la serie SH.IMM.MEAS directamente de la API del Banco Mundial.

Ejecución desde la raíz del proyecto:
    python scripts/actualizar_datos.py

Solo modifica el archivo JSON local cuando se ejecuta manualmente.
Los endpoints HTTP de la API nunca escriben ni cambian información.
"""

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

URL = "https://api.worldbank.org/v2/country/PA/indicator/SH.IMM.MEAS?format=json&per_page=20000"
DESTINO = Path(__file__).resolve().parents[1] / "datos" / "vacunas_panama.json"


def descargar_serie() -> dict:
    peticion = Request(URL, headers={"Accept": "application/json", "User-Agent": "Proyecto-academico-API-Sarampion/1.0"})
    with urlopen(peticion, timeout=20) as respuesta:
        contenido = json.load(respuesta)

    if not isinstance(contenido, list) or len(contenido) < 2 or not isinstance(contenido[1], list):
        raise ValueError("Formato inesperado en la respuesta del Banco Mundial.")

    metadatos, observaciones = contenido[0], contenido[1]
    if not isinstance(metadatos, dict) or int(metadatos.get("pages", 1)) != 1:
        raise ValueError("El resultado está paginado y no contiene toda la serie.")

    registros = []
    for fila in observaciones:
        if not isinstance(fila, dict) or fila.get("value") is None:
            continue  # Los años sin dato publicado no se inventan.
        if fila.get("countryiso3code") not in ("PAN", ""):
            continue
        anio = int(fila["date"])
        porcentaje = float(fila["value"])
        if not (1900 <= anio <= 2100 and 0 <= porcentaje <= 100):
            raise ValueError(f"Valor fuera de rango recibido para {anio}.")
        registros.append({"anio": anio, "porcentaje": porcentaje})

    registros.sort(key=lambda item: item["anio"])
    if not registros or len({r["anio"] for r in registros}) != len(registros):
        raise ValueError("La serie está vacía o presenta años duplicados.")

    return {
        "pais": "Panamá",
        "pais_codigo": "PA",
        "indicador": "SH.IMM.MEAS",
        "descripcion": "Vacunación contra el sarampión en niños de 12 a 23 meses",
        "unidad": "Porcentaje (%)",
        "fuente_original": "Banco Mundial, World Development Indicators (datos OMS/UNICEF)",
        "url_fuente": URL,
        "procedencia_datos": "Descarga directa de la API oficial del Banco Mundial",
        "descargado_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "registros": registros,
    }


def guardar_atomico(contenido: dict) -> None:
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    fd, nombre_temp = tempfile.mkstemp(prefix="vacunas_", suffix=".json", dir=DESTINO.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as archivo:
            json.dump(contenido, archivo, ensure_ascii=False, indent=2)
            archivo.write("\n")
        os.replace(nombre_temp, DESTINO)
    finally:
        if os.path.exists(nombre_temp):
            os.unlink(nombre_temp)


if __name__ == "__main__":
    try:
        serie = descargar_serie()
        guardar_atomico(serie)
    except (HTTPError, URLError, TimeoutError, ValueError, OSError, KeyError, TypeError, json.JSONDecodeError) as error:
        print(f"No se pudieron actualizar los datos: {error}", file=sys.stderr)
        print("Se conserva intacto el JSON local existente.", file=sys.stderr)
        raise SystemExit(1) from error
    print(f"Actualización completada: {len(serie['registros'])} observaciones guardadas en {DESTINO}")
