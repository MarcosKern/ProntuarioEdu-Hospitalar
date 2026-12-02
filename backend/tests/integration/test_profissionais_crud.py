from uuid import uuid4

from sqlalchemy import text

from prontuario_backend.config.database import engine
from prontuario_backend.models.profissionais import (
    atualizar,
    buscar_por_id,
    criar,
    desativar,
    listar_ativos,
)


def test_criar_profissional_com_dados_de_registro_nulos(profissionais):
    row = criar(
        {
            "nome": "Carla",
            "categoria": "estudante",
        }
    )

    assert row["id"]
    assert row["nome"] == "Carla"
    assert row["categoria"] == "estudante"
    assert row["conselho"] is None
    assert row["numero_registro"] is None
    assert row["uf_registro"] is None
    assert row["ativo"] == 1
    assert row["criado_em"] is not None
    assert buscar_por_id(row["id"]) == row


def test_buscar_profissional_e_listar_ativos(profissionais):
    found = buscar_por_id(profissionais[0]["id"])

    assert found["nome"] == "Ana"
    assert found["categoria"] == "enfermeiro"
    assert buscar_por_id(str(uuid4())) is None
    assert [row["nome"] for row in listar_ativos(10)] == ["Ana", "Ana", "Bruno"]


def test_atualizar_profissional_preserva_id(profissionais):
    profissional = profissionais[0]
    row = atualizar(
        profissional["id"],
        {
            "nome": "Ana atualizada",
            "numero_registro": None,
        },
    )

    assert row["id"] == profissional["id"]
    assert row["nome"] == "Ana atualizada"
    assert row["numero_registro"] is None
    assert atualizar(str(uuid4()), {"nome": "Ausente"}) is None


def test_desativar_profissional_mantem_vinculo_com_usuario(
    application_schema,
    profissionais,
):
    profissional = profissionais[0]
    usuario_id = str(uuid4())
    with application_schema.begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO cadastro__usuarios
                    (id, nome, profissional_id, login, hash_senha)
                VALUES
                    (:id, :nome, :profissional_id, :login, :hash_senha)
                """
            ),
            {
                "id": usuario_id,
                "nome": "Usuario vinculado",
                "profissional_id": profissional["id"],
                "login": "usuario-vinculado",
                "hash_senha": "hash-ficticio-para-teste",
            },
        )

    row = desativar(profissional["id"])

    assert row["id"] == profissional["id"]
    assert row["ativo"] == 0
    assert profissional["id"] not in {
        item["id"] for item in listar_ativos(10)
    }
    with engine().connect() as connection:
        vinculada = connection.execute(
            text(
                "SELECT profissional_id "
                "FROM cadastro__usuarios "
                "WHERE id = :id"
            ),
            {"id": usuario_id},
        ).scalar_one()
    assert vinculada == profissional["id"]
