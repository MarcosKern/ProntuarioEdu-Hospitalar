from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError

from prontuario_backend.models.leitos import (
    atualizar_codigo,
    buscar_por_id,
    criar,
)


def test_criar_leito_com_situacao_inicial(unidades, leitos):
    row = criar(unidades[0]["id"], "LEITO-NOVO")

    assert row["id"]
    assert row["unidade_id"] == unidades[0]["id"]
    assert row["codigo"] == "LEITO-NOVO"
    assert row["situacao"] == "disponivel"
    assert row["criado_em"] is not None
    assert buscar_por_id(row["id"]) == row


def test_criar_leito_rejeita_unidade_inexistente(leitos):
    with pytest.raises(IntegrityError):
        criar(str(uuid4()), "LEITO-SEM-UNIDADE")


def test_criar_leito_rejeita_codigo_repetido_na_mesma_unidade(unidades, leitos):
    with pytest.raises(IntegrityError):
        criar(unidades[0]["id"], "A-01")


def test_criar_leito_permite_codigo_repetido_em_outra_unidade(unidades, leitos):
    row = criar(unidades[1]["id"], "B-02")

    assert row["unidade_id"] == unidades[1]["id"]
    assert row["codigo"] == "B-02"


def test_atualizar_codigo_preserva_unidade_situacao_e_historico(leitos):
    original = buscar_por_id(leitos[0]["id"])
    row = atualizar_codigo(original["id"], "LEITO-CORRIGIDO")

    assert row["id"] == original["id"]
    assert row["unidade_id"] == original["unidade_id"]
    assert row["codigo"] == "LEITO-CORRIGIDO"
    assert row["situacao"] == original["situacao"]
    assert row["criado_em"] == original["criado_em"]


def test_atualizar_codigo_rejeita_duplicidade_na_mesma_unidade(leitos):
    with pytest.raises(IntegrityError):
        atualizar_codigo(leitos[0]["id"], "A-01")


def test_atualizar_codigo_que_nao_muda_valor_preserva_dados(leitos):
    original = buscar_por_id(leitos[0]["id"])
    row = atualizar_codigo(original["id"], original["codigo"])

    assert row["id"] == original["id"]
    assert row["unidade_id"] == original["unidade_id"]
    assert row["codigo"] == original["codigo"]
    assert row["situacao"] == original["situacao"]
    assert row["criado_em"] == original["criado_em"]


def test_atualizar_codigo_de_id_ausente(leitos):
    assert atualizar_codigo(str(uuid4()), "LEITO-INEXISTENTE") is None
