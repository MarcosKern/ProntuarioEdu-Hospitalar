import json

import pytest

CATALOGS = [
    ("/api/v1/unidades", "Unidades", "Unidade"),
    ("/api/v1/medicamentos", "Medicamentos", "Medicamento"),
    (
        "/api/v1/contextos-assistenciais",
        "Contextos assistenciais",
        "ContextoAssistencial",
    ),
    ("/api/v1/profissionais", "Profissionais", "Profissional"),
]
LEITO_PATHS = {
    "/api/v1/unidades/{unidade_id}/leitos",
    "/api/v1/leitos/{id}",
}

AUTH_OPERATION_ERRORS = {
    "login": {"400", "401", "415"},
    "refresh_access": {"400", "401", "422"},
    "change_password": {"400", "401", "403", "422"},
}

OPERATIONS = {
    ("/api/v1/agendamentos", "post"): (
        "criar_agendamento",
        "AgendamentoResponse",
        201,
        None,
    ),
    ("/api/v1/agendamentos", "get"): (
        "listar_agendamentos",
        "PageResponse_AgendamentoResponse_",
        200,
        None,
    ),
    ("/api/v1/agendamentos/{id}", "get"): (
        "buscar_agendamento",
        "AgendamentoResponse",
        200,
        None,
    ),
    ("/api/v1/agendamentos/{id}", "patch"): (
        "reagendar_agendamento",
        "AgendamentoResponse",
        200,
        None,
    ),
    ("/api/v1/agendamentos/{id}/cancelamento", "post"): (
        "cancelar_agendamento",
        "AgendamentoResponse",
        200,
        None,
    ),
    ("/api/v1/turmas/{turma_id}/grupos", "post"): (
        "criar_grupo",
        "GrupoResponse",
        201,
        None,
    ),
    ("/api/v1/turmas/{turma_id}/grupos", "get"): (
        "listar_grupos",
        "PageResponse_GrupoResponse_",
        200,
        None,
    ),
    ("/api/v1/grupos/{id}", "get"): ("buscar_grupo", "GrupoResponse", 200, None),
    ("/api/v1/grupos/{id}", "patch"): ("atualizar_grupo", "GrupoResponse", 200, None),
    ("/api/v1/grupos/{id}/encerramento", "post"): (
        "encerrar_grupo",
        "GrupoResponse",
        200,
        None,
    ),
    ("/api/v1/grupos/{grupo_id}/membros", "get"): (
        "listar_membros_grupo",
        "PageResponse_GrupoMembroResponse_",
        200,
        None,
    ),
    ("/api/v1/grupos/{grupo_id}/membros", "post"): (
        "adicionar_membro_grupo",
        "GrupoMembroResponse",
        201,
        None,
    ),
    ("/api/v1/grupos/{grupo_id}/membros/{membro_id}", "delete"): (
        "encerrar_membro_grupo",
        None,
        204,
        None,
    ),
    ("/health", "get"): ("check_health", "HealthResponse", 200, None),
    ("/api/v1/unidades", "post"): (
        "criar_unidade",
        "UnidadeResponse",
        201,
        None,
    ),
    ("/api/v1/unidades", "get"): (
        "listar_unidades",
        "PageResponse_UnidadeResponse_",
        200,
        None,
    ),
    ("/api/v1/unidades/{id}", "get"): (
        "buscar_unidade",
        "UnidadeResponse",
        200,
        None,
    ),
    ("/api/v1/unidades/{id}", "patch"): (
        "atualizar_unidade",
        "UnidadeResponse",
        200,
        None,
    ),
    ("/api/v1/unidades/{id}", "delete"): (
        "desativar_unidade",
        None,
        204,
        None,
    ),
    ("/api/v1/unidades/{unidade_id}/leitos", "post"): (
        "criar_leito",
        "LeitoResponse",
        201,
        None,
    ),
    ("/api/v1/unidades/{unidade_id}/leitos", "get"): (
        "listar_leitos",
        "PageResponse_LeitoResponse_",
        200,
        None,
    ),
    ("/api/v1/leitos/{id}", "get"): (
        "buscar_leito",
        "LeitoResponse",
        200,
        None,
    ),
    ("/api/v1/leitos/{id}", "patch"): (
        "atualizar_leito",
        "LeitoResponse",
        200,
        None,
    ),
    ("/api/v1/medicamentos", "post"): (
        "criar_medicamento",
        "MedicamentoResponse",
        201,
        None,
    ),
    ("/api/v1/medicamentos", "get"): (
        "listar_medicamentos",
        "PageResponse_MedicamentoResponse_",
        200,
        None,
    ),
    ("/api/v1/medicamentos/{id}", "get"): (
        "buscar_medicamento",
        "MedicamentoResponse",
        200,
        None,
    ),
    ("/api/v1/medicamentos/{id}", "patch"): (
        "atualizar_medicamento",
        "MedicamentoResponse",
        200,
        None,
    ),
    ("/api/v1/medicamentos/{id}", "delete"): (
        "desativar_medicamento",
        None,
        204,
        None,
    ),
    ("/api/v1/contextos-assistenciais", "post"): (
        "criar_contexto_assistencial",
        "ContextoAssistencialResponse",
        201,
        None,
    ),
    ("/api/v1/contextos-assistenciais", "get"): (
        "listar_contextos_assistenciais",
        "PageResponse_ContextoAssistencialResponse_",
        200,
        None,
    ),
    ("/api/v1/contextos-assistenciais/{id}", "get"): (
        "buscar_contexto_assistencial",
        "ContextoAssistencialResponse",
        200,
        None,
    ),
    ("/api/v1/contextos-assistenciais/{id}", "patch"): (
        "atualizar_contexto_assistencial",
        "ContextoAssistencialResponse",
        200,
        None,
    ),
    ("/api/v1/contextos-assistenciais/{id}", "delete"): (
        "desativar_contexto_assistencial",
        None,
        204,
        None,
    ),
    ("/api/v1/profissionais", "post"): (
        "criar_profissional",
        "ProfissionalResponse",
        201,
        None,
    ),
    ("/api/v1/profissionais", "get"): (
        "listar_profissionais",
        "PageResponse_ProfissionalResponse_",
        200,
        None,
    ),
    ("/api/v1/profissionais/{id}", "get"): (
        "buscar_profissional",
        "ProfissionalResponse",
        200,
        None,
    ),
    ("/api/v1/profissionais/{id}", "patch"): (
        "atualizar_profissional",
        "ProfissionalResponse",
        200,
        None,
    ),
    ("/api/v1/profissionais/{id}", "delete"): (
        "desativar_profissional",
        None,
        204,
        None,
    ),
    ("/api/v1/turmas", "post"): ("criar_turma", "TurmaResponse", 201, None),
    ("/api/v1/turmas", "get"): (
        "listar_turmas",
        "PageResponse_TurmaResponse_",
        200,
        None,
    ),
    ("/api/v1/turmas/{id}", "get"): ("buscar_turma", "TurmaResponse", 200, None),
    ("/api/v1/turmas/{id}", "patch"): (
        "atualizar_turma",
        "TurmaResponse",
        200,
        None,
    ),
    ("/api/v1/turmas/{id}/encerramento", "post"): (
        "encerrar_turma",
        "TurmaResponse",
        200,
        None,
    ),
    ("/api/v1/pacientes/{paciente_id}/atendimentos", "post"): (
        "criar_atendimento",
        "AtendimentoResponse",
        201,
        None,
    ),
    ("/api/v1/pacientes/{paciente_id}/atendimentos", "get"): (
        "listar_atendimentos_por_paciente",
        "PageResponse_AtendimentoResponse_",
        200,
        None,
    ),
    ("/api/v1/atendimentos/{id}", "get"): (
        "buscar_atendimento",
        "AtendimentoResponse",
        200,
        None,
    ),
    ("/api/v1/atendimentos/{id}", "patch"): (
        "atualizar_resumo_atendimento",
        "AtendimentoResponse",
        200,
        None,
    ),
    (
        "/api/v1/atendimentos/{atendimento_id}/sinais-vitais",
        "post",
    ): (
        "criar_sinais_vitais",
        "SinaisVitaisResponse",
        201,
        None,
    ),
    (
        "/api/v1/atendimentos/{atendimento_id}/sinais-vitais",
        "get",
    ): (
        "listar_sinais_vitais_por_atendimento",
        "PageResponse_SinaisVitaisResponse_",
        200,
        None,
    ),
    ("/api/v1/sinais-vitais/{id}", "get"): (
        "buscar_sinais_vitais",
        "SinaisVitaisResponse",
        200,
        None,
    ),
    ("/api/v1/me", "get"): (
        "get_current_identity",
        "IdentityResponse",
        200,
        ["identity:read"],
    ),
    ("/api/v1/auth/session", "get"): (
        "get_session_status",
        "SessionResponse",
        200,
        ["identity:read"],
    ),
    ("/api/v1/admin/me", "get"): (
        "get_admin_identity",
        "AdministratorResponse",
        200,
        ["identity:read", "admin:access"],
    ),
    ("/api/v1/auth/token", "post"): ("login", "TokenResponse", 200, None),
    ("/api/v1/auth/refresh", "post"): ("refresh_access", "TokenResponse", 200, None),
    ("/api/v1/auth/logout", "post"): ("logout", None, 204, ["identity:read"]),
    (
        "/api/v1/auth/password",
        "post",
    ): ("change_password", None, 204, ["identity:read"]),
}


