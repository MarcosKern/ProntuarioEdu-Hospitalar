from fastapi.testclient import TestClient

from prontuario_backend.main import create_app

PATHS = {
    ("/api/v1/unidades/{unidade_id}/leitos", "post"): (
        "criar_leito",
        "201",
    ),
    ("/api/v1/unidades/{unidade_id}/leitos", "get"): (
        "listar_leitos",
        "200",
    ),
    ("/api/v1/leitos/{id}", "get"): ("buscar_leito", "200"),
    ("/api/v1/leitos/{id}", "patch"): ("atualizar_leito", "200"),
}


def test_leitos_routes_and_schemas_are_documented():
    app = create_app()
    with TestClient(app, base_url="http://localhost") as client:
        schema = app.openapi()
        docs = client.get("/docs")

    assert docs.status_code == 200
    assert "/openapi.json" in docs.text
    for (path, method), (operation_id, success_status) in PATHS.items():
        operation = schema["paths"][path][method]
        assert operation["operationId"] == operation_id
        assert operation["tags"] == ["Leitos"]
        assert operation["summary"] and operation["description"]
        assert success_status in operation["responses"]
        assert operation.get("security") is None

    create = schema["paths"]["/api/v1/unidades/{unidade_id}/leitos"]["post"]
    create_schema = schema["components"]["schemas"]["LeitoCreate"]
    assert create_schema["additionalProperties"] is False
    assert create_schema["required"] == ["codigo"]
    assert create_schema["properties"]["codigo"]["maxLength"] == 30
    assert create_schema["examples"] == [{"codigo": "LEITO-01"}]
    for status in ("404", "409", "422"):
        assert (
            create["responses"][status]["content"]["application/json"]["schema"][
                "$ref"
            ].endswith("/ErrorResponse")
        )
    assert create["responses"]["201"]["content"]["application/json"]["schema"][
        "$ref"
    ].endswith("/LeitoResponse")

    patch = schema["paths"]["/api/v1/leitos/{id}"]["patch"]
    patch_schema = schema["components"]["schemas"]["LeitoPatch"]
    assert patch_schema["additionalProperties"] is False
    assert "codigo" in patch_schema["properties"]
    assert "required" not in patch_schema
    for status in ("404", "409", "422"):
        assert (
            patch["responses"][status]["content"]["application/json"]["schema"][
                "$ref"
            ].endswith("/ErrorResponse")
        )

    response = schema["components"]["schemas"]["LeitoResponse"]
    assert response["properties"]["id"]["format"] == "uuid"
    assert response["properties"]["unidade_id"]["format"] == "uuid"
    assert response["properties"]["criado_em"]["format"] == "date-time"

    listing = schema["paths"]["/api/v1/unidades/{unidade_id}/leitos"]["get"]
    assert "404" in listing["responses"]
    assert "422" in listing["responses"]
    query = {parameter["name"]: parameter for parameter in listing["parameters"]}
    assert query["limit"]["in"] == query["offset"]["in"] == "query"
    assert query["limit"]["schema"]["default"] == 20
    assert query["offset"]["schema"]["maximum"] == 100000

    get_by_id = schema["paths"]["/api/v1/leitos/{id}"]["get"]
    assert get_by_id["parameters"][0]["schema"]["format"] == "uuid"
    assert "404" in get_by_id["responses"]
    assert "422" in get_by_id["responses"]
