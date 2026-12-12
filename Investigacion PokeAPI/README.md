# Investigación PokeAPI con Python y requests

Proyecto independiente de la Biblioteca Personal. 

## Objetivo

Responder ocho preguntas sobre Pokémon con consultas HTTP a `https://pokeapi.co/api/v2/` utilizando `requests`, bucles, condiciones, filtrado, ordenamiento, paginación y manejo de errores.

## Archivos

```text
Investigacion_PokeAPI/
├── pokeapi_investigacion.py  # Consultas a la API y cálculo de respuestas
├── respuestas.md             # Resultados contrastados y explicación
├── requirements.txt          # Dependencia requests
├── .gitignore                # Exclusión de archivos temporales y caché
└── README.md                 # Esta guía
```

Al ejecutar el programa se generan `.cache_pokeapi/` (caché de respuestas) y `resultados_generados.txt` (respuestas obtenidas en la ejecución actual).

## Instalación en Windows

1. Instala Python desde https://www.python.org/downloads/ y verifica que el comando `py --version` funcione.
2. Abre la carpeta del proyecto en VS Code.
3. Abre la terminal de PowerShell y ejecuta:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe pokeapi_investigacion.py
```

Para abrir las respuestas guardadas:

```powershell
notepad resultados_generados.txt
```

## Verificar el código sin conexión

Hay pruebas unitarias para las funciones de tipos, estadísticas, evolución y paginación. Puedes ejecutarlas con:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Funcionamiento técnico

- `requests.Session` con timeout y reintentos ante HTTP 429/5xx.
- `raise_for_status()` para comprobar errores HTTP; se gestionan fallos de conexión y respuestas JSON inválidas.
- Se siguen los enlaces `next` de los endpoints paginados hasta obtener todos los resultados.
- La información de los Pokémon se obtiene con varias solicitudes HTTP en paralelo, con un máximo moderado de ocho trabajadores.
- Las respuestas JSON se guardan en `.cache_pokeapi` para evitar volver a descargarlas en ejecuciones posteriores.
- Se usan condiciones y bucles para filtrar por tipo, generación, Pokédex, tamaño y características de evolución.
- Los datos faltantes se comprueban con `get()` y no se interpretan como valores válidos.

### Endpoints de PokeAPI utilizados

```text
/api/v2/pokemon/?limit=200&offset=0 (paginación)
/api/v2/pokemon/{id-o-nombre}/
/api/v2/pokedex/kanto/
/api/v2/generation/2/
/api/v2/pokemon-species/{id-o-nombre}/
/api/v2/evolution-chain/{id}/
/api/v2/pokemon-habitat/?limit=200&offset=0
/api/v2/pokemon-habitat/{id}/
```

## Criterios que debes conocer para explicar la investigación

- PokeAPI representa alturas en **decímetros** y pesos en **hectogramos**.
- Para las preguntas sobre tipos y estadísticas se utiliza una variedad predeterminada por especie (`is_default = true`).
- Se considera que un Pokémon **no tiene evoluciones** cuando no tiene preevolución ni evolución posterior.
- Los Pokémon míticos también se excluyen del cálculo de la máxima velocidad no legendaria.
- Muchos hábitats no están definidos; se consideran únicamente los hábitats conocidos.
- Los datos de la API incluyen una forma especial con `weight = 0`; se explica la diferencia entre el mínimo literal y el mínimo positivo.

## Tiempo de ejecución y conexión

La **primera ejecución realiza más de mil solicitudes HTTP**, ya que dos preguntas exigen comparar todos los Pokémon registrados. Necesitas conexión a Internet, y el proceso puede tardar dependiendo de la red y de la disponibilidad de PokeAPI. La terminal muestra el progreso cada cien registros. Las siguientes ejecuciones son más rápidas gracias a la caché.

Si aparece un error HTTP o de conexión, comprueba tu Internet y vuelve a ejecutar. Las solicitudes descargadas correctamente se conservan. Para consultar información completamente nueva, elimina únicamente `.cache_pokeapi/` y vuelve a ejecutar.

## Evidencia sugerida para la entrega

Ejecuta el programa en la terminal de VS Code y toma una captura con los resultados. El archivo `resultados_generados.txt` contiene las respuestas y `respuestas.md` explica la metodología. Incluye `pokeapi_investigacion.py`, `requirements.txt`, `README.md` y `respuestas.md` en GitHub. No necesitas subir `.venv/` ni `.cache_pokeapi/`.

## Fuentes

- https://pokeapi.co/docs/v2
- https://pokeapi.co/how-tos/pokemon
- https://github.com/PokeAPI/pokeapi/tree/master/data/v2/csv
