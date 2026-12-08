def test_turmas_openapi_contract(schema):
    schemas = schema["components"]["schemas"]
    create = schemas["TurmaCreate"]
    assert create["additionalProperties"] is False
    assert create["required"] == ["codigo", "nome", "professor_id"]
    assert create["properties"]["codigo"]["maxLength"] == 50
    assert create["properties"]["nome"]["maxLength"] == 120
    assert create["properties"]["professor_id"]["format"] == "uuid"
    assert any(
        option.get("type") == "string" and option.get("maxLength") == 40
        for option in create["properties"]["periodo"]["anyOf"]
    )
    assert create["examples"][0]["codigo"] == "TURMA-01"

    patch = schemas["TurmaPatch"]
    assert patch["additionalProperties"] is False
    assert patch["minProperties"] == 1
    assert patch["properties"]["nome"]["maxLength"] == 120
    assert any(
        option.get("type") == "string" and option.get("maxLength") == 40
        for option in patch["properties"]["periodo"]["anyOf"]
    )

    response = schemas["TurmaResponse"]["properties"]
    assert response["id"]["format"] == "uuid"
    assert response["professor_id"]["format"] == "uuid"
    assert response["criado_em"]["format"] == "date-time"

    listing = schema["paths"]["/api/v1/turmas"]["get"]
    parameters = {parameter["name"]: parameter for parameter in listing["parameters"]}
    assert parameters["limit"]["schema"]["minimum"] == 1
    assert parameters["limit"]["schema"]["maximum"] == 100
    assert any(
        option.get("format") == "uuid"
        for option in parameters["professor_id"]["schema"]["anyOf"]
    )

    assert schema["paths"]["/api/v1/turmas"]["post"]["responses"]["409"]["description"]
    assert schema["paths"]["/api/v1/turmas/{id}"]["get"]["responses"]["404"][
        "description"
    ]
    assert schema["paths"]["/api/v1/turmas/{id}/encerramento"]["post"]["responses"][
        "200"
    ]["description"]
