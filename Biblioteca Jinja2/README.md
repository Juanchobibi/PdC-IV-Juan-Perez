# Biblioteca Personal Web — Flask + Jinja2 + KeyDB + Docker

**Materia:** Programación de Computadoras IV  
**Actividad:** Integración explícita de Jinja2 en la biblioteca Flask + KeyDB, con herencia, variables, bucles y condicionales.  
**Entorno de esta guía:** Windows, Python y Docker Desktop.

## 1. ¿Qué hace el proyecto?

Aplicación web local para gestionar una biblioteca personal:

1. **Agregar:** formulario con título, autor, género y estado de lectura.
2. **Actualizar:** formulario con los valores actuales precargados.
3. **Eliminar:** página de confirmación generada con Jinja2 que presenta los datos del libro; solo se elimina al enviar el formulario de confirmación.
4. **Listar:** tabla de libros con ID numérico corto.
5. **Buscar:** título, autor o género, sin distinguir mayúsculas ni tildes.
6. **Cerrar:** se cierra la aplicación deteniendo el proceso Flask con `Ctrl+C`.

**Arquitectura:** el navegador abre Flask (`http://127.0.0.1:5000`); Flask utiliza **redis-py** para conectarse a **KeyDB** en Docker (`127.0.0.1:6379`). La interfaz se construye con HTML/Jinja2 y CSS.

Los datos no se guardan en Flask ni en el navegador, sino en KeyDB. Cada libro ocupa una clave `libro:<id>` y un valor serializado con JSON. `biblioteca:contador_libros` permite generar IDs consecutivos con `INCR`.

## 2. Estructura de carpetas

```text
Biblioteca_Personal_Flask_KeyDB/
├── app.py                 # Rutas Flask: listado, búsqueda, agregar, editar y eliminar
├── crud.py                # CRUD previo de KeyDB, reutilizado sin cambiar el formato
├── database.py            # Conexión con redis-py y lectura de .env
├── compose.yaml           # Contenedor KeyDB opcional para instalar desde cero
├── requirements.txt       # flask, redis y python-dotenv
├── .env.example           # Configuración de ejemplo SIN contraseñas
├── .gitignore             # Evita publicar secretos y carpetas temporales
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── formulario.html
│   └── error.html
├── static/
│   └── styles.css
└── README.md
```

## 2.1. Uso explícito de Jinja2 (objetivo de esta actividad)

La **lógica y acceso a datos** permanecen en archivos Python (`app.py`, `crud.py`, `database.py`); `app.py` entrega variables a Jinja2 por medio de `render_template(...)`. **El HTML de las tablas y formularios se escribe exclusivamente en `templates/`**, no se construye concatenando cadenas desde Python.

| Plantilla | Uso de Jinja2 |
| --- | --- |
| `base.html` | Estructura HTML, barra de navegación, estilos con `url_for`, bloques `{% block title %}` y `{% block content %}`, mensajes `get_flashed_messages(with_categories=true)` con bucle `for` y condicional `if`. |
| `index.html` | Herencia `{% extends "base.html" %}`, estadísticas `{{ total }}`, `{{ leidos }}`, `{{ pendientes }}`, tabla generada por `{% for libro in libros %}`, condicionales para estados y resultados vacíos, selector de búsqueda dinámico. |
| `formulario.html` | Una misma plantilla para agregar y editar; `modo` controla título, texto y ruta, y `datos.titulo`, `datos.autor`, etc. rellenan los campos al editar. |
| `confirmar_eliminacion.html` | Nueva página previa al borrado; muestra `{{ libro.titulo }}`, `{{ libro.autor }}`, etc. y un formulario `POST` protegido con CSRF. |
| `error.html` | Hereda de la base y presenta variables de error enviadas desde Flask. |

**Ejemplos presentes en el código:**

```jinja2
{% extends "base.html" %}
{% block content %}
  {% if libros %}
    {% for libro in libros %}
      <p>{{ libro.titulo }} — {{ libro.autor }}</p>
    {% endfor %}
  {% else %}
    <p>No hay libros disponibles.</p>
  {% endif %}
{% endblock %}
```

> Este fragmento es una explicación didáctica: la aplicación real ya utiliza una tabla con el mismo bucle y los estilos del proyecto original.

**Flujo de eliminación (nuevo):**

1. La página principal enlaza con `GET /libros/<id>/eliminar`, sin borrar nada.
2. Flask recupera el libro de KeyDB y renderiza `confirmar_eliminacion.html` con sus datos.
3. Si se pulsa **Cancelar**, se vuelve al listado sin cambios.
4. Si se pulsa **Sí, eliminar libro**, un formulario envía `POST /libros/<id>/eliminar` con token CSRF, Flask ejecuta `crud.eliminar_libro()` y utiliza `flash()` para informar el resultado.
5. `base.html` presenta el mensaje visual con `get_flashed_messages()`.

