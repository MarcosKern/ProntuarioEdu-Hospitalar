from uuid import uuid4

from fastapi.testclient import TestClient

from prontuario_backend.main import app


def test_ciclo_paciente_ficticio(application_schema):
    with TestClient(app, base_url="http://localhost") as client:
        path = "/api/v1/pacientes"
        dados = {
            "identificador": f"SIM-{uuid4()}",
            "nome": "Paciente Simulado",
            "nascimento": "2000-01-15",
            "sexo": "F",
        }
        assert client.get("/docs").status_code == 200
        assert (
            client.post(path, json={**dados, "nascimento": "2000-02-30"}).status_code
            == 422
        )
        assert client.post(path, json={**dados, "ficticio": 0}).status_code == 422
        criado = client.post(path, json=dados)
        assert criado.status_code == 201
        assert criado.json()["ficticio"] == 1
        assert client.post(path, json=dados).status_code == 409
        detalhe = f"{path}/{criado.json()['id']}"
        assert client.get(detalhe).json() == criado.json()
        assert client.get(f"{path}/inválido").status_code == 422
        assert client.get(f"{path}/{uuid4()}").status_code == 404
        assert client.patch(detalhe, json={"nome": None}).status_code == 422
        editado = client.patch(detalhe, json={"sexo": None}).json()
        assert editado["nome"] == dados["nome"]
        assert editado["nascimento"] == dados["nascimento"]
        assert editado["sexo"] is None
        pagina = client.get(path).json()
        assert editado in pagina["items"]
        assert (
            client.get(path, params={"offset": 1000}).json()["total"] == pagina["total"]
        )
        desativado = client.delete(detalhe)
        assert desativado.status_code == 204 and not desativado.content
        assert client.get(detalhe).json()["ativo"] == 0
        assert client.get(path).json()["total"] == pagina["total"] - 1
