import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import Engine

from prontuario_backend.config.settings import get_settings
from prontuario_backend.main import create_app


@pytest.fixture
def schema(monkeypatch):
    secret = "isolated-signing-secret-that-must-not-be-in-openapi"
    monkeypatch.setenv("AUTH_JWT_SECRET", secret)
    get_settings.cache_clear()

    def forbidden(*args, **kwargs):
        raise AssertionError("A documentação não pode conectar ao MySQL")

    monkeypatch.setattr(Engine, "connect", forbidden)
    with TestClient(create_app(), base_url="http://localhost") as client:
        response = client.get("/openapi.json")
    assert response.status_code == 200
    assert secret not in response.text
    return response.json()
