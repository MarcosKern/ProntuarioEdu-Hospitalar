from datetime import datetime, timedelta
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
def atendimentos_schema(application_schema):
    db = engine()
    with db.begin() as connection:
        connection.execute(text("DROP TABLE IF EXISTS cadastro__atendimentos"))
        connection.execute(text("DROP TABLE IF EXISTS cadastro__turmas"))
        connection.execute(
            text("DROP TABLE IF EXISTS assistencial__contextos_assistenciais")
        )
        create_domain_tables(
            connection,
            "cadastro__turmas",
            "assistencial__contextos_assistenciais",
            "cadastro__atendimentos",
        )

    yield db

    with db.begin() as connection:
        connection.execute(text("DROP TABLE IF EXISTS cadastro__atendimentos"))
        connection.execute(text("DROP TABLE IF EXISTS cadastro__turmas"))
        connection.execute(
            text("DROP TABLE IF EXISTS assistencial__contextos_assistenciais")
        )


@pytest.fixture
def atendimento_data(atendimentos_schema, monkeypatch):
    with atendimentos_schema.begin() as connection:
        paciente_a = inserir_paciente(connection)
        paciente_b = inserir_paciente(connection)
        paciente_real = inserir_paciente(connection, ficticio=False)
        unidade_id, autor_id = inserir_unidade_e_autor(connection)

    monkeypatch.setenv("ATENDIMENTO_TEST_AUTHOR_ID", autor_id)
    get_settings.cache_clear()
    yield {
        "paciente_a": paciente_a,
        "paciente_b": paciente_b,
        "paciente_real": paciente_real,
        "unidade_id": unidade_id,
        "autor_id": autor_id,
    }
    get_settings.cache_clear()


def inserir_paciente(connection, *, ficticio=True):
    paciente_id = str(uuid4())
    connection.execute(
        text("""
            INSERT INTO cadastro__pacientes
                (id, identificador, nome, ficticio)
            VALUES (:id, :identificador, :nome, :ficticio)
        """),
        {
            "id": paciente_id,
            "identificador": f"PAC-{uuid4().hex[:12]}",
            "nome": "Paciente de Teste",
            "ficticio": int(ficticio),
        },
    )
    return paciente_id


def inserir_unidade_e_autor(connection):
    unidade_id = str(uuid4())
    autor_id = str(uuid4())
    connection.execute(
        text("""
            INSERT INTO cadastro__unidades (id, codigo, nome, tipo)
            VALUES (:id, :codigo, 'Unidade de Teste', 'hospitalar')
        """),
        {"id": unidade_id, "codigo": f"UND-{uuid4().hex[:12]}"},
    )
    connection.execute(
        text("""
            INSERT INTO cadastro__usuarios
                (id, nome, login, hash_senha, provedor, ativo)
            VALUES (:id, 'Autor de Teste', :login, 'hash-teste', 'local', 1)
        """),
        {"id": autor_id, "login": f"autor-{uuid4().hex[:12]}"},
    )
    return unidade_id, autor_id


def post_atendimento(
    client, paciente_id, unidade_id, *, tipo="consulta", admissao=None
):
    return client.post(
        f"/api/v1/pacientes/{paciente_id}/atendimentos",
        json={
            "unidade_id": unidade_id,
            "tipo_atendimento": tipo,
            "admissao_em": admissao or "2026-12-01T10:00:00-03:00",
        },
    )


def test_post_get_and_patch_atendimento(atendimentos_schema, atendimento_data):
    with TestClient(create_app(), base_url="http://localhost") as client:
        created = post_atendimento(
            client,
            atendimento_data["paciente_a"],
            atendimento_data["unidade_id"],
        )
        fetched = client.get(f"/api/v1/atendimentos/{created.json()['id']}")
        updated = client.patch(
            f"/api/v1/atendimentos/{created.json()['id']}",
            json={"diagnostico_resumo": "Resumo atualizado"},
        )
        cleared = client.patch(
            f"/api/v1/atendimentos/{created.json()['id']}",
            json={"diagnostico_resumo": None},
        )

    assert created.status_code == 201
    body = created.json()
    assert body["paciente_id"] == atendimento_data["paciente_a"]
    assert body["unidade_id"] == atendimento_data["unidade_id"]
    assert body["status"] == "ativo"
    assert body["diagnostico_resumo"] is None
    assert datetime.fromisoformat(body["admissao_em"]).utcoffset() == timedelta(0)
    assert "criado_por_usuario_id" not in body
    with atendimentos_schema.connect() as connection:
        autor_salvo = connection.execute(
            text("""
                SELECT criado_por_usuario_id
                FROM cadastro__atendimentos
                WHERE id = :id
            """),
            {"id": body["id"]},
        ).scalar_one()
    assert autor_salvo == atendimento_data["autor_id"]
    assert fetched.status_code == 200
    assert fetched.json() == body
    assert updated.status_code == 200
    assert updated.json() == body | {"diagnostico_resumo": "Resumo atualizado"}
    assert cleared.status_code == 200
    assert cleared.json() == body


