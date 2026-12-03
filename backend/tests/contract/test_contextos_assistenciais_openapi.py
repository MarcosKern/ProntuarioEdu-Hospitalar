from fastapi.testclient import TestClient

from prontuario_backend.main import create_app
from prontuario_backend.views.errors import ErrorResponse


def test_contextos_assistenciais_schemas(schema):
    create_schema = schema["components"]["schemas"]["ContextoAssistencialCreate"]
    assert create_schema["additionalProperties"] is False
    assert create_schema["required"] == [
        "codigo",
        "nome",
        "tipo_atendimento",
    ]
    assert create_schema["properties"]["codigo"]["maxLength"] == 45
    assert create_schema["properties"]["nome"]["maxLength"] == 120
    assert create_schema["properties"]["tipo_atendimento"]["maxLength"] == 30
    nivel_create = create_schema["properties"]["nivel_cuidado"]["anyOf"]
    assert nivel_create[0]["maxLength"] == 50
    assert nivel_create[1]["type"] == "null"

    patch_schema = schema["components"]["schemas"]["ContextoAssistencialPatch"]
    assert patch_schema["additionalProperties"] is False
    assert "required" not in patch_schema
    assert patch_schema["properties"]["nome"]["type"] == "string"
    assert patch_schema["properties"]["tipo_atendimento"]["type"] == "string"
    assert "null" in patch_schema["properties"]["nivel_cuidado"]["anyOf"][1]["type"]


def test_invalid_contexto_inputs_fail_before_controller(monkeypatch):
    from prontuario_backend.routes import contextos_assistenciais as routes

    def forbidden(*args, **kwargs):
        raise AssertionError("Dados inválidos não podem chamar o Controller")

    monkeypatch.setattr(routes.contextos_assistenciais, "criar", forbidden)
    monkeypatch.setattr(routes.contextos_assistenciais, "atualizar", forbidden)
    context_id = "00000000-0000-0000-0000-000000000001"

    with TestClient(create_app(), base_url="http://localhost") as client:
        invalid_create = client.post(
            "/api/v1/contextos-assistenciais",
            json={
                "codigo": "CTX-TESTE-01",
                "nome": "Contexto",
                "tipo_atendimento": "consulta",
                "secret": "never-return-this",
            },
        )
        null_nome = client.patch(
            f"/api/v1/contextos-assistenciais/{context_id}",
            json={"nome": None},
        )
        empty_patch = client.patch(
            f"/api/v1/contextos-assistenciais/{context_id}",
            json={},
        )
        invalid_uuid = client.get("/api/v1/contextos-assistenciais/not-a-uuid")

    for response in (
        invalid_create,
        null_nome,
        empty_patch,
        invalid_uuid,
    ):
        assert response.status_code == 422
        body = ErrorResponse.model_validate(response.json())
        assert body.error.code == "validation_error"
        assert str(body.error.request_id) == response.headers["x-request-id"]
    assert "never-return-this" not in invalid_create.text