**Rutas que conserva Flask:**

| Método | Ruta | Finalidad |
| --- | --- | --- |
| GET | `/` | Listado, búsqueda y estadísticas. |
| GET / POST | `/agregar` | Mostrar formulario y guardar libro. |
| GET / POST | `/libros/<id>/editar` | Cargar datos y guardar modificación. |
| GET | `/libros/<id>/eliminar` | Mostrar la plantilla de confirmación. |
| POST | `/libros/<id>/eliminar` | Eliminar después de confirmar. |

## 3. Requisitos e instalación desde cero

Si ya tienes **Python, Docker Desktop y KeyDB funcionando**, pasa a la sección **4, opción A**. No hace falta reinstalar Docker.

### 3.1. Instalar Python

1. Descarga Python 3.10 o superior desde https://www.python.org/downloads/windows/.
2. Instálalo y comprueba en PowerShell:

```powershell
py --version
```

Si `py` no existe, comprueba `python --version`; en los comandos siguientes sustituye `py` por `python`.

### 3.2. Instalar Docker Desktop

1. Comprueba que la virtualización esté habilitada en **Administrador de tareas > Rendimiento > CPU**.
2. En PowerShell **como administrador**, comprueba WSL:

```powershell
wsl --status
```

3. Si WSL 2 no está instalado, ejecuta `wsl --install` y reinicia Windows cuando sea necesario. Puedes actualizarlo con `wsl --update`.
4. Descarga Docker Desktop desde https://www.docker.com/products/docker-desktop/ e instálalo para **contenedores Linux con motor WSL 2** (consulta los requisitos de tu versión de Windows).
5. Abre Docker Desktop y comprueba que el motor aparezca activo (*Engine running*).
6. En PowerShell ejecuta:

```powershell
docker --version
docker compose version
docker info
```

`docker info` debe poder comunicarse con el motor. Docker Desktop ya incorpora Docker Compose. Documentación: https://docs.docker.com/desktop/setup/install/windows-install/.

> **Importante:** no necesitas instalar KeyDB en Windows; Docker descarga su imagen.

## 4. Configurar KeyDB: elige UNA opción

### Opción A: reutilizar tu KeyDB anterior (RECOMENDADO)

Si conservas tu contenedor del proyecto anterior, **no ejecutes** `docker compose up -d` desde esta carpeta nueva: crearías otro contenedor que intentaría ocupar el mismo puerto `6379` y usaría un volumen de datos distinto.

1. Abre Docker Desktop y confirma que el contenedor **KeyDB** de la biblioteca de consola está en ejecución (verde).
2. En la **carpeta anterior** del proyecto de consola, comprueba:

```powershell
docker compose ps
docker compose exec keydb keydb-cli ping
```

Respuesta esperada: `PONG`.

3. Mantén ese contenedor encendido. La nueva aplicación Flask se conectará a **ese mismo servidor** usando `KEYDB_HOST=127.0.0.1` y `KEYDB_PORT=6379`.
4. **Los libros anteriores aparecerán en la web**, pues seguimos usando las claves `libro:<id>` y los mismos campos JSON. No hace falta migrar datos.

### Opción B: instalar KeyDB en Docker desde cero

Úsala si **no tienes** otro servidor o contenedor KeyDB utilizando el puerto 6379.

1. Abre una terminal de VS Code **en esta carpeta**, donde está `compose.yaml`.
2. Ejecuta:

```powershell
docker compose up -d
docker compose ps
docker compose exec keydb keydb-cli ping
```

La respuesta final debe ser `PONG`. Docker descargará la imagen `eqalpha/keydb:latest` la primera vez.

El archivo `compose.yaml` publica `127.0.0.1:6379:6379` **solo en el equipo local** y utiliza un volumen `keydb_data`, con persistencia AOF (`--appendonly yes`). Los datos permanecerán al apagar/reiniciar el contenedor normalmente.

**No ejecutes** `docker compose down -v` si deseas conservar los libros: la opción `-v` elimina los volúmenes de datos de este proyecto.

Si el puerto `6379` está ocupado, revisa si ya tienes KeyDB funcionando y utiliza la opción A. Alternativamente, configura el puerto del host como `127.0.0.1:6380:6379` en `compose.yaml` y `KEYDB_PORT=6380` en `.env`.

## 5. Configurar la aplicación Flask en Windows

Abre una terminal PowerShell en la carpeta que contiene `app.py` y ejecuta:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

