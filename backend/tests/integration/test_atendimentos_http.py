from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from prontuario_backend.main import create_app
from prontuario_backend.views.errors import ErrorResponse
from tests.schema import create_domain_tables


@pytest.fixture
def atendimentos_schema(application_schema):
    table = "cadastro__atendimentos"
    patient_a = "00000000-0000-0000-0000-000000000201"
    patient_b = "00000000-0000-0000-0000-000000000202"
    unit_id = "00000000-0000-0000-0000-000000000301"
    author_id = "00000000-0000-0000-0000-000000000401"

    with application_schema.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO cadastro__unidades
                    (id, codigo, nome, tipo, ativo)
                VALUES
                    (:id, 'UN-ATEND', 'Unidade atendimento', 'hospitalar', 1)
                """
            ),
            {"id": unit_id},
        )
        connection.execute(
            text(
                """
                INSERT INTO cadastro__pacientes
                    (id, identificador, nome, ficticio, ativo)
                VALUES
                    (:id, :identificador, :nome, 1, 1)
                """
            ),
            [
                {
                    "id": patient_a,
                    "identificador": "PAC-ATEND-A",
                    "nome": "Paciente A",
                },
                {
                    "id": patient_b,
                    "identificador": "PAC-ATEND-B",
                    "nome": "Paciente B",
                },
            ],
        )
        connection.execute(
            text(
                """
                INSERT INTO cadastro__usuarios
                    (id, nome, login, provedor, ativo)
                VALUES
                    (:id, 'Autor atendimento', 'atendimento-teste', 'fixture', 1)
                """
            ),
            {"id": author_id},
        )
        create_domain_tables(
            connection,
            "cadastro__turmas",
            "assistencial__contextos_assistenciais",
            table,
        )

    yield {
        "patient_a": patient_a,
        "patient_b": patient_b,
        "unit": unit_id,
        "author": author_id,
    }

    with application_schema.begin() as connection:
        connection.execute(text("DROP TABLE IF EXISTS cadastro__atendimentos"))
        connection.execute(
            text("DROP TABLE IF EXISTS assistencial__contextos_assistenciais")
        )
        connection.execute(text("DROP TABLE IF EXISTS cadastro__turmas"))
        connection.execute(
            text(
                """
                DELETE FROM cadastro__usuarios
                WHERE id = :author
                """
            ),
            {"author": author_id},
        )
        connection.execute(
            text(
                """
                DELETE FROM cadastro__pacientes
                WHERE id IN (:patient_a, :patient_b)
                """
            ),
            {"patient_a": patient_a, "patient_b": patient_b},
        )
        connection.execute(
            text(
                """
                DELETE FROM cadastro__unidades
                WHERE id = :unit
                """
            ),
            {"unit": unit_id},
        )


def test_create_list_get_patch_and_patient_separation(atendimentos_schema):
    fixture = atendimentos_schema
    payload = {
        "unidade_id": fixture["unit"],
        "tipo_atendimento": "consulta",
        "admissao_em": "2026-11-18T09:00:00-03:00",
    }

    with TestClient(create_app(), base_url="http://localhost") as client:
        invalid_uuid = client.post(
            "/api/v1/pacientes/not-a-uuid/atendimentos",
            json=payload,
        )
        extra = client.post(
            f"/api/v1/pacientes/{fixture['patient_a']}/atendimentos",
            json=payload | {"unexpected": "field"},
        )
        created_a = client.post(
            f"/api/v1/pacientes/{fixture['patient_a']}/atendimentos",
            json=payload,
        )
        created_b = client.post(
            f"/api/v1/pacientes/{fixture['patient_b']}/atendimentos",
            json=payload,
        )
        assert created_a.status_code == 201, created_a.text
        assert created_b.status_code == 201, created_b.text
        missing_patient = client.post(
            f"/api/v1/pacientes/{uuid4()}/atendimentos",
            json=payload,
        )
        missing_unit = client.post(
            f"/api/v1/pacientes/{fixture['patient_a']}/atendimentos",
            json=payload | {"unidade_id": str(uuid4())},
        )
        list_a = client.get(
            f"/api/v1/pacientes/{fixture['patient_a']}/atendimentos"
        )
        list_b = client.get(
            f"/api/v1/pacientes/{fixture['patient_b']}/atendimentos"
        )
        found = client.get(
            f"/api/v1/atendimentos/{created_a.json()['id']}"
        )
        updated = client.patch(
            f"/api/v1/atendimentos/{created_a.json()['id']}",
            json={"diagnostico_resumo": "Resumo corrigido"},
        )
        cleared = client.patch(
            f"/api/v1/atendimentos/{created_a.json()['id']}",
            json={"diagnostico_resumo": None},
        )
        extra_patch = client.patch(
            f"/api/v1/atendimentos/{created_a.json()['id']}",
            json={"diagnostico_resumo": "ok", "unexpected": "field"},
        )
        missing = client.get(f"/api/v1/atendimentos/{uuid4()}")

    assert invalid_uuid.status_code == extra.status_code == 422
    assert created_a.status_code == 201, created_a.text
    assert created_b.status_code == 201, created_b.text
    assert missing_patient.status_code == missing_unit.status_code == 404
    assert list_a.status_code == list_b.status_code == found.status_code == 200
    assert list_a.json()["total"] == 1
    assert list_b.json()["total"] == 1
    assert list_a.json()["items"][0]["paciente_id"] == fixture["patient_a"]
    assert list_b.json()["items"][0]["paciente_id"] == fixture["patient_b"]
    assert found.json()["diagnostico_resumo"] is None
    assert updated.status_code == cleared.status_code == 200
    assert updated.json()["diagnostico_resumo"] == "Resumo corrigido"
    assert cleared.json()["diagnostico_resumo"] is None
    assert extra_patch.status_code == 422
    assert missing.status_code == 404
