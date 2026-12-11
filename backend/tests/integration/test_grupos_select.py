from uuid import uuid4

import pytest
from sqlalchemy import text
from tests.schema import create_domain_tables

from prontuario_backend.config.database import engine
from prontuario_backend.models.grupos import buscar_por_id, listar_por_turma


@pytest.fixture
def grupos_select(application_schema):
    db = engine()
    professor_id = str(uuid4())
    turma_ids = [str(uuid4()) for _ in range(3)]
    grupos = [
        {
            "id": str(uuid4()),
            "turma_id": turma_ids[0],
            "nome": "Zeta",
        },
        {
            "id": str(uuid4()),
            "turma_id": turma_ids[0],
            "nome": "Alfa",
        },
        {
            "id": str(uuid4()),
            "turma_id": turma_ids[0],
            "nome": "Alfa",
        },
        {
            "id": str(uuid4()),
            "turma_id": turma_ids[1],
            "nome": "Grupo exclusivo",
        },
    ]

    try:
        with db.begin() as connection:
            connection.execute(text("DROP TABLE IF EXISTS cadastro__grupos_trabalho"))
            create_domain_tables(connection, "cadastro__grupos_trabalho")
            connection.execute(
                text("""
                    INSERT INTO cadastro__usuarios (id, nome, login, provedor)
                    VALUES (:id, 'Professor de teste', :login, 'test')
                """),
                {"id": professor_id, "login": f"grupos-{uuid4().hex}"},
            )
            connection.execute(
                text("""
                    INSERT INTO cadastro__turmas
                        (id, codigo, nome, professor_id)
                    VALUES
                        (:id, :codigo, :nome, :professor_id)
                """),
                [
                    {
                        "id": turma_id,
                        "codigo": f"TURMA-{uuid4().hex}",
                        "nome": f"Turma {index}",
                        "professor_id": professor_id,
                    }
                    for index, turma_id in enumerate(turma_ids)
                ],
            )
            connection.execute(
                text("""
                    INSERT INTO cadastro__grupos_trabalho
                        (id, turma_id, nome, criado_por)
                    VALUES
                        (:id, :turma_id, :nome, :criado_por)
                """),
                [grupo | {"criado_por": professor_id} for grupo in grupos],
            )
        yield {
            "grupos": grupos,
            "professor_id": professor_id,
            "turma_ids": turma_ids,
        }
    finally:
        with db.begin() as connection:
            connection.execute(text("DROP TABLE IF EXISTS cadastro__grupos_trabalho"))
            connection.execute(
                text("DELETE FROM cadastro__turmas WHERE id = :id"),
                [{"id": turma_id} for turma_id in turma_ids],
            )
            connection.execute(
                text("DELETE FROM cadastro__usuarios WHERE id = :id"),
                {"id": professor_id},
            )


def test_buscar_por_id_retorna_grupo_ou_none(grupos_select):
    grupo = grupos_select["grupos"][0]

    encontrado = buscar_por_id(grupo["id"])

    assert encontrado["id"] == grupo["id"]
    assert encontrado["turma_id"] == grupo["turma_id"]
    assert encontrado["nome"] == grupo["nome"]
    assert encontrado["criado_por"] == grupos_select["professor_id"]
    assert encontrado["status"] == "ativo"
    assert encontrado["criado_em"] is not None
    assert buscar_por_id(str(uuid4())) is None
    assert buscar_por_id("") is None


def test_listar_por_turma_ordena_pagina_e_isola_turmas(grupos_select):
    turma_id, outra_turma_id, turma_vazia_id = grupos_select["turma_ids"]
    grupos_da_turma = [
        grupo for grupo in grupos_select["grupos"] if grupo["turma_id"] == turma_id
    ]
    esperados = sorted(grupos_da_turma, key=lambda grupo: (grupo["nome"], grupo["id"]))

    itens, total = listar_por_turma(turma_id, 10)
    pagina, total_pagina = listar_por_turma(turma_id, 2, 1)
    outra_turma, total_outra = listar_por_turma(outra_turma_id, 10)
    turma_vazia, total_vazia = listar_por_turma(turma_vazia_id, 10)

    assert total == 3
    assert [item["id"] for item in itens] == [grupo["id"] for grupo in esperados]
    assert total_pagina == 3
    assert [item["id"] for item in pagina] == [grupo["id"] for grupo in esperados[1:3]]
    assert total_outra == 1
    assert [item["id"] for item in outra_turma] == [grupos_select["grupos"][3]["id"]]
    assert turma_vazia == []
    assert total_vazia == 0


@pytest.mark.parametrize(
    ("limite", "deslocamento"),
    [(0, 0), (101, 0), (10, -1), (10, 100001), (True, 0), (10, False)],
)
def test_listar_por_turma_rejeita_paginacao_invalida(monkeypatch, limite, deslocamento):
    def banco_nao_deve_ser_acessado():
        pytest.fail("A validação deve acontecer antes da conexão com o banco")

    monkeypatch.setattr(
        "prontuario_backend.models.grupos.engine",
        banco_nao_deve_ser_acessado,
    )

    with pytest.raises(ValueError, match="paginação"):
        listar_por_turma(str(uuid4()), limite, deslocamento)