No necesitas activar el entorno virtual si usas la ruta `\.venv\Scripts\python.exe`. Esto evita problemas de permisos con `Activate.ps1` en PowerShell.

Edita `.env` y deja estos valores para la conexión local normal:

```env
KEYDB_HOST=127.0.0.1
KEYDB_PORT=6379
KEYDB_PASSWORD=
FLASK_SECRET_KEY=
```

- `KEYDB_HOST`: servidor de KeyDB. `127.0.0.1` cuando Flask se ejecuta en Windows.
- `KEYDB_PORT`: puerto publicado por Docker (normalmente `6379`).
- `KEYDB_PASSWORD`: se deja vacío solo en este **entorno local de práctica** sin autenticación.
- `FLASK_SECRET_KEY`: opcional para desarrollo local, pero **recomendable** fijar una clave aleatoria privada para las cookies de mensajes y la protección de formularios. Si se deja vacío, se genera una clave temporal cada vez que arranca Flask.

Puedes generar una clave segura con:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_hex(32))"
```

Copia el valor generado en `FLASK_SECRET_KEY=` dentro de **`.env`**, nunca en `.env.example` ni en GitHub.

## 6. Ejecutar la biblioteca web

Una vez que KeyDB responda `PONG`, desde la carpeta del proyecto ejecuta:

```powershell
.\.venv\Scripts\python.exe app.py
```

Verás algo parecido a:

```text
 * Serving Flask app 'app'
 * Running on http://127.0.0.1:5000
```

Abre en el navegador **http://127.0.0.1:5000**. ¡Ya puedes usar la biblioteca sin el menú de consola!

- **Ver/buscar**: página principal `/`. Selecciona título, autor o género y pulsa **Buscar**.
- **Agregar**: botón **Agregar libro**; rellena los cuatro campos.
- **Editar**: haz clic en **Editar** junto al libro; los campos aparecen precargados.
- **Eliminar**: pulsa **Eliminar**, revisa la página de confirmación y elige **Sí, eliminar libro** o **Cancelar**.
- **Alertas**: la interfaz muestra mensajes de operaciones exitosas y errores.

Para detener Flask, vuelve a la terminal y presiona **Ctrl+C**. Puedes dejar KeyDB en ejecución para la próxima sesión.

> Esta configuración solo se sirve en `127.0.0.1`. El servidor integrado de Flask se usa para **desarrollo académico local**, no para publicar la web en Internet.

## 7. Pruebas que debes realizar

1. **Agregar un libro**: título `Dracula`, autor `Bram Stoker`, género `Terror Gótico`, estado `no leído` (si ya existe en tu KeyDB, prueba con otro título).
2. **Listar**: comprueba que aparezca su número de libro y todos sus datos.
3. **Editar**: cambia el estado de `no leído` a `leído`. Los campos restantes deben mantenerse.
4. **Buscar**: selecciona autor, escribe `Bram`, confirma que se filtra el listado; prueba una búsqueda que no tenga resultados.
5. **Duplicados**: intenta guardar otro libro con **igual título y autor** (ignorando mayúsculas y tildes); se debe mostrar un aviso sin guardar un duplicado. Puede haber libros con el mismo título y distinto autor.
6. **Campos vacíos**: intenta enviar un título vacío; el navegador y Python deben rechazarlo.
7. **Eliminar**: añade un libro temporal, pulsa Eliminar, verifica que aparezca la página con sus datos, pulsa Cancelar y comprueba que sigue existiendo; repite y pulsa Sí, eliminar libro para confirmar que desaparezca.
8. **Error de conexión**: detén **temporalmente** KeyDB, refresca la web y verifica el mensaje de error; luego inicia de nuevo el contenedor.

Los estados se guardan normalizados como `leído` y `no leído`. El `crud.py` también admite `leido` y `no leido` sin tilde si se envían desde otro cliente.

## 8. Verificar directamente los datos en KeyDB

Abre otra terminal en la carpeta del proyecto **cuyo `compose.yaml` arrancó KeyDB** (la anterior si elegiste A; la actual si elegiste B):

```powershell
docker compose exec keydb keydb-cli --scan --pattern "libro:*"
```

Ejemplo de respuesta: `libro:1`, `libro:2`.

Para ver un libro:

```powershell
docker compose exec keydb keydb-cli --raw GET libro:1
```

Resultado de ejemplo (si `libro:1` existe):

```json
{"titulo": "Dracula", "autor": "Bram Stoker", "genero": "Terror Gótico", "estado": "leído"}
```

El ID se encuentra en el nombre de la clave, no en el JSON. Si `libro:1` no existe, utiliza un ID real mostrado con `--scan`. El contador está en `biblioteca:contador_libros`.

## 9. Solución de problemas

| Error | Qué revisar |
| --- | --- |
| `docker` no se reconoce | Instala Docker Desktop y vuelve a abrir la terminal. |
| Docker Engine no funciona | Abre Docker Desktop, revisa WSL 2 y virtualización. |
| `bind: address already in use` / puerto 6379 ocupado | Probablemente tu KeyDB de consola ya está activo: reutilízalo con la opción A. |
| `Error: no configuration file provided` | Ejecuta `docker compose` desde la carpeta con `compose.yaml`. |
| `No module named flask` o `No module named redis` | Instala `requirements.txt` en `.venv` usando el mismo Python con el que ejecutas `app.py`. |
| La página web no abre | Confirma que `app.py` esté ejecutándose y abre `http://127.0.0.1:5000`, no el puerto 6379. |
| HTTP 503, KeyDB no disponible | Comprueba `PONG`, `KEYDB_HOST`, `KEYDB_PORT` y el contenedor. |
| No aparecen los libros anteriores | Comprueba que la web se conecta al **mismo contenedor y puerto** que el proyecto anterior. Un `compose up` desde una carpeta distinta crea normalmente otro volumen de datos. |
| Intento de duplicado rechazado | Un título y autor iguales ya existen; cambia el libro o edita el existente. |
| HTTP 400 por formulario caducado | Recarga el formulario y vuelve a enviarlo; revisa que las cookies del navegador estén habilitadas. |
| `port 5000 already in use` | Cierra la otra instancia de Flask que ya utilizaba ese puerto. |

