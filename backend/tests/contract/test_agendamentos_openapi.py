from prontuario_backend.main import app


def test_contrato_agendamentos():
    schema = app.openapi()
    paths = schema["paths"]
    base = "/api/v1/agendamentos"
    assert {"get", "post"} <= paths[base].keys()
    assert {"get", "patch"} <= paths[f"{base}/{{id}}"].keys()
    assert "post" in paths[f"{base}/{{id}}/cancelamento"]
    assert {"201", "404", "422"} <= paths[base]["post"]["responses"].keys()
    assert {"200", "404", "409", "422"} <= paths[f"{base}/{{id}}"]["patch"][
        "responses"
    ].keys()
    models = schema["components"]["schemas"]
    assert models["AgendamentoCreate"]["additionalProperties"] is False
    assert (
        models["AgendamentoCreate"]["properties"]["inicio_previsto_em"]["format"]
        == "date-time"
    )
    assert "atendimento_id" in models["AgendamentoResponse"]["properties"]
