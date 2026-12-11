from datetime import datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from tests.schema import create_domain_tables

from prontuario_backend.config.database import engine
from prontuario_backend.config.settings import get_settings
from prontuario_backend.main import create_app
from prontuario_backend.views.errors import ErrorResponse


@pytest.fixture
def sinais_vitais_data(atendimentos_schema, monkeypatch):
    db = engine()
    try:
        with db.begin() as connection:
            create_domain_tables(connection, "clinico__sinais_vitais")
            paciente_id = str(uuid4())
            unidade_id = str(uuid4())
            autor_id = str(uuid4())
            atendimento_id = str(uuid4())
            connection.execute(
                text(
                    """
                    INSERT INTO cadastro__pacientes
                        (id, identificador, nome, ficticio)
                    VALUES
                        (:id, :identificador, 'Paciente fictício', 1)
                    """
                ),
                {
                    "id": paciente_id,
                    "identificador": f"PAC-{uuid4().hex[:12]}",
                },
            )
            connection.execute(
                text(
                    """
                    INSERT INTO cadastro__unidades
                        (id, codigo, nome, tipo)
                    VALUES
                        (:id, :codigo, 'Unidade fictícia', 'hospitalar')
                    """
                ),
                {
                    "id": unidade_id,
                    "codigo": f"UND-{uuid4().hex[:12]}",
                },
            )
            connection.execute(
                text(
                    """
                    INSERT INTO cadastro__usuarios
                        (id, nome, login, hash_senha, provedor, ativo)
                    VALUES
                        (:id, 'Autor fictício', :login, 'hash-teste', 'local', 1)
                    """
                ),
                {
                    "id": autor_id,
                    "login": f"autor-{uuid4().hex[:12]}",
                },
            )
            connection.execute(
                text(
                    """
                    INSERT INTO cadastro__atendimentos (
                        id, paciente_id, unidade_id, tipo_atendimento,
                        admissao_em, criado_por_usuario_id
                    )
                    VALUES (
                        :id, :paciente_id, :unidade_id, 'internacao',
                        :admissao_em, :autor_id
                    )
                    """
                ),
                {
                    "id": atendimento_id,
                    "paciente_id": paciente_id,
                    "unidade_id": unidade_id,
                    "admissao_em": datetime(2026, 11, 18, 12),
                    "autor_id": autor_id,
                },
            )
        monkeypatch.setenv("ATENDIMENTO_TEST_AUTHOR_ID", autor_id)
        get_settings.cache_clear()
        yield {"atendimento_id": atendimento_id, "autor_id": autor_id}
    finally:
        get_settings.cache_clear()
        with db.begin() as connection:
            connection.execute(
                text("DROP TABLE IF EXISTS clinico__sinais_vitais")
            )


def post_sinais_vitais(client, atendimento_id, payload=None):
    return client.post(
        f"/api/v1/atendimentos/{atendimento_id}/sinais-vitais",
        json=payload
        or {
            "medido_em": "2026-11-18T09:30:00-03:00",
            "observacoes": "Aferição de simulação",
        },
    )


def test_post_get_and_decimal_serialization(
    sinais_vitais_data, atendimentos_schema
):
    atendimento_id = sinais_vitais_data["atendimento_id"]
    payload = {
        "medido_em": "2026-11-18T09:30:00-03:00",
        "pas": "120.50",
        "pad": "80.25",
        "fc": "72.00",
        "temperatura": "36.75",
        "spo2": "98.50",
        "peso": "70.25",
        "altura": "1.75",
        "dor_num": 3,
        "observacoes": "Aferição fictícia",
    }

    with TestClient(create_app(), base_url="http://localhost") as client:
        created = post_sinais_vitais(client, atendimento_id, payload)
        fetched = client.get(f"/api/v1/sinais-vitais/{created.json()['id']}")

    assert created.status_code == 201
    assert created.json()["pas"] == "120.50"
    assert created.json()["pad"] == "80.25"
    assert created.json()["fc"] == "72.00"
    assert created.json()["temperatura"] == "36.75"
    assert created.json()["spo2"] == "98.50"
    assert created.json()["peso"] == "70.25"
    assert created.json()["altura"] == "1.75"
    assert created.json()["medido_em"] == "2026-11-18T12:30:00Z"
    assert "registrado_por_usuario_id" not in created.json()
    assert fetched.status_code == 200
    assert fetched.json() == created.json()
    with atendimentos_schema.connect() as connection:
        autor_salvo = connection.execute(
            text(
                """
                SELECT registrado_por_usuario_id
                FROM clinico__sinais_vitais
                WHERE id = :id
                """
            ),
            {"id": created.json()["id"]},
        ).scalar_one()
    assert autor_salvo == sinais_vitais_data["autor_id"]


