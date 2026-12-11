# Biblioteca Personal Web — Flask, Jinja2, Celery y KeyDB

Proyecto de la asignatura **Programación de Computadoras IV**. Evolución de la biblioteca de consola y de la versión Flask + Jinja2: se conserva la gestión de libros mediante KeyDB, pero ahora **agregar y eliminar un libro encola un correo de confirmación para que lo envíe un trabajador Celery** sin bloquear la respuesta web.

## 1. ¿Qué incluye?

- Agregar, consultar, editar, eliminar (con pantalla de confirmación) y buscar libros por título, autor o género.
- Formularios con validaciones de campos vacíos, estado de lectura (`leido` / `leído`) y títulos/autores duplicados.
- HTML con Jinja2 (`extends`, `block`, `for`, `if`), CSS propio, alertas con `flash()` y protección CSRF básica.
- Libros guardados como JSON con claves `libro:<id>` en KeyDB, mediante **redis-py**.
- **Celery** y **KeyDB como broker** para enviar un correo al agregar o eliminar un libro.
- **Flask-Mail** para enviar por SMTP desde el proceso trabajador, no desde el proceso web.
- Correos personalizados para las altas y eliminaciones, con título y autor del libro.
- **Mailpit** para recibir y ver correos de prueba en el navegador, **sin enviar mensajes a Internet**.
- **Gunicorn** para ejecutar Flask en el contenedor Linux, con un Nginx de demostración opcional.

### ¿Por qué Docker?

Celery no tiene soporte oficial completo para Windows. Por eso, en esta entrega **Flask/Gunicorn, Celery, KeyDB y Mailpit se ejecutan en contenedores Linux** administrados por Docker Desktop. Solo necesitas abrir el navegador en Windows.

### Flujo asíncrono

```text
Navegador -> Flask/Gunicorn -> KeyDB (libro:1, libro:2, ...)
                         |
                         +--> Celery (encola tarea en KeyDB, base 1)
                                      |
                                      v
                               Worker Celery
                                      |
                                      v
                               Flask-Mail / SMTP
                                      |
                                      v
                         Mailpit (pruebas) / SMTP real
```

Flask responde sin esperar a que termine la conexión SMTP. Si la acción sobre el libro se guardó pero el broker no acepta la tarea, se muestra una advertencia sin deshacer el cambio. Si el trabajador tiene problemas de SMTP, registra el error y reintenta; poner una tarea en cola **no garantiza la entrega final** del correo.

## 2. Estructura del proyecto

Para mantener la carpeta principal limpia, el código y las plantillas están agrupados dentro de `src/` y la configuración del proxy opcional dentro de `deploy/`.

```text
Biblioteca_Flask_Celery_KeyDB_Organizada/
├── src/
│   ├── __init__.py
│   ├── app.py                       # Rutas Flask
│   ├── crud.py                      # Gestión de libros en KeyDB
│   ├── database.py                  # Conexión a KeyDB
│   ├── celery_app.py                # Broker y configuración Celery
│   ├── tareas.py                    # Correos asíncronos
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── formulario.html
│   │   ├── confirmar_eliminacion.html
│   │   └── error.html
│   └── static/
│       └── styles.css
├── deploy/
│   └── nginx.conf                  # Proxy opcional
├── compose.yaml                    # Servicios Docker
├── Dockerfile                      # Imagen de Flask y Celery
├── requirements.txt                # Dependencias
├── README.md                       # Guía
├── .env.example                    # Variables de ejemplo
├── .gitignore
└── .dockerignore
```

**Importante:** esta distribución ya incluye los cambios necesarios de importación y ejecución. Para utilizarla, copia el **proyecto organizado completo**, no muevas solamente algunos archivos dentro del proyecto anterior. Flask buscará las plantillas automáticamente en `src/templates/` porque el módulo principal está en `src/app.py`.

## 3. Requisitos previos (Windows)

1. Instala **Docker Desktop** desde https://www.docker.com/products/docker-desktop/ y comprueba que la virtualización esté habilitada en Windows.
2. Si Docker lo solicita, habilita **WSL 2** siguiendo la documentación oficial: https://docs.docker.com/desktop/setup/install/windows-install/ . Desde PowerShell como administrador puede ser necesario ejecutar `wsl --install` y reiniciar Windows.
3. Abre Docker Desktop, espera a que indique que el motor está funcionando y verifica en PowerShell:

   ```powershell
   docker --version
   docker compose version
   docker info
   ```

4. Descarga/descomprime este proyecto y abre su carpeta (la que contiene `compose.yaml`) en VS Code.

