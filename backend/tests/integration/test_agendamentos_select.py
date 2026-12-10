from datetime import datetime
from uuid import uuid4

import pytest
from sqlalchemy import text
from tests.schema import create_domain_tables

from prontuario_backend.config.database import engine
from prontuario_backend.models.agendamentos import (
    buscar_por_id,
    listar,
)


@pytest.fixture
def agendamentos_schema(atendimentos_schema):
    """
    Prepara a tabela de agendamentos e suas FKs.

    Reutiliza a fixture de atendimentos existente.
    """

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
            connection.execute(text("DROP TABLE IF EXISTS assistencial__agendamentos"))


def criar_dependencias(connection, ficticio=1):
    """
    Cria paciente, unidade e usuário necessários
    para inserir um agendamento.
    """

    paciente_id = str(uuid4())
    unidade_id = str(uuid4())
    usuario_id = str(uuid4())

    connection.execute(
        text(
            """
            INSERT INTO cadastro__pacientes (
                id,
                identificador,
                nome,
                ativo,
                ficticio
            )
            VALUES (
                :id,
                :identificador,
                :nome,
                1,
                :ficticio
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
                id,
                codigo,
                nome,
                tipo
            )
            VALUES (
                :id,
                :codigo,
                :nome,
                :tipo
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
                id,
                nome,
                login,
                hash_senha,
                provedor,
                ativo
            )
            VALUES (
                :id,
                :nome,
                :login,
                :hash_senha,
                :provedor,
                1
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


def criar_agendamento(
    connection,
    paciente_id,
    unidade_id,
    usuario_id,
    inicio,
    status="agendado",
    agendamento_id=None,
    atendimento_id=None,
):
    """
    Insere um agendamento diretamente no MySQL.
    """

    agendamento_id = agendamento_id or str(uuid4())

    connection.execute(
        text(
            """
            INSERT INTO assistencial__agendamentos (
                id,
                paciente_id,
                professor_responsavel_id,
                unidade_id,
                inicio_previsto_em,
                status,
                atendimento_id
            )
            VALUES (
                :id,
                :paciente_id,
                :usuario_id,
                :unidade_id,
                :inicio,
                :status,
                :atendimento_id
            )
            """
        ),
        {
            "id": agendamento_id,
            "paciente_id": paciente_id,
            "usuario_id": usuario_id,
            "unidade_id": unidade_id,
            "inicio": inicio,
            "status": status,
            "atendimento_id": atendimento_id,
        },
    )

    return agendamento_id


def test_buscar_por_id(agendamentos_schema):
    with engine().begin() as connection:
        paciente_id, unidade_id, usuario_id = criar_dependencias(connection)

        agendamento_id = criar_agendamento(
            connection,
            paciente_id,
            unidade_id,
            usuario_id,
            datetime(2026, 12, 10, 10, 0),
        )

    resultado = buscar_por_id(agendamento_id)

    assert resultado is not None
    assert resultado["id"] == agendamento_id
    assert resultado["paciente_id"] == paciente_id
    assert resultado["atendimento_id"] is None


def test_buscar_por_id_ignora_paciente_nao_ficticio(
    agendamentos_schema,
):
    with engine().begin() as connection:
        paciente_id, unidade_id, usuario_id = criar_dependencias(connection, ficticio=0)

        agendamento_id = criar_agendamento(
            connection,
            paciente_id,
            unidade_id,
            usuario_id,
            datetime(2026, 12, 10, 10, 0),
        )

    assert buscar_por_id(agendamento_id) is None


def test_buscar_por_id_inexistente(agendamentos_schema):
    assert buscar_por_id(str(uuid4())) is None


def test_listar_filtros_combinados(agendamentos_schema):
    with engine().begin() as connection:
        paciente_id, unidade_id, usuario_id = criar_dependencias(connection)

        outro_paciente, _, _ = criar_dependencias(connection)

        # Registro que deve entrar no resultado.
        esperado = criar_agendamento(
            connection,
            paciente_id,
            unidade_id,
            usuario_id,
            datetime(2026, 12, 2, 10, 0),
            status="agendado",
        )

        # Mesmo paciente, mas status diferente.
        criar_agendamento(
            connection,
            paciente_id,
            unidade_id,
            usuario_id,
            datetime(2026, 12, 2, 11, 0),
            status="cancelado",
        )

        # Mesmo status, mas fora do intervalo.
        criar_agendamento(
            connection,
            paciente_id,
            unidade_id,
            usuario_id,
            datetime(2026, 12, 3, 10, 0),
            status="agendado",
        )

        # Outro paciente.
        criar_agendamento(
            connection,
            outro_paciente,
            unidade_id,
            usuario_id,
            datetime(2026, 12, 2, 10, 0),
            status="agendado",
        )

    resultados, total = listar(
        paciente_id=paciente_id,
        de="2026-12-02T00:00:00",
        ate="2026-12-03T10:00:00",
        status="agendado",
        limite=20,
        deslocamento=0,
    )

    assert total == 1
    assert len(resultados) == 1
    assert resultados[0]["id"] == esperado


def test_listar_limite_final_exclusivo(agendamentos_schema):
    with engine().begin() as connection:
        paciente_id, unidade_id, usuario_id = criar_dependencias(connection)

        inicio = datetime(2026, 12, 10, 10, 0)

        criar_agendamento(
            connection,
            paciente_id,
            unidade_id,
            usuario_id,
            inicio,
        )

    resultados, total = listar(
        paciente_id=paciente_id,
        de=datetime(2026, 12, 10, 10, 0),
        ate=datetime(2026, 12, 10, 10, 0),
    )

    assert resultados == []
    assert total == 0


def test_listar_ordenacao_e_paginacao(agendamentos_schema):
    with engine().begin() as connection:
        paciente_id, unidade_id, usuario_id = criar_dependencias(connection)

        ids = [
            str(uuid4()),
            str(uuid4()),
            str(uuid4()),
        ]

        # Todos possuem o mesmo horário.
        # A ordenação secundária deve ser pelo ID.
        for agendamento_id in ids:
            criar_agendamento(
                connection,
                paciente_id,
                unidade_id,
                usuario_id,
                datetime(2026, 12, 10, 10, 0),
                agendamento_id=agendamento_id,
            )

    primeira_pagina, total = listar(
        paciente_id=paciente_id,
        limite=2,
        deslocamento=0,
    )

    segunda_pagina, total_segunda = listar(
        paciente_id=paciente_id,
        limite=2,
        deslocamento=2,
    )

    ids_ordenados = sorted(ids)

    assert total == 3
    assert total_segunda == 3

    assert [item["id"] for item in primeira_pagina] == ids_ordenados[:2]

    assert [item["id"] for item in segunda_pagina] == ids_ordenados[2:]


def test_listar_paciente_nao_ficticio(agendamentos_schema):
    with engine().begin() as connection:
        paciente_id, unidade_id, usuario_id = criar_dependencias(connection, ficticio=0)

        criar_agendamento(
            connection,
            paciente_id,
            unidade_id,
            usuario_id,
            datetime(2026, 12, 10, 10, 0),
        )

    resultados, total = listar(
        paciente_id=paciente_id,
    )

    assert resultados == []
    assert total == 0


def test_listar_sem_resultados(agendamentos_schema):
    with engine().begin() as connection:
        paciente_id, _, _ = criar_dependencias(connection)

    resultados, total = listar(
        paciente_id=paciente_id,
    )

    assert resultados == []
    assert total == 0


def test_listar_parametros_invalidos():
    casos = [
        {"limite": 0},
        {"limite": 101},
        {"limite": True},
        {"limite": 1.5},
        {"deslocamento": -1},
        {"deslocamento": 100001},
        {"deslocamento": True},
        {"paciente_id": ""},
        {"status": ""},
        {"de": "data-invalida"},
        {"ate": "data-invalida"},
        {
            "de": "2026-12-11T10:00:00",
            "ate": "2026-12-10T10:00:00",
        },
    ]

    for parametros in casos:
        with pytest.raises(ValueError):
            listar(**parametros)