def test_openapi_covers_public_operations(schema):
    actual = {
        (path, method)
        for path, methods in schema["paths"].items()
        for method in methods
    }
    assert actual == set(OPERATIONS)
    identifiers = [
        schema["paths"][path][method]["operationId"] for path, method in actual
    ]
    assert len(identifiers) == len(set(identifiers))
    tags = {tag["name"]: tag["description"] for tag in schema["tags"]}
    assert len(tags) == len(schema["tags"])
    assert set(tags) == {
        name
        for path, method in actual
        for name in schema["paths"][path][method]["tags"]
    }
    assert all(tags.values())


DOMAIN_OPERATION_ERRORS = {
    "criar_grupo": {"404", "422"},
    "listar_grupos": {"404", "422"},
    "buscar_grupo": {"404", "422"},
    "atualizar_grupo": {"404", "422"},
    "encerrar_grupo": {"404", "422"},
    "listar_membros_grupo": {"404", "422"},
    "adicionar_membro_grupo": {"422", "404", "409"},
    "encerrar_membro_grupo": {"422", "404", "409"},
}


@pytest.mark.parametrize("path,method", OPERATIONS)
def test_operation_documents_success_errors_and_scopes(schema, path, method):
    identifier, response_model, status, scopes = OPERATIONS[path, method]
    operation = schema["paths"][path][method]
    assert operation["operationId"] == identifier
    assert operation["summary"] and operation["description"]
    assert operation.get("security") == (
        [{"OAuth2PasswordBearer": scopes}, {"BearerToken": []}] if scopes else None
    )

    errors = {"405", "413", "500", "503"}
    if path.startswith("/api/v1/"):
        errors.add("429")
    if scopes:
        errors.update({"401", "403"})
    errors.update(AUTH_OPERATION_ERRORS.get(identifier, ()))
    for prefix, tag, _ in CATALOGS:
        if path not in (prefix, prefix + "/{id}"):
            continue
        assert operation["tags"] == [tag]
        errors.add("422")
        if path.endswith("/{id}"):
            errors.add("404")
            (parameter,) = operation["parameters"]
            assert (parameter["name"], parameter["in"]) == ("id", "path")
            assert parameter["schema"]["format"] == "uuid"
        if method == "post" and tag in ("Unidades", "Contextos assistenciais"):
            errors.add("409")
        break
    if path in LEITO_PATHS:
        assert operation["tags"] == ["Leitos"]
        errors.add("404")
        errors.add("422")
        parameter = next(
            item for item in operation["parameters"] if item["in"] == "path"
        )
        assert parameter["schema"]["format"] == "uuid"
        if method in ("post", "patch"):
            errors.add("415")
            errors.add("409")
    if path.startswith("/api/v1/turmas") and identifier not in DOMAIN_OPERATION_ERRORS:
        errors.add("422")
        if path == "/api/v1/turmas" and method == "post":
            errors.update({"404", "409"})
        elif path != "/api/v1/turmas":
            errors.add("404")
            (parameter,) = operation["parameters"]
            assert (parameter["name"], parameter["in"]) == ("id", "path")
            assert parameter["schema"]["format"] == "uuid"

    if path.startswith("/api/v1/atendimentos/{atendimento_id}/sinais-vitais"):
        assert operation["tags"] == ["Sinais vitais"]
        errors.update({"404", "422"})
        parameter = next(
            item for item in operation["parameters"] if item["in"] == "path"
        )
        assert (parameter["name"], parameter["in"]) == ("atendimento_id", "path")
        assert parameter["schema"]["format"] == "uuid"
        if method == "post":
            errors.add("503")
    elif path == "/api/v1/pacientes/{paciente_id}/atendimentos" or path == (
        "/api/v1/atendimentos/{id}"
    ):
        assert operation["tags"] == ["Atendimentos"]
        errors.update({"404", "422"})
        parameter = next(
            item for item in operation["parameters"] if item["in"] == "path"
        )
        expected_name = "paciente_id" if path.startswith("/api/v1/pacientes/") else "id"
        assert (parameter["name"], parameter["in"]) == (expected_name, "path")
        assert parameter["schema"]["format"] == "uuid"
    if path.startswith("/api/v1/sinais-vitais/"):
        assert operation["tags"] == ["Sinais vitais"]
        errors.update({"404", "422"})
        (parameter,) = operation["parameters"]
        assert (parameter["name"], parameter["in"]) == ("id", "path")
        assert parameter["schema"]["format"] == "uuid"

    if identifier in DOMAIN_OPERATION_ERRORS:
        assert operation["tags"] == ["Grupos de trabalho"]
        errors.update(DOMAIN_OPERATION_ERRORS[identifier])

    if path.startswith("/api/v1/agendamentos"):
        assert operation["tags"] == ["Agendamentos"]
        errors.add("422")
        if method != "get" or "{id}" in path:
            errors.add("404")
        if method == "patch" or path.endswith("/cancelamento"):
            errors.add("409")

    if identifier in PATIENT_OPERATION_ERRORS:
        assert operation["tags"] == ["Pacientes"]
        errors.update(PATIENT_OPERATION_ERRORS[identifier])

    responses = operation["responses"]
    assert set(responses) == {str(status)} | errors
    success = responses[str(status)]
    if response_model:
        assert success["content"]["application/json"]["schema"]["$ref"].endswith(
            "/" + response_model
        )
    else:
        assert "content" not in success

    for code in errors:
        response = responses[code]
        assert response["description"]
        assert response["content"]["application/json"]["schema"]["$ref"] == (
            "#/components/schemas/ErrorResponse"
        )
    if "429" in errors:
        assert responses["429"]["headers"]["Retry-After"]["schema"]["type"] == "integer"