**No necesitas instalar KeyDB, Celery, Gunicorn, Nginx ni Python dentro de Windows** para usar el modo principal de Docker. Todo se instala en los contenedores. Python local solo es opcional para editar/probar código o generar una clave secreta.

## 4. Configurar `.env` (obligatorio)

En PowerShell, dentro de la carpeta del proyecto:

```powershell
Copy-Item .env.example .env
```

Abre `.env` y cambia por una cadena aleatoria **`FLASK_SECRET_KEY`**. Para generar una clave si tienes Python instalado:

```powershell
py -c "import secrets; print(secrets.token_hex(32))"
```

Copia el resultado en `FLASK_SECRET_KEY=`. **No publiques `.env` en GitHub.** El archivo `.env.example` no debe incluir contraseñas reales.

El ejemplo contiene:

```env
KEYDB_HOST=127.0.0.1
KEYDB_PORT=6379
KEYDB_PASSWORD=
FLASK_SECRET_KEY=CAMBIA_ESTE_VALOR_POR_UN_SECRETO_GENERADO
CELERY_BROKER_URL=redis://127.0.0.1:6379/1
NOTIFICATION_EMAIL=estudiante@example.test
MAIL_SERVER=mailpit
MAIL_PORT=1025
MAIL_USERNAME=
MAIL_PASSWORD=
MAIL_USE_TLS=false
MAIL_USE_SSL=false
MAIL_DEFAULT_SENDER=biblioteca@example.test
```

`NOTIFICATION_EMAIL` es el destinatario fijo de esta biblioteca personal; el proyecto no tiene cuentas de usuario. Con Mailpit puedes utilizar `estudiante@example.test` para simular el envío. **Mailpit guarda una copia de los mensajes de prueba, pero no envía correos reales a Gmail u Outlook**.

**Nota sobre direcciones:** dentro de Compose, el servicio web y el trabajador reciben `KEYDB_HOST=keydb` y `CELERY_BROKER_URL=redis://keydb:6379/1` automáticamente. La URI de `.env` con `127.0.0.1` es útil si ejecutas el código Python directamente desde el equipo Windows. La base `0` guarda libros; Celery usa la base `1` del mismo servidor KeyDB para separar los mensajes de las claves `libro:*`.

## 5. Importante si ya tenías KeyDB de la tarea anterior

En las tareas anteriores ejecutabas un contenedor KeyDB que probablemente sigue usando el puerto `6379`. **No pueden iniciarse simultáneamente dos contenedores que publiquen `127.0.0.1:6379`.**

- **Opción simple para comenzar una instalación independiente:** detén el contenedor KeyDB anterior desde Docker Desktop (**Stop**, no **Delete**) y luego inicia este proyecto. Se creará un volumen nuevo `biblioteca_celery_keydb_data`; no se borrará el anterior, pero los libros antiguos no aparecerán automáticamente.
- **Para conservar los libros anteriores:** antes de arrancar el proyecto nuevo, identifica el **nombre real del volumen de datos** conectado a `/data` en el contenedor anterior (Docker Desktop → contenedor KeyDB → Inspect / Mounts, o Docker Desktop → Volumes). Detén el contenedor anterior, pero **no lo elimines con sus volúmenes**. Agrega al `.env` nuevo una línea con ese nombre exacto, por ejemplo:

  ```env
  KEYDB_VOLUME_NAME=nombre_real_del_volumen_anterior
  ```

  La sección `volumes` de `compose.yaml` usará ese mismo volumen y conservará los documentos `libro:<id>`. El volumen debe contener datos compatibles de KeyDB y estar fuera de uso por el contenedor anterior. **No inventes el nombre:** compruébalo en Docker Desktop antes de iniciar. `docker compose down -v` puede borrar datos: **no lo uses** si deseas conservar libros.

- **Si vas a trabajar en la misma carpeta del proyecto Flask Jinja2 anterior:** puedes hacer una copia de seguridad y reemplazar allí los archivos de esta versión, manteniendo la identidad de Compose. Aun así, revisa que no cambie la configuración del volumen.

## 6. Levantar el sistema completo con Docker

**Nota sobre esta versión ordenada:** Docker Compose inicia Gunicorn desde `src.app:app` y Celery desde `src.celery_app:celery_app`. No necesitas ejecutar manualmente `python src/app.py`; utiliza los comandos Docker que aparecen a continuación.


Con Docker Desktop abierto y el puerto `6379` disponible:

```powershell
docker compose up -d --build
```

Se construirán y ejecutarán estos servicios:

