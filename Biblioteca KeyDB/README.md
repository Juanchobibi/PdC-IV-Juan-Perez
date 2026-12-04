# Biblioteca Personal con KeyDB, redis-py y Docker

**Materia:** Programación de Computadoras IV  
**Proyecto:** Adaptación de la biblioteca personal a KeyDB (almacenamiento clave-valor en memoria).  
**Plataforma de esta guía:** Windows 10/11 + Docker Desktop + Python.

## 1. Descripción del proyecto

Aplicación de consola en Python que permite:

1. Agregar un libro (título, autor, género y estado de lectura).
2. Actualizar cualquier dato de un libro.
3. Eliminar un libro con confirmación.
4. Listar los libros registrados.
5. Buscar por título, autor o género.
6. Salir de forma controlada.

**KeyDB es la base de datos principal y se ejecuta en un contenedor de Docker.** Python se ejecuta en Windows y se comunica con KeyDB mediante la biblioteca `redis` (`redis-py`). Cada libro se almacena como una cadena JSON en una clave `libro:<id>`.

> No es necesario instalar KeyDB directamente en Windows. Docker se encarga de descargar su imagen e iniciar el servidor. Esta versión **no importa automáticamente** los libros de MongoDB, MariaDB o SQLite.

## 2. Archivos del proyecto

```text
Biblioteca_Personal_KeyDB_Docker/
├── main.py           # Menú e interacción con el usuario
├── crud.py           # Validaciones y operaciones con KeyDB
├── database.py       # Conexión de redis-py
├── compose.yaml      # Servicio KeyDB, puerto y volumen persistente
├── requirements.txt  # Dependencias de Python
├── .env.example      # Ejemplo de variables, sin contraseñas reales
├── .gitignore        # Evita subir archivos locales sensibles o temporales
└── README.md         # Instrucciones de instalación, uso y pruebas
```

Si descargas el proyecto como ZIP, **descomprímelo** antes de ejecutar los comandos. Abre la carpeta que contiene `compose.yaml` en VS Code: **Archivo > Abrir carpeta** y luego **Terminal > Nueva terminal**.

## 3. Instalar y configurar Docker Desktop en Windows (desde cero)

### 3.1. Comprobar los requisitos

- Computadora con Windows compatible con Docker Desktop (consulta las versiones exactas admitidas en la documentación oficial).
- Virtualización de hardware activada. Se puede comprobar en **Administrador de tareas > Rendimiento > CPU > Virtualización**.
- Conexión a Internet para descargar Docker Desktop y la imagen de KeyDB por primera vez.
- Para esta guía utilizaremos el motor **WSL 2** de Docker Desktop. No necesitas crear manualmente una distribución Ubuntu para ejecutar este proyecto desde PowerShell.

**Documentación oficial:** https://docs.docker.com/desktop/setup/install/windows-install/

Si la virtualización aparece como **Deshabilitada**, actívala en el BIOS/UEFI de tu equipo siguiendo las instrucciones del fabricante; después reinicia Windows.

### 3.2. Comprobar o instalar WSL 2

Abre **PowerShell como administrador** y ejecuta:

```powershell
wsl --status
```

Si WSL no está instalado, ejecuta:

```powershell
wsl --install
```

Reinicia Windows cuando te lo solicite. Para actualizar WSL, puedes ejecutar:

```powershell
wsl --update
```

Si `wsl --install` informa que ya está instalado, no necesitas repetirlo. Consulta los requisitos y soluciones de errores de WSL en https://docs.docker.com/desktop/features/wsl/.

### 3.3. Descargar e instalar Docker Desktop

1. Abre https://www.docker.com/products/docker-desktop/ y descarga **Docker Desktop para Windows** correspondiente a tu equipo.
2. Ejecuta el instalador y sigue sus instrucciones. Cuando se ofrezca, utiliza el motor **WSL 2** para contenedores Linux.
3. Reinicia Windows si el instalador lo solicita.
4. Abre **Docker Desktop** desde Inicio; completa la configuración inicial y acepta los términos que corresponda.
5. Comprueba que Docker Desktop indique que su **motor está funcionando** (por ejemplo, *Engine running*). Si el motor no inicia, revisa los pasos de WSL 2 y virtualización anteriores.

Docker Compose viene incluido con Docker Desktop; no necesitas instalarlo por separado para esta actividad.

