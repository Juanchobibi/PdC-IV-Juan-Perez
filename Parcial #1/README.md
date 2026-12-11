# Registro de Presupuesto — Python (Consola)

## Descripción

Aplicación independiente de línea de comandos para gestionar artículos de un presupuesto. Permite registrar, buscar, editar, eliminar y listar artículos. Los datos se guardan automáticamente en un archivo JSON local.

## Estructura

```text
Registro_Presupuesto_Python/
├── app.py                 # Menú interactivo
├── gestor.py              # Validaciones, búsqueda y operaciones
├── almacenamiento.py     # Lectura/escritura segura de JSON
├── datos/                 # Carpeta de almacenamiento
│   └── .gitkeep
├── tests/
│   └── test_gestor.py     # Pruebas automáticas
├── requirements.txt      # Sin dependencias externas
├── .gitignore
└── README.md
```

La aplicación genera automáticamente `datos/articulos.json` al registrar el primer artículo. Este archivo no se incluye en GitHub para evitar publicar datos particulares.

## Instalación y ejecución en Windows / VS Code

1. Instala **Python 3** desde https://www.python.org/downloads/ y comprueba en PowerShell: `py --version`.
2. Descomprime el proyecto, ábrelo en VS Code y entra en **Terminal → New Terminal**.
3. Verifica que estás en la carpeta donde está `app.py`.
4. Ejecuta:

```powershell
py app.py
```

También puedes usar `python app.py` si ese comando está disponible en tu computadora.

No es necesario ejecutar `pip install` porque todas las bibliotecas empleadas (`json`, `decimal`, `pathlib`, etc.) vienen con Python.

## Menú del programa

```text
========== REGISTRO DE PRESUPUESTO ==========
1. Registrar artículo
2. Buscar artículos
3. Editar artículo
4. Eliminar artículo
5. Listar todos
6. Salir
=============================================
```

## Ejemplo de registro

Selecciona **1** e introduce:

```text
Nombre: Cuaderno
Categoría: Papelería
Cantidad: 3
Precio unitario (ej. 12.50): 2.50
Descripción: Cuaderno universitario rayado
```

El programa asigna un **ID numérico** automáticamente. Los precios aceptan punto o coma decimal (por ejemplo, `2.50` o `2,50`). Las cantidades deben ser números enteros positivos; el precio debe ser cero o mayor, con máximo dos decimales.

## Cómo funciona cada opción

- **Registrar:** pide los cinco campos y guarda el artículo en JSON.
- **Buscar:** permite filtrar por nombre o categoría, incluso con coincidencias parciales, sin distinguir mayúsculas ni tildes.
- **Editar:** solicita el ID y muestra los valores actuales. Deja un campo en blanco para conservarlo.
- **Eliminar:** permite indicar un ID o nombre exacto. Si varios artículos tienen el mismo nombre, solicita el ID. Pide confirmación antes de borrar.
- **Listar:** muestra todos los artículos, sus descripciones, subtotal por artículo y total estimado del presupuesto.
- **Salir:** termina el programa de forma controlada.

Los subtotales se calculan multiplicando `cantidad × precio_unitario` y se muestran con el símbolo `$` como formato ilustrativo. Puedes adaptar el símbolo a la moneda de tu presupuesto.

## Estructura del archivo JSON

Después de registrar el ejemplo, `datos/articulos.json` tendrá esta estructura:

```json
[
  {
    "nombre": "Cuaderno",
    "categoria": "Papelería",
    "cantidad": 3,
    "precio_unitario": "2.50",
    "descripcion": "Cuaderno universitario rayado",
    "id": 1
  }
]
```

El precio se guarda como **texto decimal** para mantener la precisión monetaria; el programa usa `Decimal` al calcular importes.

## Validaciones y manejo de errores

- Rechaza nombre, categoría o descripción vacíos.
- Rechaza cantidades no enteras, cero o negativas.
- Rechaza precios negativos o no numéricos, y los que tienen más de dos decimales.
- Muestra un aviso para IDs inexistentes y búsquedas sin resultados.
- Evita sobrescribir un archivo JSON dañado: informa del error y finaliza de forma segura.
- Guarda primero en un archivo temporal y lo sustituye al terminar, para reducir el riesgo de pérdida por interrupción.

## Ejecutar las pruebas automáticas

Desde la carpeta principal:

```powershell
py -m unittest discover -s tests -v
```

Estas pruebas utilizan un archivo temporal, por lo que no alteran el presupuesto real.
