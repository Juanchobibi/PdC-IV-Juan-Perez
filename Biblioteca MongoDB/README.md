.\.venv\Scripts\python.exe main.py# Biblioteca personal — MongoDB con Docker y PyMongo

Adaptación de la biblioteca personal de consola original (SQLite) a **MongoDB**, usando **Python y PyMongo**. Conserva las seis funcionalidades: agregar, actualizar, eliminar, listar, buscar y salir.

## 1. Archivos del proyecto

| Archivo | Función |
|---|---|
| `main.py` | Menú y entrada de datos, basado en la versión original. |
| `crud.py` | Inserciones, consultas, actualizaciones y eliminaciones con PyMongo. |
| `database.py` | Conexión a la base de datos. |
| `compose.yaml` | Levanta MongoDB dentro de Docker y conserva los datos en un volumen. |
| `requirements.txt` | Dependencias de Python. |
| `.env.example` | Ejemplo de variables de entorno (copiar a `.env`). |
| `.gitignore` | Evita subir `.env`, cachés y entornos virtuales a GitHub. |
| `README.md` | Instalación, ejecución, pruebas y resolución de errores. |

## 2. Requisitos

- Windows 10/11 con **Docker Desktop** funcionando, en modo **contenedores Linux** (WSL 2 si el entorno lo requiere).
- Python 3.10 o posterior.
- Conexión a Internet para descargar la imagen `mongo:8.0` y paquetes Python.
- No necesitas instalar MongoDB Community Server por separado en Windows.

Descarga Docker Desktop desde <https://www.docker.com/products/docker-desktop/> e inícialo. Comprueba en PowerShell:

```powershell
docker --version
docker compose version
```

## 3. Iniciar MongoDB usando Docker

Desde PowerShell, **dentro de la carpeta de este proyecto** (donde está `compose.yaml`), ejecuta:

```powershell
docker compose up -d
```

La primera ejecución descargará la imagen de MongoDB. Verifica que el contenedor está activo:

```powershell
docker compose ps
```

Para entrar a la consola de MongoDB **dentro del contenedor**:

```powershell
docker compose exec mongodb mongosh
```

Dentro de `mongosh`, prueba:

```javascript
db.adminCommand({ ping: 1 })
```

Debes obtener `ok: 1`. Sal con `exit`.

**Persistencia de datos:** `compose.yaml` crea el volumen administrado por Docker `biblioteca_datos` y enlaza el puerto `27017` únicamente a `127.0.0.1` de tu PC. El servidor está configurado **sin autenticación únicamente para prácticas locales**. No lo expongas a Internet ni lo uses como configuración de producción.

## 4. Instalar las dependencias de Python

Desde la carpeta del proyecto:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Abre `.env` y comprueba estas variables:

```dotenv
MONGO_URI=mongodb://127.0.0.1:27017/
MONGO_DB=biblioteca_personal
```

Se usa `127.0.0.1` porque **el programa Python se ejecuta en Windows** y Docker publica el puerto 27017 en el equipo anfitrión. Si ejecutaras Python dentro de otro contenedor de la misma red de Compose, la conexión sería distinta (`mongodb:27017`).

## 5. Ejecutar la aplicación

```powershell
.\.venv\Scripts\python.exe main.py
```

Aparecerá este menú:

```text
========== BIBLIOTECA PERSONAL ==========
1. Agregar nuevo libro
2. Actualizar información de un libro
3. Eliminar libro
4. Ver listado de libros
5. Buscar libros
6. Salir
==========================================
```

MongoDB crea la base `biblioteca_personal` y la colección `libros` cuando insertas el primer documento. No tienes que crearlas antes.

## 6. Ejemplo válido y estructura de los documentos

En la opción 1, introduce:

```text
Título: El principito
Autor: Antoine de Saint-Exupéry
Género: Fábula
Estado de lectura (leído/no leído): no leído
```

MongoDB almacenará un documento de tipo BSON, similar al siguiente (el `_id` real lo genera MongoDB):

