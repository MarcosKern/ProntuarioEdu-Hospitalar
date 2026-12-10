from datetime import datetime
from uuid import uuid4

import pytest
from sqlalchemy import text
from tests.schema import create_domain_tables

from prontuario_backend.config.database import engine
from prontuario_backend.models.agendamentos import (
    buscar_por_id,
    cancelar,
    criar,
    reagendar,
)


@pytest.fixture
def agendamentos_schema(atendimentos_schema):
    db = engine()

    try:
        with db.begin() as connection:
            create_domain_tables(
                connection,
                "assistencial__agendamentos",
            )

        yield db

    finally:
        with db.begin() as connection:
            connection.execute(
                text("DROP TABLE IF EXISTS assistencial__agendamentos")
            )


def criar_dependencias(connection, ficticio=1):
    paciente_id = str(uuid4())
    unidade_id = str(uuid4())
    usuario_id = str(uuid4())

    connection.execute(
        text(
            """
            INSERT INTO cadastro__pacientes (
                id, identificador, nome, ativo, ficticio
            )
            VALUES (
                :id, :identificador, :nome, 1, :ficticio
            )
            """
        ),
        {
            "id": paciente_id,
            "identificador": f"PAC-{uuid4().hex[:12]}",
            "nome": "Paciente Teste",
            "ficticio": ficticio,
        },
    )

    connection.execute(
        text(
            """
            INSERT INTO cadastro__unidades (
                id, codigo, nome, tipo
            )
            VALUES (
                :id, :codigo, :nome, :tipo
            )
            """
        ),
        {
            "id": unidade_id,
            "codigo": f"UND-{uuid4().hex[:12]}",
            "nome": "Unidade Teste",
            "tipo": "hospitalar",
        },
    )

    connection.execute(
        text(
            """
            INSERT INTO cadastro__usuarios (
                id, nome, login, hash_senha, provedor, ativo
            )
            VALUES (
                :id, :nome, :login, :hash_senha, :provedor, 1
            )
            """
        ),
        {
            "id": usuario_id,
            "nome": "Usuário Teste",
            "login": f"usuario-{uuid4().hex[:12]}",
            "hash_senha": "hash-teste",
            "provedor": "local",
        },
    )

    return paciente_id, unidade_id, usuario_id


def test_criar_agendamento_com_sucesso(agendamentos_schema):
    inicio = datetime(2026, 12, 15, 10, 0)
    fim = datetime(2026, 12, 15, 11, 0)

    with agendamentos_schema.begin() as connection:
        paciente_id, unidade_id, _ = criar_dependencias(connection)

    with agendamentos_schema.begin() as connection:
        atendimentos_antes = connection.execute(
            text("SELECT COUNT(*) FROM cadastro__atendimentos")
        ).scalar_one()

    agendamento = criar(
        {
            "paciente_id": paciente_id,
            "unidade_id": unidade_id,
            "inicio_previsto_em": inicio,
            "fim_previsto_em": fim,
        }
    )

    with agendamentos_schema.begin() as connection:
        atendimentos_depois = connection.execute(
            text("SELECT COUNT(*) FROM cadastro__atendimentos")
        ).scalar_one()

    assert agendamento is not None
    assert agendamento["paciente_id"] == paciente_id
    assert agendamento["unidade_id"] == unidade_id
    assert agendamento["inicio_previsto_em"] == inicio
    assert agendamento["fim_previsto_em"] == fim
    assert agendamento["status"] == "agendado"
    assert agendamento["atendimento_id"] is None

    assert buscar_por_id(agendamento["id"]) is not None
    assert atendimentos_depois == atendimentos_antes


@pytest.mark.parametrize(
    ("inicio", "fim"),
    [
        (datetime(2026, 12, 15, 10, 0), datetime(2026, 12, 15, 10, 0)),
        (datetime(2026, 12, 15, 11, 0), datetime(2026, 12, 15, 10, 0)),
    ],
)
def test_criar_agendamento_rejeita_horarios_invalidos(
    agendamentos_schema,
    inicio,
    fim,
):
    with agendamentos_schema.begin() as connection:
        paciente_id, unidade_id, _ = criar_dependencias(connection)

    with pytest.raises(ValueError, match="Fim previsto"):
        criar(
            {
                "paciente_id": paciente_id,
                "unidade_id": unidade_id,
                "inicio_previsto_em": inicio,
                "fim_previsto_em": fim,
            }
        )


