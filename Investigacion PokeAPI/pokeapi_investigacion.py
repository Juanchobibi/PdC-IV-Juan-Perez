"""Investigación de Pokémon usando únicamente la PokéAPI REST y requests.

Ejecutar: python pokeapi_investigacion.py
La primera ejecución consulta todos los Pokémon para obtener resultados globales.
Las respuestas de la API quedan guardadas en .cache_pokeapi para próximas ejecuciones.
"""

import hashlib
import json
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urljoin

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

API_BASE = "https://pokeapi.co/api/v2/"
CACHE = Path(__file__).resolve().parent / ".cache_pokeapi"
TRABAJADORES = 8
TIMEOUT = (8, 25)  # conexión, lectura en segundos
_hilo = threading.local()


class ErrorPokeAPI(Exception):
    """Error controlado al consultar o procesar los datos de la API."""


def sesion_http():
    """Cada hilo utiliza una sesión HTTP independiente y con reintentos."""
    if not hasattr(_hilo, "sesion"):
        session = requests.Session()
        retry = Retry(
            total=3,
            backoff_factor=0.8,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
        )
        adapter = HTTPAdapter(max_retries=retry)
        session.mount("https://", adapter)
        _hilo.sesion = session
    return _hilo.sesion


def consultar(ruta_o_url):
    """Realiza GET, comprueba HTTP/JSON y mantiene caché de respuestas válidas."""
    url = urljoin(API_BASE, ruta_o_url)
    CACHE.mkdir(exist_ok=True)
    fichero = CACHE / (hashlib.sha256(url.encode("utf-8")).hexdigest() + ".json")

    if fichero.exists():
        try:
            with fichero.open("r", encoding="utf-8") as archivo:
                datos = json.load(archivo)
            if isinstance(datos, dict):
                return datos
        except (OSError, ValueError):
            pass  # si la caché se dañó, se consulta la API otra vez

    try:
        respuesta = sesion_http().get(url, timeout=TIMEOUT)
        respuesta.raise_for_status()
        datos = respuesta.json()
    except (requests.RequestException, ValueError) as exc:
        raise ErrorPokeAPI(f"No se pudo consultar {url}: {exc}") from exc

    if not isinstance(datos, dict):
        raise ErrorPokeAPI(f"La respuesta de {url} no es un objeto JSON válido")

    try:
        # Un fichero por URL permite compartir caché en futuras ejecuciones.
        with fichero.open("w", encoding="utf-8") as archivo:
            json.dump(datos, archivo, ensure_ascii=False)
    except OSError:
        pass  # la aplicación puede continuar aunque el disco no permita cachear
    return datos


def recorrer_paginas(recurso, limite=200):
    """Obtiene todos los resultados de un endpoint paginado de PokeAPI."""
    pagina = f"{recurso}?limit={limite}&offset=0"
    resultados = []
    while pagina:
        datos = consultar(pagina)
        resultados.extend(datos.get("results") or [])
        pagina = datos.get("next")
    return resultados


def obtener_detalles_pokemon():
    """Carga las variedades para responder correctamente preguntas globales."""
    referencias = recorrer_paginas("pokemon/")
    print(f"Consultando {len(referencias)} registros de Pokémon (se guardan en caché)...")
    completos = []
    with ThreadPoolExecutor(max_workers=TRABAJADORES) as ejecutor:
        for numero, datos in enumerate(
            ejecutor.map(lambda elemento: consultar(elemento["url"]), referencias), 1
        ):
            completos.append(datos)
            if numero % 100 == 0 or numero == len(referencias):
                print(f"  Procesados {numero}/{len(referencias)}")
    return completos


def nombre(datos):
    if isinstance(datos, dict):
        datos = datos.get("name", "Desconocido")
    return str(datos).replace("-", " ").capitalize()


def tipos(pokemon):
    return {x.get("type", {}).get("name") for x in pokemon.get("types", [])}


def estadistica(pokemon, clave):
    for stat in pokemon.get("stats", []):
        if stat.get("stat", {}).get("name") == clave:
            return stat.get("base_stat")
    return None


