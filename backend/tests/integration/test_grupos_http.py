from uuid import uuid4

from fastapi.testclient import TestClient
from test_grupo_membros_relacao import contexto_grupo_membros as contexto_grupo_membros

from prontuario_backend.config.settings import get_settings
from prontuario_backend.main import app
from prontuario_backend.models.matriculas import matricular


def test_ciclo_grupo_e_membros(contexto_grupo_membros, monkeypatch):
    dados = contexto_grupo_membros
    turma = f"/api/v1/turmas/{dados['turma_id']}/grupos"
    settings = get_settings()
    monkeypatch.setattr(settings, "atendimento_test_author_id", None)
    with TestClient(app, base_url="http://localhost") as client:
        payload = {"nome": "Grupo de simulação"}
        assert client.post(turma, json=payload).status_code == 503
        monkeypatch.setattr(
            settings, "atendimento_test_author_id", dados["professor_id"]
        )
        assert (
            client.post(
                turma, json={**payload, "criado_por": dados["professor_id"]}
            ).status_code
            == 422
        )
        result = client.post(turma, json=payload)
        assert result.status_code == 201
        grupo = result.json()
        assert grupo["criado_por"] == dados["professor_id"]
        detalhe = f"/api/v1/grupos/{grupo['id']}"
        membros = f"{detalhe}/membros"
        assert client.get(detalhe).json() == grupo
        assert client.get("/api/v1/grupos/invalido").status_code == 422
        assert client.get(f"/api/v1/grupos/{uuid4()}").status_code == 404
        assert client.get(turma, params={"limit": 1}).json()["total"] == 3
        assert (
            client.patch(detalhe, json={"nome": "Grupo revisto"}).json()["nome"]
            == "Grupo revisto"
        )
        assert client.get(membros).json()["total"] == 0
        aluno = {"aluno_id": dados["aluno_id"]}
        assert client.post(membros, json=aluno).status_code == 409
        matricular(dados["turma_id"], dados["aluno_id"])
        result = client.post(membros, json=aluno)
        assert result.status_code == 201
        vinculo = result.json()
        assert client.post(membros, json=aluno).status_code == 409
        assert client.get(membros).json()["items"] == [vinculo]
        assert client.get(membros, params={"offset": 1}).json()["total"] == 1
        assert (
            client.delete(
                f"/api/v1/grupos/{dados['outro_grupo_id']}/membros/{vinculo['id']}"
            ).status_code
            == 404
        )
        result = client.delete(f"{membros}/{vinculo['id']}")
        assert result.status_code == 204 and not result.content
        assert client.get(membros).json()["total"] == 0
        assert client.post(f"{detalhe}/encerramento").json()["status"] == "encerrado"
        assert client.post(membros, json=aluno).status_code == 409