## 10. Seguridad, persistencia y GitHub

- **No publiques** `.env`, `.venv/`, `__pycache__/` ni contraseñas privadas. Sí puedes publicar `.env.example` sin secretos.
- Los formularios POST (incluido el de confirmación de eliminación) tienen una protección básica mediante token CSRF; Flask firma la cookie de sesión con `FLASK_SECRET_KEY`.
- Docker solo publica KeyDB en `127.0.0.1`. No expongas un KeyDB sin autenticación a Internet ni a una red pública.
- Los libros persisten en KeyDB por el volumen de Docker y la opción AOF del `compose.yaml` incluido.
- Para detener un contenedor creado con este `compose.yaml` sin eliminar sus datos, ejecuta `docker compose down` **desde su carpeta**, y luego `docker compose up -d` cuando lo necesites.
- La detección de duplicados de esta práctica consulta los libros actuales y es apropiada para una biblioteca pequeña de un solo usuario; no es un mecanismo de unicidad atómica para sistemas con muchas escrituras simultáneas.
- `app.py` usa el servidor integrado de Flask, adecuado para aprendizaje en local. Si se publica en Internet, serían necesarias medidas adicionales de autenticación, despliegue y seguridad.

## 11. Diferencias respecto a la versión de consola

| Versión de consola | Versión web |
| --- | --- |
| `main.py` con menú de 6 opciones | `app.py` con rutas HTTP, formularios y `render_template()` |
| `input()` y `print()` | Plantillas HTML/Jinja2 y mensajes `flash()` |
| Selección mediante número escrito | Botones **Editar** y **Eliminar** con ID interno |
| Búsqueda desde menú | Barra de búsqueda y filtro web |
| `crud.py` y `database.py` | Los **mismos** archivos y las mismas claves KeyDB |

## 12. Referencias oficiales

- Flask (guía inicial): https://flask.palletsprojects.com/en/stable/quickstart/
- Flask (plantillas Jinja2): https://flask.palletsprojects.com/en/stable/tutorial/templates/
- Docker Desktop Windows: https://docs.docker.com/desktop/setup/install/windows-install/
- Docker Compose: https://docs.docker.com/compose/install/
- KeyDB: https://docs.keydb.dev/docs/open-source-getting-started/
- Imagen KeyDB para Docker: https://hub.docker.com/r/eqalpha/keydb
- Cliente Python redis-py: https://redis.io/docs/latest/develop/clients/redis-py/

## 13. Documentación sobre Jinja2 y Flask

- Plantillas Flask: https://flask.palletsprojects.com/en/stable/templating/
- Herencia de plantillas: https://flask.palletsprojects.com/en/stable/patterns/templateinheritance/
- Sintaxis Jinja2 (`extends`, `block`, `for`, `if`): https://jinja.palletsprojects.com/en/stable/templates/

Esta entrega conserva las mismas claves `libro:<id>` y el mismo JSON de la biblioteca KeyDB anterior. No es necesario migrar datos ni reinstalar Docker si ya hay un contenedor KeyDB activo en `127.0.0.1:6379`.
