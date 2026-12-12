# Biblioteca Personal — API REST + Flask + KeyDB

**Programación de Computadoras IV — Proyecto de API RESTful.**

Esta versión separa la biblioteca en dos aplicaciones independientes: una **API REST Flask** que gestiona libros en **KeyDB** y un **cliente web Flask + Jinja2** que obtiene y modifica todos los libros usando solicitudes HTTP con **`requests`**. 

## 1. Requisitos previos

- Windows 10/11 con virtualización habilitada, cuando corresponda, y **Docker Desktop con contenedores Linux**. Para comprobar WSL 2, usa `wsl --status` en PowerShell; si es necesario, consulta la guía oficial de Docker Desktop.
- Conexión a Internet para descargar las imágenes y dependencias la primera vez.
- **VS Code** o un editor de texto.
- **Python 3** solo para ejecutar las pruebas automatizadas fuera de Docker (es opcional para iniciar la aplicación).

**Instalación desde cero en Windows:**

1. Descarga e instala Docker Desktop: https://www.docker.com/products/docker-desktop/ .
2. Si Docker solicita WSL 2 o reiniciar Windows, sigue el instalador. Si WSL no está instalado, en una terminal administrativa puedes usar `wsl --install` y reiniciar cuando corresponda.
3. Abre Docker Desktop y confirma que indique que el motor está ejecutándose.
4. Abre en VS Code **la carpeta raíz de este proyecto**, donde está `compose.yaml`.
5. En PowerShell, comprueba:

   ```powershell
   docker --version
   docker compose version
   ```

Si tienes contenedores de ejercicios anteriores usando los puertos **5000, 6379, 8000 o 8025**, detenlos primero. **No elimines volúmenes de bases de datos.**

## 2. Organización de los archivos

```text
Biblioteca_API_REST_Flask_KeyDB_Para_GitHub/
├── api/
│   ├── __init__.py
│   ├── app.py                  # Endpoints REST y respuestas JSON
│   ├── crud.py                 # CRUD en KeyDB (GET, SET, SCAN, DEL)
│   └── database.py             # Conexión a KeyDB
├── web/
│   ├── __init__.py
│   ├── app.py                  # Rutas del cliente Flask
│   ├── api_client.py           # Llamadas HTTP con requests
│   ├── templates/             # base, index, formulario, confirmación y error
│   └── static/styles.css      # Diseño de la biblioteca
├── notifications/
│   ├── __init__.py
│   ├── celery_app.py           # Configuración de Celery
│   └── tareas.py               # Correos de confirmación
├── deploy/nginx.conf          # Proxy para Flask web y API
├── tests/test_rest_y_web.py   # Pruebas unitarias simuladas
├── compose.yaml
├── Dockerfile
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── .gitignore
├── .dockerignore
└── README.md
```

**Separación obligatoria:** la interfaz `web/` **no accede directamente a KeyDB**. Su único acceso a los libros es `web/api_client.py`, que usa `requests` para hablar con `api/`. La API sí utiliza `redis-py` y guarda libros como JSON con claves `libro:<id>`.

## 3. Configurar las variables de entorno

En PowerShell, desde la carpeta donde está `compose.yaml`:

```powershell
Copy-Item .env.example .env
```

Si ya existe `.env`, **no lo sobrescribas**. Abre `.env` y cambia `FLASK_SECRET_KEY` por una cadena aleatoria larga. Puedes generar una con Python si está instalado:

```powershell
py -c "import secrets; print(secrets.token_hex(32))"
```

Variables importantes:

| Variable | Uso |
|---|---|
| `FLASK_SECRET_KEY` | Firma sesiones y los tokens de los formularios Flask. |
| `API_BASE_URL` | URL que usa el cliente web. Compose la fija internamente a `http://api:8000`. |
| `KEYDB_HOST`, `KEYDB_PORT`, `KEYDB_PASSWORD` | Conexión de la API a KeyDB. Compose configura `keydb:6379`. |
| `CELERY_BROKER_URL` | Cola de tareas Celery: `redis://keydb:6379/1` dentro de Docker. |
| `MAIL_SERVER`, `MAIL_PORT` | Correo de pruebas con `mailpit:1025` dentro de Docker. |
| `NOTIFICATION_EMAIL` | Destinatario de los mensajes. Puede ser `estudiante@example.test` en Mailpit. |
| `KEYDB_VOLUME_NAME` | Opcional: nombre del volumen existente para recuperar libros anteriores. |

**Importante:** `.env` se mantiene privado y está excluido mediante `.gitignore` y `.dockerignore`. **Solo `.env.example` se sube a GitHub**, sin contraseñas reales. En este ejercicio Mailpit captura mensajes localmente; no los entrega a un buzón personal.

## 4. Levantar los seis servicios con Docker

Con Docker Desktop abierto, ejecuta:

