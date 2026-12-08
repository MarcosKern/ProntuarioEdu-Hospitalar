from uuid import UUID, uuid4

from fastapi.testclient import TestClient

from prontuario_backend.main import create_app
from prontuario_backend.routes import profissionais as profissionais_routes
from prontuario_backend.views.errors import ErrorResponse


def test_profissionais_schemas(schema):
    create_schema = schema["components"]["schemas"]["ProfissionalCreate"]
    assert create_schema["additionalProperties"] is False
    assert create_schema["required"] == ["nome", "categoria"]

    properties = create_schema["properties"]
    assert properties["nome"]["maxLength"] == 160
    assert properties["categoria"]["maxLength"] == 40
    assert properties["conselho"]["anyOf"][0]["maxLength"] == 30
    assert properties["numero_registro"]["anyOf"][0]["maxLength"] == 50
    assert properties["uf_registro"]["anyOf"][0]["maxLength"] == 2

    patch_schema = schema["components"]["schemas"]["ProfissionalPatch"]
    assert patch_schema["additionalProperties"] is False
    assert "required" not in patch_schema
    assert patch_schema["minProperties"] == 1

    response_schema = schema["components"]["schemas"]["ProfissionalResponse"]
    response_properties = response_schema["properties"]

    assert response_properties["id"]["format"] == "uuid"
    assert response_properties["criado_em"]["format"] == "date-time"

    listing = schema["paths"]["/api/v1/profissionais"]["get"]
    parameters = {parameter["name"]: parameter for parameter in listing["parameters"]}
    for name, max_length in (("nome", 160), ("categoria", 40)):
        parameter = parameters[name]
        assert parameter["in"] == "query"
        assert parameter["required"] is False
        schema_property = parameter["schema"].get("anyOf", [parameter["schema"]])[0]
        assert schema_property["maxLength"] == max_length


def test_listar_profissionais_retorna_pagina_e_pagina_vazia(monkeypatch):
    rows = [
        {
            "id": str(uuid4()),
            "nome": "Ana",
            "categoria": "enfermagem",
            "conselho": None,
            "numero_registro": None,
            "uf_registro": None,
            "ativo": 1,
            "criado_em": "2026-11-20T00:00:00",
        },
        {
            "id": str(uuid4()),
            "nome": "Bruno",
            "categoria": "medicina",
            "conselho": "CRM",
            "numero_registro": "12345",
            "uf_registro": "RS",
            "ativo": 1,
            "criado_em": "2026-11-20T00:00:00",
        },
    ]
    calls = []

    def listar(limit, offset, nome=None, categoria=None):
        calls.append((limit, offset, nome, categoria))
        filtered = [
            row
            for row in rows
            if (nome is None or row["nome"] == nome)
            and (categoria is None or row["categoria"] == categoria)
        ]
        return {
            "items": filtered[offset : offset + limit],
            "total": len(filtered),
            "limit": limit,
            "offset": offset,
        }

    monkeypatch.setattr(profissionais_routes.profissionais, "listar", listar)

    with TestClient(create_app(), base_url="http://localhost") as client:
        page = client.get(
            "/api/v1/profissionais",
            params={"limit": 1, "offset": 1},
        )
        empty_page = client.get(
            "/api/v1/profissionais",
            params={"limit": 1, "offset": 5},
        )
        filtered = client.get(
            "/api/v1/profissionais",
            params={"nome": "Ana", "categoria": "enfermagem"},
        )
        empty_filtered_page = client.get(
            "/api/v1/profissionais",
            params={"nome": "Ausente"},
        )

    assert all(
        response.status_code == 200
        for response in (page, empty_page, filtered, empty_filtered_page)
    )
    assert page.json()["items"][0]["nome"] == "Bruno"
    assert page.json()["total"] == 2
    assert page.json()["limit"] == 1
    assert page.json()["offset"] == 1
    assert empty_page.json() == {
        "items": [],
        "total": 2,
        "limit": 1,
        "offset": 5,
    }
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["nome"] == "Ana"
    assert empty_filtered_page.json()["items"] == []
    assert empty_filtered_page.json()["total"] == 0
    assert calls == [
        (1, 1, None, None),
        (1, 5, None, None),
        (20, 0, "Ana", "enfermagem"),
        (20, 0, "Ausente", None),
    ]


def test_entradas_invalidas_falham_antes_do_controller(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Dados inválidos não podem chamar o Controller")

    monkeypatch.setattr(profissionais_routes.profissionais, "criar", forbidden)
    monkeypatch.setattr(profissionais_routes.profissionais, "atualizar", forbidden)

    profissional_id = str(uuid4())

    with TestClient(create_app(), base_url="http://localhost") as client:
        invalid_create = client.post(
            "/api/v1/profissionais",
            json={
                "nome": "Profissional Teste",
                "categoria": "medicina",
                "campo_extra": "nao-permitido",
            },
        )
        invalid_uf = client.post(
            "/api/v1/profissionais",
            json={
                "nome": "Profissional Teste",
                "categoria": "medicina",
                "uf_registro": "XX",
            },
        )
        null_patch = client.patch(
            f"/api/v1/profissionais/{profissional_id}",
            json={"nome": None},
        )
        empty_patch = client.patch(
            f"/api/v1/profissionais/{profissional_id}",
            json={},
        )
        invalid_uuid = client.get("/api/v1/profissionais/not-a-uuid")

    for response in (
        invalid_create,
        invalid_uf,
        null_patch,
        empty_patch,
        invalid_uuid,
    ):
        assert response.status_code == 422
        body = ErrorResponse.model_validate(response.json())
        assert body.error.code == "validation_error"
        assert str(body.error.request_id) == response.headers["x-request-id"]
        UUID(response.headers["x-request-id"])

    assert "campo_extra" not in invalid_create.text


def test_uf_e_normalizada_para_maiusculas():
    from prontuario_backend.views.profissionais import ProfissionalCreate

    profissional = ProfissionalCreate(
        nome="Profissional Teste",
        categoria="medicina",
        uf_registro="rs",
    )

    assert profissional.uf_registro == "RS"


def test_campos_opcionais_aceitam_valores_nulos():
    from prontuario_backend.views.profissionais import ProfissionalCreate

    profissional = ProfissionalCreate(
        nome="Profissional Teste",
        categoria="medicina",
        conselho=None,
        numero_registro=None,
        uf_registro=None,
    )

    assert profissional.conselho is None
    assert profissional.numero_registro is None
    assert profissional.uf_registro is None
