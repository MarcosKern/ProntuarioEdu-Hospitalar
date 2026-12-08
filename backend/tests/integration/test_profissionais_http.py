from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import text

from prontuario_backend.main import create_app
from prontuario_backend.views.errors import ErrorResponse


def test_post_profissional_cria_e_permite_nome_duplicado(profissionais):
    payload = {
        "nome": "Ana",
        "categoria": "estudante",
    }
    invalid_payload = payload | {"unexpected": "field"}

    with TestClient(create_app(), base_url="http://localhost") as client:
        invalid = client.post(
            "/api/v1/profissionais",
            json=invalid_payload,
        )
        created = client.post(
            "/api/v1/profissionais",
            json=payload,
        )

    assert invalid.status_code == 422
    assert ErrorResponse.model_validate(invalid.json()).error.code == "validation_error"
    assert created.status_code == 201
    assert created.json()["id"]
    assert created.json()["nome"] == payload["nome"]
    assert created.json()["categoria"] == payload["categoria"]
    assert created.json()["conselho"] is None
    assert created.json()["numero_registro"] is None
    assert created.json()["uf_registro"] is None
    assert created.json()["ativo"] == 1
    assert created.json()["criado_em"] is not None


def test_post_profissional_rejeita_uf_invalida(profissionais):
    with TestClient(create_app(), base_url="http://localhost") as client:
        response = client.post(
            "/api/v1/profissionais",
            json={
                "nome": "Profissional Inválido",
                "categoria": "medico",
                "uf_registro": "XX",
            },
        )

    assert response.status_code == 422
    assert (
        ErrorResponse.model_validate(response.json()).error.code == "validation_error"
    )


def test_get_profissionais_paginates_and_omits_inactive(profissionais):
    with TestClient(create_app(), base_url="http://localhost") as client:
        first = client.get(
            "/api/v1/profissionais",
            params={"limit": 1, "offset": 0},
        )
        second = client.get(
            "/api/v1/profissionais",
            params={"limit": 1, "offset": 1},
        )
        empty = client.get(
            "/api/v1/profissionais",
            params={"offset": 20},
        )
        invalid_pagination = client.get(
            "/api/v1/profissionais",
            params={"limit": 0},
        )
        filtered_by_name = client.get(
            "/api/v1/profissionais",
            params={"nome": "Ana"},
        )
        filtered_by_category = client.get(
            "/api/v1/profissionais",
            params={"categoria": "medico"},
        )
        filtered_by_both = client.get(
            "/api/v1/profissionais",
            params={"nome": "Ana", "categoria": "enfermeiro"},
        )
        empty_filtered_page = client.get(
            "/api/v1/profissionais",
            params={"nome": "Não cadastrado"},
        )

    assert first.status_code == second.status_code == empty.status_code == 200
    assert invalid_pagination.status_code == 422

    assert (
        ErrorResponse.model_validate(invalid_pagination.json()).error.code
        == "validation_error"
    )

    assert first.json()["total"] == second.json()["total"] == 3
    assert first.json()["items"][0]["nome"] == "Ana"
    assert second.json()["items"][0]["nome"] == "Ana"
    assert first.json()["items"][0]["id"] != second.json()["items"][0]["id"]
    assert empty.json()["items"] == []
    assert filtered_by_name.json()["total"] == 2
    assert {item["nome"] for item in filtered_by_name.json()["items"]} == {"Ana"}
    assert filtered_by_category.json()["total"] == 1
    assert filtered_by_category.json()["items"][0]["categoria"] == "medico"
    assert filtered_by_both.json()["total"] == 1
    assert filtered_by_both.json()["items"][0]["categoria"] == "enfermeiro"
    assert empty_filtered_page.json()["items"] == []
    assert empty_filtered_page.json()["total"] == 0

    listed_ids = {item["id"] for item in first.json()["items"] + second.json()["items"]}
    assert profissionais[3]["id"] not in listed_ids
    assert all(
        item["ativo"] == 1 for item in first.json()["items"] + second.json()["items"]
    )


def test_get_profissional_by_id_returns_not_found(profissionais):
    with TestClient(create_app(), base_url="http://localhost") as client:
        found = client.get(f"/api/v1/profissionais/{profissionais[0]['id']}")
        missing = client.get(f"/api/v1/profissionais/{uuid4()}")
        invalid_uuid = client.get("/api/v1/profissionais/not-a-uuid")

    assert found.status_code == 200
    assert found.json()["id"] == profissionais[0]["id"]
    assert found.json()["nome"] == profissionais[0]["nome"]

    assert missing.status_code == 404
    assert invalid_uuid.status_code == 422

    assert ErrorResponse.model_validate(missing.json()).error.code == "http_404"
    assert (
        ErrorResponse.model_validate(invalid_uuid.json()).error.code
        == "validation_error"
    )


def test_patch_profissional_updates_and_clears_optional_fields(profissionais):
    profissional_id = profissionais[0]["id"]

    with TestClient(create_app(), base_url="http://localhost") as client:
        updated = client.patch(
            f"/api/v1/profissionais/{profissional_id}",
            json={
                "nome": "Ana atualizada",
                "numero_registro": None,
                "uf_registro": None,
            },
        )
        missing = client.patch(
            f"/api/v1/profissionais/{uuid4()}",
            json={"nome": "Profissional ausente"},
        )
        invalid_uuid = client.patch(
            "/api/v1/profissionais/not-a-uuid",
            json={"nome": "Nome inválido"},
        )
        invalid_payload = client.patch(
            f"/api/v1/profissionais/{profissional_id}",
            json={"nome": None},
        )
        empty_payload = client.patch(
            f"/api/v1/profissionais/{profissional_id}",
            json={},
        )

    assert updated.status_code == 200
    assert updated.json()["id"] == profissional_id
    assert updated.json()["nome"] == "Ana atualizada"
    assert updated.json()["numero_registro"] is None
    assert updated.json()["uf_registro"] is None
    assert updated.json()["conselho"] == profissionais[0]["conselho"]

    assert missing.status_code == 404
    assert invalid_uuid.status_code == 422
    assert invalid_payload.status_code == empty_payload.status_code == 422

    for response in (invalid_uuid, invalid_payload, empty_payload):
        assert (
            ErrorResponse.model_validate(response.json()).error.code
            == "validation_error"
        )


def test_delete_profissional_returns_empty_204(
    profissionais,
    application_schema,
):
    profissional_id = profissionais[0]["id"]

    with TestClient(create_app(), base_url="http://localhost") as client:
        response = client.delete(f"/api/v1/profissionais/{profissional_id}")
        missing = client.delete(f"/api/v1/profissionais/{uuid4()}")
        invalid_uuid = client.delete("/api/v1/profissionais/not-a-uuid")

    assert response.status_code == 204
    assert response.content == b""
    assert missing.status_code == 404
    assert invalid_uuid.status_code == 422

    assert ErrorResponse.model_validate(missing.json()).error.code == "http_404"
    assert (
        ErrorResponse.model_validate(invalid_uuid.json()).error.code
        == "validation_error"
    )

    with application_schema.connect() as connection:
        row = (
            connection.execute(
                text("SELECT id, ativo FROM cadastro__profissionais WHERE id = :id"),
                {"id": profissional_id},
            )
            .mappings()
            .one()
        )

    assert row == {"id": profissional_id, "ativo": 0}
