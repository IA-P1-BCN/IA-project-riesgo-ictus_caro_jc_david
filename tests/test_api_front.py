"""Formulario HTML de la raíz: mismo catálogo que la API, sin recursos externos (#48)."""

import json
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.main import INDEX_HTML, create_app
from api.schemas import Patient
from src.preprocess import BINARY, CATEGORIES, FEATURES
from tests.test_api_storage import fake_predict

HTML = INDEX_HTML.read_text(encoding="utf-8")


class Form(HTMLParser):
    def __init__(self):
        super().__init__()
        self.names, self.options, self.urls = [], {}, []
        self._select = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in ("input", "select") and attrs.get("name"):
            self.names.append(attrs["name"])
        if tag == "select":
            self._select = attrs.get("name")
            self.options[self._select] = []
        if tag == "option" and self._select:
            self.options[self._select].append(attrs["value"])
        for key in ("src", "href"):
            if attrs.get(key):
                self.urls.append(attrs[key])

    def handle_endtag(self, tag):
        if tag == "select":
            self._select = None


@pytest.fixture(scope="module")
def form():
    parser = Form()
    parser.feed(HTML)
    return parser


@pytest.fixture
def client(monkeypatch):
    monkeypatch.delenv("PREDICTIONS_DB", raising=False)
    app = create_app(
        package_dir=Path("invented"), loader=lambda path: object(), predictor=fake_predict
    )
    with TestClient(app) as client:
        yield client


def test_root_serves_the_form_as_utf8_html(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/html; charset=utf-8"
    assert response.text == HTML
    assert "Solo pacientes inventados" in response.text


def test_root_is_not_part_of_the_api_contract(client):
    assert "/" not in client.get("/openapi.json").json()["paths"]


def test_form_has_exactly_the_api_fields(form):
    assert sorted(form.names) == sorted(FEATURES)


def test_selects_offer_exactly_the_shared_catalogue(form):
    for name, values in CATEGORIES.items():
        assert sorted(form.options[name]) == sorted(values), name
    for name in BINARY:
        assert form.options[name] == ["0", "1"], name


def test_page_loads_nothing_from_other_sites(form):
    # Funciona sin Internet y no envía datos fuera: solo rutas relativas de esta API.
    assert form.urls == ["docs", "health"]
    assert not re.search(r"https?://", HTML)
    assert 'fetch("predict"' in HTML


def test_example_patient_is_valid_for_the_api(client):
    example = json.loads(re.search(r"const EXAMPLE = (\{.*?\});", HTML).group(1))
    Patient.model_validate(example)
    assert client.post("/predict", json=example).status_code == 200


def test_page_escapes_text_coming_from_the_api():
    # version y avisos se insertan con esc(): nunca HTML crudo de la respuesta.
    assert "${esc(p.version)}" in HTML
    assert "warnings.map(esc)" in HTML
