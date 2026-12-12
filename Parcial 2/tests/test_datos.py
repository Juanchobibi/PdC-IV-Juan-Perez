"""Pruebas unitarias de lectura, filtros y validación del archivo local."""

import json
import tempfile
import unittest
from pathlib import Path

from servicios.datos import DatosNoDisponibles, cargar_datos, filtrar_por_periodo, obtener_por_anio


class TestDatos(unittest.TestCase):
    def setUp(self):
        self.ruta = Path(__file__).resolve().parents[1] / "datos" / "vacunas_panama.json"
        self.serie = cargar_datos(self.ruta)

    def test_registros_validos(self):
        self.assertEqual(len(self.serie["registros"]), 45)
        self.assertTrue(all(0 <= r["porcentaje"] <= 100 for r in self.serie["registros"]))

    def test_buscar_anio(self):
        self.assertEqual(obtener_por_anio(self.serie["registros"], 1983)["porcentaje"], 85)
        self.assertIsNone(obtener_por_anio(self.serie["registros"], 1970))

    def test_filtrar(self):
        self.assertEqual(len(filtrar_por_periodo(self.serie["registros"], 2000, 2005)), 6)

    def test_detectar_duplicados(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "vacunas.json"
            copia = dict(self.serie)
            copia["registros"] = [self.serie["registros"][0]] * 2
            ruta.write_text(json.dumps(copia), encoding="utf-8")
            with self.assertRaises(DatosNoDisponibles):
                cargar_datos(ruta)

    def test_no_aceptar_porcentaje_invalido(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "vacunas.json"
            copia = dict(self.serie)
            copia["registros"] = [{"anio": 2001, "porcentaje": 110}]
            ruta.write_text(json.dumps(copia), encoding="utf-8")
            with self.assertRaises(DatosNoDisponibles):
                cargar_datos(ruta)


if __name__ == "__main__":
    unittest.main()
