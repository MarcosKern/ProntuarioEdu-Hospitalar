from datetime import UTC, datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from tests.schema import create_domain_tables

from prontuario_backend.main import create_app


@pytest.fixture
def atendimentos_schema(application_schema):
    table = "cadastro__atendimentos"
    patient_a = "00000000-0000-0000-0000-000000000201"
    patient_b = "00000000-0000-0000-0000-000000000202"
    patient_nonfictional = "00000000-0000-0000-0000-000000000203"
    unit_id = "00000000-0000-0000-0000-000000000301"
    author_id = "00000000-0000-0000-0000-000000000401"
    nonfictional_attendance_id = str(uuid4())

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
                    (:id, :identificador, :nome, :ficticio, 1)
                """
            ),
            [
                {
                    "id": patient_a,
                    "identificador": "PAC-ATEND-A",
                    "nome": "Paciente A",
                    "ficticio": 1,
                },
                {
                    "id": patient_b,
                    "identificador": "PAC-ATEND-B",
                    "nome": "Paciente B",
                    "ficticio": 1,
                },
                {
                    "id": patient_nonfictional,
                    "identificador": "PAC-ATEND-NF",
                    "nome": "Paciente não fictício",
                    "ficticio": 0,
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
        connection.execute(
            text(
                """
                INSERT INTO cadastro__atendimentos (
                    id, paciente_id, unidade_id, tipo_atendimento,
                    diagnostico_resumo, admissao_em, status,
                    criado_por_usuario_id
                )
                VALUES (
                    :id, :paciente_id, :unidade_id, 'consulta',
                    'Resumo não fictício', '2026-11-18 12:00:00',
                    'ativo', :autor_id
                )
                """
            ),
            {
                "id": nonfictional_attendance_id,
                "paciente_id": patient_nonfictional,
                "unidade_id": unit_id,
                "autor_id": author_id,
            },
        )

    yield {
        "patient_a": patient_a,
        "patient_b": patient_b,
        "nonfictional_attendance": nonfictional_attendance_id,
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
                WHERE id IN (:patient_a, :patient_b, :patient_nonfictional)
                """
            ),
            {
                "patient_a": patient_a,
                "patient_b": patient_b,
                "patient_nonfictional": patient_nonfictional,
            },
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


def test_create_list_get_patch_and_patient_separation(
    atendimentos_schema, application_schema
):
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
        list_a = client.get(f"/api/v1/pacientes/{fixture['patient_a']}/atendimentos")
        list_b = client.get(f"/api/v1/pacientes/{fixture['patient_b']}/atendimentos")
        found = client.get(f"/api/v1/atendimentos/{created_a.json()['id']}")
        nonfictitious = client.get(
            f"/api/v1/atendimentos/{fixture['nonfictional_attendance']}"
        )
        nonfictitious_patch = client.patch(
            f"/api/v1/atendimentos/{fixture['nonfictional_attendance']}",
            json={"diagnostico_resumo": "Não pode alterar"},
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
    expected_admission = datetime(2026, 11, 18, 12, 0, tzinfo=UTC)
    listed_admission = datetime.fromisoformat(
        list_a.json()["items"][0]["admissao_em"].replace("Z", "+00:00")
    )
    found_admission = datetime.fromisoformat(
        found.json()["admissao_em"].replace("Z", "+00:00")
    )
    assert listed_admission == found_admission == expected_admission
    assert found.json()["diagnostico_resumo"] is None
    assert updated.status_code == cleared.status_code == 200
    assert updated.json()["diagnostico_resumo"] == "Resumo corrigido"
    assert cleared.json()["diagnostico_resumo"] is None
    assert extra_patch.status_code == 422
    assert missing.status_code == 404
    assert nonfictitious.status_code == nonfictitious_patch.status_code == 404
    with application_schema.connect() as connection:
        summary = connection.execute(
            text(
                """
                SELECT diagnostico_resumo
                FROM cadastro__atendimentos
                WHERE id = :id
                """
            ),
            {"id": fixture["nonfictional_attendance"]},
        ).scalar_one()
    assert summary == "Resumo não fictício"
