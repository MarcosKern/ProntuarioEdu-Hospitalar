from uuid import uuid4

import pytest
from sqlalchemy import text

from prontuario_backend.config.database import engine
from prontuario_backend.models.profissionais import (
    buscar_por_id,
    listar_ativos,
    listar_ativos_paginados,
)


def inserir_profissional(
    connection,
    nome,
    *,
    ativo=1,
    categoria="Medicina",
    conselho=None,
    numero_registro=None,
    uf_registro=None,
):
    profissional_id = str(uuid4())
    connection.execute(
        text("""
            INSERT INTO cadastro__profissionais
                (id, nome, categoria, conselho, numero_registro, uf_registro, ativo)
            VALUES
                (:id, :nome, :categoria, :conselho, :numero_registro,
                 :uf_registro, :ativo)
        """),
        {
            "id": profissional_id,
            "nome": nome,
            "categoria": categoria,
            "conselho": conselho,
            "numero_registro": numero_registro,
            "uf_registro": uf_registro,
            "ativo": ativo,
        },
    )
    return profissional_id


def test_buscar_por_id_retorna_campos_e_id_ausente(application_schema):
    with engine().begin() as connection:
        profissional_id = inserir_profissional(
            connection,
            "Dra. Ana",
            conselho="CRM",
            numero_registro="12345",
            uf_registro="SP",
        )

    try:
        profissional = buscar_por_id(profissional_id)

        assert profissional["id"] == profissional_id
        assert profissional["nome"] == "Dra. Ana"
        assert profissional["conselho"] == "CRM"
        assert profissional["numero_registro"] == "12345"
        assert profissional["uf_registro"] == "SP"
        assert profissional["criado_em"] is not None
        assert buscar_por_id(str(uuid4())) is None
    finally:
        with engine().begin() as connection:
            connection.execute(
                text("DELETE FROM cadastro__profissionais WHERE id = :id"),
                {"id": profissional_id},
            )


def test_buscar_por_id_preserva_campos_opcionais_nulos(application_schema):
    with engine().begin() as connection:
        profissional_id = inserir_profissional(connection, "Profissional sem registro")

    try:
        profissional = buscar_por_id(profissional_id)

        assert profissional["conselho"] is None
        assert profissional["numero_registro"] is None
        assert profissional["uf_registro"] is None
    finally:
        with engine().begin() as connection:
            connection.execute(
                text("DELETE FROM cadastro__profissionais WHERE id = :id"),
                {"id": profissional_id},
            )


def test_listar_ativos_paginados_filtra_e_conta_resultados(application_schema):
    with engine().begin() as connection:
        first = inserir_profissional(connection, "Ana 50%_ A")
        second = inserir_profissional(connection, "Ana 50%_ B")
        wrong_percent = inserir_profissional(connection, "Ana 50x_ A")
        wrong_underscore = inserir_profissional(connection, "Ana 50%X A")
        wrong_category = inserir_profissional(
            connection, "Ana 50%_ enfermagem", categoria="Enfermagem"
        )
        inactive = inserir_profissional(connection, "Ana 50%_ inativa", ativo=0)

    try:
        items, total = listar_ativos_paginados(1, 1, nome="50%_", categoria="Medicina")
        empty_page, empty_total = listar_ativos_paginados(
            1, 2, nome="50%_", categoria="Medicina"
        )

        assert total == 2
        assert [item["id"] for item in items] == [second]
        assert empty_total == total
        assert empty_page == []
    finally:
        with engine().begin() as connection:
            connection.execute(
                text("""
                    DELETE FROM cadastro__profissionais
                    WHERE id IN (
                        :first, :second, :wrong_percent, :wrong_underscore,
                        :wrong_category, :inactive
                    )
                """),
                {
                    "first": first,
                    "second": second,
                    "wrong_percent": wrong_percent,
                    "wrong_underscore": wrong_underscore,
                    "wrong_category": wrong_category,
                    "inactive": inactive,
                },
            )


def test_listar_ativos_ordena_por_nome_e_id_e_aplica_paginacao(application_schema):
    with engine().begin() as connection:
        alfa_1 = "00000000-0000-0000-0000-000000000001"
        alfa_2 = "00000000-0000-0000-0000-000000000002"
        bravo = inserir_profissional(connection, "Bravo")
        inativo = inserir_profissional(connection, "Zeta", ativo=0)
        for profissional_id, nome in ((alfa_1, "Alfa"), (alfa_2, "Alfa")):
            connection.execute(
                text("""
                    INSERT INTO cadastro__profissionais
                        (id, nome, categoria, ativo)
                    VALUES (:id, :nome, 'Medicina', 1)
                """),
                {"id": profissional_id, "nome": nome},
            )

    try:
        primeira = listar_ativos(2)
        segunda = listar_ativos(2, 2)

        assert [item["id"] for item in primeira] == [alfa_1, alfa_2]
        assert all(item["nome"] == "Alfa" for item in primeira)
        assert [item["nome"] for item in segunda] == ["Bravo"]
        assert all(item["id"] != inativo for item in listar_ativos(100))
    finally:
        with engine().begin() as connection:
            connection.execute(
                text("""
                    DELETE FROM cadastro__profissionais
                    WHERE id IN (:alfa_1, :alfa_2, :bravo, :inativo)
                """),
                {
                    "alfa_1": alfa_1,
                    "alfa_2": alfa_2,
                    "bravo": bravo,
                    "inativo": inativo,
                },
            )


@pytest.mark.parametrize(
    ("limite", "deslocamento", "erro"),
    [
        (-1, 0, ValueError),
        (0, 0, ValueError),
        (101, 0, ValueError),
        (1, -1, ValueError),
        (1, 100001, ValueError),
        (True, 0, TypeError),
        (1, False, TypeError),
        (None, 0, TypeError),
        (1, 1.5, TypeError),
    ],
)
def test_listar_ativos_rejeita_paginacao_invalida(
    application_schema, limite, deslocamento, erro
):
    with pytest.raises(erro):
        listar_ativos(limite, deslocamento)