def test_list_atendimentos_filters_pages_and_separates_patients(atendimento_data):
    with TestClient(create_app(), base_url="http://localhost") as client:
        older = post_atendimento(
            client,
            atendimento_data["paciente_a"],
            atendimento_data["unidade_id"],
            tipo="internacao",
            admissao="2026-12-01T10:00:00Z",
        )
        newer = post_atendimento(
            client,
            atendimento_data["paciente_a"],
            atendimento_data["unidade_id"],
            tipo="consulta",
            admissao="2026-12-02T10:00:00Z",
        )
        other_patient = post_atendimento(
            client,
            atendimento_data["paciente_b"],
            atendimento_data["unidade_id"],
            tipo="internacao",
        )
        filtered = client.get(
            f"/api/v1/pacientes/{atendimento_data['paciente_a']}/atendimentos",
            params={"tipo_atendimento": "internacao", "status": "ativo"},
        )
        first_page = client.get(
            f"/api/v1/pacientes/{atendimento_data['paciente_a']}/atendimentos",
            params={"limit": 1, "offset": 0},
        )
        empty_page = client.get(
            f"/api/v1/pacientes/{atendimento_data['paciente_a']}/atendimentos",
            params={"limit": 1, "offset": 2},
        )
        list_b = client.get(
            f"/api/v1/pacientes/{atendimento_data['paciente_b']}/atendimentos"
        )

    assert older.status_code == newer.status_code == other_patient.status_code == 201
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["id"] == older.json()["id"]
    assert first_page.status_code == 200
    assert first_page.json()["items"][0]["id"] == newer.json()["id"]
    assert first_page.json()["items"][0]["diagnostico_resumo"] is None
    assert empty_page.json() == {
        "items": [],
        "total": 2,
        "limit": 1,
        "offset": 2,
    }
    assert [item["id"] for item in list_b.json()["items"]] == [
        other_patient.json()["id"]
    ]


def test_invalid_inputs_missing_records_and_author_configuration(
    atendimento_data, monkeypatch
):
    missing_id = str(uuid4())
    with TestClient(create_app(), base_url="http://localhost") as client:
        invalid_uuid = client.get("/api/v1/atendimentos/not-a-uuid")
        missing_record = client.get(f"/api/v1/atendimentos/{missing_id}")
        missing_patient = post_atendimento(
            client, missing_id, atendimento_data["unidade_id"]
        )
        missing_unit = post_atendimento(
            client,
            atendimento_data["paciente_a"],
            str(uuid4()),
        )
        naive_datetime = post_atendimento(
            client,
            atendimento_data["paciente_a"],
            atendimento_data["unidade_id"],
            admissao="2026-12-01T10:00:00",
        )
        extra_author = client.post(
            f"/api/v1/pacientes/{atendimento_data['paciente_a']}/atendimentos",
            json={
                "unidade_id": atendimento_data["unidade_id"],
                "tipo_atendimento": "consulta",
                "admissao_em": "2026-12-01T10:00:00Z",
                "criado_por_usuario_id": atendimento_data["autor_id"],
            },
        )
        empty_patch = client.patch(
            f"/api/v1/atendimentos/{missing_id}",
            json={},
        )
        extra_patch = client.patch(
            f"/api/v1/atendimentos/{missing_id}",
            json={"diagnostico_resumo": "x", "status": "alta"},
        )

    monkeypatch.setenv("ATENDIMENTO_TEST_AUTHOR_ID", "")
    get_settings.cache_clear()
    with TestClient(create_app(), base_url="http://localhost") as client:
        missing_author = post_atendimento(
            client,
            atendimento_data["paciente_a"],
            atendimento_data["unidade_id"],
        )
    get_settings.cache_clear()

    assert invalid_uuid.status_code == 422
    assert missing_record.status_code == 404
    assert missing_patient.status_code == 404
    assert missing_unit.status_code == 404
    assert naive_datetime.status_code == 422
    assert extra_author.status_code == 422
    assert empty_patch.status_code == 422
    assert extra_patch.status_code == 422
    assert missing_author.status_code == 503
    assert ErrorResponse.model_validate(missing_author.json()).error.code == "http_503"


def test_real_patient_records_cannot_be_read_or_updated(
    atendimentos_schema, atendimento_data
):
    atendimento_id = str(uuid4())
    with atendimentos_schema.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO cadastro__atendimentos (
                    id, paciente_id, unidade_id, tipo_atendimento, admissao_em,
                    diagnostico_resumo, criado_por_usuario_id
                )
                VALUES (
                    :id, :paciente_id, :unidade_id, 'consulta', :admissao_em,
                    'Resumo protegido', :autor_id
                )
            """),
            {
                "id": atendimento_id,
                "paciente_id": atendimento_data["paciente_real"],
                "unidade_id": atendimento_data["unidade_id"],
                "admissao_em": datetime(2026, 12, 1, 10),
                "autor_id": atendimento_data["autor_id"],
            },
        )

    with TestClient(create_app(), base_url="http://localhost") as client:
        fetched = client.get(f"/api/v1/atendimentos/{atendimento_id}")
        updated = client.patch(
            f"/api/v1/atendimentos/{atendimento_id}",
            json={"diagnostico_resumo": "Não deve alterar"},
        )

    with atendimentos_schema.connect() as connection:
        summary = connection.execute(
            text(
                "SELECT diagnostico_resumo FROM cadastro__atendimentos WHERE id = :id"
            ),
            {"id": atendimento_id},
        ).scalar_one()

    assert fetched.status_code == 404
    assert updated.status_code == 404
    assert summary == "Resumo protegido"
