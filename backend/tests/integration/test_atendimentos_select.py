from uuid import uuid4

import pytest
from sqlalchemy import text

from prontuario_backend.config.database import engine
from prontuario_backend.models.atendimentos import (
    buscar_por_id,
    criar,
    listar_por_paciente,
    listar_por_paciente_paginada,
)


@pytest.fixture
def atendimentos_schema(application_schema):
    db = engine()
    with db.begin() as connection:
        from tests.schema import create_domain_tables

        connection.execute(text("DROP TABLE IF EXISTS cadastro__atendimentos"))
        connection.execute(text("DROP TABLE IF EXISTS cadastro__turmas"))
        connection.execute(
            text("DROP TABLE IF EXISTS assistencial__contextos_assistenciais")
        )
        create_domain_tables(
            connection,
            "cadastro__turmas",
            "assistencial__contextos_assistenciais",
            "cadastro__atendimentos",
        )

    yield db

    with db.begin() as connection:
        connection.execute(text("DROP TABLE IF EXISTS cadastro__atendimentos"))
        connection.execute(text("DROP TABLE IF EXISTS cadastro__turmas"))
        connection.execute(
            text("DROP TABLE IF EXISTS assistencial__contextos_assistenciais")
        )


def inserir_paciente(connection, *, ficticio=True):
    paciente_id = str(uuid4())
    connection.execute(
        text("""
            INSERT INTO cadastro__pacientes
                (id, identificador, nome, ficticio)
            VALUES (:id, :identificador, :nome, :ficticio)
        """),
        {
            "id": paciente_id,
            "identificador": f"PAC-{uuid4().hex[:12]}",
            "nome": "Paciente de Teste",
            "ficticio": 1 if ficticio else 0,
        },
    )
    return paciente_id


def inserir_fk_basicas(connection):
    unidade_id = str(uuid4())
    autor_id = str(uuid4())
    connection.execute(
        text("""
            INSERT INTO cadastro__unidades (id, codigo, nome, tipo)
            VALUES (:id, :codigo, 'Unidade de Teste', 'hospitalar')
        """),
        {"id": unidade_id, "codigo": f"UND-{uuid4().hex[:12]}"},
    )
    connection.execute(
        text("""
            INSERT INTO cadastro__usuarios
                (id, nome, login, hash_senha, provedor, ativo)
            VALUES (:id, 'Autor', :login, 'hash-teste', 'local', 1)
        """),
        {"id": autor_id, "login": f"autor-{uuid4().hex[:12]}"},
    )
    return unidade_id, autor_id


def criar_atendimentos(atendimentos_schema, paciente_id, unidade_id, autor_id):
    return [
        criar(
            {
                "paciente_id": paciente_id,
                "unidade_id": unidade_id,
                "tipo_atendimento": tipo,
                "admissao_em": admissao,
                "criado_por_usuario_id": autor_id,
            }
        )
        for tipo, admissao in (
            ("internacao", "2026-12-01T10:00:00Z"),
            ("ambulatorial", "2026-12-02T10:00:00Z"),
        )
    ]


def test_buscar_e_listar_separam_pacientes_e_ordenam(atendimentos_schema):
    with atendimentos_schema.begin() as connection:
        paciente_a = inserir_paciente(connection)
        paciente_b = inserir_paciente(connection)
        unidade_id, autor_id = inserir_fk_basicas(connection)

    atendimentos_a = criar_atendimentos(
        atendimentos_schema, paciente_a, unidade_id, autor_id
    )
    atendimentos_b = criar_atendimentos(
        atendimentos_schema, paciente_b, unidade_id, autor_id
    )

    assert buscar_por_id(atendimentos_a[0]["id"], paciente_a) == atendimentos_a[0]
    assert buscar_por_id(atendimentos_a[0]["id"], paciente_b) is None

    lista_a = listar_por_paciente(paciente_a, 10)
    lista_b = listar_por_paciente(paciente_b, 10)
    assert [row["id"] for row in lista_a] == [
        atendimentos_a[1]["id"],
        atendimentos_a[0]["id"],
    ]
    assert [row["id"] for row in lista_b] == [
        atendimentos_b[1]["id"],
        atendimentos_b[0]["id"],
    ]
    assert {row["paciente_id"] for row in lista_a} == {paciente_a}
    assert {row["paciente_id"] for row in lista_b} == {paciente_b}
    pagina_vazia, total = listar_por_paciente_paginada(paciente_a, 1, 2)
    assert pagina_vazia == []
    assert total == 2


def test_filtros_e_contagem_usam_os_mesmos_criterios(atendimentos_schema):
    with atendimentos_schema.begin() as connection:
        paciente_id = inserir_paciente(connection)
        unidade_id, autor_id = inserir_fk_basicas(connection)

    criar_atendimentos(atendimentos_schema, paciente_id, unidade_id, autor_id)
    itens, total = listar_por_paciente_paginada(
        paciente_id,
        10,
        0,
        tipo_atendimento="internacao",
        status="ativo",
    )

    assert total == 1
    assert len(itens) == 1
    assert itens[0]["tipo_atendimento"] == "internacao"


def test_paciente_real_e_pagina_vazia(atendimentos_schema):
    with atendimentos_schema.begin() as connection:
        paciente_real = inserir_paciente(connection, ficticio=False)
        paciente_ficticio = inserir_paciente(connection)

    assert buscar_por_id(str(uuid4()), paciente_real) is None
    assert listar_por_paciente(paciente_real, 10) == []
    assert listar_por_paciente_paginada(paciente_real, 10) == ([], 0)
    assert buscar_por_id(str(uuid4()), paciente_ficticio) is None
    assert listar_por_paciente(paciente_ficticio, 10) == []
    assert listar_por_paciente_paginada(paciente_ficticio, 10) == ([], 0)
