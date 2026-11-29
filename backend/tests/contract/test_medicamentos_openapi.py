from fastapi.testclient import TestClient

from prontuario_backend.main import create_app
from prontuario_backend.routes import medicamentos as medicamentos_routes
from prontuario_backend.views.errors import ErrorResponse


def _string_schema(properties, name):
    schema = properties[name]
    if "anyOf" in schema:
        return next(item for item in schema["anyOf"] if item.get("type") == "string")
    return schema


def test_medicamentos_schemas(schema):
    schemas = schema["components"]["schemas"]
    create_schema = schemas["MedicamentoCreate"]
    assert create_schema["additionalProperties"] is False
    assert create_schema["required"] == ["nome"]
    assert create_schema["properties"]["nome"]["maxLength"] == 160
    assert (
        _string_schema(create_schema["properties"], "principio_ativo")["maxLength"]
        == 160
    )
    assert (
        _string_schema(create_schema["properties"], "nome_comercial")["maxLength"]
        == 160
    )
    assert (
        _string_schema(create_schema["properties"], "forma_farmaceutica")["maxLength"]
        == 80
    )
    assert create_schema["examples"][0] == {
        "nome": "Medicamento de demonstração",
        "forma_farmaceutica": "comprimido",
    }

    patch_schema = schemas["MedicamentoPatch"]
    assert patch_schema["additionalProperties"] is False
    assert "required" not in patch_schema
    assert patch_schema["properties"]["nome"]["type"] == "string"

    listing = schema["paths"]["/api/v1/medicamentos"]["get"]
    query = {parameter["name"]: parameter for parameter in listing["parameters"]}
    assert {"limit", "offset", "nome"} <= query.keys()
    assert query["nome"]["in"] == "query"


def test_invalid_medicamento_inputs_fail_before_controller(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("Dados inválidos não podem chamar o Controller")

    monkeypatch.setattr(medicamentos_routes.medicamentos, "criar", forbidden)
    monkeypatch.setattr(medicamentos_routes.medicamentos, "atualizar", forbidden)

    with TestClient(create_app(), base_url="http://localhost") as client:
        invalid_create = client.post(
            "/api/v1/medicamentos",
            json={"nome": "Medicamento", "extra": "never-return-this"},
        )
        null_name = client.patch(
            "/api/v1/medicamentos/00000000-0000-0000-0000-000000000001",
            json={"nome": None},
        )
        empty_patch = client.patch(
            "/api/v1/medicamentos/00000000-0000-0000-0000-000000000001",
            json={},
        )
        invalid_uuid = client.get("/api/v1/medicamentos/not-a-uuid")

    for response in (invalid_create, null_name, empty_patch, invalid_uuid):
        assert response.status_code == 422
        body = ErrorResponse.model_validate(response.json())
        assert body.error.code == "validation_error"
        assert str(body.error.request_id) == response.headers["x-request-id"]
    assert "never-return-this" not in invalid_create.text