def cadena_completa(nodo):
    """Explora la cadena evolutiva, incluyendo ramas alternativas."""
    actual = nodo.get("species", {}).get("name", "desconocido")
    ramas = nodo.get("evolves_to") or []
    if not ramas:
        return [actual]
    rutas = []
    for rama in ramas:
        for ruta in cadena_completa(rama):
            # Cada ruta se presenta como una cadena de nombres separados con →.
            rutas.append(f"{actual} → {ruta}")
    return rutas


def resumen():
    pokemon_todos = obtener_detalles_pokemon()
    # Se usan las variedades predeterminadas para las preguntas de especies.
    principales = [p for p in pokemon_todos if p.get("is_default") is True]
    if not principales:
        raise ErrorPokeAPI("No hay variedades predeterminadas para analizar")
    especies_por_nombre = {p.get("species", {}).get("name"): p for p in principales}

    # 1a. Kanto: la Pokédex regional; tipo fuego de su forma predeterminada.
    kanto = consultar("pokedex/kanto/")
    kanto_nombres = {x.get("pokemon_species", {}).get("name") for x in kanto.get("pokemon_entries", [])}
    fuego_kanto = sorted(
        (p for p in principales if p.get("species", {}).get("name") in kanto_nombres and "fire" in tipos(p)),
        key=lambda p: p.get("id", 0),
    )

    # 1b. Tipo agua con altura >10 decímetros, es decir, >1 metro.
    agua_altos = sorted(
        (p for p in principales if "water" in tipos(p) and isinstance(p.get("height"), int) and p["height"] > 10),
        key=lambda p: p.get("id", 0),
    )

    # 2a. Ejemplo de inicial: Bulbasaur.
    bulbasaur = consultar("pokemon-species/bulbasaur/")
    evolucion_bulbasaur = cadena_completa(consultar(bulbasaur["evolution_chain"]["url"])["chain"])

    # 2b. Sin evoluciones = ni preevolución ni evolución posterior.
    electricos = [p for p in principales if "electric" in tipos(p)]
    sin_evolucion = []
    for p in electricos:
        especie = consultar(p["species"]["url"])
        evoluciones = especie.get("evolution_chain") or {}
        if not evoluciones.get("url"):
            continue  # datos incompletos: no se afirma que no evoluciona
        cadena = consultar(evoluciones["url"]).get("chain") or {}
        if (
            especie.get("evolves_from_species") is None
            and cadena.get("species", {}).get("name") == especie.get("name")
            and not cadena.get("evolves_to")
        ):
            sin_evolucion.append(p)
    sin_evolucion.sort(key=lambda p: p.get("id", 0))

    # 3a. Johto: especies introducidas en generación II, no formas Mega.
    johto = consultar("generation/2/")
    johto_nombres = {x.get("name") for x in johto.get("pokemon_species", [])}
    johto_ataques = [
        (p, estadistica(p, "attack")) for p in principales if p.get("species", {}).get("name") in johto_nombres
    ]
    johto_ataques = [(p, ataque) for p, ataque in johto_ataques if isinstance(ataque, int)]
    max_ataque = max(ataque for _, ataque in johto_ataques)
    mejores_ataques = [(p, ataque) for p, ataque in johto_ataques if ataque == max_ataque]

    # 3b. Mayor velocidad entre formas por defecto, excluyendo legendarios y míticos.
    velocidades = [(p, estadistica(p, "speed")) for p in principales]
    velocidades = [(p, v) for p, v in velocidades if isinstance(v, int)]
    velocidades.sort(key=lambda elemento: elemento[1], reverse=True)
    mayor_no_legendaria = None
    for p, velocidad in velocidades:
        especie = consultar(p["species"]["url"])
        if not especie.get("is_legendary") and not especie.get("is_mythical"):
            mayor_no_legendaria = (p, velocidad)
            break

    # 4a. Los hábitats son metadatos de especie y muchos están sin definir.
    planta_especies = {p.get("species", {}).get("name") for p in principales if "grass" in tipos(p)}
    habitats = recorrer_paginas("pokemon-habitat/")
    conteo_habitats = {}
    especies_con_habitat = set()
    for recurso in habitats:
        detalle = consultar(recurso["url"])
        coincidencias = {
            s.get("name") for s in (detalle.get("pokemon_species") or [])
            if s.get("name") in planta_especies
        }
        conteo_habitats[recurso["name"]] = len(coincidencias)
        especies_con_habitat.update(coincidencias)
    mayor_habitat = max(conteo_habitats.values()) if conteo_habitats else 0
    habitats_comunes = sorted(k for k, v in conteo_habitats.items() if v == mayor_habitat)

    # 4b. Se muestra tanto el mínimo literal (incluye variantes especiales)
    # como el mínimo positivo entre formas por defecto (datos útiles).
    pesos = [(p, p.get("weight")) for p in pokemon_todos if isinstance(p.get("weight"), int)]
    min_global = min(valor for _, valor in pesos)
    minimo_total = [p for p, valor in pesos if valor == min_global]
    pesos_normales = [(p, p.get("weight")) for p in principales if isinstance(p.get("weight"), int) and p["weight"] > 0]
    minimo_real = min(valor for _, valor in pesos_normales)
    minimo_positivo = [p for p, valor in pesos_normales if valor == minimo_real]

    lineas = [
        "INVESTIGACIÓN POKEAPI — RESULTADOS",
        "Criterio: especies en su variedad predeterminada, salvo mínimo literal de toda la API.",
        "",
        "1a) Pokémon de tipo fuego de Kanto: " + str(len(fuego_kanto)),
        "    " + ", ".join(nombre(p) for p in fuego_kanto),
        "",
        f"1b) Pokémon de agua con altura >10 decímetros (>1 m): {len(agua_altos)}",
        "    " + ", ".join(nombre(p) for p in agua_altos),
        "",
        "2a) Cadena evolutiva de Bulbasaur:",
        "    " + "; ".join(" → ".join(nombre(n) for n in ruta.split(" → ")) for ruta in evolucion_bulbasaur),
        "",
        f"2b) Pokémon eléctricos sin preevolución ni evolución posterior: {len(sin_evolucion)}",
        "    " + ", ".join(nombre(p) for p in sin_evolucion),
        "",
        "3a) Mayor ataque base en Johto:",
        "    " + ", ".join(f"{nombre(p)} ({n})" for p, n in mejores_ataques),
        "",
        "3b) Mayor velocidad base excluyendo legendarios y míticos:",
        "    " + f"{nombre(mayor_no_legendaria[0])} ({mayor_no_legendaria[1]})" if mayor_no_legendaria else "    Sin datos suficientes",
        "",
        "4a) Hábitat(s) más frecuente(s) de tipo planta (solo valores conocidos):",
        "    " + ", ".join(f"{nombre(h)} ({conteo_habitats[h]})" for h in habitats_comunes),
        f"    Especies planta sin hábitat informado: {len(planta_especies - especies_con_habitat)}",
        "",
        f"4b) Peso mínimo literal entre todos los registros: {min_global / 10:g} kg",
        "    " + ", ".join(nombre(p) for p in minimo_total),
        f"    Peso mínimo POSITIVO entre variedades predeterminadas: {minimo_real / 10:g} kg",
        "    " + ", ".join(nombre(p) for p in minimo_positivo),
        "    Nota: un peso cero en una forma especial puede ser un valor no representativo.",
    ]
    return "\n".join(lineas)


def main():
    print("Investigación académica con https://pokeapi.co/api/v2/")
    try:
        texto = resumen()
    except (ErrorPokeAPI, KeyError, TypeError, ValueError) as exc:
        print(f"\nERROR: {exc}")
        print("Comprueba Internet, vuelve a ejecutar o borra solo la caché si está dañada.")
        return 1

    print("\n" + texto)
    salida = Path(__file__).resolve().parent / "resultados_generados.txt"
    salida.write_text(texto + "\n", encoding="utf-8")
    print(f"\nResultados guardados en: {salida.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
