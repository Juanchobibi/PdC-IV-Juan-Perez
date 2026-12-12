# API RESTful de vacunación contra el sarampión en Panamá

**Asignatura:** Programación de Computadoras IV  
**Tipo de proyecto:** API RESTful de solo lectura (**GET-only**) en Python con Flask.  
**País:** Panamá (`PA`)  
**Indicador:** `SH.IMM.MEAS` — *Immunization, measles (% of children ages 12-23 months)*.

## 1. Objetivo

Exponer datos históricos de la cobertura de vacunación contra el sarampión en **niños de 12 a 23 meses de Panamá** mediante una API que devuelve JSON. Todos sus endpoints públicos son de consulta; **no hay operaciones de creación, edición o eliminación**.

El porcentaje mide el porcentaje de menores de 12 a 23 meses que recibieron la vacuna contra el sarampión, de acuerdo con la definición del indicador publicado por el Banco Mundial.

## 2. Fuente de datos y alcance

- **Fuente oficial del indicador:** Banco Mundial, World Development Indicators, `SH.IMM.MEAS`, con datos originales de OMS/UNICEF.
- **Página oficial:** https://data.worldbank.org/indicator/SH.IMM.MEAS?locations=PA
- **API oficial para descargar los datos:** https://api.worldbank.org/v2/country/PA/indicator/SH.IMM.MEAS?format=json&per_page=20000
- **Copia local incluida:** 45 observaciones nacionales de **1980 a 2024**, en `datos/vacunas_panama.json`.
- **Procedencia de la copia inicial:** serie reproducida por [TrackingZoo](https://trackingzoo.com/es/countries/panama/measles-immunization), atribuida al Banco Mundial, versión indicada **2026-11-11**, cotejada con [PiSpace Open Data](https://data.pispace.eu/es/countries/panama/measles-immunisation) para los años 2000–2024. **La copia inicial no fue descargada directamente de la API oficial del Banco Mundial.**
- Para obtener los datos **directamente de la fuente oficial**, ejecuta el script `python scripts/actualizar_datos.py`, descrito más adelante.

**Importante:** el enlace de la actividad muestra el período **1983–2018**, pero la fuente presenta una serie histórica más amplia. `GET /vacunas` entrega **todos los registros disponibles en la copia local**, mientras que `GET /vacunas?desde=1983&hasta=2018` entrega exactamente el período solicitado en ese enlace.

Esta es una **serie nacional**: el indicador consultado **no ofrece datos por provincia en esa consulta**. No se implementa `GET /vacunas/provincia/<nombre>` porque es opcional y no se quieren presentar cifras simuladas como si fueran oficiales. El proyecto **no inventa** registros regionales ni años sin datos.

## 3. Estructura del proyecto

```text
Parcial 2
├── app.py                      # API Flask, rutas y códigos de respuesta
├── servicios/
│   ├── __init__.py
│   └── datos.py                # Lectura, validación y consultas a JSON
├── datos/
│   └── vacunas_panama.json     # Serie histórica nacional verificable
├── scripts/
│   └── actualizar_datos.py    # Actualización MANUAL desde el Banco Mundial
├── tests/
│   ├── __init__.py
│   ├── test_api.py             # Pruebas HTTP con cliente de pruebas Flask
│   └── test_datos.py           # Pruebas de la capa de datos
├── requirements.txt
├── .gitignore
└── README.md
```


## 4. Requisitos

- Python **3.10 o superior**.
- Conexión a Internet **solo** para instalar Flask y, si se desea, actualizar los datos.
- Visual Studio Code (opcional).

## 5. Instalación y ejecución en Windows (VS Code / PowerShell)

1. Descomprime el archivo ZIP.
2. Abre la carpeta `Parcial 2` en VS Code.
3. Abre una terminal (`Terminal > New Terminal`) y ejecuta:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Si no deseas crear un entorno virtual, también puedes ejecutar:

```powershell
py -m pip install -r requirements.txt
py app.py
```

El programa mostrará la dirección `http://127.0.0.1:5000`. Mantén la terminal abierta mientras pruebas la API. No se necesita ejecutar previamente `scripts/actualizar_datos.py` porque el JSON histórico ya está incluido.

## 6. Endpoints de la API

| Método | Ruta | Función |
|---|---|---|
| GET | `/` | Información general y documentación de rutas. |
| GET | `/vacunas` | Lista completa de observaciones disponibles. |
| GET | `/vacunas/2001` | Registro de un año específico. |
| GET | `/vacunas?desde=1983&hasta=2018` | Filtro opcional por período (inclusive). |

**Todos los resultados son JSON.** Los filtros `desde` y `hasta` también pueden usarse individualmente.

### 6.1. Consultar la serie completa

Abrir en el navegador:

```text
http://127.0.0.1:5000/vacunas
```

Estructura de la respuesta:

```json
{
  "pais": "Panamá",
  "indicador": "SH.IMM.MEAS",
  "unidad": "Porcentaje (%)",
  "fuente": "Banco Mundial, World Development Indicators (datos OMS/UNICEF)",
  "total": 45,
  "registros": [
    {"anio": 1980, "porcentaje": 71},
    {"anio": 1981, "porcentaje": 76}
  ]
}
```

**Nota:** el ejemplo anterior está abreviado para mostrar el formato; la respuesta real incluye los 45 registros de la copia local.

### 6.2. Consultar un año

```text
http://127.0.0.1:5000/vacunas/2001
```

Respuesta esperada (`200 OK`):

```json
{
  "pais": "Panamá",
  "indicador": "SH.IMM.MEAS",
  "unidad": "Porcentaje (%)",
  "fuente": "Banco Mundial, World Development Indicators (datos OMS/UNICEF)",
  "registro": {
    "anio": 2001,
    "porcentaje": 95
  }
}
```

### 6.3. Consultar el período de la actividad (1983–2018)

```text
http://127.0.0.1:5000/vacunas?desde=1983&hasta=2018
```

Devuelve **36 registros**, uno por año entre 1983 y 2018, inclusive, según la copia local.

### 6.4. Otros comandos útiles de PowerShell

En **otra** terminal:

```powershell
Start-Process "http://127.0.0.1:5000/vacunas"
Start-Process "http://127.0.0.1:5000/vacunas/2001"
Start-Process "http://127.0.0.1:5000/vacunas?desde=1983&hasta=2018"
```

`Start-Process` abre el navegador; **no inicia el servidor**. Primero debe estar ejecutándose `app.py`.

## 7. Códigos HTTP y validaciones

| Código | Situación |
|---|---|
| `200 OK` | Consulta válida. |
| `400 Bad Request` | Filtro de años inválido o rango invertido. |
| `404 Not Found` | Año sin observación o ruta inexistente. |
| `405 Method Not Allowed` | Intentos de utilizar `POST`, `PUT` o `DELETE`. |
| `503 Service Unavailable` | Archivo JSON local ausente, corrupto o con estructura inválida. |

`GET /vacunas/1979` devuelve `404` porque 1979 no tiene observación en la copia local.

**Solo lectura:** las rutas están implementadas con `@app.get(...)`. Flask puede responder también a solicitudes `HEAD` y `OPTIONS` automáticamente, pero **no existen endpoints que modifiquen los datos**.

## 8. Pruebas unitarias

Abre **otra** terminal en el directorio raíz (no hace falta que el servidor Flask esté iniciado) y ejecuta:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Se incluyen casos de prueba para:

- Obtener todos los registros.
- Consultar los años 2001 y 2018.
- Filtrar el período 1983–2018.
- Responder `404` a años inexistentes.
- Validar parámetros (`400`).
- Rechazar métodos de escritura (`405`).
- Manejar un archivo inexistente o mal formado (`503`).
- Validar los datos y detectar años duplicados o porcentajes fuera del rango 0–100.

## 9. Actualizar datos desde la API oficial (opcional)

Si tienes acceso a Internet, ejecuta **manualmente**, desde la carpeta principal:

```powershell
.\.venv\Scripts\python.exe scripts\actualizar_datos.py
```

El script descarga el indicador **directamente** de la API pública del Banco Mundial, ignora años sin dato (`null`), comprueba los porcentajes y guarda la nueva serie histórica en `datos/vacunas_panama.json`.

- **No** añade endpoints POST, PUT ni DELETE: es una tarea de mantenimiento ejecutada manualmente desde la terminal, no a través de HTTP.
- Si la descarga falla, el archivo local existente se **conserva**.
- Si el Banco Mundial revisa cifras o agrega años, los resultados y el número de observaciones podrían cambiar después de la actualización. En ese caso los tests que comparan 45 registros y valores concretos reflejan la **copia de referencia**; actualiza esas expectativas si verificas nuevos datos oficiales.

## 10. Referencias

1. Banco Mundial. *Immunization, measles (% of children ages 12-23 months) — SH.IMM.MEAS, Panama.* https://data.worldbank.org/indicator/SH.IMM.MEAS?locations=PA
2. Banco Mundial. *API V2 — Indicators*. https://datahelpdesk.worldbank.org/knowledgebase/articles/889392-about-the-indicators-api
3. Banco Mundial. *Metadatos del indicador SH.IMM.MEAS*. https://databank.worldbank.org/metadataglossary/world-development-indicators/series/SH.IMM.MEAS
4. TrackingZoo. *Vacunación contra el sarampión en Panamá* (serie referenciada a Banco Mundial, versión 2026-11-11). https://trackingzoo.com/es/countries/panama/measles-immunization
5. PiSpace Open Data. *Vacunación contra el sarampión en Panamá* (cotejo de años 2000–2024). https://data.pispace.eu/es/countries/panama/measles-immunisation
