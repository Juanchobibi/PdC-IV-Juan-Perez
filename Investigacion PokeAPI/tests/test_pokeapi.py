"""Pruebas unitarias pequeñas que no necesitan Internet."""
import unittest
from unittest.mock import patch

import pokeapi_investigacion as api


class PruebasFunciones(unittest.TestCase):
    def test_extraer_tipos(self):
        pokemon = {"types": [{"type": {"name": "fire"}}, {"type": {"name": "flying"}}]}
        self.assertEqual(api.tipos(pokemon), {"fire", "flying"})

    def test_estadistica(self):
        pokemon = {"stats": [{"base_stat": 134, "stat": {"name": "attack"}}]}
        self.assertEqual(api.estadistica(pokemon, "attack"), 134)
        self.assertIsNone(api.estadistica(pokemon, "speed"))

    def test_cadena_evolutiva_y_ramas(self):
        nodo = {
            "species": {"name": "a"},
            "evolves_to": [
                {"species": {"name": "b"}, "evolves_to": []},
                {"species": {"name": "c"}, "evolves_to": []},
            ],
        }
        self.assertEqual(api.cadena_completa(nodo), ["a → b", "a → c"])

    def test_paginacion(self):
        respuestas = {
            "pokemon/?limit=2&offset=0": {"results": [{"name": "a"}], "next": "pagina2"},
            "pagina2": {"results": [{"name": "b"}], "next": None},
        }
        with patch.object(api, "consultar", side_effect=lambda ruta: respuestas[ruta]):
            self.assertEqual(
                api.recorrer_paginas("pokemon/", limite=2),
                [{"name": "a"}, {"name": "b"}],
            )


if __name__ == "__main__":
    unittest.main()
