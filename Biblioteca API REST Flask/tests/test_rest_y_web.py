"""Pruebas sin Redis ni Internet: cliente Flask y transporte HTTP simulado.

Ejecutar: python -m pytest -q
"""

from urllib.parse import urlparse

import pytest
import requests

from api import app as api_module
from web import app as web_module
from web import api_client


class FakeKeyDB:
    def __init__(self):
        self.db = {}
    def ping(self):
        return True
    def close(self):
        pass
    def incr(self, key):
        self.db[key] = int(self.db.get(key, 0)) + 1
        return self.db[key]
    def set(self, key, value):
        self.db[key] = value
        return True
    def get(self, key):
        return self.db.get(key)
    def delete(self, key):
        return int(self.db.pop(key, None) is not None)
    def scan_iter(self, match):
        prefix = match.removesuffix('*')
        for key in list(self.db):
            if key.startswith(prefix):
                yield key


@pytest.fixture()
def entorno(monkeypatch):
    datos = FakeKeyDB()
    monkeypatch.setattr(api_module, 'conectar', lambda: datos)
    monkeypatch.setattr(api_module, '_notificar', lambda accion, libro: 'en_cola')
    api_module.app.config.update(TESTING=True)
    web_module.app.config.update(TESTING=True, SECRET_KEY='clave-de-prueba')
    return datos, api_module.app.test_client(), web_module.app.test_client()


LIBRO = {
    'titulo': 'Drácula',
    'autor': 'Bram Stoker',
    'genero': 'Terror',
    'estado': 'no leido',
}

def test_api_endpoints_y_codigos(entorno):
    _, api, _ = entorno
    assert api.get('/books').status_code == 200
    assert api.get('/health').json['status'] == 'ok'
    assert api.post('/books', data='no-json', content_type='text/plain').status_code == 400
    assert api.post('/books', json={'titulo': 'incompleto'}).status_code == 400
    creado = api.post('/books', json=LIBRO)
    assert creado.status_code == 201
    assert creado.headers['Location'] == '/books/1'
    assert creado.json['book']['id'] == 1
    assert creado.json['book']['estado'] == 'no leído'
    assert creado.json['notification'] == 'en_cola'
    assert api.post('/books', json=LIBRO).status_code == 409
    assert api.get('/books/9999').status_code == 404
    assert len(api.get('/books?campo=autor&q=BRAM').json['books']) == 1
    assert api.get('/books?campo=invalido&q=Bram').status_code == 400
    modificado = api.put('/books/1', json={**LIBRO, 'estado': 'leído'})
    assert modificado.status_code == 200
    assert api.get('/books/1').json['book']['estado'] == 'leído'
    assert api.put('/books/99', json=LIBRO).status_code == 404
    eliminado = api.delete('/books/1')
    assert eliminado.status_code == 200
    assert api.get('/books/1').status_code == 404
    assert api.delete('/books/1').status_code == 404


class FakeHTTPResponse:
    def __init__(self, resultado):
        self.resultado = resultado
        self.status_code = resultado.status_code
        self.ok = 200 <= resultado.status_code < 400
    def json(self):
        return self.resultado.get_json()


def test_web_realiza_crud_por_peticiones_http(entorno, monkeypatch):
    """Los métodos del cliente web se traducen a GET/POST/PUT/DELETE en la API."""
    _, api, web = entorno
    llamadas = []
    def transporte(metodo, url, params=None, json=None, timeout=None):
        llamadas.append((metodo, urlparse(url).path))
        resultado = api.open(
            path=urlparse(url).path,
            method=metodo,
            query_string=params,
            json=json,
        )
        return FakeHTTPResponse(resultado)
    monkeypatch.setattr(api_client.requests, 'request', transporte)
    assert web.get('/').status_code == 200
    assert web.get('/agregar').status_code == 200
    with web.session_transaction() as sesion:
        sesion['_csrf_token'] = 'token-seguro-prueba'
    datos = {**LIBRO, '_csrf_token': 'token-seguro-prueba'}
    creado = web.post('/agregar', data=datos)
    assert creado.status_code == 302
    assert ('POST', '/books') in llamadas
    html = web.get('/').get_data(as_text=True)
    assert 'Drácula' in html
    assert ('GET', '/books') in llamadas
    assert web.get('/libros/1/editar').status_code == 200
    cambiado = web.post('/libros/1/editar', data={**datos, 'estado':'leído'})
    assert cambiado.status_code == 302
    assert ('PUT', '/books/1') in llamadas
    confirmar = web.get('/libros/1/eliminar')
    assert confirmar.status_code == 200
    assert api.get('/books/1').status_code == 200
    borrado = web.post('/libros/1/eliminar', data={'_csrf_token': 'token-seguro-prueba'})
    assert borrado.status_code == 302
    assert ('DELETE', '/books/1') in llamadas
    assert api.get('/books/1').status_code == 404


def test_api_cliente_maneja_fallo_de_red(monkeypatch):
    def falla(*args, **kwargs):
        raise requests.exceptions.ConnectionError('No disponible')
    monkeypatch.setattr(api_client.requests, 'request', falla)
    with pytest.raises(api_client.APIError) as error:
        api_client.listar_libros()
    assert error.value.status == 503
