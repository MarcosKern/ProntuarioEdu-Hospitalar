from prontuario_backend.main import create_app


def test_sinais_vitais_paths_statuses_and_unique_operation_ids(schema):
    collection = "/api/v1/atendimentos/{atendimento_id}/sinais-vitais"
    detail = "/api/v1/sinais-vitais/{id}"

    assert set(schema["paths"][collection]) == {"get", "post"}
    assert set(schema["paths"][detail]) == {"get"}

    operations = [
        schema["paths"][collection]["post"],
        schema["paths"][collection]["get"],
        schema["paths"][detail]["get"],
    ]
    assert len({operation["operationId"] for operation in operations}) == 3
    assert all(operation["tags"] == ["Sinais vitais"] for operation in operations)
    assert {"201", "404", "422", "503"} <= set(operations[0]["responses"])
    assert {"200", "404", "422"} <= set(operations[1]["responses"])
    assert {"200", "404", "422"} <= set(operations[2]["responses"])


def test_sinais_vitais_input_response_and_decimal_schemas(schema):
    schemas = schema["components"]["schemas"]
    create_schema = schemas["SinaisVitaisCreate"]
    assert create_schema["additionalProperties"] is False
    assert create_schema["required"] == ["medido_em"]
    assert create_schema["properties"]["medido_em"]["format"] == "date-time"
    assert "registrado_por_usuario_id" not in create_schema["properties"]
    assert create_schema["examples"][0]["medido_em"] == (
        "2026-11-18T09:30:00-03:00"
    )

    for field, precision, scale in (
        ("pas", 7, 2),
        ("pad", 7, 2),
        ("fc", 7, 2),
        ("fr", 7, 2),
        ("temperatura", 5, 2),
        ("spo2", 5, 2),
        ("glicemia", 8, 2),
        ("diurese", 12, 2),
        ("peso", 8, 2),
        ("altura", 8, 2),
    ):
        field_schema = create_schema["properties"][field]["anyOf"][0]
        assert field_schema["type"] == "string"
        assert field_schema["format"] == "decimal"
        assert field_schema["maxDigits"] == precision
        assert field_schema["decimalPlaces"] == scale

    response_schema = schemas["SinaisVitaisResponse"]
    assert set(response_schema["properties"]) == {
        "id",
        "atendimento_id",
        "medido_em",
        "pas",
        "pad",
        "fc",
        "fr",
        "temperatura",
        "spo2",
        "glicemia",
        "diurese",
        "peso",
        "altura",
        "dor_num",
        "observacoes",
        "criado_em",
    }
    assert "registrado_por_usuario_id" not in response_schema["properties"]
    assert response_schema["properties"]["pas"]["anyOf"][0]["format"] == "decimal"
    for operation in (
        schema["paths"][
            "/api/v1/atendimentos/{atendimento_id}/sinais-vitais"
        ]["post"],
        schema["paths"][
            "/api/v1/atendimentos/{atendimento_id}/sinais-vitais"
        ]["get"],
        schema["paths"]["/api/v1/sinais-vitais/{id}"]["get"],
    ):
        assert operation["responses"]["404"]["content"]["application/json"]["example"]
        assert operation["responses"]["422"]["content"]["application/json"]["example"]


def test_sinais_vitais_list_documents_filters_and_pagination(schema):
    operation = schema["paths"][
        "/api/v1/atendimentos/{atendimento_id}/sinais-vitais"
    ]["get"]
    parameters = {parameter["name"]: parameter for parameter in operation["parameters"]}

    assert {"limit", "offset", "medido_desde", "medido_ate"} <= set(parameters)
    assert parameters["medido_desde"]["schema"]["anyOf"][0]["format"] == "date-time"
    assert parameters["medido_ate"]["schema"]["anyOf"][0]["format"] == "date-time"
    page_ref = operation["responses"]["200"]["content"]["application/json"]["schema"]
    assert page_ref["$ref"].endswith("PageResponse_SinaisVitaisResponse_")


def test_sinais_vitais_routes_are_not_registered_in_production(monkeypatch):
    from prontuario_backend.config.settings import get_settings

    settings = get_settings().model_copy(update={"app_env": "production"})
    monkeypatch.setattr("prontuario_backend.main.get_settings", lambda: settings)

    paths = create_app().openapi()["paths"]
    assert "/api/v1/atendimentos/{atendimento_id}/sinais-vitais" not in paths
    assert "/api/v1/sinais-vitais/{id}" not in paths