def test_criar_agendamento_rejeita_paciente_nao_ficticio(agendamentos_schema):
    with agendamentos_schema.begin() as connection:
        paciente_id, unidade_id, _ = criar_dependencias(
            connection,
            ficticio=0,
        )

    with pytest.raises(ValueError, match="pacientes fictícios"):
        criar(
            {
                "paciente_id": paciente_id,
                "unidade_id": unidade_id,
                "inicio_previsto_em": datetime(2026, 12, 15, 10, 0),
            }
        )


def test_reagendar_agendamento_com_sucesso(agendamentos_schema):
    inicio = datetime(2026, 12, 15, 10, 0)
    fim = datetime(2026, 12, 15, 11, 0)

    with agendamentos_schema.begin() as connection:
        paciente_id, unidade_id, _ = criar_dependencias(connection)

    agendamento = criar(
        {
            "paciente_id": paciente_id,
            "unidade_id": unidade_id,
            "inicio_previsto_em": inicio,
            "fim_previsto_em": fim,
        }
    )

    novo_inicio = datetime(2026, 12, 16, 14, 0)
    novo_fim = datetime(2026, 12, 16, 15, 0)

    atualizado = reagendar(
        agendamento["id"],
        novo_inicio,
        novo_fim,
    )

    assert atualizado is not None
    assert atualizado["inicio_previsto_em"] == novo_inicio
    assert atualizado["fim_previsto_em"] == novo_fim
    assert atualizado["status"] == "agendado"


def test_reagendar_rejeita_fim_anterior_ao_inicio(agendamentos_schema):
    with agendamentos_schema.begin() as connection:
        paciente_id, unidade_id, _ = criar_dependencias(connection)

    agendamento = criar(
        {
            "paciente_id": paciente_id,
            "unidade_id": unidade_id,
            "inicio_previsto_em": datetime(2026, 12, 15, 10, 0),
        }
    )

    with pytest.raises(ValueError, match="Fim previsto"):
        reagendar(
            agendamento["id"],
            datetime(2026, 12, 16, 15, 0),
            datetime(2026, 12, 16, 14, 0),
        )


def test_cancelar_agendamento_preserva_registro(agendamentos_schema):
    with agendamentos_schema.begin() as connection:
        paciente_id, unidade_id, _ = criar_dependencias(connection)

    agendamento = criar(
        {
            "paciente_id": paciente_id,
            "unidade_id": unidade_id,
            "inicio_previsto_em": datetime(2026, 12, 15, 10, 0),
        }
    )

    cancelado = cancelar(agendamento["id"])

    assert cancelado is not None
    assert cancelado["status"] == "cancelado"

    encontrado = buscar_por_id(agendamento["id"])

    assert encontrado is not None
    assert encontrado["id"] == agendamento["id"]
    assert encontrado["status"] == "cancelado"


def test_criar_agendamento_converte_horarios_para_utc(agendamentos_schema):
    with agendamentos_schema.begin() as connection:
        paciente_id, unidade_id, _ = criar_dependencias(connection)

    agendamento = criar(
        {
            "paciente_id": paciente_id,
            "unidade_id": unidade_id,
            "inicio_previsto_em": "2026-12-15T10:00:00-03:00",
            "fim_previsto_em": "2026-12-15T11:00:00-03:00",
        }
    )

    assert agendamento["inicio_previsto_em"] == datetime(2026, 12, 15, 13, 0)
    assert agendamento["fim_previsto_em"] == datetime(2026, 12, 15, 14, 0)


def test_reagendar_agendamento_inexistente_retorna_none(agendamentos_schema):
    resultado = reagendar(
        str(uuid4()),
        datetime(2026, 12, 15, 10),
        datetime(2026, 12, 15, 11),
    )

    assert resultado is None


def test_cancelar_agendamento_inexistente_retorna_none(agendamentos_schema):
    resultado = cancelar(str(uuid4()))

    assert resultado is None


def test_reagendar_sem_informar_fim_preserva_fim_anterior(agendamentos_schema):
    inicio = datetime(2026, 12, 15, 10, 0)
    fim = datetime(2026, 12, 15, 11, 0)

    with agendamentos_schema.begin() as connection:
        paciente_id, unidade_id, _ = criar_dependencias(connection)

    agendamento = criar(
        {
            "paciente_id": paciente_id,
            "unidade_id": unidade_id,
            "inicio_previsto_em": inicio,
            "fim_previsto_em": fim,
        }
    )

    novo_inicio = datetime(2026, 12, 15, 10, 30)

    atualizado = reagendar(
        agendamento["id"],
        novo_inicio,
    )

    assert atualizado is not None
    assert atualizado["inicio_previsto_em"] == novo_inicio
    assert atualizado["fim_previsto_em"] == fim
    assert atualizado["status"] == "agendado"
