"""Pruebas con datos temporales para no alterar los artículos del usuario."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from almacenamiento import AlmacenamientoJSON, ErrorAlmacenamiento
from gestor import ArticuloNoEncontrado, GestorPresupuesto, validar_precio, subtotal


class PruebasPresupuesto(unittest.TestCase):
    def setUp(self):
        self.temporal = TemporaryDirectory()
        self.archivo = Path(self.temporal.name) / "articulos.json"
        self.gestor = GestorPresupuesto(AlmacenamientoJSON(self.archivo))

    def tearDown(self):
        self.temporal.cleanup()

    def test_registrar_y_persistir(self):
        articulo = self.gestor.registrar("Cuaderno", "Papelería", "3", "2,50", "Rayado")
        self.assertEqual(articulo["id"], 1)
        self.assertEqual(articulo["precio_unitario"], "2.50")
        self.assertEqual(self.gestor.listar()[0]["nombre"], "Cuaderno")
        self.assertEqual(str(subtotal(articulo)), "7.50")
        self.assertTrue(self.archivo.is_file())

    def test_buscar_sin_tildes(self):
        self.gestor.registrar("Café", "Alimentación", 2, "4.00", "Bolsa")
        self.assertEqual(len(self.gestor.buscar("cafe", "nombre")), 1)
        self.assertEqual(len(self.gestor.buscar("alimenta", "categoria")), 1)
        self.assertFalse(self.gestor.buscar("computadora", "nombre"))

    def test_editar_y_eliminar(self):
        a = self.gestor.registrar("Tornillo", "Ferretería", "10", "0.25", "Acero")
        self.gestor.editar(a["id"], "Tornillo", "Ferretería", "20", "0.30", "Acero")
        self.assertEqual(str(subtotal(self.gestor.obtener(1))), "6.00")
        self.assertEqual(self.gestor.eliminar(1)["nombre"], "Tornillo")
        self.assertEqual(self.gestor.listar(), [])
        with self.assertRaises(ArticuloNoEncontrado):
            self.gestor.obtener(1)

    def test_validaciones(self):
        with self.assertRaises(ValueError):
            self.gestor.registrar("", "Oficina", 2, "1.00", "Notas")
        with self.assertRaises(ValueError):
            self.gestor.registrar("Regla", "Oficina", 0, "1.00", "Plástico")
        with self.assertRaises(ValueError):
            self.gestor.registrar("Regla", "Oficina", 2, "abc", "Plástico")
        with self.assertRaises(ValueError):
            validar_precio("1.999")

    def test_json_corrupto_no_se_sobrescribe(self):
        self.archivo.write_text("esto no es json", encoding="utf-8")
        with self.assertRaises(ErrorAlmacenamiento):
            self.gestor.registrar("Regla", "Oficina", 2, "1.00", "Plástico")
        self.assertEqual(self.archivo.read_text(encoding="utf-8"), "esto no es json")


if __name__ == "__main__":
    unittest.main()