### 3.4. Verificar que Docker está instalado

Abre una **nueva** terminal PowerShell o la terminal de VS Code y ejecuta:

```powershell
docker --version
docker compose version
```

Ambos comandos deben mostrar una versión. Para comprobar que el motor Docker también responde:

```powershell
docker info
```

Si `docker info` muestra un error de conexión al motor, inicia Docker Desktop y espera a que su motor figure como activo antes de continuar.

## 4. Instalar y comprobar Python

1. Si todavía no tienes Python 3.10 o superior, descárgalo para Windows desde https://www.python.org/downloads/windows/ e instálalo. Asegúrate de que el comando `py` o `python` funcione en PowerShell.
2. Comprueba la versión:

```powershell
py --version
```

Si Windows no reconoce `py`, prueba `python --version` y usa `python -m venv .venv` en el paso siguiente. Visual Studio Code es opcional; también puedes trabajar directamente en PowerShell.

## 5. Crear y arrancar KeyDB mediante Docker

Abre una terminal **en la carpeta del proyecto que contiene `compose.yaml`**. No hace falta activar ningún entorno virtual para los comandos de Docker.

### 5.1. Crear el contenedor

```powershell
docker compose up -d
```

La primera vez Docker descargará la imagen `eqalpha/keydb:latest`. La opción `-d` deja el contenedor en segundo plano. El archivo `compose.yaml` ya está incluido en el proyecto: no necesitas crear un contenedor manualmente desde Docker Desktop.

### 5.2. Comprobar que KeyDB esté en ejecución

```powershell
docker compose ps
```

Debes ver el servicio `keydb` iniciado. Para confirmar que responde:

```powershell
docker compose exec keydb keydb-cli ping
```

**Respuesta esperada:**

```text
PONG
```

También puedes ir a **Docker Desktop > Containers**, desplegar el proyecto y abrir el contenedor `keydb-1` para revisar sus pestañas *Logs* y *Exec*.

### 5.3. Configuración utilizada

El proyecto ya incluye el siguiente `compose.yaml`:

```yaml
services:
  keydb:
    image: eqalpha/keydb:latest
    command: ["keydb-server", "/etc/keydb/keydb.conf", "--appendonly", "yes"]
    ports:
      - "127.0.0.1:6379:6379"
    volumes:
      - keydb_data:/data
    restart: unless-stopped

volumes:
  keydb_data:
```

- **`6379`**: puerto de KeyDB.
- **`127.0.0.1`**: el puerto se publica únicamente en tu computadora, no en todas las interfaces de red.
- **`keydb_data`**: volumen que conserva los archivos de datos entre reinicios y recreaciones normales del contenedor.
- **`--appendonly yes`**: habilita persistencia en disco mediante AOF. Aunque KeyDB es un almacén principalmente en memoria, esta configuración permite recuperar datos después de reiniciar el contenedor.
- En esta **práctica local** no se configura una contraseña; no publiques el puerto de una instancia sin autenticación hacia Internet o redes no confiables.

Si el puerto `6379` ya lo usa otro servicio, modifica la línea de `compose.yaml` a:

```yaml
ports:
  - "127.0.0.1:6380:6379"
```

Y utiliza `KEYDB_PORT=6380` en `.env` (ver siguiente sección). Aplica el cambio con `docker compose up -d`.

## 6. Configurar el proyecto Python

### 6.1. Crear el entorno virtual e instalar dependencias

Desde PowerShell, dentro de la carpeta del proyecto:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

El archivo `requirements.txt` contiene:

```text
redis>=5.0,<7.0
python-dotenv>=1.0,<2.0
```

**No necesitas activar** `.venv` en PowerShell: los comandos utilizan directamente el ejecutable Python del entorno virtual. Esto evita problemas habituales con la política de ejecución de scripts de Windows.

### 6.2. Crear `.env` a partir del ejemplo

```powershell
Copy-Item .env.example .env
```

El contenido para el contenedor incluido en este proyecto debe ser:

```env
KEYDB_HOST=127.0.0.1
KEYDB_PORT=6379
KEYDB_PASSWORD=
```

Si cambiaste el puerto de Docker a `6380`, cambia también `KEYDB_PORT=6380`. Como Python se ejecuta **en Windows** y no dentro de Docker, el host correcto es `127.0.0.1`.

