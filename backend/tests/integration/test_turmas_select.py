import pytest
from sqlalchemy import text

from prontuario_backend.models.turmas import buscar_por_codigo, listar_paginadas

PROFESSOR_ID = "00000000-0000-0000-0000-000000000601"
TURMAS = (
    {
        "id": "00000000-0000-0000-0000-000000000003",
        "codigo": "TURMA-SELECT-03",
        "nome": "Nome repetido",
    },
    {
        "id": "00000000-0000-0000-0000-000000000001",
        "codigo": "TURMA-SELECT-01",
        "nome": "Nome repetido",
    },
    {
        "id": "00000000-0000-0000-0000-000000000002",
        "codigo": "TURMA-SELECT-02",
        "nome": "Alfa",
    },
)


@pytest.fixture
def turmas_select(application_schema):
    try:
        with application_schema.begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO cadastro__usuarios (id, nome, login, provedor)
                    VALUES (:id, 'Professor de teste', 'turmas-select-professor', 'test')
                    """
                ),
                {"id": PROFESSOR_ID},
            )
            connection.execute(
                text(
                    """
                    INSERT INTO cadastro__turmas (id, codigo, nome, professor_id)
                    VALUES (:id, :codigo, :nome, :professor_id)
                    """
                ),
                [row | {"professor_id": PROFESSOR_ID} for row in TURMAS],
            )
        yield
    finally:
        with application_schema.begin() as connection:
            connection.execute(
                text(
                    """
                    DELETE FROM cadastro__turma_alunos
                    WHERE turma_id IN (
                        SELECT id FROM cadastro__turmas
                        WHERE codigo LIKE 'TURMA-SELECT-%'
                    )
                    """
                )
            )
            connection.execute(
                text("DELETE FROM cadastro__turmas WHERE codigo LIKE 'TURMA-SELECT-%'")
            )
            connection.execute(
                text("DELETE FROM cadastro__usuarios WHERE id = :id"),
                {"id": PROFESSOR_ID},
            )


def test_buscar_por_codigo_retorna_turma_ou_none(turmas_select):
    found = buscar_por_codigo("TURMA-SELECT-01")

    assert found["id"] == TURMAS[1]["id"]
    assert found["codigo"] == "TURMA-SELECT-01"
    assert buscar_por_codigo("TURMA-SELECT-INEXISTENTE") is None


def test_listar_paginadas_ordena_por_nome_e_id_com_nomes_iguais(turmas_select):
    rows, total = listar_paginadas(10, 0)

    assert total == 3
    assert [row["id"] for row in rows] == [
        "00000000-0000-0000-0000-000000000002",
        "00000000-0000-0000-0000-000000000001",
        "00000000-0000-0000-0000-000000000003",
    ]
