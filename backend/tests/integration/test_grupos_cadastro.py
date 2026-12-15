from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError
from tests.schema import create_domain_tables

from prontuario_backend.models.grupos import (
    atualizar_nome,
    buscar_por_id,
    criar,
    encerrar,
)


@pytest.fixture
def grupos_cadastro(mysql_url):
    db = create_engine(mysql_url)
    usuario_id = str(uuid4())
    turma_id = str(uuid4())

    try:
        with db.begin() as connection:
            for table in (
                "cadastro__grupos_trabalho",
                "cadastro__turmas",
                "cadastro__usuarios",
                "cadastro__profissionais",
            ):
                connection.execute(text(f"DROP TABLE IF EXISTS `{table}`"))
            create_domain_tables(
                connection,
                "cadastro__profissionais",
                "cadastro__usuarios",
                "cadastro__turmas",
                "cadastro__grupos_trabalho",
            )
            connection.execute(
                text("""
                    INSERT INTO cadastro__usuarios (id, nome, login, provedor)
                    VALUES (:id, 'Responsavel de teste', :login, 'test')
                """),
                {"id": usuario_id, "login": f"grupos-cadastro-{uuid4().hex}"},
            )
            connection.execute(
                text("""
                    INSERT INTO cadastro__turmas
                        (id, codigo, nome, professor_id)
                    VALUES
                        (:id, :codigo, 'Turma de teste', :professor_id)
                """),
                {
                    "id": turma_id,
                    "codigo": f"TURMA-{uuid4().hex}",
                    "professor_id": usuario_id,
                },
            )
        yield {"turma_id": turma_id, "usuario_id": usuario_id}
    finally:
        with db.begin() as connection:
            for table in (
                "cadastro__grupos_trabalho",
                "cadastro__turmas",
                "cadastro__usuarios",
                "cadastro__profissionais",
            ):
                connection.execute(text(f"DROP TABLE IF EXISTS `{table}`"))
        db.dispose()


def test_criar_grupo_e_consultar_por_id(grupos_cadastro):
    criado = criar(
        {
            "turma_id": grupos_cadastro["turma_id"],
            "nome": "Grupo de teste",
            "criado_por": grupos_cadastro["usuario_id"],
        }
    )

    assert criado["id"]
    assert criado["turma_id"] == grupos_cadastro["turma_id"]
    assert criado["nome"] == "Grupo de teste"
    assert criado["criado_por"] == grupos_cadastro["usuario_id"]
    assert criado["status"] == "ativo"
    assert criado["criado_em"] is not None
    assert buscar_por_id(criado["id"]) == criado


@pytest.mark.parametrize("campo_fk", ["turma_id", "criado_por"])
def test_criar_grupo_rejeita_fk_ausente(grupos_cadastro, campo_fk):
    dados = {
        "turma_id": grupos_cadastro["turma_id"],
        "nome": "Grupo invalido",
        "criado_por": grupos_cadastro["usuario_id"],
    }
    dados[campo_fk] = str(uuid4())

    with pytest.raises(IntegrityError):
        criar(dados)


def test_atualizar_nome_preserva_identidade_e_campos(grupos_cadastro):
    criado = criar(
        {
            "turma_id": grupos_cadastro["turma_id"],
            "nome": "Nome antigo",
            "criado_por": grupos_cadastro["usuario_id"],
        }
    )

    atualizado = atualizar_nome(criado["id"], "Nome novo")

    assert atualizado["id"] == criado["id"]
    assert atualizado["turma_id"] == criado["turma_id"]
    assert atualizado["criado_por"] == criado["criado_por"]
    assert atualizado["status"] == criado["status"]
    assert atualizado["criado_em"] == criado["criado_em"]
    assert atualizado["nome"] == "Nome novo"
    assert atualizar_nome(str(uuid4()), "Inexistente") is None


def test_encerrar_preserva_grupo_sem_exclusao_fisica(grupos_cadastro):
    criado = criar(
        {
            "turma_id": grupos_cadastro["turma_id"],
            "nome": "Grupo encerrado",
            "criado_por": grupos_cadastro["usuario_id"],
        }
    )

    encerrado = encerrar(criado["id"])

    assert encerrado["id"] == criado["id"]
    assert encerrado["status"] == "encerrado"
    assert buscar_por_id(criado["id"]) == encerrado
    assert encerrar(str(uuid4())) is None