```powershell
docker compose config --services
docker compose up -d --build
docker compose ps
```

Deben figurar **`keydb`, `mailpit`, `api`, `web`, `worker` y `nginx`**. A continuación, comprueba el almacenamiento:

```powershell
docker compose exec keydb keydb-cli ping
```

El resultado esperado es `PONG`.

Servicios y direcciones:

| Servicio | Función | Dirección en tu PC |
|---|---|---|
| `nginx` | Acceso web y proxy inverso | `http://localhost:5000/` |
| `api` | API REST directa, para pruebas | `http://localhost:8000/books` |
| `web` | Cliente Flask/Jinja2 (interno) | Acceder por Nginx en puerto 5000 |
| `keydb` | Libros JSON y cola Celery | Puerto local `6379` |
| `worker` | Envía los correos asíncronamente | Sin página web propia |
| `mailpit` | Bandeja de mensajes de prueba | `http://localhost:8025/` |

**Abrir las páginas desde VS Code (PowerShell):**

```powershell
Start-Process "http://localhost:5000/"
Start-Process "http://localhost:8000/books"
Start-Process "http://localhost:5000/api/books"
Start-Process "http://localhost:8025/"
```

Las dos URL `/books` (directa y mediante `/api/` de Nginx) deben mostrar el mismo JSON. Si aparece `{"books":[],"total":0}`, **no es un error**: la biblioteca de ese volumen todavía no tiene libros.

## 5. Arquitectura y funcionamiento

```text
Navegador -> Nginx (:5000) -> web (Flask + Jinja2)
                                      |
                              requests HTTP
                                      v
                                API Flask (:8000)
                                      |
                               redis-py / JSON
                                      v
                                   KeyDB
                                      |
                 broker DB 1 -> Celery worker -> SMTP Mailpit

También: Nginx /api/books -> API /books
```

La API recibe `GET`, `POST`, `PUT` y `DELETE` y produce JSON con códigos HTTP. Flask web recibe la respuesta, crea las páginas con Jinja2 y muestra alertas visuales. **Solo la API lee o escribe libros en KeyDB.**

## 6. Endpoints REST y códigos HTTP

| Método | Ruta | Función | Éxito |
|---|---|---|---|
| GET | `/books` | Listar (opcional: `?campo=autor&q=bram`) | 200 |
| GET | `/books/<id>` | Obtener libro por ID | 200 |
| POST | `/books` | Crear un libro | 201 + encabezado `Location` |
| PUT | `/books/<id>` | Actualizar los datos | 200 |
| DELETE | `/books/<id>` | Eliminar un libro | 200 |
| GET | `/health` | Comprobar API y KeyDB | 200 |

**Errores que devuelve la API (JSON):** `400` (datos incorrectos), `404` (ID inexistente), `409` (duplicado título + autor), `503` (fallo de KeyDB) y `500` (error inesperado). Los filtros admitidos en `/books` son `titulo`, `autor` y `genero`.

**Ejemplo del cuerpo JSON** de POST/PUT:

```json
{"titulo":"Dracula","autor":"Bram Stoker","genero":"Terror","estado":"no leido"}
```

La API acepta `leido`/`leído` y `no leido`/`no leído`; en KeyDB normaliza las tildes. Cada libro ocupa una clave `libro:<id>` y se puede consultar usando su ID numérico.

### Ejemplo de solicitudes desde PowerShell

```powershell
# Listar
Invoke-RestMethod -Uri "http://localhost:8000/books" -Method Get

# Crear libro y guardar el ID devuelto
$datos = @{ titulo="Dracula"; autor="Bram Stoker"; genero="Terror"; estado="no leido" } | ConvertTo-Json
$creado = Invoke-RestMethod -Uri "http://localhost:8000/books" -Method Post -ContentType "application/json; charset=utf-8" -Body ([System.Text.Encoding]::UTF8.GetBytes($datos))
$id = $creado.book.id

# Consultar libro existente
Invoke-RestMethod -Uri "http://localhost:8000/books/$id" -Method Get

# Actualizar
$cambios = @{ titulo="Dracula"; autor="Bram Stoker"; genero="Terror gótico"; estado="leido" } | ConvertTo-Json
Invoke-RestMethod -Uri "http://localhost:8000/books/$id" -Method Put -ContentType "application/json; charset=utf-8" -Body ([System.Text.Encoding]::UTF8.GetBytes($cambios))

# Eliminar solo cuando ya hayas probado el resto
Invoke-RestMethod -Uri "http://localhost:8000/books/$id" -Method Delete
```

**Nota:** si ya existe el libro de ejemplo, el POST devolverá `409` por duplicado; utiliza otro título o autor para probar. Para un ID inexistente, espera `404`.

## 7. Probar la aplicación web y los correos

