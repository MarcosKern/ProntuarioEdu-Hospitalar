from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from prontuario_backend.config.database import engine
from prontuario_backend.models.turmas import (
    atualizar,
    buscar_por_id,
    criar,
    encerrar,
    listar_paginadas,
)


def novo_professor(connection):
    """
    Cria um usuário fictício para ser utilizado como professor.
    """

    professor_id = str(uuid4())

    connection.execute(
        text("""
            INSERT INTO cadastro__usuarios (
                id,
                nome,
                login,
                provedor
            )
            VALUES (
                :id,
                :nome,
                :login,
                'externo'
            )
        """),
        {
            "id": professor_id,
            "nome": "Professor de Teste",
            "login": f"professor-{uuid4().hex[:12]}",
        },
    )

    return professor_id


def nova_turma(professor_id, **alteracoes):
    """
    Gera dados fictícios para os testes de turma.
    """

    dados = {
        "codigo": f"TURMA-{uuid4().hex[:12]}",
        "nome": "Turma de Teste",
        "professor_id": professor_id,
        "periodo": "2026/2",
    }

    dados.update(alteracoes)

    return dados


def excluir_turma(turma_id):
    """
    Remove fisicamente os dados de teste após cada execução.
    """

    with engine().begin() as connection:
        connection.execute(
            text("""
                DELETE FROM cadastro__turma_alunos
                WHERE turma_id = :id
            """),
            {"id": turma_id},
        )

        connection.execute(
            text("""
                DELETE FROM cadastro__turmas
                WHERE id = :id
            """),
            {"id": turma_id},
        )


def excluir_professor(professor_id):
    """
    Remove o usuário fictício utilizado no teste.
    """

    with engine().begin() as connection:
        connection.execute(
            text("""
                DELETE FROM cadastro__usuarios
                WHERE id = :id
            """),
            {"id": professor_id},
        )


def test_criar_turma(mysql_url, application_schema):
    try:
        with engine().begin() as connection:
            professor_id = novo_professor(connection)

        dados = nova_turma(professor_id)

        resultado = criar(dados)

        assert resultado is not None
        assert resultado["id"] is not None
        assert resultado["codigo"] == dados["codigo"]
        assert resultado["nome"] == dados["nome"]
        assert resultado["professor_id"] == professor_id
        assert resultado["periodo"] == dados["periodo"]
        assert resultado["status"] == "ativa"

    finally:
        if "resultado" in locals() and resultado:
            excluir_turma(resultado["id"])

        if "professor_id" in locals():
            excluir_professor(professor_id)


def test_criar_turma_com_professor_inexistente(
    mysql_url,
    application_schema,
):
    dados = nova_turma(str(uuid4()))

    with pytest.raises(ValueError, match="Professor não encontrado"):
        criar(dados)


def test_criar_turma_com_codigo_duplicado(
    mysql_url,
    application_schema,
):
    try:
        with engine().begin() as connection:
            professor_id = novo_professor(connection)

        dados = nova_turma(professor_id)

        primeira = criar(dados)

        with pytest.raises(IntegrityError):
            criar(dados)

        assert primeira is not None

    finally:
        if "primeira" in locals() and primeira:
            excluir_turma(primeira["id"])

        if "professor_id" in locals():
            excluir_professor(professor_id)


def test_buscar_turma_criada_por_id(
    mysql_url,
    application_schema,
):
    try:
        with engine().begin() as connection:
            professor_id = novo_professor(connection)

        dados = nova_turma(professor_id)

        criada = criar(dados)

        resultado = buscar_por_id(criada["id"])

        assert resultado is not None
        assert resultado["id"] == criada["id"]
        assert resultado["codigo"] == dados["codigo"]
        assert resultado["nome"] == dados["nome"]

    finally:
        if "criada" in locals() and criada:
            excluir_turma(criada["id"])

        if "professor_id" in locals():
            excluir_professor(professor_id)


def test_buscar_turma_inexistente(
    mysql_url,
    application_schema,
):
    resultado = buscar_por_id(str(uuid4()))

    assert resultado is None


