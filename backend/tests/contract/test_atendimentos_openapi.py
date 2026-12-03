from fastapi.testclient import TestClient

from prontuario_backend.main import create_app
from prontuario_backend.views.errors import ErrorResponse


def test_atendimentos_schemas_and_routes(schema):
    assert {
        "/api/v1/pacientes/{paciente_id}/atendimentos",
        "/api/v1/atendimentos/{atendimento_id}",
    }.issubset(schema["paths"])

    patient_routes = schema["paths"][
        "/api/v1/pacientes/{paciente_id}/atendimentos"
    ]
    assert set(patient_routes) >= {"get", "post"}

    attendance_routes = schema["paths"]["/api/v1/atendimentos/{atendimento_id}"]
    assert set(attendance_routes) >= {"get", "patch"}

    create_schema = schema["components"]["schemas"]["AtendimentoCreate"]
    assert create_schema["additionalProperties"] is False
    assert create_schema["required"] == [
        "unidade_id",
        "tipo_atendimento",
        "admissao_em",
    ]
    assert create_schema["properties"]["tipo_atendimento"]["maxLength"] == 30
    assert create_schema["properties"]["admissao_em"]["format"] == "date-time"

    patch_schema = schema["components"]["schemas"]["AtendimentoPatch"]
    assert patch_schema["additionalProperties"] is False
    assert "required" not in patch_schema


def test_invalid_atendimento_inputs_fail_before_controller(monkeypatch):
    from prontuario_backend.routes import atendimentos as routes

    def forbidden(*args, **kwargs):
        raise AssertionError("Dados inválidos não podem chamar o Controller")

    monkeypatch.setattr(routes.atendimentos, "criar", forbidden)
    monkeypatch.setattr(routes.atendimentos, "atualizar", forbidden)

    with TestClient(create_app(), base_url="http://localhost") as client:
        invalid_create = client.post(
            "/api/v1/pacientes/not-a-uuid/atendimentos",
            json={
                "unidade_id": "fcf58226-0d94-4ba3-9b82-074890cc648e",
                "tipo_atendimento": "consulta",
                "admissao_em": "2026-11-18T09:00:00-03:00",
            },
        )
        extra_create = client.post(
            "/api/v1/pacientes/00000000-0000-0000-0000-000000000001/atendimentos",
            json={
                "unidade_id": "fcf58226-0d94-4ba3-9b82-074890cc648e",
                "tipo_atendimento": "consulta",
                "admissao_em": "2026-11-18T09:00:00-03:00",
                "unexpected": "field",
            },
        )
        empty_patch = client.patch(
            "/api/v1/atendimentos/00000000-0000-0000-0000-000000000010",
            json={},
        )

    for response in (invalid_create, extra_create, empty_patch):
        assert response.status_code == 422
        body = ErrorResponse.model_validate(response.json())
        assert body.error.code == "validation_error"
