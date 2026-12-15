from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import text
from test_agendamentos_cadastro import criar_dependencias

from prontuario_backend.main import app


def test_ciclo_agendamento(agendamentos_schema):
    with agendamentos_schema.begin() as connection:
        paciente, unidade, _ = criar_dependencias(connection)
    with TestClient(app, base_url="http://localhost") as client:
        base = "/api/v1/agendamentos"
        dados = {
            "paciente_id": paciente,
            "unidade_id": unidade,
            "inicio_previsto_em": "2026-12-11T10:00:00-03:00",
            "fim_previsto_em": "2026-12-11T11:00:00-03:00",
        }
        assert (
            client.post(
                base, json={**dados, "inicio_previsto_em": "2026-12-11T10:00:00"}
            ).status_code
            == 422
        )
        assert (
            client.post(base, json={**dados, "unidade_id": str(uuid4())}).status_code
            == 404
        )
        response = client.post(base, json=dados)
        assert response.status_code == 201
        criado = response.json()
        assert criado["atendimento_id"] is None
        detalhe = f"{base}/{criado['id']}"
        assert client.get(detalhe).json() == criado
        assert client.get(f"{base}/invalido").status_code == 422
        assert client.get(f"{base}/{uuid4()}").status_code == 404
        pagina = client.get(
            base, params={"paciente_id": paciente, "unidade_id": unidade}
        ).json()
        assert pagina["items"] == [criado] and pagina["total"] == 1
        assert (
            client.patch(
                detalhe, json={"inicio_previsto_em": "2026-12-11T15:00:00Z"}
            ).status_code
            == 422
        )
        alterado = client.patch(detalhe, json={"fim_previsto_em": None}).json()
        assert alterado["inicio_previsto_em"] == criado["inicio_previsto_em"]
        assert alterado["fim_previsto_em"] is None
        cancelamento = f"{detalhe}/cancelamento"
        assert client.post(cancelamento).json()["status"] == "cancelado"
        assert client.post(cancelamento).status_code == 409


def test_agendamento_de_paciente_nao_ficticio_nao_aparece_na_api(agendamentos_schema):
    with agendamentos_schema.begin() as connection:
        paciente_ficticio, unidade, _ = criar_dependencias(connection)
        paciente_nao_ficticio, _, _ = criar_dependencias(connection, ficticio=0)
        agendamento_visivel, agendamento_oculto = str(uuid4()), str(uuid4())
        connection.execute(
            text("""
                INSERT INTO assistencial__agendamentos
                    (id, paciente_id, unidade_id, inicio_previsto_em, status)
                VALUES (:id, :paciente, :unidade, '2026-12-11 13:00:00', 'agendado')
            """),
            [
                {
                    "id": agendamento_visivel,
                    "paciente": paciente_ficticio,
                    "unidade": unidade,
                },
                {
                    "id": agendamento_oculto,
                    "paciente": paciente_nao_ficticio,
                    "unidade": unidade,
                },
            ],
        )

    with TestClient(app, base_url="http://localhost") as client:
        rota = "/api/v1/agendamentos"
        pagina = client.get(rota, params={"unidade_id": unidade}).json()
        assert pagina["total"] == 1
        assert [item["id"] for item in pagina["items"]] == [agendamento_visivel]

        pagina_oculta = client.get(
            rota, params={"paciente_id": paciente_nao_ficticio}
        ).json()
        assert pagina_oculta["total"] == 0
        assert pagina_oculta["items"] == []
        assert client.get(f"{rota}/{agendamento_oculto}").status_code == 404
