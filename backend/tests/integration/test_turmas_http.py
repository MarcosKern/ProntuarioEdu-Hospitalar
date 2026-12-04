from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from tests.schema import create_domain_tables

from prontuario_backend.main import create_app
from prontuario_backend.models.turmas import buscar_por_codigo
from prontuario_backend.views.errors import ErrorResponse

PROFESSORES = (
    "00000000-0000-0000-0000-000000000501",
    "00000000-0000-0000-0000-000000000502",
)


@pytest.fixture
def turmas(application_schema):
    try:
        with application_schema.begin() as connection:
            for index, professor_id in enumerate(PROFESSORES, start=1):
                connection.execute(
                    text(
                        """
                        INSERT INTO cadastro__usuarios (id, nome, login, provedor)
                        VALUES (:id, :nome, :login, 'test')
                        """
                    ),
                    {
                        "id": professor_id,
                        "nome": f"Professor fictício {index}",
                        "login": f"turmas-professor-{index}",
                    },
                )
            create_domain_tables(connection, "cadastro__turmas")
        yield {"professores": PROFESSORES}
    finally:
        with application_schema.begin() as connection:
            connection.execute(text("DROP TABLE IF EXISTS cadastro__turmas"))
            connection.execute(
                text("DELETE FROM cadastro__usuarios WHERE id IN (:id_a, :id_b)"),
                {"id_a": PROFESSORES[0], "id_b": PROFESSORES[1]},
            )


def _payload(codigo, nome, professor_id, periodo="2026.1"):
    return {
        "codigo": codigo,
        "nome": nome,
        "professor_id": professor_id,
        "periodo": periodo,
    }


def test_post_turma_persists_professor_and_rejects_duplicate_and_missing_professor(
    turmas, application_schema
):
    payload = _payload("TURMA-HTTP-01", "Turma HTTP", turmas["professores"][0])
    with TestClient(create_app(), base_url="http://localhost") as client:
        created = client.post("/api/v1/turmas", json=payload)
        duplicate = client.post("/api/v1/turmas", json=payload)
        missing_professor = client.post(
            "/api/v1/turmas",
            json=_payload("TURMA-HTTP-02", "Sem professor", str(uuid4())),
        )
        invalid_extra = client.post(
            "/api/v1/turmas",
            json=payload | {"status": "encerrada"},
        )

    assert created.status_code == 201
    assert created.json()["codigo"] == payload["codigo"]
    assert created.json()["status"] == "ativa"
    assert duplicate.status_code == 409
    assert ErrorResponse.model_validate(duplicate.json()).error.code == "http_409"
    assert missing_professor.status_code == 404
    assert invalid_extra.status_code == 422

    with application_schema.connect() as connection:
        persisted = connection.execute(
            text(
                """
                SELECT professor_id
                FROM cadastro__turmas
                WHERE id = :id
                """
            ),
            {"id": created.json()["id"]},
        ).scalar_one()
    assert persisted == turmas["professores"][0]


def test_get_turmas_filters_counts_and_paginates(turmas):
    professor_a, professor_b = turmas["professores"]
    with TestClient(create_app(), base_url="http://localhost") as client:
        for codigo, nome, professor_id in (
            ("TURMA-HTTP-11", "Alfa", professor_a),
            ("TURMA-HTTP-12", "Bravo", professor_a),
            ("TURMA-HTTP-13", "Charlie", professor_b),
        ):
            response = client.post(
                "/api/v1/turmas",
                json=_payload(codigo, nome, professor_id),
            )
            assert response.status_code == 201

        first = client.get(
            "/api/v1/turmas",
            params={"professor_id": professor_a, "limit": 1, "offset": 0},
        )
        second = client.get(
            "/api/v1/turmas",
            params={"professor_id": professor_a, "limit": 1, "offset": 1},
        )
        empty = client.get(
            "/api/v1/turmas",
            params={"professor_id": professor_a, "offset": 10},
        )
        other_professor = client.get(
            "/api/v1/turmas",
            params={"professor_id": professor_b},
        )
        invalid_filter = client.get(
            "/api/v1/turmas",
            params={"professor_id": "not-a-uuid"},
        )

    assert first.status_code == second.status_code == empty.status_code == 200
    assert first.json()["total"] == second.json()["total"] == empty.json()["total"] == 2
    assert first.json()["items"][0]["nome"] == "Alfa"
    assert second.json()["items"][0]["nome"] == "Bravo"
    assert empty.json()["items"] == []
    assert other_professor.json()["total"] == 1
    assert invalid_filter.status_code == 422