| Servicio | Uso | Acceso |
|---|---|---|
| `keydb` | Guarda libros y cola de mensajes | `127.0.0.1:6379` |
| `web` | Flask bajo Gunicorn | http://127.0.0.1:5000 |
| `worker` | Ejecuta tareas Celery | Sin puerto público |
| `mailpit` | Captura correos de prueba | http://127.0.0.1:8025 |
| `nginx` | Proxy de prueba (opcional) | http://127.0.0.1:8080 |

Verifica:

```powershell
docker compose ps
docker compose exec keydb keydb-cli ping
docker compose logs --tail=30 worker
```

La salida esperada de `ping` es `PONG`. El worker debería mostrar que está conectado a un broker Redis/KeyDB y que recibe tareas de la cola `correos`.

## 7. Probar las notificaciones (sin correo real)

1. Abre la biblioteca: **http://127.0.0.1:5000**.
2. En otra pestaña abre la bandeja de pruebas de Mailpit: **http://127.0.0.1:8025**.
3. En la biblioteca, **agrega** un libro nuevo, por ejemplo:
   - Título: `Dracula`
   - Autor: `Bram Stoker`
   - Género: `Terror Gótico`
   - Estado: `no leído`
4. Verás un mensaje indicando que se agregó el libro y otro que indica que el correo **se puso en cola**.
5. En Mailpit debe aparecer un correo con el título y el autor del libro. Abre el mensaje para comprobar su contenido dinámico.
6. En la biblioteca, pulsa **Eliminar** para ese libro, confirma en la página Jinja2 y revisa el **segundo correo** en Mailpit.
7. Comprueba que editar y buscar siguen funcionando. La actividad solo exige correos por **agregar y eliminar**, no por editar.

Para verificar que el envío es **realmente asíncrono**, puedes detener el trabajador, agregar un libro y reiniciar el trabajador:

```powershell
docker compose stop worker
# Agrega un libro desde la web; el cambio se guarda, pero el correo queda en cola.
docker compose start worker
```

Después de reiniciar, la tarea pendiente debería procesarse y aparecer en Mailpit. Puedes ver los registros:

```powershell
docker compose logs --tail=80 worker
```

La verificación con Mailpit demuestra entrega al SMTP local de pruebas, **no entrega a una bandeja de correo real**.

## 8. Cambiar los textos de los correos y el pie de página

Los correos se redactan en `src/tareas.py`, dentro de `enviar_confirmacion()`. El asunto y el cuerpo son distintos según se agregue o elimine un libro, y utilizan el título y el autor reales. Los mensajes son breves y terminan con la firma `Biblioteca Personal`; no incluyen frases técnicas sobre Flask o Celery.

Para cambiar su redacción, modifica únicamente las variables `asunto` y `cuerpo` de los casos `agregado` y `eliminado`. Mantén los parámetros de la tarea y el bloque `with correo_app.app_context():` que envuelve tanto `Message(...)` como `mail.send(mensaje)`. **Flask-Mail necesita ese contexto también durante la creación del mensaje**; de otro modo el worker falla con `Working outside of application context`.

El pie de página está en `src/templates/base.html` y muestra solamente **Biblioteca Personal · Proyecto Flask**. Su estilo se controla en `src/static/styles.css`.

Tras modificar los correos o el pie de página, guarda los archivos y reconstruye los contenedores involucrados:

```powershell
docker compose up -d --build web worker
```

La nueva redacción solo se aplicará a correos generados después del cambio; Mailpit conserva los mensajes antiguos.

## 9. Enviar correos reales (opcional)

Para utilizar un proveedor SMTP real, sustituye en `.env` los valores de Mailpit por los que proporciona ese proveedor:

```env
NOTIFICATION_EMAIL=tu_correo@dominio.com
MAIL_SERVER=smtp.proveedor.com
MAIL_PORT=587
MAIL_USERNAME=usuario_autorizado
MAIL_PASSWORD=contraseña_o_clave_de_aplicación
MAIL_USE_TLS=true
MAIL_USE_SSL=false
MAIL_DEFAULT_SENDER=usuario_autorizado@dominio.com
```

Es **un ejemplo**, no una configuración válida para todos los proveedores. El servidor, puerto, remitente, TLS y tipo de credencial dependen del servicio SMTP. No publiques las credenciales en GitHub. Reinicia el trabajador para cargar los cambios:

```powershell
docker compose up -d --force-recreate worker
```

**Errores SMTP:** el worker reintenta automáticamente algunos fallos temporales de conexión y registra los errores en `docker compose logs worker`. Si un proveedor rechaza permanentemente las credenciales, revisa su política y los logs; la biblioteca seguirá permitiendo operaciones CRUD.