```javascript
{
  _id: ObjectId("..."),
  titulo: "El principito",
  autor: "Antoine de Saint-Exupéry",
  genero: "Fábula",
  estado: "no leído"
}
```

El ID es un `ObjectId` hexadecimal de 24 caracteres, **no** un entero incremental como en SQLite. Copia el identificador mostrado al listar libros para modificarlo o eliminarlo.

## 7. Verificar los libros dentro de Docker

Primero agrega un libro en la aplicación. Después abre la consola:

```powershell
docker compose exec mongodb mongosh
```

Ejecuta:

```javascript
use biblioteca_personal
db.libros.find()
db.libros.countDocuments({})
```

También puedes conectarte desde MongoDB Compass con `mongodb://127.0.0.1:27017/` para ver los documentos gráficamente.

## 8. Pruebas de las seis opciones

| Opción | Prueba | Resultado esperado |
|---|---|---|
| 1 | Registrar el libro del ejemplo | Se añade y aparece su `_id`. |
| 4 | Listar todos | Aparece el libro registrado. |
| 2 | Copiar su ID y modificar el estado a `leído`, dejando otros campos vacíos | Solo cambia el estado. |
| 5 | Buscar por título `principito` | Aparece el libro. |
| 5 | Buscar por autor `No existe` | `No se encontraron libros.` |
| 3 | Copiar su ID y confirmar con `s` | Se elimina el documento. |
| 6 | Salir | Finaliza el programa y cierra la conexión. |

## 9. Comandos útiles de Docker

```powershell
docker compose ps             # Ver el estado del contenedor
docker compose logs mongodb   # Revisar los mensajes del servidor
docker compose stop           # Detener el contenedor conservando datos
docker compose start          # Volver a iniciarlo
docker compose down           # Eliminar contenedor y red, conservando datos
```

**Atención:** `docker compose down -v` también elimina el volumen y **borra los libros almacenados**. No utilices `-v` si quieres conservar tus datos.

## 10. Solución de errores habituales

- **`Cannot connect to the Docker daemon`**: inicia Docker Desktop y espera a que su motor esté activo.
- **`port is already allocated` / `address already in use`**: otro servicio está usando `27017`. Detén ese servicio o cambia `127.0.0.1:27017:27017` en `compose.yaml` por `127.0.0.1:27018:27017` y `MONGO_URI` por `mongodb://127.0.0.1:27018/`.
- **`ServerSelectionTimeoutError`**: verifica `docker compose ps`, el puerto publicado y la cadena de conexión en `.env`.
- **IDs inválidos**: el programa requiere un `ObjectId` de 24 caracteres hexadecimales en las opciones 2 y 3.
- **Documento mal estructurado**: el código valida los cuatro campos y restringe el estado a `leído` o `no leído`. Si un documento externo está incompleto, aparece un aviso al listarlo.
- **Sin resultados**: la búsqueda muestra `No se encontraron libros.`; no es un error de conexión.

## 11. Cómo se relacionan Docker, MongoDB y PyMongo

- **Docker** ejecuta MongoDB dentro de un contenedor, sin instalar directamente el servidor en Windows.
- **MongoDB** guarda libros como documentos en la colección `libros` de la base `biblioteca_personal`.
- **PyMongo** conecta el programa Python con MongoDB. Sustituye las consultas SQL mediante `insert_one`, `find`, `find_one`, `update_one` y `delete_one`.
- **Docker Compose** permite iniciar el servidor con un archivo de configuración reproducible; el volumen mantiene los libros aunque se detenga o elimine el contenedor.

No se utiliza `sqlite3`, MariaDB ni SQLAlchemy. Los libros de bases antiguas no se importan automáticamente.

## Documentación oficial

- Docker Desktop: <https://docs.docker.com/desktop/setup/install/windows-install/>
- MongoDB en Docker: <https://www.mongodb.com/docs/v8.0/tutorial/install-mongodb-community-with-docker/>
- PyMongo: <https://www.mongodb.com/docs/languages/python/pymongo-driver/current/>
