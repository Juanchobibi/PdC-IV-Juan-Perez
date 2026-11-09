# Módulo 2 PdC IV — Biblioteca Personal (Juan Pérez)

## Descripción del proyecto

Aplicación de consola desarrollada en Python para gestionar una biblioteca personal. Es una adaptación de la aplicación original con SQLite: ahora los datos se guardan en **MariaDB** y las operaciones se realizan con **SQLAlchemy 2.x (ORM)**.

Cada libro almacena **ID, título, autor, género y estado de lectura** (`leído` o `no leído`).

El programa permite:

1. Agregar un nuevo libro.
2. Actualizar la información de un libro (los campos en blanco no cambian).
3. Eliminar un libro con confirmación.
4. Ver el listado de libros.
5. Buscar libros por título, autor o género.
6. Salir correctamente.

## Archivos del proyecto

```text
biblioteca_mariadb/
├── main.py          # Menú e interacción con el usuario
├── database.py      # Configuración de MariaDB y sesiones
├── models.py        # Modelo ORM de la tabla libros
├── crud.py          # Operaciones con SQLAlchemy ORM
├── requirements.txt # Dependencias
├── .env.example     # Ejemplo de configuración
├── .gitignore       # Evita subir contraseñas y archivos temporales
└── README.md        # Esta guía
```

## Requisitos

- Windows 10/11 (los comandos siguientes usan PowerShell).
- Python 3.10 o superior, instalado con la opción de agregarlo al PATH.
- Servidor MariaDB en funcionamiento.
- Conexión a internet para instalar los paquetes de Python.

## 1. Instalar MariaDB en Windows

