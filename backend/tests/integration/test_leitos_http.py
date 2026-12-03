from uuid import uuid4

from fastapi.testclient import TestClient

from prontuario_backend.main import create_app
from prontuario_backend.views.errors import ErrorResponse


def test_post_leito_validates_payload_and_checks_duplicate_and_unit(unidades, leitos):
    unidade_id = unidades[0]["id"]
    with TestClient(create_app(), base_url="http://localhost") as client:
        invalid_extra = client.post(
            f"/api/v1/unidades/{unidade_id}/leitos",
            json={"codigo": "LEITO-01", "unexpected": "field"},
        )
        invalid_missing = client.post(
            f"/api/v1/unidades/{unidade_id}/leitos",
            json={},
        )
        created = client.post(
            f"/api/v1/unidades/{unidade_id}/leitos",
            json={"codigo": "LEITO-NEW"},
        )
        duplicate = client.post(
            f"/api/v1/unidades/{unidade_id}/leitos",
            json={"codigo": "A-01"},
        )
        missing_unit = client.post(
            f"/api/v1/unidades/{uuid4()}/leitos",
            json={"codigo": "LEITO-OTHER"},
        )

    for invalid in (invalid_extra, invalid_missing):
        assert invalid.status_code == 422
        assert (
            ErrorResponse.model_validate(invalid.json()).error.code
            == "validation_error"
        )
    assert created.status_code == 201
    assert created.json()["unidade_id"] == unidade_id
    assert created.json()["situacao"] == "disponivel"
    assert duplicate.status_code == 409
    assert missing_unit.status_code == 404


def test_list_leitos_paginates_filters_by_unit_and_returns_empty_page(unidades, leitos):
    path = f"/api/v1/unidades/{unidades[0]['id']}/leitos"
    with TestClient(create_app(), base_url="http://localhost") as client:
        first = client.get(path, params={"limit": 1, "offset": 0})
        second = client.get(path, params={"limit": 1, "offset": 1})
        empty = client.get(path, params={"limit": 1, "offset": 10})
        other_unit = client.get(
            f"/api/v1/unidades/{unidades[1]['id']}/leitos",
            params={"limit": 10, "offset": 0},
        )
        missing_unit = client.get(
            f"/api/v1/unidades/{uuid4()}/leitos",
            params={"limit": 10, "offset": 0},
        )

    assert first.status_code == second.status_code == empty.status_code == 200
    assert first.json()["total"] == 2
    assert first.json()["limit"] == 1
    assert first.json()["offset"] == 0
    assert len(first.json()["items"]) == 1
    assert first.json()["items"][0]["id"] == leitos[1]["id"]
    assert first.json()["items"][0]["codigo"] == "A-01"
    assert first.json()["items"][0]["unidade_id"] == unidades[0]["id"]
    assert first.json()["items"][0]["situacao"] == leitos[1]["situacao"]
    assert second.json()["items"][0]["id"] == leitos[0]["id"]
    assert second.json()["total"] == 2
    assert second.json()["limit"] == 1
    assert second.json()["offset"] == 1
    assert empty.json() == {"items": [], "total": 2, "limit": 1, "offset": 10}
    assert other_unit.status_code == 200
    assert other_unit.json()["total"] == 1
    assert [item["id"] for item in other_unit.json()["items"]] == [leitos[2]["id"]]
    assert missing_unit.status_code == 404


def test_get_leito_returns_200_404_and_422(unidades, leitos):
    with TestClient(create_app(), base_url="http://localhost") as client:
        found = client.get(f"/api/v1/leitos/{leitos[0]['id']}")
        missing = client.get(f"/api/v1/leitos/{uuid4()}")
        invalid_uuid = client.get("/api/v1/leitos/not-a-uuid")

    assert found.status_code == 200
    assert found.json()["id"] == leitos[0]["id"]
    assert found.json()["codigo"] == leitos[0]["codigo"]
    assert missing.status_code == 404
    assert invalid_uuid.status_code == 422
    assert (
        ErrorResponse.model_validate(invalid_uuid.json()).error.code
        == "validation_error"
    )


def test_patch_leito_validates_partial_update_and_checks_duplicate(unidades, leitos):
    leito = leitos[0]
    with TestClient(create_app(), base_url="http://localhost") as client:
        updated = client.patch(
            f"/api/v1/leitos/{leito['id']}",
            json={"codigo": "B-02-UPDATED"},
        )
        missing = client.patch(
            f"/api/v1/leitos/{uuid4()}",
            json={"codigo": "INEXISTENTE"},
        )
        invalid_extra = client.patch(
            f"/api/v1/leitos/{leito['id']}",
            json={"codigo": "VALID", "situacao": "disponivel"},
        )
        empty = client.patch(f"/api/v1/leitos/{leito['id']}", json={})
        duplicate = client.patch(
            f"/api/v1/leitos/{leito['id']}",
            json={"codigo": "A-01"},
        )

    assert updated.status_code == 200
    assert updated.json()["id"] == leito["id"]
    assert updated.json()["unidade_id"] == leito["unidade_id"]
    assert updated.json()["situacao"] == leito["situacao"]
    assert updated.json()["codigo"] == "B-02-UPDATED"
    assert missing.status_code == 404
    assert invalid_extra.status_code == 422
    assert empty.status_code == 422
    assert duplicate.status_code == 409