1. Entra a `http://localhost:5000/` y agrega un libro mediante el formulario.
2. Comprueba que se ve en el listado y en `http://localhost:8000/books` (misma información que en `http://localhost:5000/api/books`).
3. Busca por título, autor o género.
4. Edita su información, comprueba que `PUT` se refleja en la API y que acepta estados con o sin tilde.
5. Pulsa **Eliminar**: antes del DELETE aparece una página Jinja2 de confirmación. **Cancelar** debe conservar el libro.
6. Confirma la eliminación: el libro desaparece de la web y del JSON.
7. Abre **Mailpit** (`http://localhost:8025/`) y comprueba los mensajes de agregar/eliminar generados por Celery.

Los mensajes de Mailpit son **de prueba**. No necesitas proporcionar una contraseña personal para esta práctica.

## 8. Pruebas automatizadas (opcionales)

Si deseas ejecutar pruebas de los endpoints y la interfaz sin usar KeyDB real:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Las pruebas reemplazan la base por un KeyDB simulado y la comunicación HTTP por un transporte de pruebas. **No sustituyen** a la comprobación real con Docker.

## 9. Guardar datos y reutilizar volúmenes anteriores

La configuración usa el volumen nombrado `biblioteca_rest_keydb_data` por defecto. Si quieres reutilizar libros de versiones anteriores, consulta primero:

```powershell
docker volume ls
```

En `.env`, puedes configurar `KEYDB_VOLUME_NAME` con el nombre **real** de un volumen anterior, después de detener el contenedor que lo esté utilizando. No renombres ni elimines un volumen sin comprobar qué datos contiene.

Para detener y volver a iniciar sin eliminar los volúmenes:

```powershell
docker compose down
docker compose up -d
```

**No ejecutes `docker compose down -v` ni `docker volume prune`** si necesitas conservar los libros. Docker Compose permite la comunicación entre los servicios por nombre, dentro de su red predeterminada, y un volumen nombrado mantiene los datos aunque se elimine el contenedor.

## 10. Solución de problemas

| Síntoma | Comprobación o solución |
|---|---|
| `localhost:8000` rechaza conexión | `docker compose ps -a` y `docker compose logs --tail=60 api`; confirma que estás en la carpeta REST, no en un proyecto anterior. |
| `GET /books` devuelve `503` con KeyDB no disponible | Ejecuta `docker compose exec keydb keydb-cli ping` y verifica DNS desde API: `docker compose exec api python -c "import socket; print(socket.gethostbyname('keydb'))"`. |
| `Error -2 connecting to keydb:6379 / Name or service not known` | Es un fallo de resolución entre contenedores. Verifica que `api` y `keydb` pertenezcan al mismo proyecto; si hace falta, ejecuta `docker compose down` y `docker compose up -d --build` (**sin `-v`**). |
| `404` en `/api/books` pero funciona `/books` | Comprueba que el puerto 5000 corresponde al contenedor Nginx **de esta actividad**: `docker ps --format "table {{.Names}}\t{{.Ports}}"`; revisa `deploy/nginx.conf`. |
| La biblioteca se ve vacía | `{"books":[],"total":0}` es válido. Confirma el volumen `KEYDB_VOLUME_NAME` que está usando Compose. |
| Fallo 500 en Flask | `docker compose logs --tail=100 web`; verifica que estén los cinco HTML en `web/templates/` y `styles.css` en `web/static/`. |
| Los correos no llegan a Mailpit | `docker compose logs --tail=80 worker`; verifica el contexto Flask-Mail dentro de `notifications/tareas.py` y `MAIL_SERVER=mailpit`. |
| Otro servicio ocupa 5000/6379/8000/8025 | Detén los contenedores del proyecto anterior, no sus volúmenes. |
| Nginx devuelve 502 | `docker compose logs --tail=50 nginx web api` y `docker compose ps`. |


## 11. Consideraciones de producción

El cliente Flask y la API se ejecutan mediante **Gunicorn**, y **Nginx** ofrece el acceso web/proxy. Esto demuestra compatibilidad básica con su uso en despliegues. **La configuración entregada es de desarrollo local**, limitada a `127.0.0.1`: no tiene endurecimiento suficiente para exponerla a Internet. Para producción harían falta HTTPS, control de acceso, secretos protegidos y medidas de seguridad adicionales.

## Fuentes oficiales

- Docker Desktop Windows: https://docs.docker.com/desktop/setup/install/windows-install/
- Docker Compose / servicios y redes: https://docs.docker.com/compose/how-tos/networking/
- Volúmenes: https://docs.docker.com/reference/compose-file/volumes/
- Flask: https://flask.palletsprojects.com/
- Requests: https://requests.readthedocs.io/
- KeyDB: https://docs.keydb.dev/
- Celery: https://docs.celeryq.dev/
- Nginx: https://nginx.org/
