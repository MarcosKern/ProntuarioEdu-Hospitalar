from prontuario_backend.main import app


def test_contrato_grupos():
    schema = app.openapi()
    operations = {
        ("/turmas/{turma_id}/grupos", "post"): "201",
        ("/turmas/{turma_id}/grupos", "get"): "200",
        ("/grupos/{id}", "get"): "200",
        ("/grupos/{id}", "patch"): "200",
        ("/grupos/{id}/encerramento", "post"): "200",
        ("/grupos/{grupo_id}/membros", "get"): "200",
        ("/grupos/{grupo_id}/membros", "post"): "201",
        ("/grupos/{grupo_id}/membros/{membro_id}", "delete"): "204",
    }
    ids = set()
    for (path, method), expected in operations.items():
        operation = schema["paths"][f"/api/v1{path}"][method]
        ids.add(operation["operationId"])
        assert operation["tags"] == ["Grupos de trabalho"]
        assert {expected, "404", "422"} <= operation["responses"].keys()
    assert len(ids) == len(operations)
    models = schema["components"]["schemas"]
    assert models["GrupoNome"]["properties"]["nome"]["maxLength"] == 120
    assert models["GrupoMembroCreate"]["properties"]["aluno_id"]["format"] == "uuid"