def test_listar_turmas(mysql_url, application_schema):
    try:
        with engine().begin() as connection:
            professor_id = novo_professor(connection)

        dados = nova_turma(professor_id)

        criada = criar(dados)

        resultado, total = listar_paginadas(100, 0)

        ids = [turma["id"] for turma in resultado]

        assert criada["id"] in ids
        assert total == len(resultado)

    finally:
        if "criada" in locals() and criada:
            excluir_turma(criada["id"])

        if "professor_id" in locals():
            excluir_professor(professor_id)


def test_atualizar_turma(mysql_url, application_schema):
    try:
        with engine().begin() as connection:
            professor_id = novo_professor(connection)

        dados = nova_turma(professor_id)

        criada = criar(dados)

        novos_dados = {
            "nome": "Turma Atualizada",
            "periodo": "2027/1",
        }

        resultado = atualizar(
            criada["id"],
            novos_dados,
        )

        assert resultado is not None
        assert resultado["id"] == criada["id"]
        assert resultado["codigo"] == dados["codigo"]
        assert resultado["professor_id"] == professor_id
        assert resultado["nome"] == "Turma Atualizada"
        assert resultado["periodo"] == "2027/1"

    finally:
        if "criada" in locals() and criada:
            excluir_turma(criada["id"])

        if "professor_id" in locals():
            excluir_professor(professor_id)


def test_atualizar_turma_inexistente(
    mysql_url,
    application_schema,
):
    resultado = atualizar(
        str(uuid4()),
        {
            "nome": "Turma Inexistente",
            "periodo": "2027/1",
        },
    )

    assert resultado is None


def test_encerrar_turma_preservando_registro(
    mysql_url,
    application_schema,
):
    try:
        with engine().begin() as connection:
            professor_id = novo_professor(connection)

        dados = nova_turma(professor_id)

        criada = criar(dados)

        resultado = encerrar(criada["id"])

        assert resultado is not None
        assert resultado["id"] == criada["id"]
        assert resultado["status"] == "encerrada"

        turma = buscar_por_id(criada["id"])

        assert turma is not None
        assert turma["id"] == criada["id"]
        assert turma["codigo"] == dados["codigo"]
        assert turma["status"] == "encerrada"

    finally:
        if "criada" in locals() and criada:
            excluir_turma(criada["id"])

        if "professor_id" in locals():
            excluir_professor(professor_id)


def test_encerrar_turma_preservando_matriculas(
    mysql_url,
    application_schema,
):
    try:
        with engine().begin() as connection:
            professor_id = novo_professor(connection)
            aluno_id = novo_professor(connection)

        dados = nova_turma(professor_id)

        criada = criar(dados)
        matricula_id = str(uuid4())

        with engine().begin() as connection:
            connection.execute(
                text("""
                    INSERT INTO cadastro__turma_alunos (
                        id,
                        turma_id,
                        aluno_id
                    )
                    VALUES (
                        :id,
                        :turma_id,
                        :aluno_id
                    )
                """),
                {
                    "id": matricula_id,
                    "turma_id": criada["id"],
                    "aluno_id": aluno_id,
                },
            )

        resultado = encerrar(criada["id"])

        assert resultado is not None
        assert resultado["id"] == criada["id"]
        assert resultado["status"] == "encerrada"

        turma = buscar_por_id(criada["id"])

        assert turma is not None
        assert turma["status"] == "encerrada"

        with engine().connect() as connection:
            matricula = (
                connection.execute(
                    text("""
                        SELECT
                            id,
                            turma_id,
                            aluno_id,
                            status,
                            saiu_em
                        FROM cadastro__turma_alunos
                        WHERE id = :id
                    """),
                    {"id": matricula_id},
                )
                .mappings()
                .one_or_none()
            )

        assert matricula is not None
        assert matricula["id"] == matricula_id
        assert matricula["turma_id"] == criada["id"]
        assert matricula["aluno_id"] == aluno_id
        assert matricula["status"] == "ativo"
        assert matricula["saiu_em"] is None

    finally:
        if "criada" in locals() and criada:
            excluir_turma(criada["id"])

        if "aluno_id" in locals():
            excluir_professor(aluno_id)

        if "professor_id" in locals():
            excluir_professor(professor_id)


def test_encerrar_turma_inexistente(
    mysql_url,
    application_schema,
):
    resultado = encerrar(str(uuid4()))

    assert resultado is None
