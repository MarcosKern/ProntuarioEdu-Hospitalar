from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from tests.schema import create_domain_tables

from prontuario_backend.config.database import engine
from prontuario_backend.models.medicamento_contextos import (
    associar,
    criar_versao,
    desabilitar_versao,
    listar_por_medicamento,
)

MEDICAMENTOS = "assistencial__medicamentos"
CONTEXTOS = "assistencial__contextos_assistenciais"
RELACAO = "assistencial__medicamento_contextos"


@pytest.fixture
def catalogos_medicamento_contexto(mysql_url):
    medicamentos = [
        {"id": str(uuid4()), "nome": "Medicamento ficticio A"},
        {"id": str(uuid4()), "nome": "Medicamento ficticio B"},
    ]
    contextos = [
        {
            "id": str(uuid4()),
            "codigo": "CTX-FICTICIO-A",
            "nome": "Contexto ficticio A",
            "tipo_atendimento": "ambulatorial",
        },
        {
            "id": str(uuid4()),
            "codigo": "CTX-FICTICIO-B",
            "nome": "Contexto ficticio B",
            "tipo_atendimento": "internacao",
        },
    ]
    db = engine()

    try:
        with db.begin() as connection:
            for table in (RELACAO, CONTEXTOS, MEDICAMENTOS):
                connection.execute(text(f"DROP TABLE IF EXISTS `{table}`"))
            create_domain_tables(connection, MEDICAMENTOS, CONTEXTOS)
            create_domain_tables(connection, RELACAO)
            connection.execute(
                text(
                    f"""
INSERT INTO `{MEDICAMENTOS}` (id, nome)
VALUES (:id, :nome)
"""
                ),
                medicamentos,
            )
            connection.execute(
                text(
                    f"""
INSERT INTO `{CONTEXTOS}` (id, codigo, nome, tipo_atendimento)
VALUES (:id, :codigo, :nome, :tipo_atendimento)
"""
                ),
                contextos,
            )
        yield {"medicamentos": medicamentos, "contextos": contextos}
    finally:
        with db.begin() as connection:
            for table in (RELACAO, CONTEXTOS, MEDICAMENTOS):
                connection.execute(text(f"DROP TABLE IF EXISTS `{table}`"))


def test_associar_lista_contextos_vigentes_por_medicamento(
    catalogos_medicamento_contexto,
):
    medicamento_a, medicamento_b = catalogos_medicamento_contexto["medicamentos"]
    contexto_a, contexto_b = catalogos_medicamento_contexto["contextos"]

    associacao_a = associar(
        medicamento_a["id"],
        contexto_a["id"],
        descricao_aplicacao_padrao="Descricao A",
    )
    associacao_b = associar(
        medicamento_a["id"],
        contexto_b["id"],
        orientacao_operacional="Orientacao B",
    )
    associacao_outro_medicamento = associar(medicamento_b["id"], contexto_a["id"])

    assert associacao_a["versao"] == 1
    assert associacao_b["versao"] == 1
    assert associacao_outro_medicamento["versao"] == 1
    rows = listar_por_medicamento(medicamento_a["id"])
    assert [row["contexto_id"] for row in rows] == [
        contexto_a["id"],
        contexto_b["id"],
    ]
    assert rows[0]["medicamento_nome"] == medicamento_a["nome"]
    assert rows[0]["contexto_nome"] == contexto_a["nome"]
    assert rows[0]["descricao_aplicacao_padrao"] == "Descricao A"
    assert rows[1]["orientacao_operacional"] == "Orientacao B"
    assert [
        row["contexto_id"] for row in listar_por_medicamento(medicamento_b["id"])
    ] == [contexto_a["id"]]


def test_associar_nao_permite_repetir_par_e_versao(catalogos_medicamento_contexto):
    medicamento = catalogos_medicamento_contexto["medicamentos"][0]
    contexto = catalogos_medicamento_contexto["contextos"][0]

    associar(medicamento["id"], contexto["id"])

    with pytest.raises(IntegrityError):
        associar(medicamento["id"], contexto["id"])


def test_criar_versao_preserva_historico(catalogos_medicamento_contexto):
    medicamento = catalogos_medicamento_contexto["medicamentos"][0]
    contexto = catalogos_medicamento_contexto["contextos"][0]

    primeira = associar(
        medicamento["id"],
        contexto["id"],
        descricao_aplicacao_padrao="Texto anterior",
        orientacao_operacional="Orientacao anterior",
    )
    segunda = criar_versao(
        medicamento["id"],
        contexto["id"],
        descricao_aplicacao_padrao="Texto atualizado",
        orientacao_operacional="Orientacao atualizada",
    )

    assert segunda["versao"] == 2
    assert segunda["id"] != primeira["id"]
    with engine().connect() as connection:
        historico = (
            connection.execute(
                text(
                    f"""
SELECT id, descricao_aplicacao_padrao, orientacao_operacional, versao
FROM `{RELACAO}`
WHERE medicamento_id = :medicamento_id AND contexto_id = :contexto_id
ORDER BY versao
"""
                ),
                {
                    "medicamento_id": medicamento["id"],
                    "contexto_id": contexto["id"],
                },
            )
            .mappings()
            .all()
        )

    assert [row["id"] for row in historico] == [primeira["id"], segunda["id"]]
    assert [row["versao"] for row in historico] == [1, 2]
    assert historico[0]["descricao_aplicacao_padrao"] == "Texto anterior"
    assert historico[0]["orientacao_operacional"] == "Orientacao anterior"
    assert historico[1]["descricao_aplicacao_padrao"] == "Texto atualizado"
    assert listar_por_medicamento(medicamento["id"])[0]["versao"] == 2


def test_desabilitar_ultima_versao_nao_reativa_anterior(
    catalogos_medicamento_contexto,
):
    medicamento = catalogos_medicamento_contexto["medicamentos"][0]
    contexto = catalogos_medicamento_contexto["contextos"][0]
    anterior = associar(
        medicamento["id"], contexto["id"], descricao_aplicacao_padrao="Anterior"
    )
    atual = criar_versao(
        medicamento["id"], contexto["id"], descricao_aplicacao_padrao="Atual"
    )

    desabilitada = desabilitar_versao(medicamento["id"], contexto["id"])

    assert desabilitada["id"] == atual["id"]
    assert desabilitada["versao"] == 2
    assert desabilitada["habilitado"] == 0
    assert listar_por_medicamento(medicamento["id"]) == []
    with engine().connect() as connection:
        historico = (
            connection.execute(
                text(
                    f"""
SELECT id, habilitado
FROM `{RELACAO}`
WHERE medicamento_id = :medicamento_id AND contexto_id = :contexto_id
ORDER BY versao
"""
                ),
                {
                    "medicamento_id": medicamento["id"],
                    "contexto_id": contexto["id"],
                },
            )
            .mappings()
            .all()
        )

    assert historico[0]["id"] == anterior["id"]
    assert historico[0]["habilitado"] == 1
    assert historico[1]["id"] == atual["id"]
    assert historico[1]["habilitado"] == 0
