from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from prontuario_backend.main import create_app
from prontuario_backend.routes import unidades as unidades_routes
from prontuario_backend.views.errors import ErrorResponse


def test_unidades_schemas(schema):
    create_schema = schema["components"]["schemas"]["UnidadeCreate"]
    assert create_schema["additionalProperties"] is False
    assert create_schema["required"] == ["codigo", "nome", "tipo"]
    assert create_schema["properties"]["codigo"]["maxLength"] == 30
    assert create_schema["properties"]["nome"]["maxLength"] == 120
    assert create_schema["properties"]["tipo"]["maxLength"] == 40
    assert create_schema["examples"][0] == {
        "codigo": "UN-TESTE-01",
        "nome": "Unidade Escola",
        "tipo": "ensino",
    }

    patch_schema = schema["components"]["schemas"]["UnidadePatch"]
    assert patch_schema["additionalProperties"] is False
    assert "required" not in patch_schema
    assert patch_schema["properties"]["nome"]["type"] == "string"
    assert patch_schema["properties"]["tipo"]["type"] == "string"


def test_listar_unidades_retorna_pagina_e_pagina_vazia(monkeypatch):
    rows = [
        {
            "id": str(uuid4()),
            "codigo": "UN-ATIVA-A",
            "nome": "Alfa",
            "tipo": "hospitalar",
            "ativo": 1,
            "criado_em": "2026-11-20T00:00:00",
        },
        {
            "id": str(uuid4()),
            "codigo": "UN-ATIVA-B",
            "nome": "Bravo",
            "tipo": "ambulatorio",
            "ativo": 1,
            "criado_em": "2026-11-20T00:00:00",
        },
    ]
    calls = []

    def listar(limit, offset):
        calls.append((limit, offset))
        return {
            "items": rows[offset : offset + limit],
            "total": len(rows),
            "limit": limit,
            "offset": offset,
        }

    monkeypatch.setattr(unidades_routes.unidades, "listar", listar)
    with TestClient(create_app(), base_url="http://localhost") as client:
        page = client.get("/api/v1/unidades", params={"limit": 1, "offset": 1})
        empty_page = client.get("/api/v1/unidades", params={"limit": 1, "offset": 5})

    assert page.status_code == empty_page.status_code == 200
    assert page.json()["items"][0]["nome"] == "Bravo"
    assert page.json()["total"] == 2
    assert page.json()["limit"] == 1 and page.json()["offset"] == 1
    assert empty_page.json() == {"items": [], "total": 2, "limit": 1, "offset": 5}
    assert calls == [(1, 1), (1, 5)]


def test_invalid_create_and_patch_inputs_fail_before_controller(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Dados inválidos não podem chamar o Controller")

    monkeypatch.setattr(unidades_routes.unidades, "criar", forbidden)
    monkeypatch.setattr(unidades_routes.unidades, "atualizar", forbidden)
    unit_id = str(uuid4())

    with TestClient(create_app(), base_url="http://localhost") as client:
        invalid_create = client.post(
            "/api/v1/unidades",
            json={
                "codigo": "UN-TESTE-01",
                "nome": "Unidade",
                "tipo": "ensino",
                "secret": "never-return-this",
            },
        )
        null_patch = client.patch(f"/api/v1/unidades/{unit_id}", json={"nome": None})
        empty_patch = client.patch(f"/api/v1/unidades/{unit_id}", json={})
        invalid_uuid = client.get("/api/v1/unidades/not-a-uuid")

    for response in (invalid_create, null_patch, empty_patch, invalid_uuid):
        assert response.status_code == 422
        body = ErrorResponse.model_validate(response.json())
        assert body.error.code == "validation_error"
        assert str(body.error.request_id) == response.headers["x-request-id"]
        UUID(response.headers["x-request-id"])
    assert "never-return-this" not in invalid_create.text