## 10. Gunicorn y Nginx (compatibilidad solicitada)

En el servicio `web`, Flask ya se ejecuta con Gunicorn dentro del contenedor Linux:

```text
gunicorn -w 2 -b 0.0.0.0:5000 src.app:app
```

Para comprobar el proxy Nginx de demostración, inicia el perfil opcional:

```powershell
docker compose --profile proxy up -d --build
```

Luego visita **http://127.0.0.1:8080**. El archivo `deploy/nginx.conf` envía las solicitudes a `web:5000`, y Gunicorn ejecuta la misma app Flask. El worker Celery permanece en otro servicio y no depende de que la web use Gunicorn o Nginx.

Esta configuración ilustra la **compatibilidad de funcionamiento**, pero no es un despliegue público endurecido: antes de publicar en Internet tendrías que configurar HTTPS, autenticación, reglas de red, controles de acceso y un SMTP apropiado.

## 11. Errores frecuentes

| Problema | Qué revisar |
|---|---|
| `port is already allocated` en 6379 | Detén el KeyDB de la actividad anterior, sin eliminar su volumen. |
| No abre http://127.0.0.1:5000 | `docker compose ps` y `docker compose logs --tail=50 web`. |
| No aparece el correo en Mailpit | `docker compose ps worker mailpit` y `docker compose logs --tail=100 worker`. |
| Libro guardado pero no pudo ponerse el correo en cola | Comprueba que KeyDB esté activo y que `CELERY_BROKER_URL` apunte a la base `1`. |
| El correo queda en cola indefinidamente | Inicia `worker`; comprueba que está escuchando la cola `correos`. |
| Error SMTP | Verifica `MAIL_SERVER`, puerto, TLS y credenciales en `.env`, luego recrea el worker. |
| `Working outside of application context` en `src/tareas.py` | Revisa que tanto `Message(...)` como `mail.send(...)` estén dentro de `with correo_app.app_context():`; reconstruye `worker`. |
| `SyntaxError: return outside function` | Corrige la indentación: el `return` debe estar dentro de `enviar_confirmacion()` y fuera del bloque `with`. |
| `Formulario caducado o inválido` | Actualiza la página; utiliza una `FLASK_SECRET_KEY` estable entre reinicios y workers. |
| No aparecen libros antiguos | Comprueba el `KEYDB_VOLUME_NAME` y el volumen usado por el contenedor anterior. |
| `docker` no se reconoce | Instala o inicia Docker Desktop, reabre PowerShell y prueba `docker info`. |

Para detener los servicios sin borrar los datos:

```powershell
docker compose down
```

**Nunca uses `docker compose down -v`** si deseas conservar la biblioteca; `-v` elimina volúmenes definidos por Compose.

## 12. Dependencias

Las dependencias se instalan automáticamente en la imagen del `Dockerfile` con `requirements.txt`:

- `Flask`: rutas y plantillas Jinja2.
- `Flask-Mail`: mensajes SMTP.
- `Celery`: tareas en segundo plano.
- `redis`: acceso a KeyDB y transporte Redis para Celery.
- `python-dotenv`: variables en `.env`.
- `gunicorn`: servidor de aplicación para Linux.

El servicio Nginx usa su propia imagen Docker; Mailpit también.

## 13. Seguridad y limitaciones académicas

- La práctica no tiene autenticación de usuarios: `NOTIFICATION_EMAIL` es un único destinatario configurado en el servidor. Para múltiples usuarios reales sería necesario crear cuentas y gestionar preferencias de notificación.
- Las conexiones locales de prueba se restringen a `127.0.0.1`; KeyDB sin contraseña **no debe exponerse a Internet**.
- No se deben subir `.env`, `.venv/`, credenciales SMTP ni volúmenes de datos a GitHub.
- Encolar un correo no equivale a garantizar que llegue. Un mismo correo podría reintentarse por fallo transitorio; para producción haría falta un seguimiento de resultados y una estrategia de idempotencia.
- El proyecto conserva las validaciones originales y la página de confirmación de eliminación hecha con Jinja2.

## Referencias oficiales

- [Flask y tareas Celery](https://flask.palletsprojects.com/en/stable/patterns/celery/)
- [Celery y Redis como broker](https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/redis.html)
- [KeyDB y su compatibilidad con Redis](https://docs.keydb.dev/docs/migration/)
- [Mailpit en Docker](https://mailpit.axllent.org/docs/install/docker/)
- [Docker Desktop para Windows](https://docs.docker.com/desktop/setup/install/windows-install/)
