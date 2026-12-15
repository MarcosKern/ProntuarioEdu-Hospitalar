from prontuario_backend.main import app


def test_contrato_pacientes():
    schema = app.openapi()
    operations = [
        ("post", "", "criar", "201", {"409", "422"}),
        ("get", "", "listar", "200", {"422"}),
        ("get", "/{id}", "buscar", "200", {"404", "422"}),
        ("patch", "/{id}", "atualizar", "200", {"404", "422"}),
        ("delete", "/{id}", "desativar", "204", {"404", "422"}),
    ]
    for method, suffix, name, status, errors in operations:
        operation = schema["paths"][f"/api/v1/pacientes{suffix}"][method]
        operation_id = "listar_pacientes" if name == "listar" else f"{name}_paciente"
        assert operation["operationId"] == operation_id
        assert operation["tags"] == ["Pacientes"]
        assert {status, *errors} <= operation["responses"].keys()

    schemas = schema["components"]["schemas"]
    assert schemas["PacienteCreate"]["properties"]["identificador"]["maxLength"] == 60
    assert schemas["PacientePatch"]["additionalProperties"] is False
    assert schemas["PacienteResponse"]["properties"]["id"]["format"] == "uuid"
