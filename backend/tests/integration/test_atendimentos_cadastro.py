from datetime import datetime
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from prontuario_backend.config.database import engine
from prontuario_backend.models.atendimentos import (
    atualizar_resumo,
    buscar_por_id,
    criar,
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


def inserir_paciente(application_schema, *, ficticio=True):
    paciente_id = str(uuid4())
    with application_schema.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO cadastro__pacientes
                    (id, identificador, nome, ficticio)
                VALUES
                    (:id, :identificador, :nome, :ficticio)
            """),
            {
                "id": paciente_id,
                "identificador": f"PAC-{uuid4().hex[:12]}",
                "nome": "Paciente de Teste",
                "ficticio": 1 if ficticio else 0,
            },
        )
    return paciente_id


def inserir_usuario(application_schema):
    usuario_id = str(uuid4())
    with application_schema.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO cadastro__usuarios
                    (id, nome, login, hash_senha, provedor, ativo)
                VALUES
                    (:id, 'Autor de Teste', :login, 'hash-teste', 'local', 1)
            """),
            {"id": usuario_id, "login": f"autor-{uuid4().hex[:12]}"},
        )
    return usuario_id


def inserir_unidade(application_schema):
    unidade_id = str(uuid4())
    with application_schema.begin() as connection:
        connection.execute(
            text("""
                INSERT INTO cadastro__unidades
                    (id, codigo, nome, tipo)
                VALUES
                    (:id, :codigo, 'Unidade de Teste', 'hospitalar')
            """),
            {"id": unidade_id, "codigo": f"UND-{uuid4().hex[:12]}"},
        )
    return unidade_id


def test_criar_atendimento_e_consultar_por_id(atendimentos_schema):
    paciente_id = inserir_paciente(atendimentos_schema)
    unidade_id = inserir_unidade(atendimentos_schema)
    autor_id = inserir_usuario(atendimentos_schema)

    criado = criar(
        {
            "paciente_id": paciente_id,
            "unidade_id": unidade_id,
            "tipo_atendimento": "internacao",
            "admissao_em": "2026-11-30T23:30:00-03:00",
            "criado_por_usuario_id": autor_id,
            "diagnostico_resumo": "Resumo inicial",
        }
    )

    assert criado["id"]
    assert criado["paciente_id"] == paciente_id
    assert criado["unidade_id"] == unidade_id
    assert criado["criado_por_usuario_id"] == autor_id
    assert criado["status"] == "ativo"
    assert criado["alta_em"] is None
    assert criado["contexto_atual_id"] is None
    assert criado["diagnostico_resumo"] == "Resumo inicial"
    assert criado["admissao_em"] == datetime(2026, 12, 1, 2, 30)
    assert buscar_por_id(criado["id"], paciente_id) == criado
    assert buscar_por_id(criado["id"], str(uuid4())) is None


def test_consultar_atendimentos_separa_pacientes(atendimentos_schema):
    unidade_id = inserir_unidade(atendimentos_schema)
    autor_id = inserir_usuario(atendimentos_schema)
    paciente_a = inserir_paciente(atendimentos_schema)
    paciente_b = inserir_paciente(atendimentos_schema)

    atendimento_a = criar(
        {
            "paciente_id": paciente_a,
            "unidade_id": unidade_id,
            "tipo_atendimento": "internacao",
            "admissao_em": "2026-12-01T10:00:00Z",
            "criado_por_usuario_id": autor_id,
        }
    )
    atendimento_b = criar(
        {
            "paciente_id": paciente_b,
            "unidade_id": unidade_id,
            "tipo_atendimento": "ambulatorial",
            "admissao_em": "2026-12-01T11:00:00Z",
            "criado_por_usuario_id": autor_id,
        }
    )

    assert buscar_por_id(atendimento_a["id"], paciente_a) == atendimento_a
    assert buscar_por_id(atendimento_b["id"], paciente_b) == atendimento_b
    assert buscar_por_id(atendimento_a["id"], paciente_b) is None
    assert buscar_por_id(atendimento_b["id"], paciente_a) is None


def test_atualizar_resumo_preserva_campos_e_aceita_null(atendimentos_schema):
    paciente_id = inserir_paciente(atendimentos_schema)
    unidade_id = inserir_unidade(atendimentos_schema)
    autor_id = inserir_usuario(atendimentos_schema)
    criado = criar(
        {
            "paciente_id": paciente_id,
            "unidade_id": unidade_id,
            "tipo_atendimento": "ambulatorial",
            "admissao_em": "2026-12-01T10:00:00Z",
            "criado_por_usuario_id": autor_id,
        }
    )

    atualizado = atualizar_resumo(criado["id"], "Resumo corrigido")

    assert {
        campo: valor
        for campo, valor in atualizado.items()
        if campo != "diagnostico_resumo"
    } == {
        campo: valor for campo, valor in criado.items() if campo != "diagnostico_resumo"
    }
    assert atualizado["diagnostico_resumo"] == "Resumo corrigido"

    atualizado = atualizar_resumo(criado["id"], None)
    assert {
        campo: valor
        for campo, valor in atualizado.items()
        if campo != "diagnostico_resumo"
    } == {
        campo: valor for campo, valor in criado.items() if campo != "diagnostico_resumo"
    }
    assert atualizado["diagnostico_resumo"] is None


def test_paciente_nao_ficticio_nao_pode_receber_atendimento(atendimentos_schema):
    paciente_real = inserir_paciente(atendimentos_schema, ficticio=False)
    unidade_id = inserir_unidade(atendimentos_schema)
    autor_id = inserir_usuario(atendimentos_schema)

    with pytest.raises(ValueError, match="fictícios"):
        criar(
            {
                "paciente_id": paciente_real,
                "unidade_id": unidade_id,
                "tipo_atendimento": "internacao",
                "admissao_em": "2026-12-01T10:00:00Z",
                "criado_por_usuario_id": autor_id,
            }
        )


@pytest.mark.parametrize("campo_fk", ["unidade_id", "criado_por_usuario_id"])
def test_criar_atendimento_rejeita_fk_ausente(atendimentos_schema, campo_fk):
    paciente_ficticio = inserir_paciente(atendimentos_schema)
    unidade_id = inserir_unidade(atendimentos_schema)
    autor_id = inserir_usuario(atendimentos_schema)
    dados = {
        "paciente_id": paciente_ficticio,
        "unidade_id": unidade_id,
        "tipo_atendimento": "internacao",
        "admissao_em": "2026-12-01T10:00:00Z",
        "criado_por_usuario_id": autor_id,
    }
    dados[campo_fk] = str(uuid4())

    with pytest.raises(IntegrityError):
        criar(dados)