**Seguridad:** `.env` es configuración local y no debe subirse a GitHub. El archivo `.env.example` sí se publica porque no contiene secretos reales. Mantén `.env` incluido en `.gitignore`.

## 7. Ejecutar la aplicación

Una vez que KeyDB responda `PONG`, en la misma carpeta del proyecto ejecuta:

```powershell
.\.venv\Scripts\python.exe main.py
```

Resultado esperado:

```text
Conexión a KeyDB establecida correctamente.

========== BIBLIOTECA PERSONAL ==========
1. Agregar nuevo libro
2. Actualizar información de un libro
3. Eliminar libro
4. Ver listado de libros
5. Buscar libros
6. Salir
==========================================
```

La primera ejecución puede mostrar una biblioteca vacía; los libros se crean cuando seleccionas la opción 1.

## 8. Cómo se almacenan los libros en KeyDB

Cada libro se guarda en una clave `libro:<id>`, por ejemplo `libro:1`, mediante `SET` con un valor JSON:

```json
{
  "titulo": "Dracula",
  "autor": "Bram Stoker",
  "genero": "Terror Gotico",
  "estado": "no leído"
}
```

El ID se encuentra en el **nombre de la clave**, no dentro del JSON. Una clave auxiliar `biblioteca:contador_libros` usa `INCR` para generar IDs numéricos únicos. Si eliminas un libro, el contador no retrocede: los IDs siguientes pueden saltar números.

| Funcionalidad | Operaciones KeyDB |
| --- | --- |
| Agregar | `INCR` y `SET` |
| Consultar un libro | `GET` |
| Listar | `SCAN` y `GET` |
| Actualizar | `GET` y `SET` |
| Eliminar | `DEL` |
| Buscar | `SCAN`, `GET` y filtrado en Python |

El programa compara cadenas de texto para buscar por título, autor o género, sin instalar un módulo de índices. Es suficiente para una biblioteca personal de tamaño pequeño.

El estado de lectura acepta `leído`/`leido` y `no leído`/`no leido`, independientemente de mayúsculas, y siempre lo guarda con la tilde normalizada.

## 9. Probar las seis opciones del menú

1. **Agregar (1):** introduce `Dracula`, `Bram Stoker`, `Terror Gotico` y `no leido`. Debe indicar que el libro se agregó y mostrar su **ID numérico**.
2. **Listar (4):** comprueba que aparece el libro con los cuatro campos; anota el ID mostrado.
3. **Actualizar (2):** escribe ese ID y cambia el estado a `leido`; deja los demás campos vacíos para conservarlos.
4. **Buscar (5):** elige búsqueda por autor y escribe `stoker`. Debe encontrarse el libro.
5. **Eliminar (3):** introduce su ID y confirma con `s`; vuelve a listar y comprueba que desapareció.
6. **Salir (6):** comprueba que aparezca `Programa finalizado.`.

Validaciones incluidas en el código:

- Título, autor, género y estado son obligatorios al agregar.
- El estado debe ser leído/no leído (con o sin tilde).
- Al actualizar, dejar un campo vacío mantiene el valor anterior.
- Un ID incorrecto o inexistente no permite actualizar ni eliminar.
- Una búsqueda sin coincidencias muestra `No se encontraron libros.`.
- Una clave con JSON inválido o campos incorrectos se omite al listar y genera una advertencia.
- Cuando se pierde la conexión, el programa muestra un mensaje de error de KeyDB.

## 10. Verificar directamente los datos desde Docker / KeyDB CLI

Abre **otra terminal** en la carpeta del proyecto. Mantén al menos un libro guardado para comprobarlo:

```powershell
# Comprobar conexión
docker compose exec keydb keydb-cli ping

# Listar claves de libros
docker compose exec keydb keydb-cli --scan --pattern "libro:*"

# Consultar un libro (sustituye 1 por el ID real)
docker compose exec keydb keydb-cli --raw GET libro:1

# Ver el último ID asignado por el contador
docker compose exec keydb keydb-cli GET biblioteca:contador_libros
```

**Importante:** si ya borraste el libro `libro:1` o el primero que creaste recibió otro número, `GET libro:1` devolverá `(nil)`; eso no es un fallo. Usa la clave real indicada por `--scan`.

Alternativamente, abre **Docker Desktop > Containers > tu proyecto > contenedor KeyDB > Exec** y ejecuta:

