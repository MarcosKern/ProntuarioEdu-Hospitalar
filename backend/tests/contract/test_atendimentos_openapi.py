from prontuario_backend.config.settings import get_settings
from prontuario_backend.main import create_app


def test_atendimentos_paths_statuses_and_unique_operation_ids(schema):
    create_path = "/api/v1/pacientes/{paciente_id}/atendimentos"
    id_path = "/api/v1/atendimentos/{id}"

    assert set(schema["paths"][create_path]) == {"get", "post"}
    assert set(schema["paths"][id_path]) == {"get", "patch"}

    operations = [
        schema["paths"][create_path]["post"],
        schema["paths"][create_path]["get"],
        schema["paths"][id_path]["get"],
        schema["paths"][id_path]["patch"],
    ]
    assert len({operation["operationId"] for operation in operations}) == 4
    assert all(operation["tags"] == ["Atendimentos"] for operation in operations)

    assert "201" in operations[0]["responses"]
    assert {"404", "422", "503"} <= set(operations[0]["responses"])
    assert {"200", "404", "422"} <= set(operations[1]["responses"])
    assert {"200", "404", "422"} <= set(operations[2]["responses"])
    assert {"200", "404", "422"} <= set(operations[3]["responses"])


def test_atendimento_input_and_response_schemas(schema):
    schemas = schema["components"]["schemas"]
    create_schema = schemas["AtendimentoCreate"]
    assert create_schema["additionalProperties"] is False
    assert create_schema["required"] == [
        "unidade_id",
        "tipo_atendimento",
        "admissao_em",
    ]
    assert create_schema["properties"]["unidade_id"]["format"] == "uuid"
    assert create_schema["properties"]["tipo_atendimento"]["maxLength"] == 30
    assert create_schema["properties"]["admissao_em"]["format"] == "date-time"
    assert "criado_por_usuario_id" not in create_schema["properties"]

    patch_schema = schemas["AtendimentoPatch"]
    assert patch_schema["additionalProperties"] is False
    assert patch_schema["minProperties"] == 1
    assert "diagnostico_resumo" not in patch_schema.get("required", [])
    assert patch_schema["properties"]["diagnostico_resumo"]["anyOf"][1]["type"] == (
        "null"
    )

    response_schema = schemas["AtendimentoResponse"]
    assert set(response_schema["properties"]) == {
        "id",
        "paciente_id",
        "unidade_id",
        "tipo_atendimento",
        "admissao_em",
        "status",
        "diagnostico_resumo",
    }


def test_atendimento_list_documents_filters_and_pagination(schema):
    operation = schema["paths"]["/api/v1/pacientes/{paciente_id}/atendimentos"]["get"]
    parameters = {parameter["name"]: parameter for parameter in operation["parameters"]}

    assert {"limit", "offset", "tipo_atendimento", "status"} <= set(parameters)
    assert parameters["limit"]["schema"]["minimum"] == 1
    assert parameters["limit"]["schema"]["maximum"] == 100
    for name in ("tipo_atendimento", "status"):
        assert parameters[name]["schema"]["anyOf"][0]["maxLength"] == 30
    assert operation["responses"]["200"]["content"]["application/json"]["schema"][
        "$ref"
    ].endswith("PageResponse_AtendimentoResponse_")


def test_atendimento_routes_are_not_registered_in_production(monkeypatch):
    settings = get_settings().model_copy(update={"app_env": "production"})
    monkeypatch.setattr(
        "prontuario_backend.main.get_settings",
        lambda: settings,
    )

    app = create_app()

    paths = app.openapi()["paths"]
    assert "/api/v1/atendimentos/{id}" not in paths
    assert "/api/v1/pacientes/{paciente_id}/atendimentos" not in paths
