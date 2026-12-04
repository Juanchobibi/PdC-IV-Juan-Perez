"""Operaciones de la biblioteca usando KeyDB (claves y valores JSON)."""

import json
import unicodedata

CAMPOS = ("titulo", "autor", "genero", "estado")
ESTADOS = ("leído", "no leído")
PREFIJO = "libro:"
CONTADOR = "biblioteca:contador_libros"


def _sin_tildes(texto):
    """Permite escribir 'leido' y 'leído' indistintamente."""
    return "".join(
        caracter for caracter in unicodedata.normalize("NFD", texto)
        if unicodedata.category(caracter) != "Mn"
    )


def validar_datos(datos, parcial=False):
    """Valida datos completos o cambios parciales; normaliza el estado."""
    if not isinstance(datos, dict):
        raise ValueError("Los datos del libro deben ser un diccionario.")
    if not parcial and set(datos) != set(CAMPOS):
        raise ValueError("Se requieren título, autor, género y estado de lectura.")
    if parcial and not datos:
        raise ValueError("No se indicó ningún cambio.")
    if any(campo not in CAMPOS for campo in datos):
        raise ValueError("El libro contiene campos no permitidos.")

    resultado = {}
    for campo, valor in datos.items():
        if not isinstance(valor, str) or not valor.strip():
            raise ValueError(f"El campo '{campo}' debe contener texto.")
        valor = valor.strip()
        if campo == "estado":
            forma = " ".join(_sin_tildes(valor.casefold()).split())
            if forma not in ("leido", "no leido"):
                raise ValueError("El estado debe ser 'leído' o 'no leído' (con o sin tilde).")
            valor = "leído" if forma == "leido" else "no leído"
        resultado[campo] = valor
    return resultado


def _clave(id_libro):
    """Crea una clave segura a partir de un ID numérico."""
    try:
        numero = int(str(id_libro).strip())
    except (TypeError, ValueError):
        raise ValueError("El ID del libro debe ser un número entero positivo.") from None
    if numero <= 0 or str(numero) != str(id_libro).strip():
        raise ValueError("El ID del libro debe ser un número entero positivo.")
    return f"{PREFIJO}{numero}"


def _leer_json(valor, clave):
    """Comprueba que el valor guardado sea un libro válido."""
    try:
        datos = json.loads(valor)
        datos = validar_datos(datos)
    except (ValueError, TypeError) as error:
        raise ValueError(f"El registro '{clave}' está mal estructurado: {error}") from None
    return {"id": int(clave.removeprefix(PREFIJO)), **datos}


def agregar_libro(cliente, datos):
    """INCR asigna un ID corto único y SET almacena el libro como JSON."""
    libro = validar_datos(datos)
    id_libro = cliente.incr(CONTADOR)
    cliente.set(_clave(id_libro), json.dumps(libro, ensure_ascii=False))
    return id_libro


def obtener_libro(cliente, id_libro):
    clave = _clave(id_libro)
    valor = cliente.get(clave)
    if valor is None:
        return None
    return _leer_json(valor, clave)


def listar_libros(cliente):
    """SCAN recorre solo claves de libros, sin bloquear por usar KEYS *."""
    libros = []
    for clave in cliente.scan_iter(match=f"{PREFIJO}*"):
        if not clave.removeprefix(PREFIJO).isdigit():
            continue
        valor = cliente.get(clave)
        if valor is None:
            continue  # Es posible que otro proceso eliminara la clave.
        try:
            libros.append(_leer_json(valor, clave))
        except ValueError as error:
            print(f"Aviso: {error}. Se omitió este registro.")
    return sorted(libros, key=lambda libro: libro["id"])


def actualizar_libro(cliente, id_libro, cambios):
    """GET + SET actualiza solo los campos indicados."""
    cambios = validar_datos(cambios, parcial=True)
    existente = obtener_libro(cliente, id_libro)
    if existente is None:
        return False
    datos = {campo: existente[campo] for campo in CAMPOS}
    datos.update(cambios)
    cliente.set(_clave(id_libro), json.dumps(datos, ensure_ascii=False))
    return True


def eliminar_libro(cliente, id_libro):
    """DEL devuelve 1 cuando la clave existía y fue eliminada."""
    return cliente.delete(_clave(id_libro)) > 0


def buscar_libros(cliente, campo, texto):
    """Para este ejercicio pequeño, filtra en Python los datos leídos por SCAN."""
    if campo not in ("titulo", "autor", "genero"):
        raise ValueError("La búsqueda debe ser por título, autor o género.")
    if not isinstance(texto, str) or not texto.strip():
        raise ValueError("Debe ingresar texto para buscar.")
    buscado = _sin_tildes(texto.strip().casefold())
    return [
        libro for libro in listar_libros(cliente)
        if buscado in _sin_tildes(libro[campo].casefold())
    ]
