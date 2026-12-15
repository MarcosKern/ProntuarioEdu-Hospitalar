from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from prontuario_backend.config.auth import hash_password, verify_password
from prontuario_backend.models.users import (
    atualizar_cadastro,
    buscar_cadastro_por_id,
    criar_cadastro_local,
    desativar_cadastro,
    listar_cadastros,
)

PASSWORD = "Senha-Ficticia-123"


def test_criar_cadastro_local_persiste_hash_e_retorna_campos_publicos(
    application_schema,
):
    password_hash = hash_password(PASSWORD)

    criado = criar_cadastro_local(
        {
            "nome": "Usuario Local",
            "login": f"usuario-{uuid4().hex}",
            "email": "usuario@teste.local",
        },
        password_hash,
    )

    assert set(criado) == {"id", "nome", "login", "email", "ativo"}
    assert criado["nome"] == "Usuario Local"
    assert criado["email"] == "usuario@teste.local"
    assert criado["ativo"] == 1
    assert buscar_cadastro_por_id(criado["id"]) == criado

    with application_schema.connect() as connection:
        stored_hash = connection.execute(
            text("SELECT hash_senha FROM cadastro__usuarios WHERE id = :id"),
            {"id": criado["id"]},
        ).scalar_one()
    assert stored_hash == password_hash
    assert verify_password(PASSWORD, stored_hash)


def test_criar_cadastro_local_rejeita_login_duplicado(application_schema):
    login = f"usuario-{uuid4().hex}"
    criar_cadastro_local(
        {"nome": "Usuario Original", "login": login},
        hash_password(PASSWORD),
    )

    with pytest.raises(IntegrityError):
        criar_cadastro_local(
            {"nome": "Usuario Duplicado", "login": login},
            hash_password(PASSWORD),
        )
    with application_schema.connect() as connection:
        total = connection.execute(
            text("SELECT COUNT(*) FROM cadastro__usuarios WHERE login = :login"),
            {"login": login},
        ).scalar_one()
    assert total == 1


def test_atualizar_cadastro_preserva_identidade_login_e_hash(application_schema):
    password_hash = hash_password(PASSWORD)
    criado = criar_cadastro_local(
        {
            "nome": "Nome antigo",
            "login": f"usuario-{uuid4().hex}",
            "email": "antigo@teste.local",
        },
        password_hash,
    )

    atualizado = atualizar_cadastro(
        criado["id"],
        {"nome": "Nome novo", "email": "novo@teste.local"},
    )

    assert atualizado["id"] == criado["id"]
    assert atualizado["login"] == criado["login"]
    assert atualizado["nome"] == "Nome novo"
    assert atualizado["email"] == "novo@teste.local"
    assert atualizado["ativo"] == criado["ativo"]

    with application_schema.connect() as connection:
        stored_hash = connection.execute(
            text("SELECT hash_senha FROM cadastro__usuarios WHERE id = :id"),
            {"id": criado["id"]},
        ).scalar_one()
    assert stored_hash == password_hash
    assert atualizar_cadastro(str(uuid4()), {"nome": "Inexistente"}) is None


def test_desativar_cadastro_preserva_registro(application_schema):
    criado = criar_cadastro_local(
        {
            "nome": "Usuario Desativado",
            "login": f"usuario-{uuid4().hex}",
        },
        hash_password(PASSWORD),
    )

    desativado = desativar_cadastro(criado["id"])

    assert desativado["id"] == criado["id"]
    assert desativado["ativo"] == 0
    assert buscar_cadastro_por_id(criado["id"]) == desativado
    with application_schema.connect() as connection:
        total = connection.execute(
            text("SELECT COUNT(*) FROM cadastro__usuarios WHERE id = :id"),
            {"id": criado["id"]},
        ).scalar_one()
    assert total == 1
    assert desativar_cadastro(str(uuid4())) is None


@pytest.mark.parametrize(
    ("limite", "deslocamento"), [(0, 0), (101, 0), (True, 0), (20, -1)]
)
def test_listar_cadastros_recusa_paginacao_invalida(limite, deslocamento):
    with pytest.raises(ValueError, match="paginação"):
        listar_cadastros(limite, deslocamento)


def test_listar_cadastros_pagina_por_status_e_expoe_apenas_campos_publicos(
    application_schema,
):
    password_hash = hash_password(PASSWORD)
    primeiro, segundo, inativo = [
        criar_cadastro_local(
            {"nome": "Usuário fictício", "login": login}, password_hash
        )
        for login in ("teste-a", "teste-b", "teste-c")
    ]
    inativo = desativar_cadastro(inativo["id"])

    assert listar_cadastros(1, 0, ativo=True) == [primeiro]
    assert listar_cadastros(1, 1, ativo=True) == [segundo]
    assert listar_cadastros(1, 2, ativo=True) == []
    assert listar_cadastros(1, 0, ativo=False) == [inativo]
    assert listar_cadastros(3, 0) == [primeiro, segundo, inativo]
    assert set(primeiro) == {"id", "nome", "login", "email", "ativo"}