@pytest.mark.parametrize("path,tag,model", CATALOGS)
def test_catalog_documents_body_and_pagination(schema, path, tag, model):
    schemas = schema["components"]["schemas"]
    collection = schema["paths"][path]
    for operation, suffix in (
        (collection["post"], "Create"),
        (schema["paths"][path + "/{id}"]["patch"], "Patch"),
    ):
        assert operation["requestBody"]["content"]["application/json"]["schema"] == {
            "$ref": f"#/components/schemas/{model}{suffix}"
        }
        assert schemas[model + suffix]["examples"]
    patch_schema = schemas[model + "Patch"]
    assert patch_schema["minProperties"] == 1
    assert "default" not in patch_schema["properties"]["nome"]

    response = schemas[model + "Response"]["properties"]
    assert response["id"]["format"] == "uuid"
    assert response["criado_em"]["format"] == "date-time"
    assert response["ativo"]["type"] == "integer"

    listing = collection["get"]
    page_ref = listing["responses"]["200"]["content"]["application/json"]["schema"]
    page = schemas[page_ref["$ref"].rsplit("/", 1)[-1]]["properties"]
    assert page["items"]["items"]["$ref"] == f"#/components/schemas/{model}Response"
    params = {param["name"]: param for param in listing["parameters"]}
    for name, default, minimum, maximum in (
        ("limit", 20, 1, 100),
        ("offset", 0, 0, 100000),
    ):
        assert params[name]["in"] == "query"
        param_schema = params[name]["schema"]
        assert (
            param_schema["default"],
            param_schema["minimum"],
            param_schema["maximum"],
        ) == (default, minimum, maximum)