1. Descarga el instalador **MSI para Windows** desde [mariadb.org/download][Descargar MariaDB](https://mariadb.org/download/)
2. Ejecuta el instalador. Define una contraseña para el usuario administrador `root`.
3. Mantén habilitada la instalación de MariaDB como servicio de Windows y el puerto **3306**, si está disponible.
4. Abre PowerShell como administrador y verifica el nombre real del servicio:

```powershell
Get-Service *MariaDB*
```

Si el servicio aparece detenido y se llama `MariaDB`, inícialo:

```powershell
Start-Service MariaDB
```

El nombre puede variar según la versión. Utiliza el nombre mostrado por `Get-Service`.

## 2. Acceder a MariaDB y preparar la base de datos

Abre **MariaDB Client** desde el menú Inicio, o ejecuta este comando si el cliente está disponible en tu `PATH`:

```powershell
mariadb -u root -p
```

Introduce la contraseña de `root` configurada durante la instalación. Dentro de MariaDB ejecuta:

```sql
CREATE DATABASE IF NOT EXISTS biblioteca_personal
CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'biblioteca_app'@'localhost'
IDENTIFIED BY 'CAMBIA_ESTA_CONTRASENA';

GRANT SELECT, INSERT, UPDATE, DELETE, CREATE
ON biblioteca_personal.*
TO 'biblioteca_app'@'localhost';
```

**IMPORTANTE:** reemplaza `CAMBIA_ESTA_CONTRASENA` con tu contraseña real. Usa esa misma contraseña en tu archivo `.env`. Los permisos `CREATE` permiten a SQLAlchemy crear la tabla la primera vez.

La tabla `libros` se crea automáticamente mediante `Base.metadata.create_all()` cuando se inicia el programa. No es necesario escribir a mano un comando `CREATE TABLE`.

## 3. Preparar el entorno de Python

Abre PowerShell dentro de la carpeta `biblioteca_mariadb` y ejecuta:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Crea el archivo local de configuración a partir del ejemplo:

```powershell
Copy-Item .env.example .env
```

Abre `.env` con tu editor y completa los valores:

```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=biblioteca_app
DB_PASSWORD=TU_CONTRASENA_REAL
DB_NAME=biblioteca_personal
```

Si usaste otro puerto o alojas MariaDB en otra computadora, cambia `DB_PORT` o `DB_HOST` según corresponda. **No publiques `.env` en GitHub**.

SQLAlchemy se comunica con MariaDB a través del dialecto `mariadb+pymysql`. `PyMySQL` es el controlador de conexión instalado desde `requirements.txt`.

## 4. Ejecutar la aplicación

Desde la misma carpeta:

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

## 5. Pruebas de funcionamiento

Realiza las siguientes pruebas en orden. El ID de ejemplo podría ser `1`, pero debes usar el ID que muestre tu propia aplicación.

| Opción | Prueba | Resultado esperado |
|---|---|---|
| 1 | Agrega título `El principito`, autor `Antoine de Saint-Exupéry`, género `Fábula`, estado `no leído` | Muestra `Libro agregado correctamente.` |
| 4 | Lista los libros | Muestra el libro y sus datos |
| 2 | Escribe el ID anterior, deja otros campos vacíos y cambia estado a `leído` | Confirma que el libro se actualizó |
| 5 | Busca por título la palabra `principito` | Aparece el libro |
| 3 | Escribe el ID y confirma con `s` | Confirma que el libro fue eliminado |
| 6 | Selecciona Salir | Muestra `Programa finalizado.` |

### Verificar registros en MariaDB

Abre otra vez MariaDB Client e introduce:

```sql
USE biblioteca_personal;
SHOW TABLES;
DESCRIBE libros;
SELECT * FROM libros;
```

`SHOW TABLES` debe listar `libros`; `SELECT` permite comprobar los datos después de agregar o actualizar un registro. Tras eliminarlo, ya no debe aparecer. Si lo eliminaste todo, la tabla puede estar vacía, lo cual es correcto.

### Pruebas de errores controlados

- **ID inválido:** al intentar actualizar o eliminar, escribe `abc` en lugar de un número. El programa indica que el ID debe ser entero.
- **ID inexistente:** escribe un ID que no esté en el listado, como `99999`. El programa explica que no se encontró el libro.
- **Datos vacíos:** intenta dejar vacío el título al agregar. El programa lo vuelve a solicitar.
- **Estado inválido:** escribe `pendiente`. El programa solicita `leído` o `no leído`.
- **Cancelación de eliminación:** escribe `n` en la confirmación. El registro permanece intacto.
- **Conexión fallida:** detén el servicio MariaDB antes de iniciar el programa o escribe temporalmente un puerto incorrecto en `.env`. El programa muestra un mensaje de error de conexión. Restaura la configuración para continuar.

## 6. Diferencias respecto a la versión con SQLite

| Antes (SQLite) | Ahora (MariaDB + SQLAlchemy) |
|---|---|
| Archivo local `biblioteca.db` | Servidor MariaDB y base de datos `biblioteca_personal` |
| `sqlite3.connect()` | Motor de conexión con `create_engine()` |
| `cursor.execute()` con sentencias SQL | Consultas a objetos mediante el ORM |
| Tabla creada por una sentencia SQL escrita a mano | Tabla definida por la clase `Libro` |
| Credenciales no necesarias | Configuración en `.env` |

Ejemplo de inserción mediante ORM (la operación está implementada en `crud.py`):

```python
libro = Libro(titulo=titulo, autor=autor, genero=genero, estado=estado)
sesion.add(libro)
```

SQLAlchemy convierte esta operación en una inserción en MariaDB. Las transacciones se confirman al salir correctamente del bloque `sesion.begin()` y se revierten si ocurre una excepción.

## Notas

- Esta adaptación **no importa automáticamente** los registros anteriores desde `biblioteca.db`.
- Para crear la tabla de manera automática, la base de datos y el usuario MariaDB deben existir previamente.
- La aplicación atrapa errores de conexión, integridad y operaciones SQLAlchemy sin mostrar credenciales.
- `.env` debe permanecer privado. `.env.example` sí puede subirse al repositorio.