```text
keydb-cli
PING
GET libro:1
```

El comando `--raw` muestra el JSON sin el formato de escapes utilizado normalmente por `keydb-cli`. Para listar todas las claves, utiliza preferentemente `--scan`; una única llamada a `SCAN 0` puede devolver solo parte de los resultados.

## 11. Persistencia, apagado y arranque posterior

Para detener los contenedores de este proyecto sin perder el volumen:

```powershell
docker compose down
```

Para volver a utilizar la biblioteca otro día:

1. Abre Docker Desktop y asegúrate de que su motor esté activo.
2. Abre la carpeta del proyecto en VS Code.
3. Ejecuta `docker compose up -d`.
4. Comprueba `docker compose exec keydb keydb-cli ping` (respuesta `PONG`).
5. Ejecuta `.\.venv\Scripts\python.exe main.py`.

Los libros se mantienen en el volumen `keydb_data` y los archivos AOF mientras no se elimine ese volumen.

**No ejecutes `docker compose down -v` ni elimines el volumen desde Docker Desktop si quieres conservar los libros**: la opción `-v` elimina los volúmenes nombrados del proyecto.

## 12. Solución de errores frecuentes

| Problema | Qué comprobar o hacer |
| --- | --- |
| `docker` no se reconoce | Instala Docker Desktop, ábrelo y reinicia la terminal. |
| Docker no puede iniciar el motor | Revisa WSL 2, virtualización y `docker info`. |
| `docker compose` no se reconoce | Comprueba que tienes Docker Desktop actualizado, que incluye Compose. |
| `no configuration file provided` | Ejecuta los comandos desde la carpeta donde se encuentra `compose.yaml`. |
| El contenedor se detiene o no inicia | Comprueba `docker compose ps` y `docker compose logs keydb --tail 50`. |
| `port is already allocated` | Cambia el puerto publicado a `6380` en Compose y también en `.env`. |
| Python no se conecta a KeyDB | Primero verifica `PONG`; revisa `KEYDB_HOST=127.0.0.1` y `KEYDB_PORT`. |
| `No module named 'redis'` | Instala las dependencias con `.\.venv\Scripts\python.exe -m pip install -r requirements.txt`. |
| `py` no se reconoce | Revisa Python y usa `python -m venv .venv` si corresponde. |
| No aparece el libro al hacer `GET libro:1` | Verifica la clave verdadera con `--scan`; los IDs no se reutilizan. |
| El listado avisa que un JSON está mal estructurado | Revisa la clave con `keydb-cli GET libro:<id>`; no modifiques manualmente valores JSON inválidos. |

## 13. Diferencias respecto a MongoDB

| MongoDB | KeyDB |
| --- | --- |
| Base de datos orientada a documentos | Almacén de clave-valor principalmente en memoria |
| Colección `libros` | Claves `libro:1`, `libro:2`, etc. |
| ID `ObjectId(...)` | ID numérico con `INCR` |
| `insert_one`, `find`, `update_one`, `delete_one` | `SET`, `GET`, `SCAN`, `DEL` |
| `pymongo` | `redis-py` |

MongoDB y KeyDB pueden ejecutarse simultáneamente en Docker porque normalmente usan puertos distintos (`27017` y `6379`). Sus bases de datos son independientes.

## 14. Recomendaciones para subir a GitHub

Sube estos archivos: `main.py`, `crud.py`, `database.py`, `compose.yaml`, `requirements.txt`, `.env.example`, `.gitignore` y `README.md`.

**No subas** `.env`, `.venv/`, `__pycache__/` ni las carpetas o volúmenes de datos de Docker. No incluyas contraseñas reales en `.env.example` ni en `compose.yaml`.

## 15. Referencias oficiales

- Instalación de Docker Desktop en Windows: https://docs.docker.com/desktop/setup/install/windows-install/
- Docker Desktop y WSL 2: https://docs.docker.com/desktop/features/wsl/
- Instalación de Docker Compose: https://docs.docker.com/compose/install/
- Descarga de Python: https://www.python.org/downloads/windows/
- Primeros pasos de KeyDB: https://docs.keydb.dev/docs/open-source-getting-started/
- Imagen oficial de KeyDB en Docker Hub: https://hub.docker.com/r/eqalpha/keydb
- Cliente Python `redis-py`: https://redis.io/docs/latest/develop/clients/redis-py/
