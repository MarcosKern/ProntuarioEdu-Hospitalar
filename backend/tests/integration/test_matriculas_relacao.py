from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from prontuario_backend.config.database import engine
from prontuario_backend.models.matriculas import (
    encerrar,
    listar_ativas,
    matricular,
)
from prontuario_backend.models.turmas import criar as criar_turma


@pytest.fixture
def contexto_matricula(application_schema):
    """
    Cria professor, aluno e turma para os testes.
    Remove os registros ao finalizar.
    """

    professor_id = str(uuid4())
    aluno_id = str(uuid4())
    turma_id = None

    try:
        with engine().begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO cadastro__usuarios
                        (id, nome, login, provedor)
                    VALUES
                        (:id, :nome, :login, 'externo')
                    """
                ),
                [
                    {
                        "id": professor_id,
                        "nome": "Professor de Teste",
                        "login": f"professor-{uuid4().hex[:12]}",
                    },
                    {
                        "id": aluno_id,
                        "nome": "Aluno de Teste",
                        "login": f"aluno-{uuid4().hex[:12]}",
                    },
                ],
            )

        turma = criar_turma(
            {
                "codigo": f"TURMA-{uuid4().hex[:12]}",
                "nome": "Turma de Teste",
                "professor_id": professor_id,
                "periodo": "2026/2",
            }
        )

        turma_id = turma["id"]

        yield {
            "professor_id": professor_id,
            "aluno_id": aluno_id,
            "turma_id": turma_id,
        }

    finally:
        with engine().begin() as connection:
            if turma_id:
                connection.execute(
                    text(
                        """
                        DELETE FROM cadastro__turma_alunos
                        WHERE turma_id = :id
                        """
                    ),
                    {"id": turma_id},
                )

                connection.execute(
                    text(
                        """
                        DELETE FROM cadastro__turmas
                        WHERE id = :id
                        """
                    ),
                    {"id": turma_id},
                )

            connection.execute(
                text(
                    """
                    DELETE FROM cadastro__usuarios
                    WHERE id IN (:professor_id, :aluno_id)
                    """
                ),
                {
                    "professor_id": professor_id,
                    "aluno_id": aluno_id,
                },
            )


def test_listar_ativas_retorna_matriculas_da_turma(
    mysql_url,
    contexto_matricula,
):
    turma_id = contexto_matricula["turma_id"]
    aluno_id = contexto_matricula["aluno_id"]

    criada = matricular(turma_id, aluno_id)

    resultado = listar_ativas(turma_id)

    assert len(resultado) == 1
    assert resultado[0]["id"] == criada["id"]
    assert resultado[0]["turma_id"] == turma_id
    assert resultado[0]["aluno_id"] == aluno_id
    assert resultado[0]["status"] == "ativo"
    assert resultado[0]["saiu_em"] is None


def test_listar_ativas_retorna_lista_vazia(
    mysql_url,
    contexto_matricula,
):
    resultado = listar_ativas(contexto_matricula["turma_id"])

    assert resultado == []


def test_matricular_aluno_existente(
    mysql_url,
    contexto_matricula,
):
    turma_id = contexto_matricula["turma_id"]
    aluno_id = contexto_matricula["aluno_id"]

    resultado = matricular(turma_id, aluno_id)

    assert resultado is not None
    assert resultado["id"] is not None
    assert resultado["turma_id"] == turma_id
    assert resultado["aluno_id"] == aluno_id
    assert resultado["status"] == "ativo"
    assert resultado["saiu_em"] is None


def test_matricular_aluno_com_turma_inexistente(
    mysql_url,
    contexto_matricula,
):
    with pytest.raises(ValueError, match="Turma não encontrada"):
        matricular(str(uuid4()), contexto_matricula["aluno_id"])


def test_matricular_aluno_inexistente(
    mysql_url,
    contexto_matricula,
):
    with pytest.raises(ValueError, match="Aluno não encontrado"):
        matricular(contexto_matricula["turma_id"], str(uuid4()))


def test_impedir_matricula_ativa_duplicada(
    mysql_url,
    contexto_matricula,
):
    turma_id = contexto_matricula["turma_id"]
    aluno_id = contexto_matricula["aluno_id"]

    primeira = matricular(turma_id, aluno_id)

    with pytest.raises(ValueError, match="matrícula ativa"):
        matricular(turma_id, aluno_id)

    resultado = listar_ativas(turma_id)

    assert len(resultado) == 1
    assert resultado[0]["id"] == primeira["id"]


def test_encerrar_matricula_preservando_historico(
    mysql_url,
    contexto_matricula,
):
    turma_id = contexto_matricula["turma_id"]
    aluno_id = contexto_matricula["aluno_id"]

    criada = matricular(turma_id, aluno_id)

    resultado = encerrar(criada["id"], turma_id)

    assert resultado is not None
    assert resultado["id"] == criada["id"]
    assert resultado["status"] == "inativo"
    assert resultado["saiu_em"] is not None

    # A matrícula encerrada não deve aparecer entre as ativas.
    assert listar_ativas(turma_id) == []

    # O registro original continua armazenado.
    with engine().connect() as connection:
        historico = (
            connection.execute(
                text(
                    """
                SELECT id, turma_id, aluno_id, status, saiu_em
                FROM cadastro__turma_alunos
                WHERE id = :id
                """
                ),
                {"id": criada["id"]},
            )
            .mappings()
            .one_or_none()
        )

    assert historico is not None
    assert historico["id"] == criada["id"]
    assert historico["status"] == "inativo"
    assert historico["saiu_em"] is not None


def test_permitir_nova_matricula_apos_encerramento(
    mysql_url,
    contexto_matricula,
):
    turma_id = contexto_matricula["turma_id"]
    aluno_id = contexto_matricula["aluno_id"]

    primeira = matricular(turma_id, aluno_id)

    encerrar(primeira["id"], turma_id)

    segunda = matricular(turma_id, aluno_id)

    assert segunda is not None
    assert segunda["id"] != primeira["id"]
    assert segunda["status"] == "ativo"

    # Somente a nova matrícula deve estar ativa.
    ativas = listar_ativas(turma_id)

    assert len(ativas) == 1
    assert ativas[0]["id"] == segunda["id"]

    # As duas matrículas devem continuar no histórico.
    with engine().connect() as connection:
        historico = (
            connection.execute(
                text(
                    """
                SELECT id, status, saiu_em
                FROM cadastro__turma_alunos
                WHERE turma_id = :turma_id
                  AND aluno_id = :aluno_id
                ORDER BY ingressou_em, id
                """
                ),
                {
                    "turma_id": turma_id,
                    "aluno_id": aluno_id,
                },
            )
            .mappings()
            .all()
        )

    assert len(historico) == 2
    assert historico[0]["id"] == primeira["id"]
    assert historico[0]["status"] == "inativo"
    assert historico[0]["saiu_em"] is not None

    assert historico[1]["id"] == segunda["id"]
    assert historico[1]["status"] == "ativo"
    assert historico[1]["saiu_em"] is None


def test_encerrar_matricula_inexistente(
    mysql_url,
    contexto_matricula,
):
    resultado = encerrar(
        str(uuid4()),
        contexto_matricula["turma_id"],
    )

    assert resultado is None


def test_rejeitar_data_de_saida_anterior_a_entrada(
    mysql_url,
    contexto_matricula,
):
    agora = datetime.now(UTC).replace(tzinfo=None)

    ingressou_em = agora + timedelta(days=1)
    saiu_em = agora

    with pytest.raises(DBAPIError) as exc_info:
        with engine().begin() as connection:
            connection.execute(
                text(
                    """
                    INSERT INTO cadastro__turma_alunos
                        (
                            id,
                            turma_id,
                            aluno_id,
                            ingressou_em,
                            saiu_em,
                            status
                        )
                    VALUES
                        (
                            :id,
                            :turma_id,
                            :aluno_id,
                            :ingressou_em,
                            :saiu_em,
                            'inativo'
                        )
                    """
                ),
                {
                    "id": str(uuid4()),
                    "turma_id": contexto_matricula["turma_id"],
                    "aluno_id": contexto_matricula["aluno_id"],
                    "ingressou_em": ingressou_em,
                    "saiu_em": saiu_em,
                },
            )

    assert exc_info.value.orig.args[0] == 3819