def test_list_filters_pagination_and_order(sinais_vitais_data):
    atendimento_id = sinais_vitais_data["atendimento_id"]
    with TestClient(create_app(), base_url="http://localhost") as client:
        older = post_sinais_vitais(
            client,
            atendimento_id,
            {
                "medido_em": "2026-11-18T09:00:00-03:00",
                "fc": "70.00",
            },
        )
        newer = post_sinais_vitais(
            client,
            atendimento_id,
            {
                "medido_em": "2026-11-18T10:00:00-03:00",
                "fc": "72.00",
            },
        )
        page = client.get(
            f"/api/v1/atendimentos/{atendimento_id}/sinais-vitais",
            params={
                "medido_desde": "2026-11-18T12:30:00Z",
                "medido_ate": "2026-11-18T13:30:00Z",
                "limit": 1,
                "offset": 0,
            },
        )
        empty = client.get(
            f"/api/v1/atendimentos/{atendimento_id}/sinais-vitais",
            params={"limit": 1, "offset": 2},
        )

    assert older.status_code == newer.status_code == 201
    assert page.status_code == 200
    assert page.json()["total"] == 1
    assert page.json()["items"][0]["id"] == newer.json()["id"]
    assert page.json()["limit"] == 1
    assert page.json()["offset"] == 0
    assert empty.json() == {"items": [], "total": 2, "limit": 1, "offset": 2}


def test_invalid_inputs_missing_records_and_author_configuration(
    sinais_vitais_data, monkeypatch
):
    atendimento_id = sinais_vitais_data["atendimento_id"]
    missing_id = str(uuid4())
    with TestClient(create_app(), base_url="http://localhost") as client:
        invalid_uuid = client.get("/api/v1/sinais-vitais/not-a-uuid")
        missing = client.get(f"/api/v1/sinais-vitais/{missing_id}")
        missing_atendimento = post_sinais_vitais(client, missing_id)
        naive = post_sinais_vitais(
            client,
            atendimento_id,
            {"medido_em": "2026-11-18T09:30:00"},
        )
        invalid_decimal = post_sinais_vitais(
            client,
            atendimento_id,
            {"medido_em": "2026-11-18T09:30:00Z", "pas": "120.501"},
        )
        extra = post_sinais_vitais(
            client,
            atendimento_id,
            {
                "medido_em": "2026-11-18T09:30:00Z",
                "registrado_por_usuario_id": sinais_vitais_data["autor_id"],
            },
        )
        reversed_period = client.get(
            f"/api/v1/atendimentos/{atendimento_id}/sinais-vitais",
            params={
                "medido_desde": "2026-11-18T13:00:00Z",
                "medido_ate": "2026-11-18T12:00:00Z",
            },
        )

    monkeypatch.setenv("ATENDIMENTO_TEST_AUTHOR_ID", "")
    get_settings.cache_clear()
    with TestClient(create_app(), base_url="http://localhost") as client:
        missing_author = post_sinais_vitais(client, atendimento_id)
    get_settings.cache_clear()

    assert invalid_uuid.status_code == 422
    assert missing.status_code == 404
    assert missing_atendimento.status_code == 404
    assert naive.status_code == 422
    assert invalid_decimal.status_code == 422
    assert extra.status_code == 422
    assert reversed_period.status_code == 422
    assert missing_author.status_code == 503
    assert ErrorResponse.model_validate(missing_author.json()).error.code == "http_503"