def test_openapi_references_resolve_and_export_preserves_the_contract(schema, tmp_path):
    def check(value):
        if isinstance(value, dict):
            if "$ref" in value:
                assert value["$ref"].startswith("#/")
                target = schema
                for part in value["$ref"][2:].split("/"):
                    target = target[part.replace("~1", "/").replace("~0", "~")]
                assert target
            for nested in value.values():
                check(nested)
        elif isinstance(value, list):
            for nested in value:
                check(nested)

    check(schema)
    output = tmp_path / "openapi.json"
    output.write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n")
    assert json.loads(output.read_text()) == schema


def test_openapi_documents_input_limits_identifiers_and_protocol_headers(schema):
    schemas = schema["components"]["schemas"]
    assert schemas["IdentityResponse"]["properties"]["subject"]["format"] == "uuid"
    assert schemas["ErrorDetail"]["properties"]["request_id"]["format"] == "uuid"
    assert schemas["RefreshRequest"]["additionalProperties"] is False
    assert schemas["RefreshRequest"]["properties"]["refresh_token"]["maxLength"] == 200
    password = schemas["PasswordChangeRequest"]["properties"]["new_password"]
    assert password["minLength"] == 12 and password["maxLength"] == 128
    assert password["writeOnly"] is True
    assert (
        "WWW-Authenticate"
        in schema["paths"]["/api/v1/me"]["get"]["responses"]["401"]["headers"]
    )
    assert (
        "Retry-After"
        in schema["paths"]["/api/v1/me"]["get"]["responses"]["429"]["headers"]
    )