def test_buscar_turma_por_codigo_retorna_none_se_inexistente(turmas):
    payload = _payload(
        "TURMA-HTTP-14",
        "Turma para busca",
        turmas["professores"][0],
    )
    with TestClient(create_app(), base_url="http://localhost") as client:
        created = client.post("/api/v1/turmas", json=payload)

    assert created.status_code == 201
    found = buscar_por_codigo(payload["codigo"])
    assert found["id"] == created.json()["id"]
    assert found["codigo"] == payload["codigo"]
    assert buscar_por_codigo("TURMA-HTTP-INEXISTENTE") is None


def test_get_turmas_ordena_nomes_iguais_por_id(turmas, application_schema):
    id_maior = "00000000-0000-0000-0000-000000000002"
    id_menor = "00000000-0000-0000-0000-000000000001"
    with application_schema.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO cadastro__turmas (id, codigo, nome, professor_id)
                VALUES (:id, :codigo, :nome, :professor_id)
                """
            ),
            [
                {
                    "id": id_maior,
                    "codigo": "TURMA-HTTP-15",
                    "nome": "Nome repetido",
                    "professor_id": turmas["professores"][0],
                },
                {
                    "id": id_menor,
                    "codigo": "TURMA-HTTP-16",
                    "nome": "Nome repetido",
                    "professor_id": turmas["professores"][0],
                },
            ],
        )

    with TestClient(create_app(), base_url="http://localhost") as client:
        response = client.get("/api/v1/turmas")

    assert response.status_code == 200
    assert [item["id"] for item in response.json()["items"]] == [id_menor, id_maior]
    assert [item["nome"] for item in response.json()["items"]] == [
        "Nome repetido",
        "Nome repetido",
    ]


def test_get_patch_and_encerrar_turma(turmas):
    payload = _payload(
        "TURMA-HTTP-21",
        "Turma inicial",
        turmas["professores"][0],
        periodo="2026.1",
    )
    with TestClient(create_app(), base_url="http://localhost") as client:
        created = client.post("/api/v1/turmas", json=payload)
        turma_id = created.json()["id"]
        found = client.get(f"/api/v1/turmas/{turma_id}")
        patched = client.patch(
            f"/api/v1/turmas/{turma_id}",
            json={"nome": "Turma atualizada", "periodo": "2026.2"},
        )
        invalid_extra = client.patch(
            f"/api/v1/turmas/{turma_id}",
            json={"nome": "Nome inválido", "codigo": "alterado"},
        )
        invalid_period = client.patch(
            f"/api/v1/turmas/{turma_id}",
            json={"periodo": "x" * 41},
        )
        closed = client.post(f"/api/v1/turmas/{turma_id}/encerramento")
        closed_again = client.post(f"/api/v1/turmas/{turma_id}/encerramento")
        missing = client.get(f"/api/v1/turmas/{uuid4()}")
        invalid_uuid = client.get("/api/v1/turmas/not-a-uuid")
        missing_close = client.post(f"/api/v1/turmas/{uuid4()}/encerramento")

    assert created.status_code == 201
    assert found.status_code == patched.status_code == 200
    assert found.json()["id"] == turma_id
    assert patched.json()["nome"] == "Turma atualizada"
    assert patched.json()["codigo"] == payload["codigo"]
    assert patched.json()["periodo"] == "2026.2"
    assert invalid_extra.status_code == invalid_period.status_code == 422
    assert closed.status_code == closed_again.status_code == 200
    assert closed.json()["status"] == closed_again.json()["status"] == "encerrada"
    assert missing.status_code == missing_close.status_code == 404
    assert invalid_uuid.status_code == 422
