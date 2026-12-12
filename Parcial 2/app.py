"""API RESTful GET-only sobre vacunación contra el sarampión en Panamá.

Indicador del Banco Mundial: SH.IMM.MEAS (niños de 12 a 23 meses).
Ejecución local: python app.py
"""

import os
from pathlib import Path

from flask import Flask, jsonify, request
from servicios.datos import (
    DatosNoDisponibles, cargar_datos, filtrar_por_periodo, obtener_por_anio,
)

BASE_DIR = Path(__file__).resolve().parent


def crear_app(configuracion: dict | None = None) -> Flask:
    """Crea la aplicación y registra sus rutas, útil también para tests."""
    app = Flask(__name__)
    app.json.ensure_ascii = False
    app.config["DATA_FILE"] = BASE_DIR / "datos" / "vacunas_panama.json"
    if configuracion:
        app.config.update(configuracion)

    def responder_datos():
        return cargar_datos(Path(app.config["DATA_FILE"]))

    @app.get("/")
    def inicio():
        return jsonify({
            "nombre": "API de vacunación contra el sarampión en Panamá",
            "descripcion": "Porcentaje de niños de 12 a 23 meses vacunados",
            "indicador": "SH.IMM.MEAS",
            "solo_lectura": True,
            "endpoints": [
                "GET /vacunas",
                "GET /vacunas/<año>",
                "GET /vacunas?desde=1983&hasta=2018",
            ],
        })

    @app.get("/vacunas")
    def listar_vacunas():
        # Los filtros son opcionales. No alteran el archivo fuente.
        def leer_filtro(nombre):
            valor = request.args.get(nombre)
            if valor is None:
                return None
            if not (len(valor) == 4 and valor.isascii() and valor.isdigit()):
                raise ValueError(f"El parámetro '{nombre}' debe ser un año de cuatro cifras.")
            return int(valor)

        try:
            desde = leer_filtro("desde")
            hasta = leer_filtro("hasta")
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        if desde is not None and hasta is not None and desde > hasta:
            return jsonify({"error": "El año 'desde' no puede superar 'hasta'."}), 400

        contenido = responder_datos()
        registros = filtrar_por_periodo(contenido["registros"], desde, hasta)
        return jsonify({
            "pais": contenido["pais"],
            "indicador": contenido["indicador"],
            "unidad": contenido["unidad"],
            "fuente": contenido["fuente_original"],
            "procedencia_copia": contenido.get("procedencia_datos"),
            "total": len(registros),
            "registros": registros,
        })

    @app.get("/vacunas/<int:anio>")
    def vacuna_por_anio(anio):
        contenido = responder_datos()
        registro = obtener_por_anio(contenido["registros"], anio)
        if registro is None:
            return jsonify({"error": f"No hay datos disponibles para el año {anio}."}), 404
        return jsonify({
            "pais": contenido["pais"],
            "indicador": contenido["indicador"],
            "unidad": contenido["unidad"],
            "fuente": contenido["fuente_original"],
            "procedencia_copia": contenido.get("procedencia_datos"),
            "registro": registro,
        })

    @app.errorhandler(DatosNoDisponibles)
    def archivo_invalido(error):
        app.logger.error("Error leyendo el dataset: %s", error)
        return jsonify({"error": "No se pudieron cargar los datos históricos."}), 503

    @app.errorhandler(404)
    def no_encontrado(_error):
        return jsonify({"error": "Ruta no encontrada o año no válido."}), 404

    @app.errorhandler(405)
    def metodo_no_permitido(_error):
        return jsonify({"error": "Método no permitido. Esta API es de solo lectura (GET)."}), 405

    return app


app = crear_app()

if __name__ == "__main__":
    # Servidor de desarrollo; no publicar debug=True en Internet.
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=False)
