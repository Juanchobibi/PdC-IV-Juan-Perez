"""Pruebas unitarias de endpoints REST con unittest (sin usar Internet)."""

import json
import tempfile
import unittest
from pathlib import Path

from app import crear_app


class TestVacunasAPI(unittest.TestCase):
    def setUp(self):
        self.app = crear_app({"TESTING": True})
        self.cliente = self.app.test_client()

    def test_raiz_documenta_endpoints(self):
        respuesta = self.cliente.get("/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertTrue(respuesta.json["solo_lectura"])

    def test_lista_completa(self):
        respuesta = self.cliente.get("/vacunas")
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json
        self.assertEqual(datos["total"], 45)
        self.assertEqual(len(datos["registros"]), 45)
        self.assertEqual(datos["registros"][0]["anio"], 1980)
        self.assertEqual(datos["registros"][-1]["anio"], 2024)

    def test_ano_2001(self):
        respuesta = self.cliente.get("/vacunas/2001")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json["registro"], {"anio": 2001, "porcentaje": 95})

    def test_ano_2018(self):
        respuesta = self.cliente.get("/vacunas/2018")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json["registro"]["porcentaje"], 98)

    def test_filtrar_periodo_del_enunciado(self):
        respuesta = self.cliente.get("/vacunas?desde=1983&hasta=2018")
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta.json["total"], 36)
        self.assertEqual(respuesta.json["registros"][0]["anio"], 1983)
        self.assertEqual(respuesta.json["registros"][-1]["anio"], 2018)

    def test_sin_dato_responde_404(self):
        respuesta = self.cliente.get("/vacunas/1979")
        self.assertEqual(respuesta.status_code, 404)
        self.assertIn("error", respuesta.json)

    def test_parametro_no_numerico_responde_404(self):
        self.assertEqual(self.cliente.get("/vacunas/abcd").status_code, 404)

    def test_periodo_invertido_responde_400(self):
        self.assertEqual(self.cliente.get("/vacunas?desde=2018&hasta=1983").status_code, 400)

    def test_filtro_invalido_responde_400(self):
        self.assertEqual(self.cliente.get("/vacunas?desde=abc").status_code, 400)

    def test_filtro_vacio_responde_400(self):
        self.assertEqual(self.cliente.get("/vacunas?hasta=").status_code, 400)

    def test_no_permite_post_put_delete(self):
        for verbo in (self.cliente.post, self.cliente.put, self.cliente.delete):
            with self.subTest(metodo=verbo.__name__):
                respuesta = verbo("/vacunas")
                self.assertEqual(respuesta.status_code, 405)

    def test_no_permite_post_para_un_anio(self):
        self.assertEqual(self.cliente.post("/vacunas/2001").status_code, 405)

    def test_archivo_inexistente_responde_503(self):
        app = crear_app({"TESTING": True, "DATA_FILE": "/archivo/que/no/existe.json"})
        self.assertEqual(app.test_client().get("/vacunas").status_code, 503)

    def test_archivo_json_invalido_responde_503(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = Path(carpeta) / "corrupto.json"
            ruta.write_text("{no es json}", encoding="utf-8")
            app = crear_app({"TESTING": True, "DATA_FILE": ruta})
            self.assertEqual(app.test_client().get("/vacunas").status_code, 503)


if __name__ == "__main__":
    unittest.main()
