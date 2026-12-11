from datetime import datetime
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from tests.schema import create_domain_tables

from prontuario_backend.config.database import engine
from prontuario_backend.models.atendimentos import buscar_por_id
from prontuario_backend.models.historico_contextos import (
    listar_por_atendimento,
    registrar_transicao,
)

HISTORICO = "assistencial__historico_contextos_atendimento"
CONTEXTOS = "assistencial__contextos_assistenciais"
ATENDIMENTOS = "cadastro__atendimentos"


@pytest.fixture
def atendimento_contexto(application_schema):
    unidade_id = str(uuid4())
    usuario_id = str(uuid4())
    paciente_id = str(uuid4())
    atendimento_id = str(uuid4())
    contextos = [
        {
            "id": str(uuid4()),
            "codigo": "CTX-HISTORICO-A",
            "nome": "Contexto A",
            "tipo_atendimento": "internacao",
        },
        {
            "id": str(uuid4()),
            "codigo": "CTX-HISTORICO-B",
            "nome": "Contexto B",
            "tipo_atendimento": "internacao",
        },
    ]
    db = engine()

    try:
        with db.begin() as connection:
            for table in (HISTORICO, ATENDIMENTOS, CONTEXTOS):
                connection.execute(text(f"DROP TABLE IF EXISTS `{table}`"))
            create_domain_tables(connection, CONTEXTOS, ATENDIMENTOS)
            create_domain_tables(connection, HISTORICO)
            connection.execute(
                text(
                    """
INSERT INTO cadastro__unidades (id, codigo, nome, tipo)
VALUES (:id, :codigo, 'Unidade Historico', 'hospitalar')
"""
                ),
                {
                    "id": unidade_id,
                    "codigo": f"UND-HIST-{uuid4().hex[:12]}",
                },
            )
            connection.execute(
                text(
                    """
INSERT INTO cadastro__usuarios
    (id, nome, login, hash_senha, provedor, ativo)
VALUES
    (:id, 'Responsavel Historico', :login, 'hash-teste', 'local', 1)
"""
                ),
                {
                    "id": usuario_id,
                    "login": f"responsavel-{uuid4().hex[:12]}",
                },
            )
            connection.execute(
                text(
                    """
INSERT INTO cadastro__pacientes (id, identificador, nome, ficticio)
VALUES (:id, :identificador, 'Paciente Historico', 1)
"""
                ),
                {
                    "id": paciente_id,
                    "identificador": f"PAC-HIST-{uuid4().hex[:12]}",
                },
            )
            connection.execute(
                text(
                    """
INSERT INTO assistencial__contextos_assistenciais
    (id, codigo, nome, tipo_atendimento)
VALUES
    (:id, :codigo, :nome, :tipo_atendimento)
"""
                ),
                contextos,
            )
            connection.execute(
                text(
                    """
INSERT INTO cadastro__atendimentos
    (id, paciente_id, unidade_id, tipo_atendimento, admissao_em,
     criado_por_usuario_id)
VALUES
    (:id, :paciente_id, :unidade_id, 'internacao', :admissao_em,
     :criado_por_usuario_id)
"""
                ),
                {
                    "id": atendimento_id,
                    "paciente_id": paciente_id,
                    "unidade_id": unidade_id,
                    "admissao_em": datetime(2026, 12, 1, 10),
                    "criado_por_usuario_id": usuario_id,
                },
            )
        yield {
            "atendimento_id": atendimento_id,
            "unidade_id": unidade_id,
            "usuario_id": usuario_id,
            "contextos": contextos,
        }
    finally:
        with db.begin() as connection:
            for table in (HISTORICO, ATENDIMENTOS, CONTEXTOS):
                connection.execute(text(f"DROP TABLE IF EXISTS `{table}`"))


def test_registrar_primeira_passagem_atualiza_contexto(
    atendimento_contexto,
):
    atendimento_id = atendimento_contexto["atendimento_id"]
    contexto = atendimento_contexto["contextos"][0]

    passagem = registrar_transicao(
        atendimento_id,
        contexto["id"],
        atendimento_contexto["usuario_id"],
        "2026-12-01T10:30:00-03:00",
        "Início do atendimento",
    )

    assert passagem["atendimento_id"] == atendimento_id
    assert passagem["contexto_id"] == contexto["id"]
    assert passagem["unidade_id"] == atendimento_contexto["unidade_id"]
    assert passagem["inicio_em"] == datetime(2026, 12, 1, 13, 30)
    assert passagem["fim_em"] is None
    assert passagem["motivo"] == "Início do atendimento"
    assert passagem["responsavel_usuario_id"] == atendimento_contexto["usuario_id"]
    assert passagem["criado_em"] is not None
    assert buscar_por_id(atendimento_id)["contexto_atual_id"] == contexto["id"]
    assert listar_por_atendimento(atendimento_id) == [passagem]


def test_registrar_troca_encerrar_passagem_e_listar_cronologicamente(
    atendimento_contexto,
):
    atendimento_id = atendimento_contexto["atendimento_id"]
    contexto_a, contexto_b = atendimento_contexto["contextos"]
    primeira = registrar_transicao(
        atendimento_id,
        contexto_a["id"],
        atendimento_contexto["usuario_id"],
        datetime(2026, 12, 1, 10),
    )

    segunda = registrar_transicao(
        atendimento_id,
        contexto_b["id"],
        atendimento_contexto["usuario_id"],
        datetime(2026, 12, 1, 11),
        "Transferência",
    )

    historico = listar_por_atendimento(atendimento_id)
    assert [row["id"] for row in historico] == [primeira["id"], segunda["id"]]
    assert historico[0]["fim_em"] == datetime(2026, 12, 1, 11)
    assert historico[1]["fim_em"] is None
    assert buscar_por_id(atendimento_id)["contexto_atual_id"] == contexto_b["id"]


def test_inicio_nao_posterior_a_passagem_aberta_preserva_contexto(
    atendimento_contexto,
):
    atendimento_id = atendimento_contexto["atendimento_id"]
    contexto_a, contexto_b = atendimento_contexto["contextos"]
    primeira = registrar_transicao(
        atendimento_id,
        contexto_a["id"],
        atendimento_contexto["usuario_id"],
        datetime(2026, 12, 1, 10),
    )

    with pytest.raises(ValueError, match="posterior"):
        registrar_transicao(
            atendimento_id,
            contexto_b["id"],
            atendimento_contexto["usuario_id"],
            datetime(2026, 12, 1, 10),
        )

    assert listar_por_atendimento(atendimento_id) == [primeira]
    assert buscar_por_id(atendimento_id)["contexto_atual_id"] == contexto_a["id"]


def test_falha_no_insert_reverte_encerramento_e_contexto(
    atendimento_contexto,
):
    atendimento_id = atendimento_contexto["atendimento_id"]
    contexto = atendimento_contexto["contextos"][0]
    primeira = registrar_transicao(
        atendimento_id,
        contexto["id"],
        atendimento_contexto["usuario_id"],
        datetime(2026, 12, 1, 10),
    )

    with pytest.raises(IntegrityError):
        registrar_transicao(
            atendimento_id,
            str(uuid4()),
            atendimento_contexto["usuario_id"],
            datetime(2026, 12, 1, 11),
        )

    assert listar_por_atendimento(atendimento_id) == [primeira]
    assert buscar_por_id(atendimento_id)["contexto_atual_id"] == contexto["id"]
