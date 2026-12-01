from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from prontuario_backend.models.leitos import (
    atualizar_codigo,
    buscar_por_id,
    criar,
)


@pytest.fixture
def leitos(application_schema, unidades):
    with application_schema.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO cadastro__leitos (id, unidade_id, codigo)
                VALUES
                    (:id_a, :unidade_a, 'LEITO-A'),
                    (:id_b, :unidade_b, 'LEITO-B')
                """
            ),
            {
                "id_a": str(uuid4()),
                "unidade_a": unidades[0]["id"],
                "id_b": str(uuid4()),
                "unidade_b": unidades[0]["id"],
            },
        )
        rows = connection.execute(
            text(
                """
                SELECT id, unidade_id, codigo, situacao, criado_em
                FROM cadastro__leitos
                ORDER BY codigo
                """
            )
        ).mappings().all()
    return [dict(row) for row in rows]


def test_criar_leito_com_situacao_inicial(unidades):
    row = criar(unidades[0]["id"], "LEITO-NOVO")

    assert row["id"]
    assert row["unidade_id"] == unidades[0]["id"]
    assert row["codigo"] == "LEITO-NOVO"
    assert row["situacao"] == "disponivel"
    assert row["criado_em"] is not None
    assert buscar_por_id(row["id"]) == row


def test_criar_leito_rejeita_unidade_inexistente(application_schema):
    with pytest.raises(IntegrityError):
        criar(str(uuid4()), "LEITO-SEM-UNIDADE")


def test_criar_leito_rejeita_codigo_repetido_na_mesma_unidade(unidades, leitos):
    with pytest.raises(IntegrityError):
        criar(unidades[0]["id"], "LEITO-A")


def test_criar_leito_permite_codigo_em_outra_unidade(unidades, leitos):
    row = criar(unidades[1]["id"], "LEITO-A")

    assert row["unidade_id"] == unidades[1]["id"]
    assert row["codigo"] == "LEITO-A"


def test_atualizar_codigo_preserva_unidade_situacao_e_id(unidades, leitos):
    original = leitos[0]
    row = atualizar_codigo(original["id"], "LEITO-CORRIGIDO")

    assert row["id"] == original["id"]
    assert row["unidade_id"] == original["unidade_id"]
    assert row["codigo"] == "LEITO-CORRIGIDO"
    assert row["situacao"] == "disponivel"
    assert row["criado_em"] == original["criado_em"]


def test_atualizar_codigo_rejeita_duplicidade_na_mesma_unidade(unidades, leitos):
    with pytest.raises(IntegrityError):
        atualizar_codigo(leitos[1]["id"], "LEITO-A")


def test_atualizar_codigo_que_nao_muda_valor_preserva_situacao_e_historico(leitos):
    original = leitos[0]
    row = atualizar_codigo(original["id"], original["codigo"])

    assert row["id"] == original["id"]
    assert row["unidade_id"] == original["unidade_id"]
    assert row["codigo"] == original["codigo"]
    assert row["situacao"] == "disponivel"
    assert row["criado_em"] == original["criado_em"]


def test_atualizar_codigo_de_id_ausente(application_schema):
    assert atualizar_codigo(str(uuid4()), "LEITO-INEXISTENTE") is None
